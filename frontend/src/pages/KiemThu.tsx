import { useEffect, useState } from "react";
import { LevelBadge } from "../components/LevelBadge";
import { Verdict } from "../components/Verdict";
import { request, type Level } from "../lib/api";
import { dateTime } from "../lib/format";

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
    level_accuracy: number;
    f1: number | null;
    wer: number | null;
    groups: Record<string, { total: number; right: number }>;
  };
  wrong: WrongCase[];
}
type SetName = "thi_2" | "thi" | "luyen_tap";
type Results = Record<SetName, SimResult[]>;

const SETS: { id: SetName; label: string }[] = [
  { id: "thi_2", label: "Bộ thi mới" },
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

export function KiemThu() {
  const [data, setData] = useState<Results | null>(null);
  const [error, setError] = useState("");
  const [chosen, setChosen] = useState<SetName>("thi_2");
  const [config, setConfig] = useState(0);
  useEffect(() => {
    request<Results>("/sim").then(setData, (e: Error) => setError(e.message));
  }, []);

  if (error) return <p className="notice notice-red" role="alert">{error}</p>;
  if (!data) return <p>Đang tải kết quả.</p>;
  const results = data[chosen];
  const result = results[Math.min(config, results.length - 1)];
  return (
    <>
      <div className="page-head">
        <div>
          <h1>Kiểm thử với bệnh nhân ảo</h1>
          <p>Đáp án viết sẵn trong hồ sơ từng người, không lấy từ bộ luật xếp mức.</p>
        </div>
        <div className="row" role="group" aria-label="Chọn bộ">
          {SETS.map((s) => (
            <button key={s.id} aria-pressed={chosen === s.id} className={chosen === s.id ? "primary" : ""} onClick={() => {
              setChosen(s.id);
              setConfig(0);
            }}>
              {s.label}
            </button>
          ))}
        </div>
      </div>
      {results.length > 1 && (
        <div className="row configs" role="group" aria-label="Chọn cấu hình">
          {results.map((r, i) => (
            <button key={r.model} aria-pressed={r === result} className={r === result ? "primary" : ""} onClick={() => setConfig(i)}>
              {r.is_mock ? "Chỉ từ khóa" : `Từ khóa và ${r.model}`}
            </button>
          ))}
        </div>
      )}
      {result ? (
        <Result key={`${chosen}-${result.model}`} result={result} />
      ) : (
        <p className="notice">
          Chưa đo. Chạy trong thư mục backend: <code>.venv\Scripts\python -m app.sim.run {chosen}</code>
        </p>
      )}
    </>
  );
}

function Result({ result }: { result: SimResult }) {
  const { scores: s, targets: t } = result;
  const rows: { name: string; value: string; target: string; ok: boolean | null }[] = [
    { name: `Ca Đỏ bị bỏ sót, trong ${s.red_total} ca`, value: String(s.red_missed), target: String(t.red_missed), ok: s.red_missed <= t.red_missed },
    { name: "Xếp đúng mức", value: percent(s.level_accuracy), target: `từ ${number(t.level_accuracy * 100, 0)}%`, ok: s.level_accuracy >= t.level_accuracy },
    { name: "F1 bóc thuốc và triệu chứng", value: s.f1 === null ? "Chưa đo" : number(s.f1, 3), target: `từ ${number(t.f1, 2)}`, ok: s.f1 === null ? null : s.f1 >= t.f1 },
    { name: "Chữ nghe sai (WER)", value: s.wer === null ? "Chưa đo" : percent(s.wer), target: `tối đa ${number(t.wer * 100, 0)}%`, ok: s.wer === null ? null : s.wer <= t.wer },
    { name: `Ca báo Đỏ nhầm, trong ${s.total - s.red_total} ca`, value: String(s.false_red), target: "không đặt", ok: null },
  ];
  return (
    <>
      {result.is_mock && (
        <p className="notice">
          <strong>Chỉ chạy bằng từ khóa, chưa có mô hình AI.</strong> Điểm này không phải chất lượng AI.
        </p>
      )}
      <p className="run-info">
        Mô hình <strong>{result.model}</strong>, chạy lúc {dateTime(result.ran_at)}. {s.total} người, ghép từ {result.distinct_cores} mẫu ca.
        {result.seconds?.extract && <> {speed(result.seconds.extract)}</>}
      </p>
      <dl className="scoreboard">
        {rows.map((r) => (
          <div key={r.name}>
            <dt>
              {r.name} <span>Mục tiêu: {r.target}</span>
            </dt>
            <dd className={r.value.length > 6 ? "score score-text" : "score"}>{r.value}</dd>
            <dd>{r.ok === null ? "Không xét" : <Verdict ok={r.ok} yes="Đạt" no="Chưa đạt" />}</dd>
          </div>
        ))}
      </dl>
      <h2>Xếp đúng mức theo nhóm</h2>
      <ul className="groups">
        {Object.entries(s.groups).map(([g, v]) => (
          <li key={g}>
            {GROUPS[g] ?? g}: <strong>{v.right}/{v.total}</strong>
          </li>
        ))}
      </ul>
      <details className="fold">
        <summary>Ca sai để đọc lại ({result.wrong.length})</summary>
        {result.wrong.length === 0 && <p>Không có ca nào sai.</p>}
        {[...result.wrong].sort((x, y) => severity(y) - severity(x)).map((w) => (
          <WrongItem key={w.id} item={w} />
        ))}
      </details>
    </>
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
    <details className="call-item">
      <summary>
        {item.id}. Đúng ra <LevelBadge level={item.truth.level} /> máy xếp <LevelBadge level={item.got.level} />
      </summary>
      {item.missing.length > 0 && <p>Bóc thiếu: {item.missing.join(", ")}</p>}
      {item.extra.length > 0 && <p>Bóc thừa: {item.extra.join(", ")}</p>}
      <ol>
        {item.talk.map(([who, text], i) => (
          <li key={i}>
            <strong>{who}:</strong> {text}
          </li>
        ))}
      </ol>
    </details>
  );
}
