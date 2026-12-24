import { useEffect, useState } from "react";
import { Icon } from "../components/Icon";
import { InCall } from "../components/InCall";
import { portrait } from "../components/portrait";
import { VoiceHelp } from "../components/VoiceHelp";
import { callApi, request, type Call, type Info, type PatientSummary } from "../lib/api";
import { capital, clock } from "../lib/format";

export function GoiDien({ info, patientId }: { info: Info; patientId: number | null }) {
  const [patients, setPatients] = useState<PatientSummary[]>([]);
  const [error, setError] = useState("");
  const reload = () => request<PatientSummary[]>("/patients").then(setPatients, (e: Error) => setError(e.message));
  useEffect(() => void reload(), []);

  const patient = patients.find((p) => p.id === patientId) ?? patients[0];
  return (
    <>
      {error && <p className="notice notice-red" role="alert">{error}</p>}
      {patient && <Phone key={patient.id} info={info} patient={patient} patients={patients} onChange={reload} />}
    </>
  );
}

interface PhoneProps {
  info: Info;
  patient: PatientSummary;
  patients: PatientSummary[];
  onChange: () => void;
}

function Phone({ info, patient, patients, onChange }: PhoneProps) {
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
  const callAi = () => run(async () => setCall(await callApi.callAi(patient.id)));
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

  const ringing = unfinished || patient.today_call !== null;
  return (
    <div className="stage stage-incoming">
      <section className="intro">
        <h1>{heading(patient, unfinished)}</h1>
        {!unfinished && (
          <button className="call-ai" disabled={busy} onClick={callAi}>
            <Icon name="phone" size={30} /> Gọi cho cháu
          </button>
        )}
        <Picker patients={patients} chosen={patient} />
        {info.tts.in_browser && <VoiceHelp />}
        {info.stt.in_browser && <p className="privacy">Chrome gửi tiếng nói tới máy chủ của Google để chuyển thành chữ. Chỉ nói nội dung giả lập.</p>}
      </section>

      <section className="phone" aria-label="Điện thoại">
        <div className="incoming">
          <img className={ringing ? "caller ringing" : "caller"} src={`/hinh/tro-ly-${ringing ? "goi" : "nghe"}.svg`} alt="" />
          <h2>Trợ lý AI của bệnh viện</h2>
          <p>{unfinished ? "Cuộc gọi đang dở" : `đang gọi cho ${patient.name}`}</p>
          {message && <p className="notice" role="status">{message}</p>}
        </div>
        <div className="call-buttons">
          {!unfinished && patient.today_call && (
            <button className="round round-decline" disabled={busy} onClick={decline}>
              <span><Icon name="hangup" size={44} /></span>
              Từ chối
            </button>
          )}
          <button className="round round-answer" disabled={busy} onClick={answer}>
            <span><Icon name="phone" size={44} /></span>
            {unfinished ? "Nghe tiếp" : "Nghe"}
          </button>
        </div>
      </section>

      <img className="person" src={portrait(patient.name, false)} alt={capital(patient.name)} />
    </div>
  );
}

function heading(patient: PatientSummary, unfinished: boolean) {
  if (unfinished) return `Cuộc gọi với ${patient.name} còn dở`;
  if (patient.today_call) return `Đến giờ gọi ${patient.name}`;
  return `Gọi thử ${patient.name}`;
}

/** Công cụ để người trình bày đổi vai, nên gấp lại cho gọn. */
function Picker({ patients, chosen }: { patients: PatientSummary[]; chosen: PatientSummary }) {
  return (
    <details className="picker">
      <summary>
        <span>
          {chosen.age} tuổi, {chosen.condition.toLowerCase()}. {when(chosen)}.
        </span>
        <strong>Đổi người bệnh</strong>
      </summary>
      <ul>
        {patients.map((p) => (
          <li key={p.id}>
            <a href={`#/goi-dien?bn=${p.id}`} aria-current={p.id === chosen.id ? "true" : undefined}>
              <strong>{capital(p.name)}</strong> {when(p)}
            </a>
          </li>
        ))}
      </ul>
    </details>
  );
}

function when(p: PatientSummary) {
  return p.today_call ? `Ngày ${p.today_call.day}, hẹn ${clock(p.today_call.at)}` : "Hôm nay không có lịch";
}
