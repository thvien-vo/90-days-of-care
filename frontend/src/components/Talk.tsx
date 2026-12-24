import { useMemo, type ReactNode } from "react";
import { useCare } from "../lib/care";
import { capital } from "../lib/format";
import { highlight } from "../lib/highlight";
import type { Evidence } from "../lib/nurse";
import { PlayQuote } from "./PlayQuote";

interface Line {
  turn_no: number;
  speaker: "ai" | "nguoi_benh";
  text: string;
  evidence?: Evidence | null;
}

/** Lời thoại kiểu tin nhắn: AI bên trái, người bệnh bên phải. */
export function Talk({ lines, name, children }: { lines: Line[]; name: string; children?: ReactNode }) {
  return (
    <ol className="talk">
      {lines.map((t) => (
        <li key={t.turn_no} className={t.speaker === "ai" ? "ai" : "pt"}>
          <p>
            <span className="sr-only">{t.speaker === "ai" ? "AI" : capital(name)}: </span>
            {t.text ? <Marked text={t.text} on={t.speaker === "nguoi_benh"} /> : "(im lặng)"}
          </p>
          {t.evidence?.clip && t.speaker === "nguoi_benh" && <PlayQuote evidence={t.evidence} label={t.text} />}
        </li>
      ))}
      {children}
    </ol>
  );
}

function Marked({ text, on }: { text: string; on: boolean }) {
  const { radar } = useCare();
  const words = useMemo(() => [...new Set(radar?.rows.map((r) => r.symptom))], [radar]);
  if (!on) return text;
  return highlight(text, words).map((p, i) => (p.mark ? <mark key={i}>{p.text}</mark> : p.text));
}
