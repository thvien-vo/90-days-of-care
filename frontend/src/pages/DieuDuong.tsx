import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Blister } from "../components/Blister";
import { Bubble } from "../components/Bubble";
import { LevelBadge } from "../components/LevelBadge";
import { PlayQuote } from "../components/PlayQuote";
import { FamilyMessage } from "../components/InCall";
import { RedAlarm } from "../components/RedAlarm";
import type { Level } from "../lib/api";
import { capital, dateTime, dayMonth, LEVEL_TEXT, waited } from "../lib/format";
import { nurseApi, type CallRecord, type PatientDetail, type Queue, type Reason, type Waiting } from "../lib/nurse";

const REFRESH_MS = 2000;

export function DieuDuong({ patientId }: { patientId: number | null }) {
  const [queue, setQueue] = useState<Queue | null>(null);
  const [staffList, setStaffList] = useState<string[]>([]);
  const [staff, setStaff] = useState("");
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    try {
      const next = await nurseApi.queue();
      setQueue(next);
      setError("");
    } catch (e) {
      setError(`${(e as Error).message}. Danh sách có thể đã cũ.`);
    }
  }, []);
  useEffect(() => {
    nurseApi.staff().then((s) => {
      setStaffList(s);
      setStaff(s[0]);
    }, () => {});
    void refresh();
    const timer = setInterval(refresh, REFRESH_MS);
    return () => clearInterval(timer);
  }, [refresh]);

  if (!queue) return error ? <p className="notice notice-red" role="alert">{error}</p> : <p>Đang tải danh sách.</p>;
  const [first, ...rest] = queue.waiting;
  const selected = queue.waiting.find((w) => w.patient_id === patientId);
  const row = (id: number) => ({ id, selected: id === patientId });
  return (
    <>
      <div className="page-head">
        <div>
          <h1>{first ? `Gọi ${first.name} trước` : "Chưa có ai cần gọi"}</h1>
          <p>{queue.waiting.length > 0 && `${queue.waiting.length} người đang chờ. `}Danh sách tự cập nhật.</p>
        </div>
        <label className="staff">
          Người trực
          <select value={staff} onChange={(e) => setStaff(e.target.value)}>
            {staffList.map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </label>
      </div>
      {error && <p className="notice notice-red" role="alert">{error}</p>}
      <RedAlarm waiting={queue.waiting} now={queue.now} staff={staff} onSeen={refresh} />
      <div className="nurse-page" data-open={patientId !== null}>
        <div className="queue">
          {first && <FirstCard key={first.patient_id} item={first} now={queue.now} selected={first.patient_id === patientId} />}
          {rest.length > 0 && (
            <section>
              <h2>Gọi tiếp theo</h2>
              <ol className="next-list">
                {rest.map((w) => (
                  <li key={w.patient_id}>
                    <LevelBadge level={w.level} />
                    <div>
                      <PatientLink {...row(w.patient_id)} name={w.name} /> <strong>{w.reasons[0]?.text}</strong>
                      {w.reasons[0]?.quote && <q>{w.reasons[0].quote}</q>}
                    </div>
                    <span className="waited">{waitText(w, queue.now)}</span>
                  </li>
                ))}
              </ol>
            </section>
          )}
          {queue.handled.length > 0 && (
            <section>
              <h2>Đã gọi</h2>
              <ul className="quiet-list">
                {queue.handled.map((h) => (
                  <li key={h.patient_id}>
                    <PatientLink {...row(h.patient_id)} name={h.name} />
                    <span>
                      {h.by}, {dateTime(h.at)}
                    </span>
                  </li>
                ))}
              </ul>
            </section>
          )}
          <section>
            <h2>Đang ổn</h2>
            <ul className="quiet-list">
              {queue.stable.map((s) => (
                <li key={s.patient_id}>
                  <PatientLink {...row(s.patient_id)} name={s.name} />
                  <LevelBadge level={s.level} />
                  <span>
                    {s.reasons[0]}. Gọi {dateTime(s.at)}
                  </span>
                </li>
              ))}
            </ul>
          </section>
        </div>
        {patientId !== null && <Detail key={patientId} id={patientId} staff={staff} waiting={selected} onDone={refresh} />}
      </div>
    </>
  );
}

const waitText = (w: Waiting, now: string) => (w.in_call ? "đang trong cuộc gọi" : waited(w.since, now));

function PatientLink({ id, name, selected }: { id: number; name: string; selected: boolean }) {
  return (
    <a href={`#/dieu-duong?bn=${id}`} aria-current={selected ? "true" : undefined}>
      {capital(name)}
    </a>
  );
}

