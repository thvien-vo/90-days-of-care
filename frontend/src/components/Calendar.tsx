import type { CSSProperties } from "react";
import { clock } from "../lib/format";
import type { PatientDetail } from "../lib/nurse";

type Scheduled = PatientDetail["schedule"][number];

const STATUS: Record<string, { text: string; look: string }> = {
  hoan_thanh: { text: "đã gọi", look: "ok" },
  lo: { text: "lỡ", look: "mi" },
  hen_lai: { text: "hẹn lại", look: "re" },
  cho_goi: { text: "sắp gọi", look: "up" },
  dang_goi: { text: "đang gọi", look: "up" },
};
const DAYS = Array.from({ length: 90 }, (_, i) => i + 1);

/** Lịch 90 ngày, mỗi ngày một ô. */
export function Calendar({ schedule, today }: { schedule: Scheduled[]; today: number }) {
  const byDay = new Map(schedule.map((s) => [s.day, s])); // Cùng ngày thì cuộc sau thay cuộc hẹn lại.
  const moved = [...byDay.values()].some((s) => s.status === "hen_lai");
  return (
    <>
      <ol className="grid" aria-label="Lịch 90 ngày">
        {DAYS.map((day) => {
          const call = byDay.get(day);
          const status = call && STATUS[call.status];
          const text = day === 90 ? "tái khám" : call ? `${status!.text}, ${clock(call.at)}, ${call.minutes} phút` : "uống thuốc, không gọi";
          return (
            <li key={day} className={day === 90 ? "fin" : (status?.look ?? "")} aria-current={day === today ? "date" : undefined} title={`Ngày ${day}: ${text}`} style={{ "--x": (day - 1) % 15 } as CSSProperties}>
              {day}
              <span className="sr-only">: {text}</span>
            </li>
          );
        })}
      </ol>
      <ul className="lg" aria-label="Chú thích">
        <li>
          <i className="ok" />
          Đã gọi
        </li>
        <li>
          <i className="mi" />
          Lỡ
        </li>
        {moved && (
          <li>
            <i className="re" />
            Hẹn lại
          </li>
        )}
        <li>
          <i className="now" />
          Hôm nay
        </li>
        <li>
          <i className="up" />
          Sắp gọi
        </li>
        <li>
          <i className="fin" />
          Tái khám
        </li>
      </ul>
    </>
  );
}
