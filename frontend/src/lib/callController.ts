import { ApiError, type Call, type CallApi, type Span, type TurnInput } from "./api";
import type { Recorder } from "./recorder";
import type { Ears, HearError, Mouth } from "./voice";

export type Phase = "dang_noi" | "dang_nghe" | "cho_go" | "dang_gui" | "loi_gui" | "da_xong";

export interface Snapshot {
  call: Call;
  phase: Phase;
  partial: string;
  micOn: boolean;
  recording: boolean;
  notice: string;
  pending: string;
}

export interface Tools {
  api: CallApi;
  ears: Ears | null;
  mouth: Mouth | null;
  createRecorder: () => Recorder;
  now: () => number;
  wait: (ms: number) => Promise<void>;
}

const HEAR_NOTICE: Record<HearError, string> = {
  khong_ho_tro: "Trình duyệt này không nhận được giọng nói. Hãy gõ chữ bên dưới, hoặc mở bằng Chrome.",
  bi_tu_choi: "Micro đang bị chặn. Bấm biểu tượng cạnh thanh địa chỉ để cho phép, hoặc gõ chữ bên dưới.",
  mat_mang: "Không nhận được giọng nói vì mất mạng. Hãy gõ chữ bên dưới.",
  may_chu_loi: "Bộ nghe trên máy chưa chạy được. Hãy gõ chữ bên dưới.",
  khong_co_micro: "Không tìm thấy micro. Hãy gõ chữ bên dưới.",
};
const NO_VOICE = "Máy này chưa có giọng đọc tiếng Việt, nên AI chỉ hiện chữ.";
const EMERGENCY = "Nếu đang nguy cấp, gọi 115 ngay.";
const SILENT_RETRIES = 2;
const MAX_TEXT = 8000; // Cùng mức với máy chủ.

interface Outgoing {
  text: string;
  source: "chu" | "giong_noi";
  timing: Span;
  clip: { wav: Blob; startMs: number } | null;
}

/** Điều khiển một cuộc gọi: AI nói, rồi nghe, rồi gửi, lặp lại đến khi xong. */
export class CallController {
  private snapshot: Snapshot;
  private listeners = new Set<() => void>();
  private readonly startedAt: number;
  private aiTiming: Span | null = null;
  private stopListening: (() => void) | null = null;
  private recorder: Recorder | null = null;
  private round = 0; // Tăng mỗi khi có việc mới, để việc cũ còn dở tự dừng.
  private silentTimes = 0;
  private outgoing: Outgoing | null = null;
  private closed = false;

