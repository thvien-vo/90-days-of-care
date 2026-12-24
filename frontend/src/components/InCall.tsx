import { useEffect, useMemo, useRef, useState, useSyncExternalStore, type FormEvent } from "react";
import { callApi, type Call, type Info } from "../lib/api";
import { CallController, type Phase } from "../lib/callController";
import { capital } from "../lib/format";
import { createRecorder } from "../lib/recorder";
import { chromeEars, chromeMouth } from "../lib/voice";
import { Bubble } from "./Bubble";
import { Icon } from "./Icon";
import { portrait } from "./portrait";

/** Lượt của ai: bảng hiệu gắn dưới đúng nhân vật đó. */
const TURN: Record<Phase, { who: "ai" | "nguoi_benh"; text: (name: string) => string }> = {
  dang_noi: { who: "ai", text: () => "AI đang nói" },
  dang_gui: { who: "ai", text: () => "AI đang nghĩ" },
  loi_gui: { who: "ai", text: () => "Chưa gửi được" },
  da_xong: { who: "ai", text: () => "Đã kết thúc" },
  dang_nghe: { who: "nguoi_benh", text: (n) => `Đang nghe ${n}` },
  cho_go: { who: "nguoi_benh", text: (n) => `Chờ ${n} trả lời` },
};

export function InCall({ info, call: firstCall, onClose }: { info: Info; call: Call; onClose: () => void }) {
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
  }, [call.turns.length, partial, pending, notice, phase]);

  function submit(e: FormEvent) {
    e.preventDefault();
    if (!draft.trim() || !controller.canType()) return;
    void controller.sendText(draft);
    setDraft("");
  }

  const live = partial || pending;
  const turn = TURN[phase];
  const name = call.patient_name;
  return (
    <div className="stage stage-call" data-emergency={call.emergency || undefined}>
      <Character who="ai" src={`/hinh/tro-ly-${phase === "dang_noi" ? "goi" : "nghe"}.svg`} alt="Trợ lý AI" active={turn.who === "ai"} phase={phase} sign={turn.text(name)} />
      <section className="phone phone-call" aria-label="Đang gọi">
        <header className="call-head">
          <h1>Trợ lý AI của bệnh viện</h1>
          <p data-recording={recording || undefined}>{recordingText(call, recording, phase)}</p>
        </header>
        {call.emergency && (
          <p className="emergency" role="alert">
            <Icon name="alert" size={40} /> Gọi 115 ngay hoặc nhờ người bên cạnh
          </p>
        )}
        <ol className="talk" ref={log} aria-live="polite">
          {call.turns.map((t) => (
            <li key={t.turn_no}>
              <Bubble from={t.speaker}>
                <span className="sr-only">{t.speaker === "ai" ? "AI" : capital(name)}: </span>
                {t.text || "(im lặng)"}
              </Bubble>
            </li>
          ))}
          {live && (
            <li>
              <Bubble from="nguoi_benh" live>
                {live}
              </Bubble>
            </li>
          )}
        </ol>
        {notice && <p className="notice" role="alert">{notice}</p>}
        {phase === "da_xong" && call.family_message && <FamilyMessage {...call.family_message} />}
        {phase === "da_xong" ? (
          <div className="call-tools">
            <button className="primary" onClick={onClose}>
              Về màn hình chính
            </button>
          </div>
        ) : (
          <>
            <form className="type-box" onSubmit={submit}>
              <input value={draft} onChange={(e) => setDraft(e.target.value)} maxLength={8000} autoComplete="off" aria-label={`Gõ lời của ${name}`} placeholder="Hoặc gõ ở đây" />
              <button type="submit" disabled={!draft.trim() || !controller.canType()}>
                <Icon name="send" /> Gửi
              </button>
            </form>
            <div className="call-tools">
              {phase === "loi_gui" && (
                <button className="primary" onClick={() => void controller.retry()}>
                  Gửi lại
                </button>
              )}
              {info.stt.in_browser && phase !== "loi_gui" && (
                <button aria-pressed={!micOn} onClick={() => void controller.toggleMic()}>
                  <Icon name={micOn ? "mic" : "micOff"} /> {micOn ? "Tắt micro" : "Bật micro"}
                </button>
              )}
              <button className="hang-up" onClick={() => void controller.hangUp()}>
                <span><Icon name="hangup" size={26} /></span> Kết thúc
              </button>
            </div>
          </>
        )}
      </section>
      <Character who="nguoi_benh" src={portrait(name, call.unwell)} alt={capital(name)} active={turn.who === "nguoi_benh"} phase={phase} sign={turn.text(name)} />
    </div>
  );
}

export function FamilyMessage({ recipient, text }: { recipient: string; text: string }) {
  return (
    <aside className="family-message">
      <strong>Tin soạn sẵn cho {recipient}</strong>
      <p>{text}</p>
      <small>Chỉ hiện ở đây, chưa gửi cho ai.</small>
    </aside>
  );
}

function Character(props: { who: string; src: string; alt: string; active: boolean; phase: Phase; sign: string }) {
  return (
    <div className={`character character-${props.who}`} data-active={props.active || undefined} data-phase={props.phase}>
      <img src={props.src} alt={props.alt} />
      <p className="sign" role={props.active ? "status" : undefined}>
        {props.active ? props.sign : ""}
      </p>
    </div>
  );
}

function recordingText(call: Call, recording: boolean, phase: Phase) {
  if (recording) return "Đang ghi âm";
  if (call.recording_allowed === null) return "Chưa ghi âm";
  if (!call.recording_allowed) return "Không ghi âm, theo ý người bệnh";
  return phase === "da_xong" ? "Đã dừng ghi âm" : "Được phép ghi âm";
}
