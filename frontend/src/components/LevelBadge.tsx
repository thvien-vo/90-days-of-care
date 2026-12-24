import type { Level } from "../lib/api";
import { LEVEL_TEXT } from "../lib/format";

export function LevelBadge({ level }: { level: Level }) {
  return <strong className={`level level-${level}`}>{LEVEL_TEXT[level]}</strong>;
}
