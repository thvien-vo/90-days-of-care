import { useEffect, useRef, useState, type CSSProperties } from "react";
import { audioUrl } from "../lib/api";
import { callTime } from "../lib/format";
import type { Evidence } from "../lib/nurse";
import { wavePeaks } from "../lib/wave";
import { Icon } from "./Icon";

const BARS = 64;
const LEAD_MS = 300; // Mở sớm một chút để không mất chữ đầu.
let playing: HTMLAudioElement | null = null; // Chỉ một đoạn phát mỗi lúc.

/** Phát đúng đoạn người bệnh kể. Thanh sóng tính từ âm thanh thật, bấm hoặc dùng phím mũi tên để tua. */
export function PlayQuote({ evidence, label }: { evidence: Evidence; label: string }) {
  if (!evidence.clip) return null;
  const { from_ms, to_ms } = evidence.clip;
  return <Player callId={evidence.call_id} turnNo={evidence.turn_no} from={Math.max(0, from_ms - LEAD_MS)} to={to_ms} label={label} />;
}

function Player({ callId, turnNo, from, to, label }: { callId: number; turnNo: number; from: number; to: number; label: string }) {
  const audio = useRef<HTMLAudioElement | null>(null);
  const [peaks, setPeaks] = useState<number[] | null>(null);
  const [failed, setFailed] = useState(false);
  const [active, setActive] = useState(false);
  const [at, setAt] = useState(0); // Mili giây tính từ đầu đoạn cần nghe.
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let gone = false;
    let url = "";
    setFailed(false);
    (async () => {
      const response = await fetch(audioUrl(callId, turnNo));
      if (!response.ok) throw new Error("Không có ghi âm");
      const blob = await response.blob();
      const sound = await new OfflineAudioContext(1, 1, 16000).decodeAudioData(await blob.arrayBuffer());
      if (gone) return;
      url = URL.createObjectURL(blob);
      const player = new Audio(url);
      player.currentTime = from / 1000;
      player.onplay = () => setActive(true);
      player.onpause = () => setActive(false);
      player.onerror = () => setFailed(true);
      audio.current = player;
      setPeaks(wavePeaks(sound.getChannelData(0), sound.sampleRate, from, to, BARS));
    })().catch(() => !gone && setFailed(true));
    return () => {
      gone = true;
      audio.current?.pause();
      audio.current = null;
      URL.revokeObjectURL(url);
    };
  }, [callId, turnNo, from, to, attempt]);

  useEffect(() => {
    if (!active) return;
    let frame = 0;
    const follow = () => {
      const player = audio.current;
      if (!player) return;
      const now = player.currentTime * 1000;
      if (now >= to || player.ended) {
        player.pause();
        player.currentTime = from / 1000;
        setAt(0);
        return;
      }
      setAt(Math.max(0, now - from));
      frame = requestAnimationFrame(follow);
    };
    frame = requestAnimationFrame(follow);
    // Thẻ bị che thì trình duyệt ngừng vẽ, nên canh thêm bằng đồng hồ để vẫn dừng đúng chỗ.
    const timer = setInterval(() => document.hidden && audio.current && audio.current.currentTime * 1000 >= to && audio.current.pause(), 100);
    return () => {
      cancelAnimationFrame(frame);
      clearInterval(timer);
    };
  }, [active, from, to]);

  const length = Math.max(1, to - from);

  function toggle() {
    const player = audio.current;
    if (!player) return;
    if (!player.paused) return player.pause();
    if (playing !== player) playing?.pause();
    playing = player;
    if (player.currentTime * 1000 >= to - 50) player.currentTime = from / 1000;
    player.play().catch(() => setFailed(true));
  }
  function seek(ms: number) {
    if (audio.current) audio.current.currentTime = (from + ms) / 1000;
    setAt(ms);
  }

  if (failed)
    return (
      <p className="no-audio">
        Không phát được đoạn này. <button onClick={() => setAttempt(attempt + 1)}>Thử lại</button>
      </p>
    );
  return (
    <div className="au" data-playing={active || undefined}>
      <button className="pl" disabled={!peaks} aria-label={`${active ? "Dừng" : "Nghe đoạn kể"}: ${label}`} onClick={toggle}>
        <Icon name={active ? "pause" : "play"} size={16} />
      </button>
      <div className="wv">
        {(peaks ?? Array<number>(BARS).fill(0)).map((p, i) => (
          <i key={i} data-on={(i + 0.5) / BARS <= at / length || undefined} style={{ "--h": `${4 + p * 24}px` } as CSSProperties} />
        ))}
        <input type="range" min={0} max={length} step={100} value={at} disabled={!peaks} aria-label={`Tua: ${label}`} aria-valuetext={`${callTime(at)} trên ${callTime(length)}`} onChange={(e) => seek(Number(e.target.value))} />
      </div>
      <time>{callTime(at > 0 ? at : Math.max(1000, Math.round(length / 1000) * 1000))}</time>
    </div>
  );
}
