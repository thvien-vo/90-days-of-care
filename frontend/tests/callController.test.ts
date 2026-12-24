import { describe, expect, it, vi } from "vitest";
import { ApiError, type Call, type CallApi, type TurnInput } from "../src/lib/api";
import { CallController, type Tools } from "../src/lib/callController";
import type { HearResult } from "../src/lib/voice";
import { downsample, encodeWav } from "../src/lib/wav";

function makeCall(over: Partial<Call> = {}): Call {
  return {
    id: 7, patient_id: 1, patient_name: "bà Hoa", finished: false, outcome: null, recording_allowed: null, elapsed_ms: 0,
    turn_no: 1, emergency: false, keywords_only: false, unwell: false, family_message: null,
    turns: [{ turn_no: 1, speaker: "ai", text: "Dạ cháu chào bà.", start_ms: 0, end_ms: 0, has_audio: false }],
    ...over,
  };
}

function reply(call: Call, input: TurnInput, over: Partial<Call> = {}): Call {
  const n = call.turn_no;
  return {
    ...call,
    turn_no: n + 2,
    turns: [
      ...call.turns,
      { turn_no: n + 1, speaker: "nguoi_benh", text: input.text, ...input.timing, has_audio: false },
      { turn_no: n + 2, speaker: "ai", text: "Dạ vâng ạ.", start_ms: 0, end_ms: 0, has_audio: false },
    ],
    ...over,
  };
}

function setup(heard: HearResult[], call = makeCall(), after: Partial<Call> = { finished: true }) {
  let clock = 1000;
  const queue = [...heard];
  const cancel = vi.fn();
  const recorder = { start: vi.fn(async () => {}), soFar: vi.fn(() => null), stop: vi.fn(() => new Blob(["x"])), close: vi.fn() };
  const turn = vi.fn(async (_id: number, input: TurnInput) => reply(call, input, after));
  const api = {
    turn, get: vi.fn(async () => call), end: vi.fn(async () => ({ ...call, finished: true })),
    uploadAudio: vi.fn(async () => ({})), active: vi.fn(), answer: vi.fn(), decline: vi.fn(),
  };
  const listen = vi.fn(() => {
    const next = queue.shift();
    return { done: next ? Promise.resolve(next) : new Promise<HearResult>(() => {}), cancel };
  });
  const tools: Tools = {
    api: api as unknown as CallApi,
    ears: { supported: true, listen },
    mouth: { speak: vi.fn(async () => true), stop: vi.fn() },
    createRecorder: () => recorder,
    now: () => (clock += 100),
    wait: async () => {},
  };
  return { controller: new CallController(call, tools), api, recorder, listen, cancel, tools };
}

