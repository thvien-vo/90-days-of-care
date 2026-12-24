import { Icon } from "./Icon";

/** Đạt hay chưa đạt: có dấu và chữ, không dùng nhãn màu đặc vì nhãn đó dành cho mức Đỏ, Vàng, Xanh. */
export function Verdict({ ok, yes, no }: { ok: boolean; yes: string; no: string }) {
  return (
    <strong className="verdict" data-ok={ok}>
      <Icon name={ok ? "check" : "cross"} size={18} />
      {ok ? yes : no}
    </strong>
  );
}
