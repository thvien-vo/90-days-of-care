import { useCallback, useEffect, useState, type CSSProperties } from "react";
import { LevelBadge } from "../components/LevelBadge";
import { PageHead } from "../components/PageHead";
import { Empty, Failed, Skeleton } from "../components/States";
import { Tabs } from "../components/Tabs";
import { Verdict } from "../components/Verdict";
import { DoNghe } from "./DoNghe";
import { request, type Level } from "../lib/api";
import { capital, dateTime, LEVELS, LEVEL_TEXT } from "../lib/format";

interface Answer {
  level: Level;
}
interface WrongCase {
  id: string;
  truth: Answer;
  got: Answer;
  missing: string[];
  extra: string[];
  talk: [string, string][];
}
interface SimResult {
  model: string;
  is_mock: boolean;
  ran_at: string;
  distinct_cores: number;
  seconds?: Record<string, { calls: number; median: number; p95: number }> | null;
  targets: { red_missed: number; level_accuracy: number; f1: number; wer: number };
  scores: {
    total: number;
    red_total: number;
    red_missed: number;
    false_red: number;
    /** Kết quả chạy trước khi có mức Nghi Đỏ thì không có hai mục này. */
    red_to?: Record<Level, number>;
    false_suspect?: number;
    level_accuracy: number;
    f1: number | null;
    wer: number | null;
    groups: Record<string, { total: number; right: number }>;
  };
  wrong: WrongCase[];
}
type SetName = "thi_3" | "thi_2" | "thi" | "luyen_tap";
type Results = Record<SetName, SimResult[]>;

const SETS: { id: SetName; label: string }[] = [
  { id: "thi_3", label: "Bộ thi mới" },
  { id: "thi_2", label: "Bộ thi 2" },
  { id: "thi", label: "Bộ thi cũ" },
  { id: "luyen_tap", label: "Bộ luyện tập" },
];
const GROUPS: Record<string, string> = {
  lan_man: "Kể lan man",
  giau_benh: "Giấu bệnh",
  giong_vung: "Giọng ba miền",
  khan_cap: "Ca khẩn cấp",
};
const number = (v: number, digits: number) => v.toLocaleString("vi-VN", { minimumFractionDigits: digits, maximumFractionDigits: digits });
const percent = (v: number) => `${number(v * 100, 1)}%`;

const TABS = [...SETS.map((s) => ({ to: `/kiem-thu/${s.id}`, text: s.label })), { to: "/kiem-thu/do-nghe", text: "Đo nghe" }];

export function KiemThu({ set }: { set?: string }) {
  if (set !== "do-nghe") return <KetQua set={set} />;
  return (
    <div className="sheet">
      <PageHead title="Kiểm thử">
        <Tabs label="Bộ đề" current="/kiem-thu/do-nghe" items={TABS} />
      </PageHead>
      <DoNghe />
    </div>
  );
}

function KetQua({ set }: { set?: string }) {
  const [data, setData] = useState<Results | null>(null);
  const [error, setError] = useState("");
  const [model, setModel] = useState("");
  const load = useCallback(() => {
    setError("");
    request<Results>("/sim").then(setData, (e: Error) => setError(e.message));
  }, []);
  useEffect(load, [load]);
  const chosen = SETS.find((s) => s.id === set)?.id ?? SETS[0].id;
  const results = data?.[chosen];
  const result = results?.find((r) => r.model === model) ?? results?.[0];
  return (
    <div className="sheet">
      <PageHead title="Kiểm thử">
        <Tabs label="Bộ đề" current={`/kiem-thu/${chosen}`} items={TABS} />
      </PageHead>
      {error && <Failed message={error} onRetry={load} />}
      {!data && !error && <Skeleton kind="row" rows={5} />}
      {results && results.length > 1 && (
        <div className="acts sheet-row" role="group" aria-label="Chọn cấu hình">
          {results.map((r) => (
            <button key={r.model} aria-pressed={r === result} onClick={() => setModel(r.model)}>
              {r.is_mock ? "Chỉ từ khóa" : `Từ khóa và ${r.model}`}
            </button>
          ))}
        </div>
      )}
      {result && <Result key={`${chosen}-${result.model}`} result={result} />}
      {data && !result && (
        <Empty title="Chưa đo">
          <p>
            Chạy trong thư mục backend: <code>.venv\Scripts\python -m app.sim.run {chosen}</code>
          </p>
        </Empty>
      )}
    </div>
  );
}