describe("CallController", () => {
  it("đọc, nghe, gửi rồi kết thúc", async () => {
    const { controller, api } = setup([{ text: "Ừ", speechStart: null }]);
    await controller.begin();
    expect(api.turn.mock.calls[0][1]).toMatchObject({ text: "Ừ", expected_turn: 1, source: "giong_noi" });
    expect(controller.getSnapshot().phase).toBe("da_xong");
  });

  it("chưa đồng ý thì không mở máy ghi âm", async () => {
    for (const allowed of [null, false]) {
      const { controller, api, recorder } = setup([{ text: "Ừ", speechStart: null }], makeCall({ recording_allowed: allowed }));
      await controller.begin();
      expect(recorder.start).not.toHaveBeenCalled();
      expect(api.uploadAudio).not.toHaveBeenCalled();
    }
  });

  it("đã đồng ý thì gửi tiếng của đúng lượt người bệnh", async () => {
    const { controller, api } = setup([{ text: "Uống đều", speechStart: null }], makeCall({ recording_allowed: true, turn_no: 5 }));
    await controller.begin();
    expect(api.uploadAudio).toHaveBeenCalledWith(7, 6, expect.any(Number), expect.any(Blob));
  });

  it("micro bị từ chối thì chuyển sang gõ chữ", async () => {
    const { controller, api } = setup([{ error: "bi_tu_choi" }]);
    await controller.begin();
    expect(controller.getSnapshot()).toMatchObject({ phase: "cho_go", micOn: false });
    expect(controller.getSnapshot().notice).toContain("Micro đang bị chặn");
    await controller.sendText("Bà uống đều");
    expect(api.turn.mock.calls[0][1]).toMatchObject({ text: "Bà uống đều", source: "chu" });
  });

  it("tắt micro giữa chừng thì ngừng nghe và vẫn gõ được", async () => {
    const { controller, api, cancel } = setup([]);
    void controller.begin();
    await vi.waitFor(() => expect(controller.getSnapshot().phase).toBe("dang_nghe"));
    await controller.toggleMic();
    expect(cancel).toHaveBeenCalled();
    expect(controller.getSnapshot()).toMatchObject({ phase: "cho_go", micOn: false });
    await controller.sendText("Ừ");
    expect(api.turn).toHaveBeenCalledOnce();
  });

  it("im lặng thì nghe lại 2 lần rồi mới báo cho máy chủ", async () => {
    const silent = { text: "", speechStart: null };
    const { controller, api, listen } = setup([silent, silent, silent]);
    await controller.begin();
    expect(listen).toHaveBeenCalledTimes(3);
    expect(api.turn.mock.calls[0][1].text).toBe("");
  });

  it("mất mạng thì giữ lại lời nói để gửi lại", async () => {
    const { controller, api } = setup([{ text: "Bà chóng mặt", speechStart: null }]);
    api.turn.mockRejectedValueOnce(new ApiError(0, "Mất kết nối"));
    await controller.begin();
    expect(controller.getSnapshot()).toMatchObject({ phase: "loi_gui", pending: "Bà chóng mặt" });
    await controller.retry();
    expect(api.turn.mock.calls[1][1].text).toBe("Bà chóng mặt");
    expect(controller.getSnapshot().phase).toBe("da_xong");
  });

  it("máy chủ báo trùng lượt thì lấy lại trạng thái thật", async () => {
    const { controller, api } = setup([{ text: "Ừ", speechStart: null }]);
    api.turn.mockRejectedValueOnce(new ApiError(409, "trùng"));
    api.get.mockResolvedValueOnce(makeCall({ finished: true }));
    await controller.begin();
    expect(controller.getSnapshot().phase).toBe("da_xong");
  });

  it("đang mất mạng mà cúp máy thì gửi nốt lời kể rồi mới kết thúc", async () => {
    const { controller, api } = setup([{ text: "Bà đau ngực", speechStart: null }]);
    api.turn.mockRejectedValueOnce(new ApiError(0, "Mất kết nối"));
    await controller.begin();
    expect(controller.getSnapshot().notice).toContain("115");
    api.turn.mockRejectedValueOnce(new ApiError(0, "Mất kết nối"));
    await controller.hangUp();
    expect(controller.getSnapshot()).toMatchObject({ phase: "loi_gui", pending: "Bà đau ngực" });
    expect(api.end).not.toHaveBeenCalled();
    await controller.hangUp();
    expect(api.turn.mock.calls[2][1].text).toBe("Bà đau ngực");
    expect(controller.getSnapshot().phase).toBe("da_xong");
  });

  it("nói rất dài thì cắt bớt, không kẹt cuộc gọi", async () => {
    const { controller, api } = setup([{ text: "a ".repeat(9000), speechStart: null }]);
    await controller.begin();
    expect(api.turn.mock.calls[0][1].text.length).toBe(8000);
  });

  it("cúp máy thì ngừng nghe", async () => {
    const { controller, api, cancel } = setup([]);
    void controller.begin();
    await vi.waitFor(() => expect(controller.getSnapshot().phase).toBe("dang_nghe"));
    await controller.hangUp();
    expect(cancel).toHaveBeenCalled();
    expect(api.end).toHaveBeenCalledWith(7);
    expect(controller.getSnapshot().phase).toBe("da_xong");
  });

  it("không có giọng tiếng Việt thì báo và vẫn gọi tiếp", async () => {
    const { controller, tools, api } = setup([{ text: "Ừ", speechStart: null }]);
    tools.mouth!.speak = async () => false;
    await controller.begin();
    expect(controller.getSnapshot().notice).toContain("chưa có giọng đọc");
    expect(api.turn).toHaveBeenCalled();
  });
});

describe("WAV", () => {
  it("đúng phần đầu và độ dài", () => {
    const view = new DataView(encodeWav(new Float32Array([0, 1, -1]), 16000));
    expect(view.byteLength).toBe(50);
    expect(view.getUint32(24, true)).toBe(16000);
    expect(view.getInt16(46, true)).toBe(32767);
  });
  it("hạ từ 48 kHz xuống 16 kHz", () => {
    expect(downsample(new Float32Array(4800).fill(0.5), 48000)).toHaveLength(1600);
    expect(downsample(new Float32Array(4800).fill(0.5), 48000)[10]).toBeCloseTo(0.5);
  });
});
