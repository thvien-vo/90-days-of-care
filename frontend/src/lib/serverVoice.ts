/** Nghe và đọc qua máy chủ của hệ thống, dùng khi STT_PROVIDER hoặc TTS_PROVIDER không phải là Chrome. */

import { callApi, speechUrl } from "./api";
import { createRecorder, type Recorder } from "./recorder";
import { SpeechGate } from "./speechGate";
import { chromeMouth, type Ears, type HearResult, type Mouth } from "./voice";

/** Mỗi cuộc gọi một bộ, để micro mở sẵn giữa các lượt và trả lại khi hết cuộc. */
export function createServerEars(): Ears {
  let recorder: Recorder | null = null;
  let onLevel: ((rms: number, ms: number) => void) | null = null;

  return {
    supported: true,
    listen(_onPartial, callId) {
      let finish: (result: HearResult) => void = () => {};
      const done = new Promise<HearResult>((resolve) => (finish = resolve));
      const stop = () => {
        onLevel = null;
        recorder?.stop();
      };
      const gate = new SpeechGate();
      let speechStart: number | null = null;
      let early: Promise<string> | null = null;

      const transcribe = () => {
        const wav = recorder?.soFar();
        const text = wav ? callApi.transcribe(callId, wav).then((r) => r.text) : Promise.resolve("");
        text.catch(() => {}); // Lỗi được xử lý ở chỗ chờ kết quả.
        return text;
      };
      const level = (rms: number, ms: number) => {
        const event = gate.feed(rms, ms);
        if (event === "bat_dau") speechStart = performance.now() - ms;
        else if (event === "tam_ngung") early = transcribe();
        else if (event === "khong_noi") {
          stop();
          finish({ text: "", speechStart: null });
        } else if (event === "xong") {
          // Bản chữ lấy trước chỉ dùng được khi từ lúc đó người bệnh không nói thêm.
          const text = gate.paused && early ? early : transcribe();
          stop();
          text.then((t) => finish({ text: t, speechStart }), () => finish({ error: "may_chu_loi" }));
        }
      };

      recorder ??= createRecorder((rms, ms) => onLevel?.(rms, ms));
      recorder.start().then(
        () => (onLevel = level),
        (e: unknown) => finish({ error: e instanceof DOMException && e.name === "NotFoundError" ? "khong_co_micro" : "bi_tu_choi" }),
      );
      return {
        done,
        cancel: () => {
          stop();
          finish({ text: "", speechStart: null });
        },
      };
    },
    close() {
      onLevel = null;
      recorder?.close();
      recorder = null;
    },
  };
}

let playing: { audio: HTMLAudioElement; stop: () => void } | null = null;

/** Bộ đọc ở máy chủ hỏng thì thử giọng của Chrome, vẫn không có thì chỉ hiện chữ. */
export const serverMouth: Mouth = {
  async speak(line) {
    serverMouth.stop();
    const audio = new Audio(speechUrl(line.callId, line.turnNo));
    let stopped = false;
    const ok = await new Promise<boolean>((resolve) => {
      playing = { audio, stop: () => ((stopped = true), resolve(true)) };
      audio.onended = () => resolve(true);
      audio.onerror = () => resolve(false);
      audio.play().catch(() => resolve(false));
    });
    if (playing?.audio === audio) playing = null;
    return ok || stopped ? true : chromeMouth.speak(line);
  },
  stop() {
    playing?.audio.pause();
    playing?.stop();
    playing = null;
    chromeMouth.stop();
  },
};
