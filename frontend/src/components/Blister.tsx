import { clock } from "../lib/format";
import type { PatientDetail } from "../lib/nurse";
import { Icon } from "./Icon";

type Scheduled = PatientDetail["schedule"][number];

const STATUS_TEXT: Record<string, string> = {
  hoan_thanh: "đã gọi",
  lo: "lỡ",
  hen_lai: "hẹn lại",
  cho_goi: "sắp gọi",
  dang_goi: "đang gọi",
};
const DAYS = Array.from({ length: 90 }, (_, i) => i + 1);

/** Lịch 90 ngày vẽ thành vỉ thuốc. Viên đã gọi thì đã bóc, viên sắp gọi còn đầy màu. */
export function Blister({ schedule, today }: { schedule: Scheduled[]; today: number }) {
  const byDay = new Map(schedule.map((s) => [s.day, s])); // Cùng ngày thì cuộc sau thay cuộc hẹn lại.
  return (
    <figure className="blister-wrap">
      <ol className="blister" aria-label="Lịch 90 ngày">
        {DAYS.map((day) => (
          <Pill key={day} day={day} call={byDay.get(day)} today={today} />
        ))}
      </ol>
      <figcaption>
        <ul className="legend">
          <li><i className="pill pill-cho_goi" /> Sắp gọi, nhắc thuốc</li>
          <li><i className="pill pill-cho_goi pill-long" /> Sắp gọi, trò chuyện</li>
          <li><i className="pill pill-hoan_thanh"><Icon name="check" size={14} /></i> Đã gọi</li>
          <li><i className="pill pill-lo"><Icon name="cross" size={14} /></i> Lỡ</li>
          <li><i className="pill pill-hen_lai" /> Hẹn lại</li>
          <li><i className="pill pill-revisit" /> Tái khám</li>
          <li><i className="pill pill-today" /> Hôm nay</li>
          <li><i className="pill" /> Uống thuốc, không gọi</li>
        </ul>
      </figcaption>
    </figure>
  );
}

function Pill({ day, call, today }: { day: number; call?: Scheduled; today: number }) {
  const revisit = day === 90;
  const text = revisit ? "tái khám" : call ? `${STATUS_TEXT[call.status]}, ${clock(call.at)}, ${call.minutes} phút` : "uống thuốc, không gọi";
  const kind = revisit ? "pill-revisit" : call ? `pill-${call.status}${call.minutes >= 5 ? " pill-long" : ""}` : "";
  return (
    <li className={`pill ${kind}`} aria-current={day === today ? "date" : undefined} title={`Ngày ${day}: ${text}`}>
      <span>{day}</span>
      {call?.status === "hoan_thanh" && <Icon name="check" size={15} />}
      {call?.status === "lo" && <Icon name="cross" size={15} />}
      <span className="sr-only">{text}</span>
    </li>
  );
}
