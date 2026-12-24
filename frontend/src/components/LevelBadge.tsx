import type { Level } from "../lib/api";
import { LEVEL_TEXT } from "../lib/format";
import { Icon, type IconName } from "./Icon";

const LEVEL_ICON: Record<Level, IconName> = { do: "alert", vang: "phone", xanh: "check" };

/** Mức luôn có chữ và hình riêng, không chỉ dựa vào màu. */
export function LevelBadge({ level }: { level: Level }) {
  return (
    <strong className={`level level-${level}`}>
      <span className="level-mark">
        <Icon name={LEVEL_ICON[level]} size={18} />
      </span>
      {LEVEL_TEXT[level]}
    </strong>
  );
}
