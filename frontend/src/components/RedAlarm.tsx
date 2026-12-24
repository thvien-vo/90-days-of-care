import { useEffect, useState } from "react";
import { startAlarm } from "../lib/alarm";
import { capital, waited } from "../lib/format";
import { nurseApi, type Waiting } from "../lib/nurse";
import { Icon } from "./Icon";

/** Biểu ngữ và chuông khi có ca Đỏ chưa ai nhận. Nhận rồi thì tắt chuông, ca vẫn nằm trong danh sách. */
export function RedAlarm({ waiting, now, staff, onSeen }: { waiting: Waiting[]; now: string; staff: string; onSeen: () => Promise<void> }) {
  const [audible, setAudible] = useState(true);
  const [error, setError] = useState("");
  const red = waiting.filter((w) => w.red_unseen.length > 0);
  const ringing = red.length > 0;
  useEffect(() => (ringing ? startAlarm(setAudible) : undefined), [ringing]);

  async function take(item: Waiting) {
    try {
      await nurseApi.seen(item.patient_id, staff, item.red_unseen);
      setError("");
    } catch (e) {
      setError((e as Error).message);
    }
    await onSeen();
  }
  if (!ringing) return error ? <p className="notice" role="alert">{error}</p> : null;
  return (
    <section className="red-alarm" role="alert" aria-label="Ca Đỏ chưa có người nhận">
      {red.map((w) => (
        <div key={w.patient_id}>
          <Icon name="bell" size={44} />
          <p>
            <strong>Ca Đỏ: {capital(w.name)}</strong>
            {w.reasons[0]?.text}, {waited(w.since, now)}
          </p>
          <button className="primary" disabled={!staff} onClick={() => void take(w)}>
            Tôi đã nhận
          </button>
        </div>
      ))}
      {!audible && <p>Chuông đang tắt vì Chrome chờ thao tác. Bấm vào chỗ bất kỳ để bật.</p>}
      {error && <p>{error}</p>}
    </section>
  );
}