/** Người cần gọi trước nhất: thẻ lớn, dải màu theo mức, lý do và nút nghe đoạn kể. */
function FirstCard({ item, now, selected }: { item: Waiting; now: string; selected: boolean }) {
  return (
    <article className={`card first first-${item.level}`}>
      <header>
        <LevelBadge level={item.level} />
        <strong className="plate">{waitText(item, now)}</strong>
        {item.seen && <strong className="plate">{item.seen.by} đã nhận lúc {item.seen.at.slice(11, 16)}</strong>}
      </header>
      <div className="first-body">
        <div className="first-who">
          <h2>{capital(item.name)}</h2>
          <p>
            {item.age} tuổi, {item.condition.toLowerCase()}
          </p>
          {!selected && (
            <a className="button primary" href={`#/dieu-duong?bn=${item.patient_id}`}>
              Mở hồ sơ để ghi đã gọi
            </a>
          )}
        </div>
        <ul className="reasons">
          {item.reasons.map((r, i) => (
            <ReasonLine key={i} reason={r} />
          ))}
        </ul>
      </div>
      {item.changed && (
        <p className="changed">
          {item.changed.staff} đã đổi mức lúc {dateTime(item.changed.at)}: {item.changed.detail}
        </p>
      )}
    </article>
  );
}

function ReasonLine({ reason }: { reason: Reason }) {
  return (
    <li>
      <h3>{reason.text}</h3>
      {reason.quote && <Bubble from="nguoi_benh">“{reason.quote}”</Bubble>}
      {reason.evidence?.clip ? (
        <PlayQuote evidence={reason.evidence} label={reason.text} big />
      ) : (
        reason.evidence && <span>Không có ghi âm cho đoạn này</span>
      )}
    </li>
  );
}

function Detail({ id, staff, waiting, onDone }: { id: number; staff: string; waiting?: Waiting; onDone: () => Promise<void> }) {
  const [detail, setDetail] = useState<PatientDetail | null>(null);
  const [message, setMessage] = useState("");
  const signature = waiting ? `${waiting.alert_ids}-${waiting.level}-${waiting.reasons.length}-${waiting.in_call}` : "";

  const load = useCallback(() => nurseApi.patient(id).then(setDetail, (e: Error) => setMessage(e.message)), [id]);
  useEffect(() => void load(), [load, signature]);

  async function act(action: () => Promise<unknown>, done: string) {
    try {
      await action();
      setMessage(done);
    } catch (e) {
      setMessage((e as Error).message);
    }
    await Promise.all([load(), onDone()]);
  }

  if (!detail) return <p className="detail">{message || "Đang tải."}</p>;
  return (
    <article className="detail">
      <header>
        <a className="close" href="#/dieu-duong">
          Đóng hồ sơ
        </a>
        <h2>Hồ sơ {detail.name}</h2>
        <p>
          {detail.age} tuổi, {detail.condition.toLowerCase()}. {detail.prescriptions.map((p) => `${p.drug}, ${p.dose}`).join("; ")}.
        </p>
        <p>
          Hôm nay là ngày {detail.today_day}. Tái khám {dayMonth(detail.revisit_date)}.
        </p>
      </header>
      {message && <p className="notice" role="status">{message}</p>}
      <Actions
        waiting={waiting}
        onCalled={(note) => act(() => nurseApi.called(id, staff, waiting?.alert_ids ?? [], note), "Đã ghi là đã gọi.")}
        onNote={(note) => act(() => nurseApi.note(id, staff, note), "Đã lưu ghi chú.")}
        onLevel={(level, reason) => act(() => nurseApi.level(id, staff, waiting?.alert_ids ?? [], level, reason), `Đã đổi sang mức ${LEVEL_TEXT[level]}.`)}
      />
      <Schedule detail={detail} />
      <section>
        <h3>Chuyện AI nhớ về {detail.name}</h3>
        {detail.memories.length === 0 && <p>Chưa có chuyện nào.</p>}
        <ul className="memories">
          {detail.memories.map((m) => (
            <li key={m.id}>
              <span>
                {capital(m.text)}
                <small>
                  Từ cuộc gọi ngày {dayMonth(m.created_at)}
                  {m.sentiment === "buon" && ". Chuyện buồn, AI không tự nhắc lại"}
                </small>
              </span>
              <button onClick={() => void act(() => nurseApi.forget(m.id, staff), "Đã xóa chuyện này.")}>Xóa</button>
            </li>
          ))}
        </ul>
      </section>
      <section>
        <h3>Các cuộc gọi</h3>
        {detail.calls.map((c, i) => (
          <CallItem key={c.id} call={c} open={i === 0} patientName={detail.name} />
        ))}
      </section>
      <section>
        <h3>Nhật ký chăm sóc</h3>
        {detail.actions.length === 0 && <p>Chưa có ghi chú nào.</p>}
        <ul className="actions-log">
          {detail.actions.map((a, i) => (
            <li key={i}>
              <strong>{actionText(a)}</strong> {a.detail}
              <small>
                {a.staff}, {dateTime(a.at)}
              </small>
            </li>
          ))}
        </ul>
      </section>
    </article>
  );
}

