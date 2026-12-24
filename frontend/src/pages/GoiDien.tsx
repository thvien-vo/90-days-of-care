import { useCallback, useEffect, useRef, useState } from "react";
import { Avatar } from "../components/Avatar";
import { ChatHead } from "../components/ChatHead";
import { Clock } from "../components/Clock";
import { Icon } from "../components/Icon";
import { InCall } from "../components/InCall";
import { Link } from "../components/Link";
import { PageHead } from "../components/PageHead";
import { Empty, Skeleton } from "../components/States";
import { Talk } from "../components/Talk";
import { VoiceHelp } from "../components/VoiceHelp";
import { callApi, type Call, type PatientSummary } from "../lib/api";
import { useCare } from "../lib/care";
import { capital, clock, dateTime, fullTime, OUTCOME_TEXT, shortTime } from "../lib/format";
import type { CallRecord } from "../lib/nurse";
import { toast, toastError } from "../lib/toast";
import { useStickToEnd } from "../lib/useStickToEnd";

interface Live {
  id: number;
  since: number;
}

/** Danh sách bên trái, cuộc gọi bên phải. Trang này đóng vai điện thoại của người bệnh. */
export function GoiDien({ patientId }: { patientId: number | null }) {
  const { patients } = useCare();
  const [live, setLive] = useState<Live | null>(null);
  const patient = patients.find((p) => p.id === patientId);
  return (
    <div className="split" data-open={patientId !== null}>
      <section className="list">
        <PageHead title="Cuộc gọi" />
        <CallList chosen={patientId} live={live} />
      </section>
      {patient ? (
        <Phone key={patient.id} patient={patient} onLive={setLive} />
      ) : (
        <div className="chat">
          <Empty title={patientId === null ? "Chọn một người bệnh" : "Không có người bệnh này"}>
            <p>Khung này đóng vai điện thoại của người bệnh. Cuộc gọi là giả lập trên web, chưa gọi qua số thật.</p>
          </Empty>
        </div>
      )}
    </div>
  );
}

function CallList({ chosen, live }: { chosen: number | null; live: Live | null }) {
  const { patients, details, queue } = useCare();
  if (!details) return <Skeleton kind="row" rows={8} />;
  const today = queue.now.slice(0, 10);
  const rows = patients.map((p) => {
    const last = details.get(p.id)?.calls[0];
    const missed = details.get(p.id)?.schedule.find((s) => s.status === "lo" && s.at.startsWith(today) && s.at > (last?.started_at ?? ""));
    return { p, last, missed, at: missed?.at ?? last?.started_at };
  });
  const order = (r: (typeof rows)[number]) => (live?.id === r.p.id ? "0" : r.p.today_call ? `1${r.p.today_call.at}` : "2");
  rows.sort((a, b) => order(a).localeCompare(order(b)) || (b.at ?? "").localeCompare(a.at ?? ""));
  return (
    <ul className="rows">
      {rows.map(({ p, last, missed, at }) => {
        const calling = live?.id === p.id;
        return (
          <li key={p.id}>
            <Link to={`/cuoc-goi/${p.id}`} className="rw" aria-current={p.id === chosen ? "true" : undefined}>
              <Avatar id={p.id} name={p.name} size={52} ring={calling ? "goi" : undefined} />
              <span>
                <b>{capital(p.name)}</b>
                <small>{calling ? "Đang gọi" : p.today_call ? `Hẹn gọi lúc ${clock(p.today_call.at)}` : missed ? "Không nghe máy" : last ? summary(last) : "Chưa có cuộc nào"}</small>
              </span>
              {calling ? <Clock since={live.since} /> : at && <time title={fullTime(at)}>{shortTime(at, queue.now)}</time>}
            </Link>
          </li>
        );
      })}
    </ul>
  );
}

const summary = (c: CallRecord) => c.reasons[0]?.text ?? (c.outcome ? OUTCOME_TEXT[c.outcome] : "Cuộc gọi đang dở");

