import { Icon } from "./Icon";

export function Verdict({ ok, yes, no }: { ok: boolean; yes: string; no: string }) {
  return (
    <strong className={`verdict verdict-${ok ? "yes" : "no"}`}>
      <span>
        <Icon name={ok ? "check" : "cross"} size={18} />
      </span>
      {ok ? yes : no}
    </strong>
  );
}