function actionText(a: PatientDetail["actions"][number]): string {
  if (a.kind === "doi_muc" && a.level_from && a.level_to) return `Đổi mức ${LEVEL_TEXT[a.level_from]} sang ${LEVEL_TEXT[a.level_to]}.`;
  return { da_goi: "Đã gọi.", ghi_chu: "Ghi chú.", xoa_tri_nho: "Xóa một chuyện AI đã nhớ.", nhan_ca: "Đã nhận ca Đỏ.", nhap_don: "Nhập đơn thuốc." }[a.kind] ?? a.kind;
}

function Actions(props: {
  waiting?: Waiting;
  onCalled: (note: string) => Promise<void>;
  onNote: (note: string) => Promise<void>;
  onLevel: (level: Level, reason: string) => Promise<void>;
}) {
  const { waiting } = props;
  const [note, setNote] = useState("");
  const [level, setLevel] = useState<Level | "">("");
  const [reason, setReason] = useState("");
  const enough = (s: string) => s.trim().length >= 3;

  async function submitLevel(e: FormEvent) {
    e.preventDefault();
    if (!level || !enough(reason)) return;
    await props.onLevel(level, reason);
    setLevel("");
    setReason("");
  }
  return (
    <section className="actions">
      <label>
        Ghi chú
        <textarea rows={2} maxLength={500} value={note} onChange={(e) => setNote(e.target.value)} />
      </label>
      <div className="row">
        <button className="primary" disabled={!waiting} onClick={() => void props.onCalled(note).then(() => setNote(""))}>
          Đã gọi
        </button>
        <button disabled={!enough(note)} onClick={() => void props.onNote(note).then(() => setNote(""))}>
          Chỉ lưu ghi chú
        </button>
      </div>
      <form className="row" onSubmit={(e) => void submitLevel(e)}>
        <label>
          Đổi mức
          <select value={level} onChange={(e) => setLevel(e.target.value as Level)}>
            <option value="">Chọn mức</option>
            {(["do", "vang", "xanh"] as const)
              .filter((l) => l !== waiting?.level)
              .map((l) => (
                <option key={l} value={l}>
                  {LEVEL_TEXT[l]}
                </option>
              ))}
          </select>
        </label>
        <label className="grow">
          Lý do
          <input value={reason} maxLength={500} onChange={(e) => setReason(e.target.value)} />
        </label>
        <button type="submit" disabled={!level || !enough(reason)}>
          Đổi mức
        </button>
      </form>
    </section>
  );
}

function Schedule({ detail }: { detail: PatientDetail }) {
  const count = (status: string) => detail.schedule.filter((s) => s.status === status).length;
  const next = detail.schedule.find((s) => s.status === "cho_goi" && s.day >= detail.today_day);
  return (
    <section>
      <h3>Lịch 90 ngày</h3>
      <p>
        Đã gọi {count("hoan_thanh")}, lỡ {count("lo")}, hẹn lại {count("hen_lai")}, sắp gọi {count("cho_goi")}.
        {next && ` Cuộc tới: ${dateTime(next.at)}.`}
      </p>
      <Blister schedule={detail.schedule} today={detail.today_day} />
    </section>
  );
}

const OUTCOME_TEXT: Record<string, string> = {
  hoan_thanh: "Gọi xong",
  hen_lai: "Bận, hẹn lại",
  khan_cap: "Khẩn cấp",
  chuyen_nguoi_that: "Chuyển người thật",
  ngat_giua_chung: "Ngắt giữa chừng",
  khong_noi_chuyen: "Không nói gì",
};

function CallItem({ call, open, patientName }: { call: CallRecord; open: boolean; patientName: string }) {
  return (
    <details className="call-item" open={open}>
      <summary>
        {dateTime(call.started_at)}. {call.started_by === "nguoi_benh" && "Người bệnh tự gọi. "}{call.outcome ? OUTCOME_TEXT[call.outcome] : "Đang gọi"} {call.level && <LevelBadge level={call.level} />}
      </summary>
      {call.family_message && <FamilyMessage {...call.family_message} />}
      {call.recording_allowed === 0 && <p>Cuộc này không ghi âm.</p>}
      <ol>
        {call.turns.map((t) => (
          <li key={t.turn_no}>
            <strong>{t.speaker === "ai" ? "AI" : capital(patientName)}:</strong> {t.text || "(im lặng)"}{" "}
            {t.speaker === "nguoi_benh" && <PlayQuote evidence={t.evidence} label={t.text} />}
          </li>
        ))}
      </ol>
    </details>
  );
}
