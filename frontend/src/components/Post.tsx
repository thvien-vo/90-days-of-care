import type { ReactNode } from "react";
import type { Level } from "../lib/api";
import { capital } from "../lib/format";
import type { Person, Reason, Waiting } from "../lib/nurse";
import { Ago } from "./Ago";
import { Avatar } from "./Avatar";
import { CareActions } from "./Composer";
import { Icon } from "./Icon";
import { LevelBadge } from "./LevelBadge";
import { Link } from "./Link";
import { Menu } from "./Menu";
import { PlayQuote } from "./PlayQuote";

/** Mỗi người bệnh là một bài trong bảng tin. */
export function Post({ person, level, at, now, item, children }: { person: Person; level: Level; at: string; now: string; item?: Waiting; children: ReactNode }) {
  const { patient_id: id, name } = person;
  const profile = `/nguoi-benh/${id}`;
  return (
    <article className="post" aria-label={capital(name)}>
      <Link to={profile} tabIndex={-1} aria-hidden="true">
        <Avatar id={id} name={name} size={48} ring={item ? level : undefined} />
      </Link>
      <div className="post-body">
        <header>
          <Link to={profile} className="post-name">
            {capital(name)}
          </Link>
          <span className="post-age">{person.age} tuổi</span>
          {item?.in_call ? <span>đang gọi</span> : <Ago at={at} now={now} />}
          <LevelBadge level={level} />
          <Menu label={`Thêm về ${name}`} className="post-more" button={<Icon name="more" size={20} />}>
            <Link to={profile}>Mở hồ sơ</Link>
            <Link to={`${profile}/cuoc-goi`}>Đọc các cuộc gọi</Link>
            <Link to={`/cuoc-goi/${id}`}>Mở điện thoại của {name}</Link>
          </Menu>
        </header>
        {children}
        <CareActions id={id} name={name} item={item} level={level} />
      </div>
    </article>
  );
}

/** Lý do, câu gốc và đoạn ghi âm. Hai lý do cùng một câu thì câu đó chỉ hiện một lần. */
export function Reasons({ reasons }: { reasons: Reason[] }) {
  const shown = new Set<string>();
  return reasons.map((r, i) => {
    const key = r.evidence ? `${r.evidence.call_id}-${r.evidence.turn_no}` : (r.quote ?? "");
    const repeated = shown.has(key);
    if (key) shown.add(key);
    return (
      <div key={i} className="reason">
        <p className="why">{r.text}</p>
        {r.quote && !repeated && <blockquote>“{r.quote}”</blockquote>}
        {r.evidence && !repeated && (r.evidence.clip ? <PlayQuote evidence={r.evidence} label={r.text} /> : <p className="no-audio">Không có ghi âm cho đoạn này</p>)}
      </div>
    );
  });
}
