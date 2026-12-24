export type ReviewStatus = "chua_kiem_tra" | "dang_kiem_tra" | "da_kiem_tra";

export interface Row {
  drug: string;
  symptom: string;
  a: number;
  b: number;
  c: number;
  d: number;
  prr: number | null;
  chi2: number | null;
  signal: boolean;
  enough_data: boolean;
  checks: { cases: boolean; prr: boolean; chi2: boolean };
  from_calls: number;
  review: { status: ReviewStatus; note: string; staff: string; at: string; cases: number } | null;
}
export interface RadarData {
  people: number;
  thresholds: { cases: number; prr: number; chi2: number };
  disclaimer: string;
  rows: Row[];
}

export const NOT_ENOUGH = "Chưa đủ dữ liệu";
export const whole = (v: number) => v.toLocaleString("vi-VN");
export const decimal = (v: number | null, digits: number) =>
  v === null ? NOT_ENOUGH : v.toLocaleString("vi-VN", { minimumFractionDigits: digits, maximumFractionDigits: digits });
/** Gấp mấy lần: số tròn thì không ghi phần lẻ. */
export const times = (prr: number) => decimal(prr, prr % 1 ? 1 : 0);
