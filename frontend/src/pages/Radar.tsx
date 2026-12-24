import { useCallback, useEffect, useState } from "react";
import { RadarScope } from "../components/RadarScope";
import { Verdict } from "../components/Verdict";
import { request, send } from "../lib/api";
import { capital, dateTime } from "../lib/format";
import { nurseApi } from "../lib/nurse";

type ReviewStatus = "chua_kiem_tra" | "dang_kiem_tra" | "da_kiem_tra";
export interface Row {
  drug: string;
  symptom: string;
  a: number;
  b: number;
  c: number;
  d: number;
  prr: number | null;
  chi2: number | null;
  signal: boolean;
  enough_data: boolean;
  checks: { cases: boolean; prr: boolean; chi2: boolean };
  from_calls: number;
  review: { status: ReviewStatus; note: string; staff: string; at: string; cases: number } | null;
}
interface RadarData {
  people: number;
  thresholds: { cases: number; prr: number; chi2: number };
  disclaimer: string;
  rows: Row[];
}

const REVIEW_TEXT: Record<ReviewStatus, string> = {
  chua_kiem_tra: "Chưa kiểm tra",
  dang_kiem_tra: "Đang kiểm tra",
  da_kiem_tra: "Đã kiểm tra",
};
const NOT_ENOUGH = "Chưa đủ dữ liệu";
const whole = (v: number) => v.toLocaleString("vi-VN");
const decimal = (v: number | null, digits: number) =>
  v === null ? NOT_ENOUGH : v.toLocaleString("vi-VN", { minimumFractionDigits: digits, maximumFractionDigits: digits });
const share = (part: number, total: number) => (total ? `${decimal((part / total) * 100, 1)}%` : NOT_ENOUGH);
const keyOf = (r: Row) => `${r.drug}|${r.symptom}`;

