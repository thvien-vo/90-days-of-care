export type Level = "xanh" | "vang" | "nghi_do" | "do";

export interface Info {
  simulated: boolean;
  rules_status: string;
  /** in_browser: Chrome làm. on_server: máy chủ làm. Cả hai đều không thì chỉ có chữ. */
  stt: { name: string; in_browser: boolean; on_server: boolean };
  tts: { name: string; in_browser: boolean; on_server: boolean };
  llm: { name: string; model: string };
  ocr: { name: string };
}

export interface PatientSummary {
  id: number;
  name: string;
  age: number;
  condition: string;
  today_call: { at: string; minutes: number; day: number } | null;
}

export interface Turn {
  turn_no: number;
  speaker: "ai" | "nguoi_benh";
  text: string;
  start_ms: number;
  end_ms: number;
  has_audio: boolean;
}

export interface Call {
  id: number;
  patient_id: number;
  patient_name: string;
  finished: boolean;
  outcome: string | null;
  recording_allowed: boolean | null;
  elapsed_ms: number;
  turn_no: number;
  emergency: boolean;
  /** Mô hình AI hỏng hoặc quá chậm giữa cuộc, phần còn lại chỉ dùng từ khóa. */
  keywords_only: boolean;
  unwell: boolean;
  family_message: { recipient: string; text: string } | null;
  turns: Turn[];
}

export interface Span {
  start_ms: number;
  end_ms: number;
}

export interface TurnInput {
  text: string;
  expected_turn: number;
  source: "chu" | "giong_noi";
  timing: Span;
  ai_timing: Span | null;
}

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
  }
}

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, init);
  } catch {
    throw new ApiError(0, "Mất kết nối với máy chủ");
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const detail = typeof body?.detail === "string" ? body.detail : `Máy chủ báo lỗi ${response.status}`;
    throw new ApiError(response.status, detail);
  }
  return response.json() as Promise<T>;
}

export function send<T>(path: string, body: unknown = {}, method = "POST"): Promise<T> {
  return request<T>(path, { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
}

export const speechUrl = (callId: number, turnNo: number) => `/api/calls/${callId}/speech/${turnNo}`;
export const audioUrl = (callId: number, turnNo: number) => `/api/calls/${callId}/audio/${turnNo}`;

export const callApi = {
  active: (patientId: number) => request<Call | null>(`/patients/${patientId}/active-call`),
  get: (id: number) => request<Call>(`/calls/${id}`),
  answer: (patientId: number) => send<Call>(`/patients/${patientId}/call`),
  callAi: (patientId: number) => send<Call>(`/patients/${patientId}/call?by_patient=true`),
  decline: (patientId: number) => send<{ alert_created: boolean }>(`/patients/${patientId}/decline`),
  turn: (id: number, input: TurnInput) => send<Call>(`/calls/${id}/turns`, input),
  end: (id: number) => send<Call>(`/calls/${id}/end`),
  /** Nghe ở máy chủ. Tiếng chỉ dùng để đổi thành chữ, không lưu. */
  transcribe: (id: number, wav: Blob) => request<{ text: string }>(`/calls/${id}/transcribe`, { method: "POST", headers: { "Content-Type": "audio/wav" }, body: wav }),
  uploadAudio: (id: number, turnNo: number, clipStartMs: number, wav: Blob) =>
    request(`/calls/${id}/audio/${turnNo}?clip_start_ms=${Math.round(clipStartMs)}`, {
      method: "PUT",
      headers: { "Content-Type": "audio/wav" },
      body: wav,
    }),
};
export type CallApi = typeof callApi;
