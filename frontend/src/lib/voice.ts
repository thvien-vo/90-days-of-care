/** Nghe và đọc tiếng Việt bằng tính năng có sẵn của Chrome. */

export type HearError = "khong_ho_tro" | "bi_tu_choi" | "mat_mang" | "khong_co_micro" | "may_chu_loi";
export type HearResult = { text: string; speechStart: number | null } | { error: HearError };

export interface Ears {
  supported: boolean;
  listen(onPartial: (text: string) => void, callId: number): { done: Promise<HearResult>; cancel: () => void };
  /** Hết cuộc gọi thì trả micro. */
  close?(): void;
}

/** Câu của AI cần đọc. */
export interface Line {
  callId: number;
  turnNo: number;
  text: string;
}

export interface Mouth {
  /** Đọc xong thì trả true. Máy không có giọng tiếng Việt thì trả false. */
  speak(line: Line): Promise<boolean>;
  stop(): void;
}

const SILENCE_MS = 1800;

interface RecognitionEvent {
  results: ArrayLike<ArrayLike<{ transcript: string }>>;
}
interface Recognition {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  onresult: ((e: RecognitionEvent) => void) | null;
  onspeechstart: (() => void) | null;
  onerror: ((e: { error: string }) => void) | null;
  onend: (() => void) | null;
  start(): void;
  stop(): void;
  abort(): void;
}

function recognitionClass(): (new () => Recognition) | undefined {
  const w = window as unknown as Record<string, new () => Recognition>;
  return w.SpeechRecognition ?? w.webkitSpeechRecognition;
}

export const chromeEars: Ears = {
  get supported() {
    return recognitionClass() !== undefined;
  },
  listen(onPartial) {
    const Class = recognitionClass();
    if (!Class) return { done: Promise.resolve({ error: "khong_ho_tro" }), cancel: () => {} };
    const rec = new Class();
    rec.lang = "vi-VN";
    rec.continuous = true;
    rec.interimResults = true;
    let text = "";
    let speechStart: number | null = null;
    let error: HearError | null = null;
    let silence = 0;

    const done = new Promise<HearResult>((resolve) => {
      rec.onspeechstart = () => (speechStart ??= performance.now());
      rec.onresult = (e) => {
        speechStart ??= performance.now();
        text = Array.from(e.results, (r) => r[0].transcript.trim()).join(" ").trim();
        onPartial(text);
        window.clearTimeout(silence);
        silence = window.setTimeout(() => rec.stop(), SILENCE_MS);
      };
      rec.onerror = (e) => {
        if (e.error === "not-allowed" || e.error === "service-not-allowed") error = "bi_tu_choi";
        else if (e.error === "audio-capture") error = "khong_co_micro";
        else if (e.error === "network") error = "mat_mang";
      };
      rec.onend = () => {
        window.clearTimeout(silence);
        resolve(error && !text ? { error } : { text, speechStart });
      };
    });
    rec.start();
    return { done, cancel: () => rec.abort() };
  },
};

function loadVoices(): Promise<SpeechSynthesisVoice[]> {
  const voices = speechSynthesis.getVoices();
  if (voices.length) return Promise.resolve(voices);
  return new Promise((resolve) => {
    const finish = () => resolve(speechSynthesis.getVoices());
    speechSynthesis.addEventListener("voiceschanged", finish, { once: true });
    window.setTimeout(finish, 1000);
  });
}

async function vietnameseVoice(): Promise<SpeechSynthesisVoice | undefined> {
  return (await loadVoices()).find((v) => v.lang.toLowerCase().startsWith("vi"));
}

export async function hasVietnameseVoice(): Promise<boolean> {
  return "speechSynthesis" in window && (await vietnameseVoice()) !== undefined;
}

export const chromeMouth: Mouth = {
  async speak({ text }) {
    if (!("speechSynthesis" in window)) return false;
    const voice = await vietnameseVoice();
    if (!voice) return false;
    speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.voice = voice;
    utterance.lang = voice.lang;
    utterance.rate = 0.9;
    await new Promise<void>((resolve) => {
      utterance.onend = utterance.onerror = () => resolve();
      window.setTimeout(resolve, 4000 + text.length * 140); // Chrome đôi khi không báo đọc xong.
      speechSynthesis.speak(utterance);
    });
    return true;
  },
  stop() {
    if ("speechSynthesis" in window) speechSynthesis.cancel();
  },
};