export function Radar() {
  const [data, setData] = useState<RadarData | null>(null);
  const [error, setError] = useState("");
  const [chosen, setChosen] = useState("");
  const load = useCallback(
    () =>
      request<RadarData>("/radar").then(
        (d) => {
          setData(d);
          setError("");
        },
        (e: Error) => setError(e.message),
      ),
    [],
  );
  useEffect(() => {
    void load();
    const timer = setInterval(load, 3000);
    return () => clearInterval(timer);
  }, [load]);

  if (!data) return error ? <p className="notice notice-red" role="alert">{error}</p> : <p>Đang tải Radar.</p>;
  const row = data.rows.find((r) => keyOf(r) === chosen) ?? data.rows[0];
  if (!row) return <p className="notice">Chưa có ca nào để so sánh.</p>;
  return (
    <>
      {error && <p className="notice notice-red" role="alert">{error}. Số liệu có thể đã cũ.</p>}
      <div className="radar-top">
        <RadarScope rows={data.rows} chosen={row} threshold={data.thresholds.prr} onChoose={(r) => setChosen(keyOf(r))} />
        <Finding key={keyOf(row)} row={row} people={data.people} disclaimer={data.disclaimer} onSaved={load} />
      </div>
      <details className="fold">
        <summary>Bảng 2x2 và cách tính cho {row.drug}, {row.symptom}</summary>
        <Working row={row} thresholds={data.thresholds} />
      </details>
      <details className="fold">
        <summary>Mọi cặp thuốc và triệu chứng ({data.rows.length})</summary>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Thuốc và triệu chứng</th>
                <th>Số ca</th>
                <th>PRR</th>
                <th>Khi bình phương</th>
                <th>Trạng thái</th>
              </tr>
            </thead>
            <tbody>
              {data.rows.map((r) => (
                <tr key={keyOf(r)}>
                  <th scope="row">
                    <button className="link" aria-current={r === row ? "true" : undefined} onClick={() => setChosen(keyOf(r))}>
                      {r.drug}, {r.symptom}
                    </button>
                  </th>
                  <td>{r.a}</td>
                  <td>{decimal(r.prr, 2)}</td>
                  <td>{decimal(r.chi2, 1)}</td>
                  <td>{statusText(r)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </>
  );
}

function statusText(r: Row) {
  if (r.signal) return <strong>Tín hiệu</strong>;
  return r.enough_data ? "Không có tín hiệu" : NOT_ENOUGH;
}

/** Kết luận bằng một câu, tính thẳng từ bảng 2x2. */
function headline(r: Row): string {
  const drug = r.drug.replace(" ", "\u00a0");
  if (r.prr === null || r.chi2 === null) return `Chưa đủ dữ liệu về ${r.symptom} ở ${drug}`;
  if (r.signal) return `Người dùng ${drug} bị ${r.symptom} nhiều gấp ${decimal(r.prr, r.prr % 1 ? 1 : 0)} lần`;
  return `${drug} chưa có tín hiệu về ${r.symptom}`;
}

function Finding({ row: r, people, disclaimer, onSaved }: { row: Row; people: number; disclaimer: string; onSaved: () => Promise<void> }) {
  return (
    <section className="finding">
      <h1>{headline(r)}</h1>
      <dl className="compare">
        <div>
          <dt>Dùng {r.drug}</dt>
          <dd>
            <strong>{whole(r.a)}</strong> trên {whole(r.a + r.b)} người bị {r.symptom}
          </dd>
        </div>
        <div>
          <dt>Dùng thuốc khác</dt>
          <dd>
            <strong>{whole(r.c)}</strong> trên {whole(r.c + r.d)} người bị {r.symptom}
          </dd>
        </div>
      </dl>
      {r.from_calls > 0 && <p>Có {r.from_calls} ca vừa cộng thêm từ cuộc gọi.</p>}
      <p className="notice">
        <strong>{disclaimer}</strong> Số liệu trên {whole(people)} người giả lập.
      </p>
      <Review row={r} onSaved={onSaved} />
    </section>
  );
}

function Working({ row: r, thresholds: t }: { row: Row; thresholds: RadarData["thresholds"] }) {
  const users = r.a + r.b;
  const others = r.c + r.d;
  const checks = [
    { ok: r.checks.cases, text: `Số ca từ ${t.cases} trở lên`, value: String(r.a) },
    { ok: r.checks.prr, text: `PRR từ ${t.prr} trở lên`, value: decimal(r.prr, 2) },
    { ok: r.checks.chi2, text: `Khi bình phương từ ${t.chi2} trở lên`, value: decimal(r.chi2, 1) },
  ];
  return (
    <div className="working">
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <td />
              <th>Có {r.symptom}</th>
              <th>Không có</th>
              <th>Tỉ lệ có</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <th scope="row">Dùng {r.drug}</th>
              <td className="big">a = {whole(r.a)}</td>
              <td className="big">b = {whole(r.b)}</td>
              <td className="big">{share(r.a, users)}</td>
            </tr>
            <tr>
              <th scope="row">Dùng thuốc khác</th>
              <td className="big">c = {whole(r.c)}</td>
              <td className="big">d = {whole(r.d)}</td>
              <td className="big">{share(r.c, others)}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p>
        PRR = (a / (a + b)) / (c / (c + d)) = ({whole(r.a)} / {whole(users)}) / ({whole(r.c)} / {whole(others)}) = <strong>{decimal(r.prr, 2)}</strong>
      </p>
      <p>
        Khi bình phương Pearson, không hiệu chỉnh Yates = <strong>{decimal(r.chi2, 1)}</strong>
      </p>
      <p>Mỗi người chỉ đếm một lần. Báo tín hiệu khi đủ cả ba điều kiện:</p>
      <ul className="checks">
        {checks.map((c) => (
          <li key={c.text}>
            <Verdict ok={c.ok} yes="Đủ" no="Chưa đủ" /> {c.text}: <strong>{c.value}</strong>
          </li>
        ))}
      </ul>
    </div>
  );
}

function Review({ row, onSaved }: { row: Row; onSaved: () => Promise<void> }) {
  const [pharmacist, setPharmacist] = useState("");
  const [status, setStatus] = useState<ReviewStatus>(row.review?.status ?? "dang_kiem_tra");
  const [note, setNote] = useState("");
  const [message, setMessage] = useState("");
  useEffect(() => {
    nurseApi.staff().then((s) => setPharmacist(s.find((x) => x.startsWith("Dược sĩ")) ?? ""), () => {});
  }, []);

  async function save() {
    try {
      await send("/radar/review", { drug: row.drug, symptom: row.symptom, status, note, staff: pharmacist });
      setNote("");
      setMessage("Đã lưu.");
      await onSaved();
    } catch (e) {
      setMessage((e as Error).message);
    }
  }
  const { review } = row;
  const added = review ? row.a - review.cases : 0;
  return (
    <div className="actions">
      <h3>Dược sĩ: {REVIEW_TEXT[review?.status ?? "chua_kiem_tra"]}</h3>
      {review && (
        <p>
          {review.staff}, {dateTime(review.at)}. {capital(review.note)}
        </p>
      )}
      {added > 0 && <p className="notice">Có thêm {added} ca sau lần kiểm tra này.</p>}
      <div className="row">
        <label>
          Trạng thái
          <select value={status} onChange={(e) => setStatus(e.target.value as ReviewStatus)}>
            {Object.entries(REVIEW_TEXT).map(([value, text]) => (
              <option key={value} value={value}>
                {text}
              </option>
            ))}
          </select>
        </label>
        <label className="grow">
          Ghi chú
          <input value={note} maxLength={500} onChange={(e) => setNote(e.target.value)} />
        </label>
        <button className="primary" disabled={!pharmacist} onClick={() => void save()}>
          Lưu
        </button>
      </div>
      {message && <p role="status">{message}</p>}
    </div>
  );
}
