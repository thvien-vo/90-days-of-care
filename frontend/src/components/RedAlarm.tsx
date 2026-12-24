import { useEffect, useState } from "react";
import { startAlarm } from "../lib/alarm";
import { useCare } from "../lib/care";
import { ago, capital } from "../lib/format";
import { nurseApi, type Waiting } from "../lib/nurse";
import { toast, toastError } from "../lib/toast";
import { Icon } from "./Icon";
import { Link } from "./Link";

/** Biểu ngữ và chuông khi có ca Đỏ hoặc Nghi Đỏ chưa ai nhận. Nhận rồi thì tắt chuông, ca vẫn nằm trong danh sách. */
export function RedAlarm() {
  const { queue, staff, refresh } = useCare();
  const [audible, setAudible] = useState(true);
  const red = queue.waiting.filter((w) => w.urgent_unseen.length > 0);
  const ringing = red.length > 0;
  useEffect(() => (ringing ? startAlarm(setAudible) : undefined), [ringing]);

  async function take(item: Waiting) {
    try {
      await nurseApi.seen(item.patient_id, staff, item.urgent_unseen);
      toast(`${staff} đã nhận ca ${item.name}`);
    } catch (e) {
      toastError(e);
    }
    await refresh();
  }
  if (!ringing) return null;
  return (
    <section className="red-alarm" role="alert" aria-label="Ca khẩn chưa có người nhận">
      {red.map((w) => (
        <div key={w.patient_id}>
          <Icon name="bell" size={26} />
          <p>
            <Link to={`/nguoi-benh/${w.patient_id}`}>{w.level === "nghi_do" ? "Nghi Đỏ, gọi kiểm tra ngay" : "Ca Đỏ"}: {capital(w.name)}</Link>
            <span>
              {w.reasons[0]?.text}, {ago(w.since, queue.now)}
            </span>
          </p>
          <button onClick={() => void take(w)}>Tôi đã nhận</button>
        </div>
      ))}
      {!audible && <p>Chuông đang tắt vì Chrome chờ thao tác. Bấm vào chỗ bất kỳ để bật.</p>}
    </section>
  );
}
