import { useEffect, useMemo, useRef, useState, useSyncExternalStore, type FormEvent } from "react";
import { callApi, type Call, type PatientSummary } from "../lib/api";
import { useCare } from "../lib/care";
import { CallController, type Phase } from "../lib/callController";
import { createRecorder } from "../lib/recorder";
import { useStickToEnd } from "../lib/useStickToEnd";
import { createServerEars, serverMouth } from "../lib/serverVoice";
import { chromeEars, chromeMouth } from "../lib/voice";
import { ChatHead } from "./ChatHead";
import { Clock } from "./Clock";
import { FamilyMessage } from "./FamilyMessage";
import { Icon } from "./Icon";
import { Talk } from "./Talk";

/** Luôn thấy rõ đang ở lượt ai. */
const TURN: Record<Phase, { who: "ai" | "pt"; moving: boolean; text: (name: string) => string }> = {
  dang_noi: { who: "ai", moving: true, text: () => "AI đang nói" },
  dang_gui: { who: "ai", moving: true, text: () => "AI đang nghĩ" },
  loi_gui: { who: "pt", moving: false, text: () => "Chưa gửi được" },
  da_xong: { who: "ai", moving: false, text: () => "Cuộc gọi đã kết thúc" },
  dang_nghe: { who: "pt", moving: true, text: (n) => `Đang nghe ${n}` },
  cho_go: { who: "pt", moving: false, text: (n) => `Chờ ${n} trả lời` },
};

export function InCall({ patient, call: firstCall, startedAt, onEnd, onClose }: { patient: PatientSummary; call: Call; startedAt: number; onEnd: () => void; onClose: () => void }) {
  const { info } = useCare();
  const hears = info.stt.in_browser || info.stt.on_server;
  const controller = useMemo(
    () =>
      new CallController(firstCall, {
        api: callApi,
        ears: info.stt.on_server ? createServerEars() : info.stt.in_browser ? chromeEars : null,
        mouth: info.tts.on_server ? serverMouth : info.tts.in_browser ? chromeMouth : null,
        createRecorder,
        now: () => performance.now(),
        wait: (ms) => new Promise((r) => setTimeout(r, ms)),
      }),
    [firstCall, info],
  );
  const { call, phase, partial, micOn, recording, notice, pending } = useSyncExternalStore(controller.subscribe, controller.getSnapshot);
  const [draft, setDraft] = useState("");
  const log = useRef<HTMLDivElement>(null);
  const ended = phase === "da_xong";

  useEffect(() => {
    void controller.begin();
    return () => controller.close();
  }, [controller]);
  useStickToEnd(log, [call.turns.length, partial, pending, notice, phase]);
  const end = useRef(onEnd);
  end.current = onEnd;
  useEffect(() => {
    if (ended) end.current();
  }, [ended]);

  function submit(e: FormEvent) {
    e.preventDefault();
    if (!draft.trim() || !controller.canType()) return;
    void controller.sendText(draft);
    setDraft("");
  }

  const name = call.patient_name;
  const turn = TURN[phase];
  const live = partial || pending;
  return (
    <section className="chat" data-live aria-label={`Cuộc gọi với ${name}`}>
      <ChatHead patient={patient}>
        <span className="rec" data-on={recording || undefined}>
          {recordingText(call, recording, ended)} {!ended && <Clock since={startedAt} />}
        </span>
      </ChatHead>
      {call.emergency && (
        <p className="emergency" role="alert">
          <Icon name="alert" size={28} /> Gọi 115 ngay hoặc nhờ người bên cạnh
        </p>
      )}
      <div className="msgs" ref={log} aria-live="polite">
        <Talk lines={call.turns} name={name}>
          {live && (
            <li className="pt" data-draft>
              <p>{live}</p>
            </li>
          )}
          <li className={`lis lis-${turn.who}`} role="status">
            {turn.moving && (
              <span className="eq" aria-hidden="true">
                <i />
                <i />
                <i />
                <i />
              </span>
            )}
            {turn.text(name)}
          </li>
        </Talk>
        {ended && call.family_message && <FamilyMessage {...call.family_message} />}
      </div>
      {call.keywords_only && (
        <p className="chat-note" role="status">
          Mô hình AI không trả lời kịp. Cuộc này đang chỉ dùng từ khóa để hiểu lời kể.
        </p>
      )}
      {notice && (
        <p className="chat-note" role="alert">
          {notice}
          {phase === "loi_gui" && (
            <button className="pri" onClick={() => void controller.retry()}>
              Gửi lại
            </button>
          )}
        </p>
      )}
      {ended ? (
        <div className="ctl">
          <button className="pri big" onClick={onClose}>
            Đóng cuộc gọi
          </button>
        </div>
      ) : (
        <form className="ctl" onSubmit={submit}>
          <label>
            <input value={draft} onChange={(e) => setDraft(e.target.value)} maxLength={8000} autoComplete="off" aria-label={`Gõ lời của ${name}`} placeholder="Hoặc gõ câu trả lời" />
            <button type="submit" className="ico" aria-label="Gửi" disabled={!draft.trim() || !controller.canType()}>
              <Icon name="send" size={22} />
            </button>
          </label>
          {hears && phase !== "loi_gui" && (
            <button type="button" className="rd" aria-pressed={!micOn} aria-label={micOn ? "Tắt micro" : "Bật micro"} title={micOn ? "Tắt micro" : "Bật micro"} onClick={() => void controller.toggleMic()}>
              <Icon name={micOn ? "mic" : "micOff"} />
            </button>
          )}
          <button type="button" className="rd end" aria-label="Kết thúc" title="Kết thúc" onClick={() => void controller.hangUp()}>
            <Icon name="hangup" size={26} />
          </button>
        </form>
      )}
    </section>
  );
}

function recordingText(call: Call, recording: boolean, ended: boolean) {
  if (recording) return "Đang ghi âm";
  if (call.recording_allowed === null) return "Chưa ghi âm";
  if (!call.recording_allowed) return "Không ghi âm";
  return ended ? "Đã dừng ghi âm" : "Được phép ghi âm";
}
