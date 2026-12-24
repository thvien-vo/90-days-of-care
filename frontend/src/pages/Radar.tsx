import { useEffect, useState, type CSSProperties } from "react";
import { Icon } from "../components/Icon";
import { Link } from "../components/Link";
import { PageHead } from "../components/PageHead";
import { Empty, Skeleton } from "../components/States";
import { Verdict } from "../components/Verdict";
import { send } from "../lib/api";
import { useCare } from "../lib/care";
import { capital, dateTime } from "../lib/format";
import { decimal, NOT_ENOUGH, times, whole, type RadarData, type ReviewStatus, type Row } from "../lib/radar";
import { makePath } from "../lib/route";
import { toast, toastError } from "../lib/toast";

const REVIEW_TEXT: Record<ReviewStatus, string> = {
  chua_kiem_tra: "Chưa kiểm tra",
  dang_kiem_tra: "Đang kiểm tra",
  da_kiem_tra: "Đã kiểm tra",
};
const rate = (part: number, total: number) => (total ? (part / total) * 100 : null);
const percent = (v: number | null) => (v === null ? NOT_ENOUGH : `${decimal(v, 1)}%`);
const pathOf = (r: Row) => makePath("tin-hieu-thuoc", r.drug, r.symptom);

/** So một thuốc với các thuốc còn lại, theo từng triệu chứng. */
export function Radar({ drug, symptom }: { drug?: string; symptom?: string }) {
  const { radar } = useCare();
  const rows = radar?.rows ?? [];
  const row = drug ? rows.find((r) => r.drug === drug && r.symptom === symptom) : rows[0];
  return (
    <div className="split" data-open={drug !== undefined}>
      <section className="list">
        <PageHead title="Tín hiệu thuốc" />
        {!radar && <Skeleton kind="row" rows={8} />}
        {radar && !rows.length && (
          <Empty title="Chưa có ca nào để so sánh">
            <p>Người bệnh kể triệu chứng trong cuộc gọi thì ca được cộng vào đây.</p>
          </Empty>
        )}
        <ul className="rows">
          {rows.map((r) => (
            <li key={pathOf(r)}>
              <Link to={pathOf(r)} className="rw" aria-current={r === row ? "true" : undefined}>
                <span>
                  <b>{capital(r.symptom)}</b>
                  <small>
                    {r.drug}, {r.a} trên {r.a + r.b} người
                  </small>
                </span>
                {r.signal ? <b className="hot">Gấp {times(r.prr!)} lần</b> : <small>{r.enough_data ? "Không có tín hiệu" : NOT_ENOUGH}</small>}
              </Link>
            </li>
          ))}
        </ul>
      </section>
      <section className="pane">
        {radar && row && <Finding key={pathOf(row)} row={row} data={radar} />}
        {radar && !row && rows.length > 0 && (
          <Empty title="Không có cặp thuốc và triệu chứng này">
            <Link className="btn" to="/tin-hieu-thuoc">
              Xem danh sách
            </Link>
          </Empty>
        )}
      </section>
    </div>
  );
}

/** Kết luận bằng một câu, tính thẳng từ bảng 2x2. */
function headline(r: Row): string {
  const drug = r.drug.replace(" ", "\u00a0");
  if (r.prr === null || r.chi2 === null) return `Chưa đủ dữ liệu về ${r.symptom} ở ${drug}`;
  if (r.signal) return `Người dùng ${drug} bị ${r.symptom} nhiều gấp ${times(r.prr)} lần`;
  return `${drug} chưa có tín hiệu về ${r.symptom}`;
}

