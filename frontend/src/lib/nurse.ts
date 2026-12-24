import { request, type Level } from "./api";

/** keepalive: rời trang giữa chừng thì trình duyệt vẫn gửi nốt. */
const save = (path: string, body: unknown) =>
  request(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), keepalive: true });

export interface Evidence {
  call_id: number;
  turn_no: number;
  start_ms: number;
  end_ms: number;
  clip: { from_ms: number; to_ms: number } | null;
}
export interface Reason {
  code: string;
  level: Level;
  text: string;
  quote: string | null;
  evidence: Evidence | null;
}
export interface Person {
  patient_id: number;
  name: string;
  age: number;
  condition: string;
}
export interface Waiting extends Person {
  level: Level;
  since: string;
  alert_ids: number[];
  reasons: Reason[];
  changed: { staff: string; detail: string; at: string } | null;
  in_call: boolean;
  /** Cảnh báo Đỏ và Nghi Đỏ chưa ai bấm nhận. */
  urgent_unseen: number[];
  seen: { by: string; at: string } | null;
}
export interface Queue {
  now: string;
  waiting: Waiting[];
  handled: (Person & { at: string; by: string; level: Level })[];
  stable: (Person & { at: string; level: Level; reasons: string[] })[];
}
export interface CallRecord {
  id: number;
  started_at: string;
  started_by: "ai" | "nguoi_benh";
  family_message: { recipient: string; text: string } | null;
  outcome: string | null;
  level: Level | null;
  reasons: { code: string; text: string }[];
  recording_allowed: number | null;
  turns: { turn_no: number; speaker: "ai" | "nguoi_benh"; text: string; evidence: Evidence }[];
}
export interface PatientDetail {
  id: number;
  name: string;
  age: number;
  condition: string;
  today_day: number;
  revisit_date: string;
  prescriptions: { drug: string; dose: string; days: number }[];
  schedule: { id: number; day: number; at: string; minutes: number; kind: string; status: string }[];
  calls: CallRecord[];
  memories: { id: number; call_id: number; text: string; sentiment: string; created_at: string }[];
  actions: { staff: string; kind: string; detail: string; level_from: Level | null; level_to: Level | null; at: string }[];
  open_alert_ids: number[];
}

export const nurseApi = {
  staff: () => request<string[]>("/staff"),
  queue: () => request<Queue>("/queue"),
  patient: (id: number) => request<PatientDetail>(`/patients/${id}`),
  called: (id: number, staff: string, alert_ids: number[], note: string) => save(`/patients/${id}/called`, { staff, alert_ids, note }),
  seen: (id: number, staff: string, alert_ids: number[]) => save(`/patients/${id}/seen`, { staff, alert_ids }),
  note: (id: number, staff: string, note: string) => save(`/patients/${id}/notes`, { staff, note }),
  level: (id: number, staff: string, alert_ids: number[], level: Level, reason: string) =>
    save(`/patients/${id}/level`, { staff, alert_ids, level, reason }),
  forget: (memoryId: number, staff: string) => request(`/memories/${memoryId}?staff=${encodeURIComponent(staff)}`, { method: "DELETE", keepalive: true }),
};
