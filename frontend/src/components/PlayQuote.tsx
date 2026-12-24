import { useEffect, useRef, useState } from "react";
import { audioUrl } from "../lib/api";
import { callTime } from "../lib/format";
import type { Evidence } from "../lib/nurse";
import { Icon } from "./Icon";

let playing: HTMLAudioElement | null = null;
const LEAD_MS = 300; // Mở sớm một chút để không mất chữ đầu.

/** Phát đúng đoạn người bệnh kể, tính từ start_ms và end_ms của lượt nói. */
export function PlayQuote({ evidence, label, big }: { evidence: Evidence; label: string; big?: boolean }) {
  const audio = useRef<HTMLAudioElement | null>(null);
  const [state, setState] = useState<"dung" | "phat" | "loi">("dung");
  const { clip } = evidence;

  useEffect(() => () => audio.current?.pause(), []);
  if (!clip) return null;

  function toggle() {
    if (state === "phat") return audio.current?.pause();
    playing?.pause();
    const a = new Audio(audioUrl(evidence.call_id, evidence.turn_no));
    audio.current = playing = a;
    const end = clip!.to_ms / 1000;
    a.onloadedmetadata = () => (a.currentTime = Math.max(0, clip!.from_ms - LEAD_MS) / 1000);
    a.ontimeupdate = () => a.currentTime >= end && a.pause();
    a.onpause = a.onended = () => setState("dung");
    a.onerror = () => setState("loi");
    a.play().then(() => setState("phat"), () => setState("loi"));
  }

  return (
    <button className={big ? "play play-big" : "play"} onClick={toggle} aria-label={`${state === "phat" ? "Dừng" : "Nghe"}: ${label}`}>
      <Icon name={state === "phat" ? "stop" : "play"} size={big ? 26 : 18} />
      {state === "phat" ? "Dừng" : state === "loi" ? "Không phát được, thử lại" : `Nghe đoạn kể, phút ${callTime(evidence.start_ms)}`}
    </button>
  );
}
