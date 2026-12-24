import { useEffect, useState } from "react";
import { LevelBadge } from "../components/LevelBadge";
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
type SetName = "thi" | "luyen_tap";

const SETS: { id: SetName; label: string }[] = [
  { id: "thi", label: "Bộ thi 200 người" },
  { id: "luyen_tap", label: "Bộ luyện tập 40 người" },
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
  const [data, setData] = useState<Record<SetName, SimResult | null> | null>(null);
  const [error, setError] = useState("");
  const [chosen, setChosen] = useState<SetName>("thi");
  useEffect(() => {
    request<Record<SetName, SimResult | null>>("/sim").then(setData, (e: Error) => setError(e.message));
  }, []);

  if (error) return <p className="notice notice-red" role="alert">{error}</p>;
  if (!data) return <p>Đang tải kết quả.</p>;
  const result = data[chosen];
  return (
    <>
      <div className="page-head">
        <div>
          <h1>Kiểm thử với bệnh nhân ảo</h1>
          <p>Đáp án viết sẵn trong hồ sơ từng người, không lấy từ bộ luật xếp mức.</p>
        </div>
        <div className="row" role="group" aria-label="Chọn bộ">
          {SETS.map((s) => (
            <button key={s.id} aria-pressed={chosen === s.id} className={chosen === s.id ? "primary" : ""} onClick={() => setChosen(s.id)}>
              {s.label}
            </button>
          ))}
        </div>
      </div>
      {result ? (
        <Result key={chosen} result={result} />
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
          <strong>Chạy bằng mô hình giả lập.</strong> Điểm này chỉ để kiểm tra phần mềm, không phải chất lượng AI.
        </p>
      )}
      <p className="run-info">
        Mô hình <strong>{result.model}</strong>, chạy lúc {dateTime(result.ran_at)}. {s.total} người, ghép từ {result.distinct_cores} mẫu ca.
      </p>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Chỉ số</th>
              <th>Kết quả</th>
              <th>Mục tiêu</th>
              <th>So với mục tiêu</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.name}>
                <th scope="row">{r.name}</th>
                <td className="big">{r.value}</td>
                <td>{r.target}</td>
                <td>{r.ok === null ? "Không xét" : <strong className={r.ok ? "pass" : "fail"}>{r.ok ? "Đạt" : "Chưa đạt"}</strong>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <h2>Xếp đúng mức theo nhóm</h2>
      <ul className="groups">
        {Object.entries(s.groups).map(([g, v]) => (
          <li key={g}>
            {GROUPS[g] ?? g}: <strong>{v.right}/{v.total}</strong>
          </li>
        ))}
      </ul>
      <h2>Ca sai để đọc lại ({result.wrong.length})</h2>
      {result.wrong.length === 0 && <p>Không có ca nào sai.</p>}
      {[...result.wrong].sort((x, y) => severity(y) - severity(x)).map((w) => (
        <WrongItem key={w.id} item={w} />
      ))}
    </>
  );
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
