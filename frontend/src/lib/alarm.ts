/** Chuông báo ca Đỏ: hai tiếng bíp, lặp lại tới khi có người nhận. Tự tạo âm, không cần file. */
const EVERY_MS = 2500;
let context: AudioContext | null = null;

function beep(at: number, hz: number) {
  const tone = context!.createOscillator();
  const volume = context!.createGain();
  tone.frequency.value = hz;
  volume.gain.setValueAtTime(0.25, at);
  volume.gain.exponentialRampToValueAtTime(0.001, at + 0.35);
  tone.connect(volume).connect(context!.destination);
  tone.start(at);
  tone.stop(at + 0.36);
}

/** Chrome chỉ cho phát tiếng sau khi người dùng đã bấm vào trang. `onState` cho biết chuông có đang kêu được không. */
export function startAlarm(onState: (audible: boolean) => void): () => void {
  const ring = () => {
    if (context?.state !== "running") return;
    beep(context!.currentTime, 880);
    beep(context!.currentTime + 0.4, 660);
  };
  const report = () => onState(context?.state === "running");
  const wake = () => {
    if (!context) {
      context = new AudioContext();
      context.addEventListener("statechange", changed);
    }
    void context.resume();
    changed();
  };
  const changed = () => {
    report();
    ring();
  };
  context?.addEventListener("statechange", changed);
  document.addEventListener("pointerdown", wake);
  document.addEventListener("keydown", wake);
  if (navigator.userActivation?.hasBeenActive) wake();
  else report();
  const timer = setInterval(ring, EVERY_MS);
  return () => {
    clearInterval(timer);
    context?.removeEventListener("statechange", changed);
    document.removeEventListener("pointerdown", wake);
    document.removeEventListener("keydown", wake);
  };
}
