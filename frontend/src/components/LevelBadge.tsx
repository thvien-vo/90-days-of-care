import type { Level } from "../lib/api";
import { LEVEL_TEXT } from "../lib/format";

/** Mức luôn là nhãn màu đặc kèm chữ, để không lẫn với màu trang trí. */
export const LevelBadge = ({ level }: { level: Level }) => <span className={`lv lv-${level}`}>{LEVEL_TEXT[level]}</span>;
