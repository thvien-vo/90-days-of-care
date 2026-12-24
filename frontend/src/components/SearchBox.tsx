import { useId, useState } from "react";
import { useCare } from "../lib/care";
import { capital } from "../lib/format";
import { findPeople } from "../lib/people";
import { go } from "../lib/route";
import { Avatar } from "./Avatar";
import { Icon } from "./Icon";
import { Link } from "./Link";

/** Tìm theo tên hoặc bệnh, không cần gõ dấu. `open` thì hiện sẵn mọi người khi chưa gõ. */
export function SearchBox({ open }: { open?: boolean }) {
  const { patients } = useCare();
  const [query, setQuery] = useState("");
  const listId = useId();
  const found = findPeople(patients, query);
  const show = open || query.trim() !== "";
  return (
    <search
      className="search"
      data-open={open || undefined}
      onKeyDown={(e) => {
        if (e.key === "Escape") setQuery("");
        if (e.key === "Enter" && e.target instanceof HTMLInputElement && query.trim() && found[0]) go(`/nguoi-benh/${found[0].id}`);
      }}
    >
      <label className="find">
        <Icon name="search" size={18} />
        <input type="search" autoFocus={open} value={query} onChange={(e) => setQuery(e.target.value)} aria-label="Tìm người bệnh" aria-controls={listId} placeholder="Tìm người bệnh" autoComplete="off" />
      </label>
      <div id={listId} className="found" hidden={!show}>
        {show &&
          found.map((p) => (
            <Link key={p.id} to={`/nguoi-benh/${p.id}`} className="rw" onClick={() => setQuery("")}>
              <Avatar id={p.id} name={p.name} size={40} />
              <span>
                <b>{capital(p.name)}</b>
                <small>
                  {p.age} tuổi, {p.condition.toLowerCase()}
                </small>
              </span>
            </Link>
          ))}
        {show && !found.length && <p>Không tìm thấy ai tên “{query.trim()}”. Thử gõ tên hoặc bệnh, có dấu hay không đều được.</p>}
      </div>
    </search>
  );
}