function Result({ result }: { result: SimResult }) {
  const { scores: s, targets: t } = result;
  const rows: { name: string; value: string; target: string; ok: boolean | null }[] = [
    { name: `Ca Đỏ không được xếp Đỏ, trong ${s.red_total} ca`, value: String(s.red_missed), target: `mục tiêu ${t.red_missed}`, ok: s.red_missed <= t.red_missed },
    { name: "Xếp đúng mức", value: percent(s.level_accuracy), target: `mục tiêu từ ${number(t.level_accuracy * 100, 0)}%`, ok: s.level_accuracy >= t.level_accuracy },
    { name: "F1 bóc thuốc và triệu chứng", value: s.f1 === null ? "Chưa đo" : number(s.f1, 3), target: `mục tiêu từ ${number(t.f1, 2)}`, ok: s.f1 === null ? null : s.f1 >= t.f1 },
    { name: "Chữ nghe sai (WER)", value: s.wer === null ? "Chưa đo" : percent(s.wer), target: `mục tiêu tối đa ${number(t.wer * 100, 0)}%`, ok: s.wer === null ? null : s.wer <= t.wer },
    { name: `Ca báo Đỏ nhầm, trong ${s.total - s.red_total} ca`, value: String(s.false_red), target: "không đặt mục tiêu", ok: null },
    ...(s.false_suspect === undefined ? [] : [{ name: `Ca báo Nghi Đỏ nhầm, trong ${s.total - s.red_total} ca`, value: String(s.false_suspect), target: "không đặt mục tiêu", ok: null }]),
  ];
  return (
    <>
      <p className="sheet-row">
        {result.is_mock && (
          <>
            <b>Chỉ chạy bằng từ khóa, chưa có mô hình AI. Điểm này không phải chất lượng AI.</b>
            <br />
          </>
        )}
        Mô hình {result.model}, chạy lúc {dateTime(result.ran_at)}. {s.total} bệnh nhân ảo, ghép từ {result.distinct_cores} mẫu ca. Đáp án viết sẵn trong hồ sơ từng người, không lấy từ bộ luật xếp mức.
        {result.seconds?.extract && <> {speed(result.seconds.extract)}</>}
      </p>
      <dl className="scores">
        {rows.map((r) => (
          <div key={r.name}>
            <dt>
              {r.name}
              <small>{capital(r.target)}</small>
            </dt>
            <dd>{r.value}</dd>
            <dd>{r.ok === null ? <span>Không xét</span> : <Verdict ok={r.ok} yes="Đạt" no="Chưa đạt" />}</dd>
          </div>
        ))}
      </dl>
      {s.red_to && (
        <section className="sheet-row">
          <h2>{s.red_total} ca Đỏ được máy xếp vào đâu</h2>
          <Bars rows={LEVELS.map((l) => ({ name: LEVEL_TEXT[l], value: s.red_to![l], total: s.red_total }))} />
          <p>Nghi Đỏ có báo người trực gọi ngay, nhưng không tính là xếp đúng Đỏ. Ca Đỏ ra Xanh là nguy hiểm nhất vì không ai được báo.</p>
        </section>
      )}
      <section className="sheet-row">
        <h2>Xếp đúng mức theo nhóm</h2>
        <Bars rows={Object.entries(s.groups).map(([g, v]) => ({ name: GROUPS[g] ?? g, value: v.right, total: v.total }))} />
      </section>
      <details className="fold sheet-row">
        <summary>
          <b>Ca sai để đọc lại ({result.wrong.length})</b>
        </summary>
        {result.wrong.length === 0 && <p>Không có ca nào sai.</p>}
        {[...result.wrong].sort((x, y) => severity(y) - severity(x)).map((w) => (
          <WrongItem key={w.id} item={w} />
        ))}
      </details>
    </>
  );
}

function Bars({ rows }: { rows: { name: string; value: number; total: number }[] }) {
  return (
    <dl className="bars">
      {rows.map((r) => (
        <div key={r.name}>
          <dt>{r.name}</dt>
          <dd>
            <span className="bar" data-kind="rest" style={{ "--w": `${(r.value / r.total) * 100}%` } as CSSProperties} aria-hidden="true" />
            <b>
              {r.value}/{r.total}
            </b>
          </dd>
        </div>
      ))}
    </dl>
  );
}

const MAX_LIVE_SECONDS = 4;

function speed({ median, p95 }: { median: number; p95: number }) {
  const slow = p95 > MAX_LIVE_SECONDS ? " Quá chậm để gọi trực tiếp." : "";
  return `Hiểu một câu mất ${number(median, 1)} giây, 95% số câu dưới ${number(p95, 1)} giây.${slow}`;
}

/** Ca Đỏ bị sót lên đầu, rồi ca xếp sai mức, rồi ca chỉ bóc thiếu thông tin. */
function severity(w: WrongCase): number {
  if (w.truth.level === w.got.level) return 0;
  return w.truth.level === "do" ? 2 : 1;
}

function WrongItem({ item }: { item: WrongCase }) {
  return (
    <details className="fold">
      <summary>
        <b>{item.id}</b>
        <span>
          Đúng ra <LevelBadge level={item.truth.level} /> máy xếp <LevelBadge level={item.got.level} />
        </span>
      </summary>
      {item.missing.length > 0 && <p>Bóc thiếu: {item.missing.join(", ")}</p>}
      {item.extra.length > 0 && <p>Bóc thừa: {item.extra.join(", ")}</p>}
      <ol className="wrong-talk">
        {item.talk.map(([who, text], i) => (
          <li key={i}>
            <strong>{who}:</strong> {text}
          </li>
        ))}
      </ol>
    </details>
  );
}
