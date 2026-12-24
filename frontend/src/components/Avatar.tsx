import type { CSSProperties } from "react";
import type { Level } from "../lib/api";
import { avatarColor, initial } from "../lib/people";

/** Viền: theo mức, "chua" là hôm nay chưa xong, "xong" là đã xong, "goi" là đang gọi. */
export type Ring = Level | "chua" | "xong" | "goi";

export function Avatar({ id, name, size, ring }: { id: number; name: string; size: number; ring?: Ring }) {
  return (
    <span className="av" data-ring={ring} style={{ "--s": `${size}px`, "--c": avatarColor(id) } as CSSProperties} aria-hidden="true">
      <b>{initial(name)}</b>
    </span>
  );
}
