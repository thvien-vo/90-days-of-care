import { useEffect, useMemo, useRef, useState, useSyncExternalStore, type FormEvent } from "react";
import { callApi, request, type Call, type Info, type PatientSummary } from "../lib/api";
import { CallController, type Phase } from "../lib/callController";
import { createRecorder } from "../lib/recorder";
import { chromeEars, chromeMouth } from "../lib/voice";

export function GoiDien({ info, patientId }: { info: Info; patientId: number | null }) {
  const [patients, setPatients] = useState<PatientSummary[]>([]);
  const [error, setError] = useState("");
  const reload = () => request<PatientSummary[]>("/patients").then(setPatients, (e: Error) => setError(e.message));
  useEffect(() => void reload(), []);

  const patient = patients.find((p) => p.id === patientId) ?? patients[0];
  return (
    <div className="call-page">
      <section className="picker" aria-label="Chọn người bệnh">
        <h1>Gọi thử</h1>
        <p>Chọn một người bệnh giả lập rồi bấm Nghe trên điện thoại.</p>
        <ul>
          {patients.map((p) => (
            <li key={p.id}>
              <a href={`#/goi-dien?bn=${p.id}`} aria-current={p.id === patient?.id ? "true" : undefined}>
                <strong>{capital(p.name)}</strong>
                <span>
                  {p.age} tuổi, {p.condition.toLowerCase()}
                </span>
                <span>{p.today_call ? `Ngày ${p.today_call.day}, hẹn gọi ${clock(p.today_call.at)}` : "Hôm nay không có lịch gọi"}</span>
              </a>
            </li>
          ))}
        </ul>
      </section>
      {error && <p className="notice notice-red" role="alert">{error}</p>}
      {patient && <Phone key={patient.id} info={info} patient={patient} onChange={reload} />}
    </div>
  );
}