  constructor(
    call: Call,
    private readonly tools: Tools,
  ) {
    this.startedAt = tools.now() - call.elapsed_ms;
    this.snapshot = {
      call,
      phase: call.finished ? "da_xong" : "dang_noi",
      partial: "",
      micOn: tools.ears !== null,
      recording: false,
      notice: "",
      pending: "",
    };
  }

  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };
  getSnapshot = () => this.snapshot;

  /** Đọc câu AI mới nhất rồi bắt đầu nghe. */
  async begin(): Promise<void> {
    const round = ++this.round;
    const { call } = this.snapshot;
    const line = [...call.turns].reverse().find((t) => t.speaker === "ai");
    this.update({ phase: "dang_noi", partial: "", pending: "" });
    const start = this.ms();
    if (line && this.tools.mouth) {
      const spoken = await this.tools.mouth.speak({ callId: call.id, turnNo: line.turn_no, text: line.text });
      if (round !== this.round) return;
      if (!spoken) this.update({ notice: this.snapshot.notice || NO_VOICE });
    }
    this.aiTiming = { start_ms: start, end_ms: this.ms() };
    if (call.finished) return this.finish();
    await this.listen(round);
  }

  async sendText(text: string): Promise<void> {
    const clean = text.trim();
    if (!clean || !this.canType()) return;
    this.interrupt();
    this.aiTiming ??= { start_ms: this.ms(), end_ms: this.ms() };
    const at = this.ms();
    await this.deliver({ text: clean, source: "chu", timing: { start_ms: at, end_ms: at }, clip: null });
  }

  async retry(): Promise<void> {
    if (this.snapshot.phase === "loi_gui" && this.outgoing) await this.deliver(this.outgoing);
  }

  async toggleMic(): Promise<void> {
    if (!this.tools.ears) return;
    const micOn = !this.snapshot.micOn;
    this.update({ micOn, notice: "" });
    if (!micOn && this.snapshot.phase === "dang_nghe") {
      this.interrupt();
      this.update({ phase: "cho_go", partial: "", recording: false });
    } else if (micOn && this.snapshot.phase === "cho_go") {
      await this.listen(++this.round);
    }
  }

  async hangUp(): Promise<void> {
    this.interrupt();
    try {
      await this.sendUnsent();
      this.update({ call: await this.tools.api.end(this.snapshot.call.id), pending: "" });
      this.finish();
    } catch (e) {
      const phase = this.outgoing ? "loi_gui" : "cho_go";
      this.update({ phase, partial: "", recording: false, notice: `${message(e)}. Chưa kết thúc được, hãy bấm lại. ${EMERGENCY}` });
    }
  }

  /** Lời kể chưa gửi được có thể là dấu hiệu khẩn, nên gửi nốt trước khi cúp máy. */
  private async sendUnsent(): Promise<void> {
    const out = this.outgoing;
    if (!out) return;
    try {
      const call = await this.tools.api.turn(this.snapshot.call.id, this.toInput(out));
      this.update({ call });
    } catch (e) {
      if (!(e instanceof ApiError) || (e.status !== 409 && e.status !== 400)) throw e; // 409, 400: máy chủ đã nhận hoặc đã đóng cuộc gọi.
    }
    this.outgoing = null;
  }

  private toInput(out: Outgoing): TurnInput {
    return {
      text: out.text.slice(0, MAX_TEXT),
      expected_turn: this.snapshot.call.turn_no,
      source: out.source,
      timing: out.timing,
      ai_timing: this.aiTiming,
    };
  }

  close(): void {
    this.closed = true;
    this.interrupt();
    this.recorder?.close();
    this.tools.ears?.close?.();
  }

  canType(): boolean {
    return ["dang_noi", "dang_nghe", "cho_go"].includes(this.snapshot.phase) && !this.snapshot.call.finished;
  }

  private async listen(round: number): Promise<void> {
    if (!this.snapshot.micOn || !this.tools.ears) {
      this.update({ phase: "cho_go", partial: "", recording: false });
      return;
    }
    const recording = await this.startRecording();
    if (round !== this.round) {
      this.recorder?.stop();
      return;
    }
    const listenStart = this.ms();
    this.update({ phase: "dang_nghe", partial: "", recording });
    const session = this.tools.ears.listen((partial) => round === this.round && this.update({ partial }), this.snapshot.call.id);
    this.stopListening = session.cancel;
    const heard = await session.done;
    if (round !== this.round) return;
    this.stopListening = null;
    const end = this.ms();
    const wav = recording ? (this.recorder?.stop() ?? null) : null;

    if ("error" in heard) {
      this.update({ phase: "cho_go", micOn: false, partial: "", recording: false, notice: HEAR_NOTICE[heard.error] });
      return;
    }
    if (!heard.text && this.silentTimes < SILENT_RETRIES) {
      this.silentTimes++;
      return this.listen(round);
    }
    this.silentTimes = 0;
    const start = heard.speechStart === null ? listenStart : Math.max(listenStart, heard.speechStart - this.startedAt);
    await this.deliver({
      text: heard.text,
      source: "giong_noi",
      timing: { start_ms: Math.round(start), end_ms: Math.max(Math.round(start), end) },
      clip: wav && heard.text ? { wav, startMs: listenStart } : null,
    });
  }

  private async startRecording(): Promise<boolean> {
    if (!this.snapshot.call.recording_allowed) return false;
    try {
      this.recorder ??= this.tools.createRecorder();
      await this.recorder.start();
      return true;
    } catch {
      this.update({ notice: "Không ghi âm được. Cuộc gọi vẫn tiếp tục và chỉ lưu chữ." });
      return false;
    }
  }

  private async deliver(out: Outgoing): Promise<void> {
    const round = ++this.round;
    this.outgoing = out;
    this.update({ phase: "dang_gui", pending: out.text, partial: "", recording: false });
    const id = this.snapshot.call.id;
    try {
      const call = await this.tools.api.turn(id, this.toInput(out));
      if (out.clip) void this.upload(call, out.clip);
      if (round !== this.round) return;
      this.outgoing = null;
      this.aiTiming = null;
      this.update({ call, pending: "" });
    } catch (e) {
      if (round !== this.round) return;
      // 409 hoặc 400: máy chủ đã nhận lượt này hoặc cuộc gọi đã đóng. Lấy lại trạng thái thật rồi đi tiếp.
      if (e instanceof ApiError && (e.status === 409 || e.status === 400)) {
        const call = await this.tools.api.get(id).catch(() => null);
        if (call) {
          this.outgoing = null;
          this.update({ call, pending: "" });
          return this.begin();
        }
      }
      this.update({ phase: "loi_gui", notice: `${message(e)}. Lời vừa rồi chưa gửi được. ${EMERGENCY}` });
      return;
    }
    await this.begin();
  }

  private async upload(call: Call, clip: { wav: Blob; startMs: number }): Promise<void> {
    const turn = [...call.turns].reverse().find((t) => t.speaker === "nguoi_benh");
    if (!turn) return;
    for (let attempt = 1; attempt <= 3; attempt++) {
      try {
        await this.tools.api.uploadAudio(call.id, turn.turn_no, clip.startMs, clip.wav);
        return;
      } catch (e) {
        if (e instanceof ApiError && e.status >= 400 && e.status < 500) break;
        await this.tools.wait(500 * attempt);
      }
    }
    this.update({ notice: "Một đoạn ghi âm chưa lưu được. Nội dung chữ vẫn còn đủ." });
  }

  private finish(): void {
    this.tools.ears?.close?.();
    this.recorder?.close();
    this.recorder = null;
    this.update({ phase: "da_xong", partial: "", pending: "", recording: false });
  }

  private interrupt(): void {
    this.round++;
    this.stopListening?.();
    this.stopListening = null;
    this.recorder?.stop();
    this.tools.mouth?.stop();
  }

  private ms(): number {
    return Math.max(0, Math.round(this.tools.now() - this.startedAt));
  }

  private update(change: Partial<Snapshot>): void {
    if (this.closed) return;
    this.snapshot = { ...this.snapshot, ...change };
    this.listeners.forEach((l) => l());
  }
}

function message(e: unknown): string {
  return e instanceof Error ? e.message : "Có lỗi";
}
