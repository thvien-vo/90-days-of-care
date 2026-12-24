import { useState, type FormEvent, type KeyboardEvent, type ReactNode } from "react";
import type { Level } from "../lib/api";
import { useCare } from "../lib/care";
import { LEVELS, LEVEL_TEXT, urgent } from "../lib/format";
import { nurseApi, type Waiting } from "../lib/nurse";
import { toast, toastError } from "../lib/toast";
import { Icon, type IconName } from "./Icon";

type Mode = "goi" | "ghi_chu" | "doi_muc";
const enough = (s: string) => s.trim().length >= 3;

/** Ba việc điều dưỡng làm với một người bệnh. Dùng chung cho bảng tin và hồ sơ. */
export function CareActions({ id, name, item, level, children }: { id: number; name: string; item?: Waiting; level?: Level; children?: ReactNode }) {
  const [mode, setMode] = useState<Mode | null>(null);
  const close = () => setMode(null);
  const button = (to: Mode, icon: IconName, text: string, className = "") => (
    <button className={className} data-kind={to} aria-expanded={mode === to} onClick={() => setMode(mode === to ? null : to)}>
      <Icon name={icon} size={18} />
      {text}
    </button>
  );
  const props = { id, name, item, onClose: close };
  return (
    <>
      <div className="acts">
        {item && button("goi", "phone", "Gọi lại", urgent(item.level) ? "pri" : "")}
        {children}
        {button("ghi_chu", "pen", "Ghi chú")}
        {button("doi_muc", "swap", "Đổi mức")}
      </div>
      {mode === "goi" && item && <CalledForm {...props} item={item} />}
      {mode === "ghi_chu" && <NoteForm {...props} />}
      {mode === "doi_muc" && <LevelForm {...props} current={item?.level ?? level} />}
    </>
  );
}

interface FormProps {
  id: number;
  name: string;
  item?: Waiting;
  onClose: () => void;
}
const closeOnEscape = (onClose: () => void) => (e: KeyboardEvent) => e.key === "Escape" && onClose();

function CalledForm({ name, item, onClose }: FormProps & { item: Waiting }) {
  const { markCalled } = useCare();
  const [note, setNote] = useState("");
  return (
    <form
      className="composer"
      onKeyDown={closeOnEscape(onClose)}
      onSubmit={(e) => {
        e.preventDefault();
        onClose();
        markCalled(item, note);
      }}
    >
      <p>Gọi {name} bằng điện thoại của khoa, rồi ghi lại ở đây. Bản này chưa nối tổng đài.</p>
      <textarea autoFocus rows={2} maxLength={500} value={note} onChange={(e) => setNote(e.target.value)} aria-label="Kết quả cuộc gọi" placeholder="Kết quả cuộc gọi, không bắt buộc" />
      <div className="acts">
        <button type="submit" className="pri">
          Đã gọi xong
        </button>
        <button type="button" onClick={onClose}>
          Thôi
        </button>
      </div>
    </form>
  );
}

function NoteForm({ id, name, onClose }: FormProps) {
  const { staff, refresh } = useCare();
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(e: FormEvent) {
    e.preventDefault();
    if (!enough(note)) return;
    setBusy(true);
    try {
      await nurseApi.note(id, staff, note);
      toast(`Đã lưu ghi chú về ${name}`);
      onClose();
      void refresh();
    } catch (err) {
      toastError(err);
      setBusy(false);
    }
  }
  return (
    <form className="composer" onKeyDown={closeOnEscape(onClose)} onSubmit={(e) => void submit(e)}>
      <textarea autoFocus rows={2} maxLength={500} value={note} onChange={(e) => setNote(e.target.value)} aria-label={`Ghi chú về ${name}`} placeholder={`Ghi chú về ${name}`} />
      <div className="acts">
        <button type="submit" className="pri" disabled={busy || !enough(note)}>
          Lưu ghi chú
        </button>
        <button type="button" onClick={onClose}>
          Thôi
        </button>
      </div>
    </form>
  );
}

function LevelForm({ id, name, item, current, onClose }: FormProps & { current?: Level }) {
  const { staff, refresh } = useCare();
  const [level, setLevel] = useState<Level | null>(null);
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);

  async function change(to: Level, why: string) {
    await nurseApi.level(id, staff, item?.alert_ids ?? [], to, why);
    void refresh();
  }
  async function submit(e: FormEvent) {
    e.preventDefault();
    if (!level || !enough(reason)) return;
    setBusy(true);
    try {
      await change(level, reason);
      // Đổi mức có hiệu lực ngay vì liên quan an toàn. Hoàn tác là đổi lại, và nhật ký ghi cả hai lần.
      const undo = item && (() => void change(item.level, "Hoàn tác đổi mức").then(() => toast(`${name} về lại mức ${LEVEL_TEXT[item.level]}`), toastError));
      toast(`Đã đổi ${name} sang mức ${LEVEL_TEXT[level]}`, undo);
      onClose();
    } catch (err) {
      toastError(err);
      setBusy(false);
    }
  }
  return (
    <form className="composer" onKeyDown={closeOnEscape(onClose)} onSubmit={(e) => void submit(e)}>
      <fieldset className="pick-level">
        {/* Nghi Đỏ là lúc máy chưa rõ. Người đã gọi kiểm tra thì chọn hẳn một mức. */}
        <legend>Đổi {name} sang mức</legend>
        {LEVELS.filter((l) => l !== current && l !== "nghi_do").map((l, i) => (
          <label key={l}>
            <input type="radio" name={`muc-${id}`} autoFocus={i === 0} checked={level === l} onChange={() => setLevel(l)} />
            <span className={`lv lv-${l}`}>{LEVEL_TEXT[l]}</span>
          </label>
        ))}
      </fieldset>
      <input className="field" value={reason} maxLength={500} onChange={(e) => setReason(e.target.value)} aria-label="Lý do đổi mức" placeholder="Lý do, bắt buộc" />
      <div className="acts">
        <button type="submit" className="pri" disabled={busy || !level || !enough(reason)}>
          Đổi mức
        </button>
        <button type="button" onClick={onClose}>
          Thôi
        </button>
      </div>
    </form>
  );
}
