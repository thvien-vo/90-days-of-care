import { Avatar } from "../components/Avatar";
import { Icon } from "../components/Icon";
import { Link } from "../components/Link";
import { PageHead } from "../components/PageHead";
import { Post, Reasons } from "../components/Post";
import { RedAlarm } from "../components/RedAlarm";
import { SearchBox } from "../components/SearchBox";
import { Empty } from "../components/States";
import { Tabs } from "../components/Tabs";
import { useCare } from "../lib/care";
import { capital, clock, fullTime } from "../lib/format";
import type { Waiting } from "../lib/nurse";
import { times } from "../lib/radar";
import { makePath } from "../lib/route";

export type FeedTab = "" | "dang-on" | "da-goi";

export function DieuDuong({ tab }: { tab: FeedTab }) {
  const { queue } = useCare();
  return (
    <div className="home">
      <div className="feed">
        <PageHead title="Cần gọi">
          <Tabs
            label="Danh sách"
            current={`/${tab}`}
            items={[
              { to: "/", text: "Cần gọi", count: queue.waiting.length },
              { to: "/dang-on", text: "Đang ổn" },
              { to: "/da-goi", text: "Đã gọi" },
            ]}
          />
        </PageHead>
        <RedAlarm />
        <Stories />
        {tab === "" && <WaitingFeed />}
        {tab === "dang-on" && <StableFeed />}
        {tab === "da-goi" && <HandledFeed />}
      </div>
      <aside className="right">
        <SearchBox />
        <Today />
        <TopSignal />
        <p className="ft">Dữ liệu giả lập. Quy tắc y tế chưa được bác sĩ duyệt.</p>
      </aside>
    </div>
  );
}

/** Viền màu: hôm nay còn cuộc AI chưa gọi, hoặc điều dưỡng chưa gọi lại. Viền xám: đã xong. */
function Stories() {
  const { patients, queue } = useCare();
  const waiting = new Set(queue.waiting.map((w) => w.patient_id));
  const all = patients.map((p) => ({ ...p, open: waiting.has(p.id) || p.today_call !== null }));
  const sorted = [...all.filter((p) => p.open), ...all.filter((p) => !p.open)];
  return (
    <ul className="stories" aria-label="Người bệnh hôm nay">
      {sorted.map((p) => (
        <li key={p.id}>
          <Link to={`/nguoi-benh/${p.id}`} title={p.open ? "Hôm nay chưa xong" : "Hôm nay đã xong"}>
            <Avatar id={p.id} name={p.name} size={60} ring={p.open ? "chua" : "xong"} />
            <span>{capital(p.name)}</span>
            <span className="sr-only">{p.open ? "hôm nay chưa xong" : "hôm nay đã xong"}</span>
          </Link>
        </li>
      ))}
    </ul>
  );
}

function WaitingFeed() {
  const { queue } = useCare();
  if (!queue.waiting.length)
    return (
      <Empty title="Chưa có ai cần gọi lại">
        <p>AI gọi hỏi thăm từng người. Ai kể chuyện lạ, tự ngưng thuốc hoặc lỡ 3 cuộc liền sẽ hiện ở đây.</p>
        <Link className="btn pri" to="/cuoc-goi">
          <Icon name="phone" size={18} />
          Mở Cuộc gọi
        </Link>
      </Empty>
    );
  return queue.waiting.map((w) => (
    <Post key={w.patient_id} person={w} level={w.level} at={w.since} now={queue.now} item={w}>
      <Reasons reasons={w.reasons} />
      <Handling item={w} />
    </Post>
  ));
}

export function Handling({ item }: { item: Waiting }) {
  return (
    <>
      {item.seen && (
        <p className="by">
          {item.seen.by} đã nhận lúc {clock(item.seen.at)}
        </p>
      )}
      {item.changed && (
        <p className="by">
          {item.changed.staff} đã đổi mức lúc {clock(item.changed.at)}: {item.changed.detail}
        </p>
      )}
    </>
  );
}

function StableFeed() {
  const { queue } = useCare();
  if (!queue.stable.length)
    return (
      <Empty title="Chưa có ai ở mục này">
        <p>Người uống thuốc đều và không có gì lạ sau cuộc gọi sẽ hiện ở đây.</p>
      </Empty>
    );
  return queue.stable.map((s) => (
    <Post key={s.patient_id} person={s} level={s.level} at={s.at} now={queue.now}>
      <p className="why">{s.reasons.join(". ")}</p>
    </Post>
  ));
}

function HandledFeed() {
  const { queue } = useCare();
  if (!queue.handled.length)
    return (
      <Empty title="Chưa gọi lại ai">
        <p>Bấm Gọi lại ở mục Cần gọi. Ghi xong thì người bệnh chuyển sang đây.</p>
      </Empty>
    );
  return queue.handled.map((h) => (
    <Post key={h.patient_id} person={h} level={h.level} at={h.at} now={queue.now}>
      <p className="why" title={fullTime(h.at)}>
        {h.by} đã gọi lại lúc {clock(h.at)}
      </p>
    </Post>
  ));
}

function Today() {
  const { queue, details } = useCare();
  const today = queue.now.slice(0, 10);
  const all = details && [...details.values()];
  const done = all?.flatMap((d) => d.calls).filter((c) => c.started_at.startsWith(today) && c.level).length;
  const missed = all?.flatMap((d) => d.schedule).filter((s) => s.at.startsWith(today) && s.status === "lo").length;
  const rows = [
    { name: "Đã gọi xong", value: done, color: "var(--green)" },
    { name: "Đang chờ gọi lại", value: queue.waiting.length, color: "#C2185B" },
    { name: "Không nghe máy", value: missed, color: "var(--amber)" },
  ];
  return (
    <section className="card">
      <h2>Hôm nay</h2>
      <dl>
        {rows.map((r) => (
          <div key={r.name}>
            <dt>{r.name}</dt>
            <dd style={{ color: r.color }}>{r.value ?? <i className="blank" />}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

function TopSignal() {
  const { radar } = useCare();
  const top = radar?.rows.find((r) => r.signal && r.review?.status !== "da_kiem_tra") ?? radar?.rows.find((r) => r.signal);
  if (!top || top.prr === null) return null;
  return (
    <section className="card card-signal">
      <h2>Tín hiệu thuốc</h2>
      <p>
        <b>{top.drug}</b> và {top.symptom}
      </p>
      <p>
        {top.a} trên {top.a + top.b} người dùng thuốc bị {top.symptom}, gấp {times(top.prr)} lần nhóm còn lại.
      </p>
      <small>Chưa phải kết luận. Dược sĩ kiểm tra trước.</small>
      <Link to={makePath("tin-hieu-thuoc", top.drug, top.symptom)}>Xem chi tiết</Link>
    </section>
  );
}
