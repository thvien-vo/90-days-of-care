import { useEffect, useState, type ChangeEvent, type FormEvent, type ReactNode } from "react";
import { Icon } from "../components/Icon";
import { Link } from "../components/Link";
import { PageHead } from "../components/PageHead";
import { Skeleton } from "../components/States";
import { request, send } from "../lib/api";
import { useCare } from "../lib/care";
import { toastError } from "../lib/toast";

interface Item {
  drug: string;
  dose: string;
  days: number;
}
interface Done {
  id: number;
  calls: number;
  name: string;
}
type Step = 1 | 2 | 3;

const SAMPLE = "/hinh/don-mau.png";
const EMPTY = { name: "", pronoun: "bà", age: "", condition: "Tăng huyết áp", call_time: "08:00" };
const STEPS = ["Ảnh đơn", "Kiểm tra thuốc", "Người bệnh"];

/** Ba bước: đưa ảnh, kiểm tra từng dòng, rồi nhập người bệnh. Ảnh đơn luôn ở bên trái để so. */
export function NhapDon() {
  const { info, staff, refresh } = useCare();
  const [step, setStep] = useState<Step>(1);
  const [image, setImage] = useState("");
  const [items, setItems] = useState<Item[]>([]);
  const [checked, setChecked] = useState(false);
  const [person, setPerson] = useState(EMPTY);
  const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState<Done | null>(null);
  useEffect(() => () => URL.revokeObjectURL(image), [image]);

  async function read(file: Blob) {
    setBusy(true);
    setChecked(false);
    setImage(URL.createObjectURL(file));
    try {
      setItems((await request<{ items: Item[] }>("/prescriptions/read", { method: "POST", body: file })).items);
      setStep(2);
    } catch (e) {
      toastError(e);
      setImage("");
    } finally {
      setBusy(false);
    }
  }
  const useSample = async () => {
    try {
      await read(await (await fetch(SAMPLE)).blob());
    } catch {
      toastError(new Error("Không mở được đơn mẫu"));
    }
  };
  /** Sửa gì trong đơn thì phải đánh dấu kiểm tra lại. */
  function edit(i: number, change: Partial<Item>) {
    setItems(items.map((item, k) => (k === i ? { ...item, ...change } : item)));
    setChecked(false);
  }
  const field = (name: keyof typeof EMPTY) => ({
    className: "field",
    value: person[name],
    onChange: (e: ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setPerson({ ...person, [name]: e.target.value }),
  });
  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    try {
      const made = await send<{ id: number; calls: number }>("/patients", { ...person, age: Number(person.age), staff, items, checked, consent });
      setDone({ ...made, name: `${person.pronoun} ${person.name.trim()}` });
      await refresh();
    } catch (err) {
      toastError(err);
    } finally {
      setBusy(false);
    }
  }
  function restart() {
    setDone(null);
    setStep(1);
    setImage("");
    setItems([]);
    setChecked(false);
    setPerson(EMPTY);
    setConsent(false);
  }

  const pick = (
    <label className="btn file">
      Chọn ảnh khác
      <input
        type="file"
        accept="image/png,image/jpeg,image/webp"
        disabled={busy}
        onChange={(e) => {
          const file = e.target.files?.[0];
          e.target.value = "";
          if (file) void read(file);
        }}
      />
    </label>
  );
  return (
    <div className="sheet">
      <PageHead title="Đơn thuốc">
        <ol className="steps" aria-label="Các bước">
          {STEPS.map((text, i) => (
            <li key={text} aria-current={!done && step === i + 1 ? "step" : undefined} data-done={done || step > i + 1 || undefined}>
              <i>{done || step > i + 1 ? <Icon name="check" size={16} /> : i + 1}</i>
              {text}
            </li>
          ))}
        </ol>
      </PageHead>
      {info.ocr.name === "mock" && (
        <p className="sheet-row">
          <b>Đọc ảnh đang là giả lập.</b> Dù đưa ảnh nào vào, máy cũng trả về cùng một đơn mẫu. Chưa nối SmartReader thật.
        </p>
      )}
      <div className="intake">
        <section className="scan" aria-label="Ảnh đơn thuốc">
          {image ? (
            <img src={image} alt="Ảnh đơn thuốc vừa chọn" />
          ) : (
            <div className="scan-empty">
              <Icon name="image" size={40} />
              <p>Ảnh đơn sẽ hiện ở đây để so với phần máy đọc.</p>
            </div>
          )}
        </section>
        {done ? (
          <section className="check" role="status">
            <h2>
              Đã tạo {done.calls} cuộc gọi cho {done.name}
            </h2>
            <p>Cuộc đầu tiên là hôm nay. Ảnh đơn không được lưu lại.</p>
            <div className="acts">
              <Link className="btn pri" to={`/nguoi-benh/${done.id}`}>
                Xem lịch 90 ngày
              </Link>
              <Link className="btn" to={`/cuoc-goi/${done.id}`}>
                Mở cuộc gọi
              </Link>
              <button onClick={restart}>Nhập đơn khác</button>
            </div>
          </section>
        ) : step === 1 ? (
          <section className="check">
            <h2>Đưa ảnh đơn vào</h2>
            {busy ? (
              <Skeleton kind="row" rows={3} />
            ) : (
              <>
                <p>Máy đọc trước, nhân viên y tế kiểm tra từng dòng rồi mới tạo lịch gọi. Chỉ dùng đơn tự vẽ, không dùng đơn của người thật.</p>
                <div className="acts">
                  <button className="pri" onClick={() => void useSample()}>
                    Dùng đơn mẫu
                  </button>
                  {pick}
                </div>
              </>
            )}
          </section>
        ) : step === 2 ? (
          <form
            className="check"
            onSubmit={(e) => {
              e.preventDefault();
              setStep(3);
            }}
          >
            <h2>So từng dòng với đơn gốc</h2>
            {items.map((item, i) => (
              <fieldset key={i}>
                <legend>Thuốc {i + 1}</legend>
                <Field label="Tên thuốc">
                  <input className="field" required maxLength={80} value={item.drug} onChange={(e) => edit(i, { drug: e.target.value })} />
                </Field>
                <Field label="Cách dùng">
                  <input className="field" required maxLength={80} value={item.dose} onChange={(e) => edit(i, { dose: e.target.value })} />
                </Field>
                <Field label="Số ngày">
                  <input className="field" required type="number" min={1} max={365} value={item.days || ""} onChange={(e) => edit(i, { days: Number(e.target.value) })} />
                </Field>
              </fieldset>
            ))}
            <Tick checked={checked} onChange={setChecked}>
              Tôi đã so từng dòng với đơn gốc
            </Tick>
            <div className="acts">
              <button type="submit" className="pri" disabled={!checked}>
                Tiếp tục
              </button>
              {pick}
            </div>
          </form>
        ) : (
          <form className="check" onSubmit={(e) => void submit(e)}>
            <h2>Người bệnh</h2>
            <div className="pair">
              <Field label="Gọi là">
                <select {...field("pronoun")}>
                  <option>bà</option>
                  <option>ông</option>
                </select>
              </Field>
              <Field label="Tên giả lập">
                <input required maxLength={80} autoComplete="off" {...field("name")} />
              </Field>
            </div>
            <div className="pair">
              <Field label="Tuổi">
                <input required type="number" min={18} max={120} {...field("age")} />
              </Field>
              <Field label="Bệnh">
                <input required maxLength={80} {...field("condition")} />
              </Field>
            </div>
            <Field label="Giờ gọi">
              <input required type="time" {...field("call_time")} />
            </Field>
            <Tick checked={consent} onChange={setConsent}>
              Người bệnh đồng ý để trợ lý AI gọi điện hỏi thăm
            </Tick>
            <div className="acts">
              <button type="submit" className="pri" disabled={busy || !consent}>
                Tạo lịch gọi
              </button>
              <button type="button" onClick={() => setStep(2)}>
                Quay lại
              </button>
            </div>
            <small>Người kiểm tra: {staff}. Đổi ở góc người trực.</small>
          </form>
        )}
      </div>
    </div>
  );
}

const Field = ({ label, children }: { label: string; children: ReactNode }) => (
  <label className="labelled">
    <span>{label}</span>
    {children}
  </label>
);
const Tick = ({ checked, onChange, children }: { checked: boolean; onChange: (on: boolean) => void; children: ReactNode }) => (
  <label className="tick">
    <input type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} />
    {children}
  </label>
);
