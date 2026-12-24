import { useCallback, useEffect, useState } from "react";
import { Avatar } from "../components/Avatar";
import { Calendar } from "../components/Calendar";
import { LevelBadge } from "../components/LevelBadge";
import { PageHead } from "../components/PageHead";
import { Failed, Skeleton } from "../components/States";
import { Talk } from "../components/Talk";
import { request, send, type Level } from "../lib/api";
import { capital, clock, dateTime, fullTime } from "../lib/format";
import type { PatientDetail } from "../lib/nurse";
import { toastError } from "../lib/toast";
import { Counts } from "./HoSo";

type Scheduled = PatientDetail["schedule"][number] & { remind_revisit: number };
type Choice = "uong_deu" | "quen" | "chong_mat" | "ban" | "khong_nghe";
interface Rehearsal {
  patient: string;
  now: string;
  day: number;
  schedule: Scheduled[];
  ringing: Scheduled | null;
  missed_in_row: number;
  minutes_done: number;
  calls_done: number;
  alerts: { at: string; level: Level; reasons: string[] }[];
  last: { choice: Choice; day: number; lines: ["ai" | "nguoi_benh", string][]; added: Scheduled[]; alerted: boolean } | null;
  finished: boolean;
}

const CHOICES: { id: Choice; label: string }[] = [
  { id: "uong_deu", label: "Bà uống đều" },
  { id: "quen", label: "Bà quên thuốc" },
  { id: "chong_mat", label: "Bà chóng mặt" },
  { id: "ban", label: "Bà đang bận" },
  { id: "khong_nghe", label: "Không ai nghe" },
];

/** Tua lịch của một người bệnh bằng đồng hồ giả, để thấy luật lịch gọi chạy trọn 90 ngày. */
export function TuaNhanh() {
  const [data, setData] = useState<Rehearsal | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const load = useCallback(() => {
    setError("");
    request<Rehearsal>("/rehearsal").then(setData, (e: Error) => setError(e.message));
  }, []);
  useEffect(load, [load]);

  async function act(path: string, body: unknown = {}) {
    setBusy(true);
    try {
      setData(await send<Rehearsal>(`/rehearsal/${path}`, body));
    } catch (e) {
      toastError(e);
    } finally {
      setBusy(false);
    }
  }
  if (!data)
    return (
      <>
        <PageHead title="Lịch 90 ngày" />
        {error ? <Failed message={error} onRetry={load} /> : <Skeleton kind="page" rows={2} />}
      </>
    );
  const next = data.schedule.find((s) => s.status === "cho_goi");
  return (
    <>
      <PageHead title="Lịch 90 ngày" />
      <div className="prof">
        <header>
          <Avatar id={1} name={data.patient} size={132} ring="chua" />
          <div className="prof-text">
            <div className="t">
              <h1>{capital(data.patient)}</h1>
              <div className="acts">
                <button className="pri" disabled={busy || data.finished || data.ringing !== null} onClick={() => void act("forward", { to_next_call: true })}>
                  {next || data.finished ? "Tới cuộc kế tiếp" : "Tới ngày tái khám"}
                </button>
                <button disabled={busy || data.finished || data.ringing !== null} onClick={() => void act("forward")}>
                  Sang ngày sau
                </button>
                <button disabled={busy} onClick={() => void act("reset")}>
                  Tua lại từ đầu
                </button>
              </div>
            </div>
            <Counts schedule={data.schedule} />
            <p>
              <b>
                Ngày {data.day} trên 90, {dateTime(data.now)}
              </b>
              <br />
              Các cuộc đã gọi cộng lại {data.minutes_done} phút theo lịch. Lỡ liên tiếp: {data.missed_in_row}.
              <br />
              Đồng hồ giả và lời người bệnh soạn sẵn. Luật lịch gọi là luật thật của phần mềm.
            </p>
          </div>
        </header>
        <div className="tape" aria-live="polite">
          {data.ringing ? (
            <Ringing call={data.ringing} busy={busy} onPick={(choice) => void act("answer", { choice })} />
          ) : (
            <>
              {data.last && <Last last={data.last} missed={data.missed_in_row} name={data.patient} />}
              <p>
                {data.finished ? <b>Hôm nay bà đi tái khám.</b> : next ? <>Cuộc tới: <b>ngày {next.day}, {clock(next.at)}</b></> : "Hết cuộc gọi, chờ ngày tái khám."}
              </p>
            </>
          )}
        </div>
        <Calendar schedule={data.schedule} today={data.day} />
        <section className="tape-alerts">
          <h2>Đã báo điều dưỡng</h2>
          {!data.alerts.length && <p>Chưa có lần nào. Lỡ 3 cuộc liên tiếp hoặc kể triệu chứng mới thì sẽ báo.</p>}
          <ul className="lines">
            {data.alerts.map((a, i) => (
              <li key={i}>
                <div>
                  <b>{a.reasons.join(", ")}</b>
                  <small title={fullTime(a.at)}>{dateTime(a.at)}</small>
                </div>
                <LevelBadge level={a.level} />
              </li>
            ))}
          </ul>
        </section>
      </div>
    </>
  );
}

function Ringing({ call, busy, onPick }: { call: Scheduled; busy: boolean; onPick: (c: Choice) => void }) {
  return (
    <>
      <p>
        <b>AI đang gọi bà, {call.minutes} phút.</b> {call.remind_revisit ? "Cuộc này nhắc lịch tái khám. " : ""}Chọn chuyện xảy ra:
      </p>
      <div className="acts">
        {CHOICES.map((c) => (
          <button key={c.id} disabled={busy} onClick={() => onPick(c.id)}>
            {c.label}
          </button>
        ))}
      </div>
    </>
  );
}

function Last({ last, missed, name }: { last: NonNullable<Rehearsal["last"]>; missed: number; name: string }) {
  const booked = last.added[0];
  return (
    <>
      <p>
        <b>Cuộc ngày {last.day}: {CHOICES.find((c) => c.id === last.choice)?.label.toLowerCase()}.</b>{" "}
        {last.choice === "khong_nghe" && `Lỡ ${missed} cuộc liên tiếp. `}
        {last.choice === "ban" && booked && `Hẹn gọi lại lúc ${dateTime(booked.at)}, không tính là lỡ. `}
        {last.choice !== "ban" && booked && `Thêm cuộc gọi lại ngày ${booked.day}. `}
        {last.alerted ? <b className="bad">Đã báo điều dưỡng.</b> : "Không cần báo điều dưỡng."}
      </p>
      {last.lines.length > 0 && (
        <details className="fold">
          <summary>
            <b>Đọc lời thoại</b>
          </summary>
          <Talk lines={last.lines.map(([speaker, text], i) => ({ turn_no: i, speaker, text }))} name={name} />
        </details>
      )}
    </>
  );
}
