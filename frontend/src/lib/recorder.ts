import { downsample, encodeWav, WAV_RATE } from "./wav";

const WORKLET = `
class Tap extends AudioWorkletProcessor {
  process(inputs) {
    if (inputs[0][0]) this.port.postMessage(inputs[0][0].slice());
    return true;
  }
}
registerProcessor("tap", Tap);`;

export interface Recorder {
  start(): Promise<void>;
  stop(): Blob | null;
  close(): void;
}

/** Ghi âm từng lượt nói. Micro chỉ được mở khi người bệnh đã đồng ý. */
export function createRecorder(): Recorder {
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
    tap.port.onmessage = (e: MessageEvent<Float32Array>) => chunks?.push(e.data);
    context.createMediaStreamSource(media).connect(tap);
  }

  return {
    async start() {
      await open();
      await context?.resume();
      chunks = [];
    },
    stop() {
      const recorded = chunks;
      chunks = null;
      if (!recorded?.length || !context) return null;
      const all = new Float32Array(recorded.reduce((n, c) => n + c.length, 0));
      let at = 0;
      for (const c of recorded) {
        all.set(c, at);
        at += c.length;
      }
      const rate = Math.min(context.sampleRate, WAV_RATE);
      return new Blob([encodeWav(downsample(all, context.sampleRate), rate)], { type: "audio/wav" });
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