function Finding({ row: r, data }: { row: Row; data: RadarData }) {
  const mine = rate(r.a, r.a + r.b);
  const others = rate(r.c, r.c + r.d);
  const top = Math.max(mine ?? 0, others ?? 0, 1);
  const bars = [
    { name: `Dùng ${r.drug}`, part: r.a, total: r.a + r.b, value: mine, kind: "mine" },
    { name: "Dùng thuốc khác", part: r.c, total: r.c + r.d, value: others, kind: "rest" },
  ];
  return (
    <article className="finding">
      <Link to="/tin-hieu-thuoc" className="ico only-phone" aria-label="Về danh sách tín hiệu">
        <Icon name="back" />
      </Link>
      <h2>{headline(r)}</h2>
      <p className="finding-note">
        <b>{data.disclaimer}</b> Số liệu trên {whole(data.people)} người giả lập.
      </p>
      <dl className="bars">
        {bars.map((b) => (
          <div key={b.name}>
            <dt>{b.name}</dt>
            <dd>
              <span className="bar" data-kind={b.kind} style={{ "--w": `${((b.value ?? 0) / top) * 100}%` } as CSSProperties} aria-hidden="true" />
              <b>{percent(b.value)}</b>
              <small>
                {whole(b.part)} trên {whole(b.total)} người bị {r.symptom}
              </small>
            </dd>
          </div>
        ))}
      </dl>
      {r.from_calls > 0 && <p>Có {r.from_calls} ca vừa cộng thêm từ cuộc gọi.</p>}
      <Review row={r} />
      <Working row={r} thresholds={data.thresholds} />
    </article>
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
    <section>
      <h3>Vì sao {r.signal ? "báo" : "chưa báo"} tín hiệu</h3>
      <p>Mỗi người chỉ đếm một lần. Phải đủ cả ba điều kiện:</p>
      <ul className="checks">
        {checks.map((c) => (
          <li key={c.text}>
            <span>{c.text}</span>
            <b>{c.value}</b>
            <Verdict ok={c.ok} yes="Đủ" no="Chưa đủ" />
          </li>
        ))}
      </ul>
      <details className="fold">
        <summary>
          <b>Bảng 2x2 và công thức</b>
        </summary>
        <table>
          <thead>
            <tr>
              <td />
              <th>Có {r.symptom}</th>
              <th>Không có</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <th scope="row">Dùng {r.drug}</th>
              <td>a = {whole(r.a)}</td>
              <td>b = {whole(r.b)}</td>
            </tr>
            <tr>
              <th scope="row">Dùng thuốc khác</th>
              <td>c = {whole(r.c)}</td>
              <td>d = {whole(r.d)}</td>
            </tr>
          </tbody>
        </table>
        <p>
          PRR = (a / (a + b)) / (c / (c + d)) = ({whole(r.a)} / {whole(users)}) / ({whole(r.c)} / {whole(others)}) = <b>{decimal(r.prr, 2)}</b>
        </p>
        <p>
          Khi bình phương Pearson, không hiệu chỉnh Yates = <b>{decimal(r.chi2, 1)}</b>
        </p>
      </details>
    </section>
  );
}

function Review({ row }: { row: Row }) {
  const { staff, staffList, refresh } = useCare();
  const pharmacist = staff.startsWith("Dược sĩ") ? staff : staffList.find((s) => s.startsWith("Dược sĩ"));
  const [status, setStatus] = useState<ReviewStatus>(row.review?.status ?? "dang_kiem_tra");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const { review } = row;
  const added = review ? row.a - review.cases : 0;
  const saved = review?.status;
  useEffect(() => {
    if (saved) setStatus(saved);
  }, [saved]);

  async function save() {
    setBusy(true);
    try {
      await send("/radar/review", { drug: row.drug, symptom: row.symptom, status, note, staff: pharmacist });
      setNote("");
      toast("Đã ghi nhận kết quả kiểm tra");
      await refresh();
    } catch (e) {
      toastError(e);
    } finally {
      setBusy(false);
    }
  }
  return (
    <section>
      <h3>Dược sĩ: {REVIEW_TEXT[review?.status ?? "chua_kiem_tra"].toLowerCase()}</h3>
      {review && (
        <p>
          {review.staff}, {dateTime(review.at)}.{review.note && ` ${capital(review.note)}`}
        </p>
      )}
      {added > 0 && <p className="bad">Có thêm {added} ca sau lần kiểm tra này.</p>}
      <form
        className="review"
        onSubmit={(e) => {
          e.preventDefault();
          void save();
        }}
      >
        <select className="field" value={status} aria-label="Trạng thái kiểm tra" onChange={(e) => setStatus(e.target.value as ReviewStatus)}>
          {Object.entries(REVIEW_TEXT).map(([value, text]) => (
            <option key={value} value={value}>
              {text}
            </option>
          ))}
        </select>
        <input className="field" value={note} maxLength={500} aria-label="Ghi chú của dược sĩ" placeholder="Ghi chú của dược sĩ" onChange={(e) => setNote(e.target.value)} />
        <button disabled={busy || !pharmacist}>Lưu</button>
      </form>
      <small>Ghi với tên {pharmacist}.</small>
    </section>
  );
}