function Phone({ info, patient, onChange }: { info: Info; patient: PatientSummary; onChange: () => void }) {
  const [call, setCall] = useState<Call | null>(null);
  const [unfinished, setUnfinished] = useState(false);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(true);

  useEffect(() => {
    callApi
      .active(patient.id)
      .then((c) => setUnfinished(c !== null), (e: Error) => setMessage(e.message))
      .finally(() => setBusy(false));
  }, [patient.id]);

  async function run(action: () => Promise<void>) {
    setBusy(true);
    setMessage("");
    try {
      await action();
    } catch (e) {
      setMessage((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  const answer = () => run(async () => setCall(await callApi.answer(patient.id)));
  const decline = () =>
    run(async () => {
      const { alert_created } = await callApi.decline(patient.id);
      setMessage(alert_created ? "Đã ghi là cuộc lỡ. Lỡ 3 cuộc liên tiếp nên đã báo điều dưỡng." : "Đã ghi là cuộc lỡ.");
      onChange();
    });

  if (call)
    return (
      <InCall
        key={call.id}
        info={info}
        call={call}
        onClose={() => {
          setCall(null);
          setUnfinished(false);
          onChange();
        }}
      />
    );

  return (
    <section className="phone" aria-label="Điện thoại">
      <div className="incoming">
        <p className="phone-label">{unfinished ? "Cuộc gọi đang dở" : "Cuộc gọi đến"}</p>
        <h2>Trợ lý AI của bệnh viện</h2>
        <p>gọi cho {patient.name}</p>
        {!unfinished && !patient.today_call && <p>Hôm nay không có lịch, đây là cuộc gọi thử thêm.</p>}
        {message && <p className="notice" role="status">{message}</p>}
      </div>
      <div className="phone-buttons">
        {!unfinished && (
          <button className="button-decline" disabled={busy || !patient.today_call} onClick={decline}>
            Từ chối
          </button>
        )}
        <button className="button-answer" disabled={busy} onClick={answer}>
          {unfinished ? "Nghe tiếp" : "Nghe"}
        </button>
      </div>
      {info.stt.in_browser && (
        <p className="privacy">Chrome gửi tiếng nói tới máy chủ của Google để chuyển thành chữ. Chỉ nói nội dung giả lập.</p>
      )}
    </section>
  );
}

const PHASE_TEXT: Record<Phase, string> = {
  dang_noi: "AI đang nói",
  dang_nghe: "Đang nghe, mời nói",
  cho_go: "Mời gõ chữ",
  dang_gui: "AI đang nghĩ",
  loi_gui: "Chưa gửi được",
  da_xong: "Cuộc gọi đã kết thúc",
};

function InCall({ info, call: firstCall, onClose }: { info: Info; call: Call; onClose: () => void }) {
  const controller = useMemo(
    () =>
      new CallController(firstCall, {
        api: callApi,
        ears: info.stt.in_browser ? chromeEars : null,
        mouth: info.tts.in_browser ? chromeMouth : null,
        createRecorder,
        now: () => performance.now(),
        wait: (ms) => new Promise((r) => setTimeout(r, ms)),
      }),
    [firstCall, info],
  );
  const { call, phase, partial, micOn, recording, notice, pending } = useSyncExternalStore(controller.subscribe, controller.getSnapshot);
  const [draft, setDraft] = useState("");
  const log = useRef<HTMLOListElement>(null);

  useEffect(() => {
    void controller.begin();
    return () => controller.close();
  }, [controller]);
  useEffect(() => {
    log.current?.scrollTo({ top: log.current.scrollHeight });
  }, [call.turns.length, partial, pending]);

  function submit(e: FormEvent) {
    e.preventDefault();
    if (!draft.trim() || !controller.canType()) return;
    void controller.sendText(draft);
    setDraft("");
  }

  const live = partial || pending;
  return (
    <section className="phone in-call" aria-label="Đang gọi">
      <div className="call-head">
        <h2>Trợ lý AI của bệnh viện</h2>
        <p className={`phase phase-${phase}`} role="status">
          {PHASE_TEXT[phase]}
        </p>
        <p>{recordingText(call, recording, phase)}</p>
      </div>
      {call.emergency && (
        <p className="emergency" role="alert">
          Gọi 115 ngay hoặc nhờ người bên cạnh
        </p>
      )}
      <ol className="talk" ref={log} aria-live="polite">
        {call.turns.map((t) => (
          <li key={t.turn_no} className={t.speaker === "ai" ? "said-ai" : "said-patient"}>
            <span className="who">{t.speaker === "ai" ? "AI" : capital(call.patient_name)}</span>
            {t.text || "(im lặng)"}
          </li>
        ))}
        {live && (
          <li className="said-patient said-live">
            <span className="who">{capital(call.patient_name)}</span>
            {live}
          </li>
        )}
      </ol>
      {notice && <p className="notice" role="alert">{notice}</p>}
      {phase === "da_xong" ? (
        <div className="phone-buttons">
          <button className="button-answer" onClick={onClose}>
            Về màn hình chính
          </button>
        </div>
      ) : (
        <>
          <form className="type-box" onSubmit={submit}>
            <label htmlFor="typed">Hoặc gõ lời của {call.patient_name}</label>
            <div>
              <input id="typed" value={draft} onChange={(e) => setDraft(e.target.value)} maxLength={1000} autoComplete="off" />
              <button type="submit" disabled={!draft.trim() || !controller.canType()}>
                Gửi
              </button>
            </div>
          </form>
          <div className="phone-buttons">
            {phase === "loi_gui" && (
              <button className="button-answer" onClick={() => void controller.retry()}>
                Gửi lại
              </button>
            )}
            {info.stt.in_browser && phase !== "loi_gui" && (
              <button className="button-plain" aria-pressed={!micOn} onClick={() => void controller.toggleMic()}>
                {micOn ? "Tắt micro" : "Bật micro"}
              </button>
            )}
            <button className="button-decline" onClick={() => void controller.hangUp()}>
              Kết thúc
            </button>
          </div>
        </>
      )}
    </section>
  );
}

function recordingText(call: Call, recording: boolean, phase: Phase) {
  if (recording) return "● Đang ghi âm";
  if (call.recording_allowed === null) return "Chưa ghi âm";
  if (!call.recording_allowed) return "Không ghi âm, theo ý người bệnh";
  return phase === "da_xong" ? "Đã dừng ghi âm" : "Được phép ghi âm";
}

const capital = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);
const clock = (iso: string) => iso.slice(11, 16);