function Phone({ patient, onLive }: { patient: PatientSummary; onLive: (live: Live | null) => void }) {
  const { refresh } = useCare();
  const [call, setCall] = useState<{ call: Call; since: number } | null>(null);
  const [unfinished, setUnfinished] = useState<boolean | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    callApi.active(patient.id).then((c) => setUnfinished(c !== null), (e: Error) => {
      toastError(e);
      setUnfinished(false);
    });
    return () => onLive(null);
  }, [patient.id, onLive]);
  const ended = useCallback(() => {
    onLive(null);
    setUnfinished(false);
    void refresh();
  }, [onLive, refresh]);

  async function run(action: () => Promise<void>) {
    setBusy(true);
    try {
      await action();
    } catch (e) {
      toastError(e);
    } finally {
      setBusy(false);
    }
  }
  const open = (start: (id: number) => Promise<Call>) =>
    run(async () => {
      const opened = await start(patient.id);
      const since = performance.now() - opened.elapsed_ms;
      setCall({ call: opened, since });
      onLive({ id: patient.id, since });
    });
  const answer = () => void open(callApi.answer);
  const callAi = () => void open(callApi.callAi);
  const decline = () =>
    void run(async () => {
      const { alert_created } = await callApi.decline(patient.id);
      toast(alert_created ? "Đã ghi là cuộc lỡ. Lỡ 3 cuộc liên tiếp nên đã báo điều dưỡng." : "Đã ghi là cuộc lỡ.");
      await refresh();
    });

  if (call) return <InCall key={call.call.id} patient={patient} call={call.call} startedAt={call.since} onEnd={ended} onClose={() => setCall(null)} />;
  if (unfinished === null)
    return (
      <div className="chat">
        <ChatHead patient={patient} />
        <Skeleton kind="row" rows={3} />
      </div>
    );
  if (unfinished || patient.today_call)
    return <Incoming patient={patient} unfinished={unfinished} busy={busy} onAnswer={answer} onDecline={unfinished ? undefined : decline} onCallAi={unfinished ? undefined : callAi} />;
  return <LastCall patient={patient} busy={busy} onAnswer={answer} onCallAi={callAi} />;
}

/** Màn hình đổ chuông: dải màu phủ kín, hai nút to. */
function Incoming(props: { patient: PatientSummary; unfinished: boolean; busy: boolean; onAnswer: () => void; onDecline?: () => void; onCallAi?: () => void }) {
  const { patient, unfinished, busy, onAnswer, onDecline, onCallAi } = props;
  return (
    <section className="call" aria-label="Cuộc gọi đến">
      <Link to="/cuoc-goi" className="ico only-phone call-back" aria-label="Về danh sách cuộc gọi">
        <Icon name="back" />
      </Link>
      <div className="call-who">
        <p>{unfinished ? "Cuộc gọi đang dở" : "Cuộc gọi đến"}</p>
        <h2>Trợ lý AI</h2>
        <p>Bệnh viện, gọi hỏi thăm {patient.name}</p>
      </div>
      <span className="av ping" aria-hidden="true">
        <b>AI</b>
      </span>
      <div className="call-end">
        <div className="cb">
          {onDecline && (
            <button disabled={busy} onClick={onDecline}>
              <span className="rd end">
                <Icon name="hangup" size={32} />
              </span>
              Từ chối
            </button>
          )}
          <button disabled={busy} onClick={onAnswer}>
            <span className="rd ans">
              <Icon name="phone" size={30} />
            </span>
            {unfinished ? "Nghe tiếp" : "Nghe"}
          </button>
        </div>
        {onCallAi && (
          <button className="call-self" disabled={busy} onClick={onCallAi}>
            Hoặc {patient.name} tự gọi: Gọi cho cháu
          </button>
        )}
        <CallNotes />
      </div>
    </section>
  );
}

function CallNotes() {
  const { info } = useCare();
  return (
    <div className="call-notes">
      <p>Dữ liệu giả lập.{info.stt.in_browser && " Chrome gửi tiếng nói tới máy chủ của Google để chuyển thành chữ. Chỉ nói nội dung giả lập."}{info.stt.on_server && " Tiếng nói được chuyển thành chữ ở máy chủ của hệ thống, chưa đồng ý ghi âm thì không lưu."}</p>
      {info.tts.in_browser && <VoiceHelp />}
    </div>
  );
}

/** Không có cuộc nào đang chờ: hiện lại cuộc gần nhất như một đoạn tin nhắn. */
function LastCall({ patient, busy, onAnswer, onCallAi }: { patient: PatientSummary; busy: boolean; onAnswer: () => void; onCallAi: () => void }) {
  const { details } = useCare();
  const last = details?.get(patient.id)?.calls[0];
  const log = useRef<HTMLDivElement>(null);
  useStickToEnd(log, [last?.id]);
  return (
    <section className="chat" aria-label={`Cuộc gọi gần nhất với ${patient.name}`}>
      <ChatHead patient={patient} />
      <div className="msgs" ref={log}>
        {last ? (
          <>
            <p className="msgs-day">
              {dateTime(last.started_at)}. {last.outcome ? OUTCOME_TEXT[last.outcome] : "Đang dở"}. <Link to={`/nguoi-benh/${patient.id}/cuoc-goi`}>Xem mọi cuộc gọi</Link>
            </p>
            <Talk lines={last.turns} name={patient.name} />
          </>
        ) : (
          <Empty title="Chưa có cuộc gọi nào">
            <p>Hôm nay {patient.name} không có lịch gọi.</p>
          </Empty>
        )}
      </div>
      <div className="ctl ctl-idle">
        <p>Hôm nay không còn lịch gọi.</p>
        <button className="pri" disabled={busy} onClick={onCallAi}>
          <Icon name="phone" size={18} /> Gọi cho cháu
        </button>
        <button disabled={busy} onClick={onAnswer}>
          AI gọi thử
        </button>
      </div>
    </section>
  );
}
