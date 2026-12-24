import { downsample, encodeWav, WAV_RATE } from "./wav";

const WORKLET = `
class Tap extends AudioWorkletProcessor {
  // Gộp khoảng 20 mili giây một lần gửi. Gửi từng mẩu 128 mẫu thì máy yếu xử lý không kịp.
  held = [];
  process(inputs) {
    if (inputs[0][0]) this.held.push(inputs[0][0].slice());
    if (this.held.length >= 8) {
      const out = new Float32Array(this.held.length * 128);
      this.held.forEach((h, i) => out.set(h, i * 128));
      this.port.postMessage(out);
      this.held = [];
    }
    return true;
  }
}
registerProcessor("tap", Tap);`;

export interface Recorder {
  start(): Promise<void>;
  /** Tiếng đã ghi tới lúc này, vẫn ghi tiếp. */
  soFar(): Blob | null;
  stop(): Blob | null;
  close(): void;
}

/** Ghi tiếng từng lượt nói. onLevel báo độ to của từng mẩu nhỏ, để biết lúc nào người bệnh nói xong. */
export function createRecorder(onLevel?: (rms: number, ms: number) => void): Recorder {
  let context: AudioContext | null = null;
  let stream: MediaStream | null = null;
  let chunks: Float32Array[] | null = null;
  let closed = false;

  async function open() {
    if (context) return;
    const media = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
    if (closed) {
      media.getTracks().forEach((t) => t.stop());
      return;
    }
    stream = media;
    context = new AudioContext();
    const url = URL.createObjectURL(new Blob([WORKLET], { type: "text/javascript" }));
    await context.audioWorklet.addModule(url);
    URL.revokeObjectURL(url);
    const tap = new AudioWorkletNode(context, "tap", { numberOfOutputs: 0 });
    tap.port.onmessage = (e: MessageEvent<Float32Array>) => {
      if (!chunks) return;
      chunks.push(e.data);
      onLevel?.(Math.sqrt(e.data.reduce((sum, v) => sum + v * v, 0) / e.data.length), (e.data.length / tap.context.sampleRate) * 1000);
    };
    context.createMediaStreamSource(media).connect(tap);
  }

  function soFar() {
    if (!chunks?.length || !context) return null;
    const all = new Float32Array(chunks.reduce((n, c) => n + c.length, 0));
    let at = 0;
    for (const c of chunks) {
      all.set(c, at);
      at += c.length;
    }
    const rate = Math.min(context.sampleRate, WAV_RATE);
    return new Blob([encodeWav(downsample(all, context.sampleRate), rate)], { type: "audio/wav" });
  }

  return {
    soFar,
    async start() {
      await open();
      await context?.resume();
      chunks = [];
    },
    stop() {
      const wav = soFar();
      chunks = null;
      return wav;
    },
    close() {
      closed = true;
      chunks = null;
      stream?.getTracks().forEach((t) => t.stop());
      void context?.close();
      context = null;
    },
  };
}
