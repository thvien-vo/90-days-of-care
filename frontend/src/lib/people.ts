import type { Level } from "./api";
import { capital, LEVELS } from "./format";

/** Sáu dải màu trong bộ thiết kế. Chữ trắng ở giữa đều đạt tương phản 4,5:1. */
const COLORS = [
  "linear-gradient(135deg,#3B5BFF,#8B2FF0)",
  "linear-gradient(135deg,#F0502A,#C2185B)",
  "linear-gradient(135deg,#E1306C,#C13C1B)",
  "linear-gradient(135deg,#0E7490,#3B5BFF)",
  "linear-gradient(135deg,#8B2FF0,#D6246E)",
  "linear-gradient(135deg,#0A8F6A,#0E7490)",
];

/** Mỗi người giữ một màu theo mã, tải lại trang không đổi. */
export const avatarColor = (id: number) => COLORS[(((id - 1) % COLORS.length) + COLORS.length) % COLORS.length];

/** "bà Hoa" thành "H". */
export const initial = (name: string) => name.replace(/^(bà|ông)\s+/i, "").charAt(0).toUpperCase();

/** Bỏ dấu để gõ "hoa" hay "tu" cũng tìm ra. */
export const plain = (s: string) => s.normalize("NFD").replace(/\p{M}/gu, "").replace(/đ/gi, "d").toLowerCase().trim();

export function findPeople<T extends { name: string; condition: string }>(people: T[], query: string): T[] {
  const words = plain(query).split(/\s+/).filter(Boolean);
  return people.filter((p) => {
    const text = plain(`${p.name} ${p.condition}`);
    return words.every((w) => text.split(/\s+/).some((part) => part.startsWith(w)));
  });
}

const AI_NOT_CALLED = LEVELS.length - 1; // Ngay sau các mức cần gọi lại.
/** Hàng ảnh đại diện: ai cần gọi gấp đứng trước, rồi người AI chưa gọi, cuối cùng là người đã xong. */
export function sortStories<T extends { id: number; today_call: unknown }>(patients: T[], waiting: { patient_id: number; level: Level }[]): (T & { open: boolean })[] {
  const place = new Map(waiting.map((w) => [w.patient_id, w.level === "xanh" ? AI_NOT_CALLED : LEVELS.indexOf(w.level)]));
  const rank = (p: T) => place.get(p.id) ?? (p.today_call ? AI_NOT_CALLED : AI_NOT_CALLED + 1);
  return patients.map((p) => ({ ...p, open: rank(p) <= AI_NOT_CALLED })).sort((a, b) => rank(a) - rank(b));
}

/** "Điều dưỡng Lan" thành chức danh và tên. */
export function splitStaff(staff: string): { role: string; name: string } {
  const at = staff.lastIndexOf(" ");
  return { role: capital(staff.slice(0, Math.max(at, 0))), name: staff.slice(at + 1) };
}
