import { capital } from "./format";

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

/** "Điều dưỡng Lan" thành chức danh và tên. */
export function splitStaff(staff: string): { role: string; name: string } {
  const at = staff.lastIndexOf(" ");
  return { role: capital(staff.slice(0, Math.max(at, 0))), name: staff.slice(at + 1) };
}
