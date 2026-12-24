import { useEffect, useState } from "react";
import { Blister } from "../components/Blister";
import { Bubble } from "../components/Bubble";
import { Icon } from "../components/Icon";
import { LevelBadge } from "../components/LevelBadge";
import { request, send, type Level } from "../lib/api";
import { clock, dateTime } from "../lib/format";
import type { PatientDetail } from "../lib/nurse";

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

export function TuaNhanh() {
  const [data, setData] = useState<Rehearsal | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => {
    request<Rehearsal>("/rehearsal").then(setData, (e: Error) => setError(e.message));
  }, []);

  async function act(path: string, body: unknown = {}) {
    setBusy(true);
    try {
      setData(await send<Rehearsal>(`/rehearsal/${path}`, body));
      setError("");
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  if (!data) return error ? <p className="notice notice-red" role="alert">{error}</p> : <p>Đang tải lịch.</p>;
  const next = data.schedule.find((s) => s.status === "cho_goi");
  return (
    <>
      <div className="page-head">
        <div>
          <h1>Tua 90 ngày của {data.patient}</h1>
          <p>Đồng hồ giả, lời người bệnh soạn sẵn. Luật lịch gọi là luật thật của phần mềm.</p>
        </div>
        <button disabled={busy} onClick={() => void act("reset")}>
          Tua lại từ đầu
        </button>
      </div>
      {error && <p className="notice notice-red" role="alert">{error}</p>}
      <div className="rehearsal">
        <section className="control">
          <div className="card day-card" data-ringing={data.ringing ? true : undefined}>
            <header>
              <strong className="day-number">Ngày {data.day}</strong>
              <span className="plate">{data.finished ? "Tái khám" : dateTime(data.now)}</span>
            </header>
            <div className="day-body" aria-live="polite">
              {data.ringing ? (
                <Ringing call={data.ringing} busy={busy} onPick={(choice) => void act("answer", { choice })} />
              ) : (
                <>
                  <h2>{data.finished ? "Hôm nay bà đi tái khám" : next ? `Cuộc tới: ngày ${next.day}, ${clock(next.at)}` : "Hết cuộc gọi, chờ tái khám"}</h2>
                  {!data.finished && (
                    <div className="row">
                      <button className="primary" disabled={busy} onClick={() => void act("forward", { to_next_call: true })}>
                        {next ? "Tới cuộc kế tiếp" : "Tới ngày tái khám"}
                      </button>
                      <button disabled={busy} onClick={() => void act("forward")}>
                        Sang ngày sau
                      </button>
                    </div>
                  )}
                </>
              )}
            </div>
          </div>
          {data.last && <Last last={data.last} missed={data.missed_in_row} />}
        </section>
        <section className="calendar">
          <Blister schedule={data.schedule} today={data.day} />
          <p>
            Đã gọi xong <strong>{data.calls_done} cuộc</strong>, <strong>{data.minutes_done} phút</strong> theo lịch. Lỡ liên tiếp: <strong>{data.missed_in_row}</strong>.
          </p>
          <h2>Báo cho điều dưỡng</h2>
          {data.alerts.length === 0 && <p>Chưa có báo động nào.</p>}
          <ul className="quiet-list">
            {data.alerts.map((a, i) => (
              <li key={i}>
                <LevelBadge level={a.level} /> <strong>{a.reasons.join(", ")}</strong> <span>{dateTime(a.at)}</span>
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
      <h2>
        <Icon name="phone" size={34} /> Đang gọi bà, {call.minutes} phút
      </h2>
      <p>{call.remind_revisit ? "Cuộc này nhắc lịch tái khám. " : ""}Chọn chuyện xảy ra:</p>
      <div className="choices">
        {CHOICES.map((c) => (
          <button key={c.id} disabled={busy} onClick={() => onPick(c.id)}>
            {c.label}
          </button>
        ))}
      </div>
    </>
  );
}

function Last({ last, missed }: { last: NonNullable<Rehearsal["last"]>; missed: number }) {
  const booked = last.added[0];
  return (
    <section className="last">
      <h2>Vừa xong</h2>
      <p className={`notice ${last.alerted ? "notice-red" : "notice-ok"}`} role="status">
        {last.choice === "khong_nghe" && `Lỡ ${missed} cuộc liên tiếp. `}
        {last.choice === "ban" && booked && `Hẹn gọi lại lúc ${dateTime(booked.at)}, không tính là lỡ. `}
        {last.choice !== "ban" && booked && `Thêm cuộc gọi lại ngày ${booked.day}. `}
        {last.alerted ? "Đã báo điều dưỡng." : "Không cần báo điều dưỡng."}
      </p>
      {last.lines.length > 0 && (
        <details className="fold">
          <summary>Đọc lời thoại</summary>
          <ol className="last-talk">
            {last.lines.map(([who, text], i) => (
              <li key={i}>
                <Bubble from={who}>
                  <span className="sr-only">{who === "ai" ? "AI" : "Bà"}: </span>
                  {text}
                </Bubble>
              </li>
            ))}
          </ol>
        </details>
      )}
    </section>
  );
}
