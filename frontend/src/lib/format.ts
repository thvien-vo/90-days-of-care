import type { Level } from "./api";

export const LEVEL_TEXT: Record<Level, string> = { do: "Đỏ", nghi_do: "Nghi Đỏ", vang: "Vàng", xanh: "Xanh" };

/** Từ gấp nhất tới ổn nhất. */
export const LEVELS: Level[] = ["do", "nghi_do", "vang", "xanh"];
export const urgent = (level: Level) => level === "do" || level === "nghi_do";

export const capital = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);
export const clock = (iso: string) => iso.slice(11, 16);
export const dayMonth = (iso: string) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}`;
export const dateTime = (iso: string) => `${clock(iso)} ngày ${dayMonth(iso)}`;

/** Mốc trong cuộc gọi, ví dụ 65000 thành 1:05. */
export function callTime(ms: number): string {
  const s = Math.floor(ms / 1000);
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

export const OUTCOME_TEXT: Record<string, string> = {
  hoan_thanh: "Gọi xong",
  hen_lai: "Bận, hẹn lại",
  khan_cap: "Khẩn cấp",
  nghi_khan_cap: "Nghi khẩn cấp",
  chuyen_nguoi_that: "Chuyển người thật",
  ngat_giua_chung: "Ngắt giữa chừng",
  khong_noi_chuyen: "Không nói gì",
};

/** Kiểu "2 phút trước". */
export function ago(since: string, now: string): string {
  const minutes = Math.max(0, Math.floor((Date.parse(now) - Date.parse(since)) / 60000));
  if (minutes < 1) return "vừa xong";
  if (minutes < 60) return `${minutes} phút trước`;
  if (minutes < 24 * 60) return `${Math.floor(minutes / 60)} giờ trước`;
  return `${Math.floor(minutes / (24 * 60))} ngày trước`;
}
export const fullTime = (iso: string) => `${iso.slice(11, 19)} ngày ${dayMonth(iso)}/${iso.slice(0, 4)}`;
/** Hôm nay thì ghi giờ, ngày khác thì ghi ngày. */
export const shortTime = (iso: string, now: string) => (iso.slice(0, 10) === now.slice(0, 10) ? clock(iso) : dayMonth(iso));
