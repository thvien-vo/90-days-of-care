import { useEffect, useState, type FormEvent } from "react";
import { request, send } from "../lib/api";
import { nurseApi } from "../lib/nurse";

interface Item {
  drug: string;
  dose: string;
  days: number;
}
interface ReadResult {
  is_mock: boolean;
  items: Item[];
}
const SAMPLE = "/hinh/don-mau.png";
const EMPTY = { name: "", pronoun: "bà", age: "", condition: "Tăng huyết áp", call_time: "08:00" };

export function NhapDon({ isMock }: { isMock: boolean }) {
  const [image, setImage] = useState("");
  const [items, setItems] = useState<Item[] | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState<{ id: number; calls: number; name: string } | null>(null);
  useEffect(() => () => URL.revokeObjectURL(image), [image]);

  async function read(file: Blob) {
    setBusy(true);
    setError("");
    setItems(null);
    setImage(URL.createObjectURL(file));
    try {
      setItems((await request<ReadResult>("/prescriptions/read", { method: "POST", body: file })).items);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  const useSample = async () => read(await (await fetch(SAMPLE)).blob());

  function restart() {
    setDone(null);
    setItems(null);
    setImage("");
  }
  if (done)
    return (
      <section className="card intake-done" role="status">
        <h1>Đã tạo {done.calls} cuộc gọi cho {done.name}</h1>
        <p>Cuộc đầu tiên là hôm nay. Ảnh đơn không được lưu lại.</p>
        <div className="row">
          <a className="button primary" href={`#/dieu-duong?bn=${done.id}`}>Xem lịch 90 ngày</a>
          <a className="button" href={`#/goi-dien?bn=${done.id}`}>Mở cuộc gọi</a>
          <button onClick={restart}>Nhập đơn khác</button>
        </div>
      </section>
    );
  return (
    <>
      <div className="page-head">
        <div>
          <h1>Nhập đơn thuốc</h1>
          <p>Máy đọc trước, nhân viên y tế kiểm tra từng dòng rồi mới tạo lịch gọi.</p>
        </div>
      </div>
      {isMock && (
        <p className="notice">
          <strong>Đọc ảnh đang là giả lập.</strong> Dù đưa ảnh nào vào, máy cũng trả về cùng một đơn mẫu. Chưa nối SmartReader thật.
        </p>
      )}
      {error && <p className="notice notice-red" role="alert">{error}</p>}
      <div className="intake">
        <section className="card scan">
          <h2>1. Đưa ảnh đơn vào</h2>
          {image ? <img src={image} alt="Ảnh đơn thuốc vừa chọn" /> : <p>Chỉ dùng đơn tự vẽ, không dùng đơn của người thật.</p>}
          <div className="row">
            <button className="primary" disabled={busy} onClick={() => void useSample().catch(() => setError("Không mở được đơn mẫu"))}>
              Dùng đơn mẫu
            </button>
            <label className="button file">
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
          </div>
        </section>
        {items && <CheckForm key={image} read={items} onDone={setDone} />}
      </div>
    </>
  );
}

function CheckForm({ read, onDone }: { read: Item[]; onDone: (d: { id: number; calls: number; name: string }) => void }) {
  const [items, setItems] = useState(read);
  const [person, setPerson] = useState(EMPTY);
  const [checked, setChecked] = useState(false);
  const [consent, setConsent] = useState(false);
  const [staff, setStaff] = useState("");
  const [staffList, setStaffList] = useState<string[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    nurseApi.staff().then((s) => {
      setStaffList(s);
      setStaff(s[0]);
    }, (e: Error) => setError(e.message));
  }, []);

  /** Sửa gì trong đơn thì phải đánh dấu kiểm tra lại. */
  function edit(i: number, change: Partial<Item>) {
    setItems(items.map((item, k) => (k === i ? { ...item, ...change } : item)));
    setChecked(false);
  }
  const field = (name: keyof typeof EMPTY) => ({ value: person[name], onChange: (e: { target: { value: string } }) => setPerson({ ...person, [name]: e.target.value }) });

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    try {
      const made = await send<{ id: number; calls: number }>("/patients", { ...person, age: Number(person.age), staff, items, checked, consent });
      onDone({ ...made, name: `${person.pronoun} ${person.name.trim()}` });
    } catch (err) {
      setError((err as Error).message);
      setBusy(false);
    }
  }
  return (
    <form className="check" onSubmit={(e) => void submit(e)}>
      <section>
        <h2>2. Kiểm tra và sửa</h2>
        {items.map((item, i) => (
          <fieldset key={i}>
            <legend>Thuốc {i + 1}</legend>
            <label className="grow">
              Tên thuốc
              <input required maxLength={80} value={item.drug} onChange={(e) => edit(i, { drug: e.target.value })} />
            </label>
            <label className="grow">
              Cách dùng
              <input required maxLength={80} value={item.dose} onChange={(e) => edit(i, { dose: e.target.value })} />
            </label>
            <label className="short">
              Số ngày
              <input required type="number" min={1} max={365} value={item.days || ""} onChange={(e) => edit(i, { days: Number(e.target.value) })} />
            </label>
          </fieldset>
        ))}
        <label className="tick">
          <input type="checkbox" checked={checked} onChange={(e) => setChecked(e.target.checked)} />
          Tôi đã so từng dòng với đơn gốc
        </label>
      </section>
      <section>
        <h2>3. Người bệnh</h2>
        <div className="person-fields">
          <label className="short">
            Gọi là
            <select {...field("pronoun")}>
              <option>bà</option>
              <option>ông</option>
            </select>
          </label>
          <label className="grow">
            Tên giả lập
            <input required maxLength={80} autoComplete="off" {...field("name")} />
          </label>
          <label className="short">
            Tuổi
            <input required type="number" min={18} max={120} {...field("age")} />
          </label>
          <label className="grow">
            Bệnh
            <input required maxLength={80} {...field("condition")} />
          </label>
          <label className="short">
            Giờ gọi
            <input required type="time" {...field("call_time")} />
          </label>
        </div>
        <label className="tick">
          <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
          Người bệnh đồng ý để trợ lý AI gọi điện hỏi thăm
        </label>
      </section>
      <section className="row">
        <label>
          Người kiểm tra
          <select value={staff} onChange={(e) => setStaff(e.target.value)}>
            {staffList.map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </label>
        <button type="submit" className="primary" disabled={busy || !staff || !checked || !consent}>
          Tạo lịch gọi
        </button>
      </section>
      {(!checked || !consent) && <p>Cần đánh dấu cả hai ô ở trên mới tạo được lịch.</p>}
      {error && <p className="notice notice-red" role="alert">{error}</p>}
    </form>
  );
}
