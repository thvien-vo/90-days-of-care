import { useCallback, useEffect, useState } from "react";
import { request, send } from "../lib/api";
import { capital, dateTime } from "../lib/format";
import { nurseApi } from "../lib/nurse";

type ReviewStatus = "chua_kiem_tra" | "dang_kiem_tra" | "da_kiem_tra";
interface Row {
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
  const signals = data.rows.filter((r) => r.signal).length;
  return (
    <>
      <div className="page-head">
        <div>
          <h1>Radar tác dụng phụ</h1>
          <p>
            So từng thuốc với các thuốc còn lại trên {whole(data.people)} người giả lập. Đang có {signals} tín hiệu.
          </p>
        </div>
      </div>
      <p className="notice">
        <strong>{data.disclaimer}</strong>
      </p>
      {error && <p className="notice notice-red" role="alert">{error}. Số liệu có thể đã cũ.</p>}
      <div className="radar-page">
        {row && <Detail key={keyOf(row)} row={row} thresholds={data.thresholds} onSaved={load} />}
        <section>
          <h2>Mọi cặp thuốc và triệu chứng</h2>
          <div className="table-wrap">
            <table className="pairs">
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
                  <tr key={keyOf(r)} data-selected={r === row}>
                    <th scope="row">
                      <button className="link" onClick={() => setChosen(keyOf(r))}>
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
        </section>
      </div>
    </>
  );
}

function statusText(r: Row) {
  if (r.signal) return <strong className="fail">Tín hiệu</strong>;
  return r.enough_data ? "Không có tín hiệu" : NOT_ENOUGH;
}

function Detail({ row: r, thresholds: t, onSaved }: { row: Row; thresholds: RadarData["thresholds"]; onSaved: () => Promise<void> }) {
  const users = r.a + r.b;
  const others = r.c + r.d;
  const checks = [
    { ok: r.checks.cases, text: `Số ca từ ${t.cases} trở lên`, value: String(r.a) },
    { ok: r.checks.prr, text: `PRR từ ${t.prr} trở lên`, value: decimal(r.prr, 2) },
    { ok: r.checks.chi2, text: `Khi bình phương từ ${t.chi2} trở lên`, value: decimal(r.chi2, 1) },
  ];
  return (
    <section className="radar-detail">
      <h2>
        {r.drug} và {r.symptom} {statusText(r)}
      </h2>
      {r.from_calls > 0 && <p>Có {r.from_calls} ca vừa cộng thêm từ cuộc gọi.</p>}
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
      <h3>Cách tính</h3>
      <p className="formula">
        PRR = (a / (a + b)) / (c / (c + d)) = ({whole(r.a)} / {whole(users)}) / ({whole(r.c)} / {whole(others)}) = <strong>{decimal(r.prr, 2)}</strong>
      </p>
      <p className="formula">
        Khi bình phương Pearson, không hiệu chỉnh Yates = <strong>{decimal(r.chi2, 1)}</strong>
      </p>
      <p>Mỗi người chỉ đếm một lần. Báo tín hiệu khi đủ cả ba điều kiện:</p>
      <ul className="checks">
        {checks.map((c) => (
          <li key={c.text}>
            <strong className={c.ok ? "pass" : "fail"}>{c.ok ? "Đủ" : "Chưa đủ"}</strong> {c.text}: {c.value}
          </li>
        ))}
      </ul>
      <Review row={r} onSaved={onSaved} />
    </section>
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
      <h3>Dược sĩ kiểm tra: {REVIEW_TEXT[review?.status ?? "chua_kiem_tra"]}</h3>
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
        <button disabled={!pharmacist} onClick={() => void save()}>
          Lưu, {pharmacist}
        </button>
      </div>
      {message && <p role="status">{message}</p>}
    </div>
  );
}
