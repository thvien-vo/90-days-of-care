import type { AnchorHTMLAttributes, MouseEvent } from "react";
import { go } from "../lib/route";

/** Liên kết thật: mở thẻ mới, chép địa chỉ đều được. Bấm thường thì chuyển trang không tải lại. */
export function Link({ to, onClick, ...rest }: { to: string } & Omit<AnchorHTMLAttributes<HTMLAnchorElement>, "href">) {
  function click(e: MouseEvent<HTMLAnchorElement>) {
    onClick?.(e);
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    go(to);
  }
  return <a {...rest} href={to} onClick={click} />;
}
