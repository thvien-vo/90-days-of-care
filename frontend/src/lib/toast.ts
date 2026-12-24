/** Thông báo nhỏ ở cuối màn hình, và việc còn hoàn tác được. */

export interface Toast {
  id: number;
  text: string;
  bad?: boolean;
  undo?: () => void;
}
interface Waiting {
  id: number;
  timer: ReturnType<typeof setTimeout>;
  commit: () => void;
}

export const UNDO_MS = 7000;
const SHOW_MS = 5000;
let toasts: Toast[] = [];
let waiting: Waiting[] = [];
let lastId = 0;
const listeners = new Set<() => void>();

function set(next: Toast[]) {
  toasts = next;
  listeners.forEach((l) => l());
}

export const getToasts = () => toasts;
export function subscribeToasts(listener: () => void) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}
export const dismiss = (id: number) => set(toasts.filter((t) => t.id !== id));

function show(toast: Omit<Toast, "id">, ms: number): number {
  const id = ++lastId;
  set([...toasts.slice(-2), { ...toast, id }]);
  setTimeout(() => dismiss(id), ms);
  return id;
}

export function toast(text: string, undo?: () => void) {
  const id: number = show({ text, undo: undo && (() => (dismiss(id), undo())) }, undo ? UNDO_MS : SHOW_MS);
}
export const toastError = (error: unknown) => void show({ text: error instanceof Error ? error.message : "Có lỗi", bad: true }, UNDO_MS);

/** Chờ vài giây rồi mới gửi lên máy chủ, để bấm Hoàn tác thì coi như chưa làm. Rời trang thì gửi ngay. */
export function later(text: string, commit: () => void, undo: () => void) {
  const done = () => {
    const mine = waiting.find((w) => w.id === id);
    if (!mine) return false;
    clearTimeout(mine.timer);
    waiting = waiting.filter((w) => w !== mine);
    return true;
  };
  const id: number = show({ text, undo: () => (dismiss(id), done() && undo()) }, UNDO_MS);
  waiting.push({ id, timer: setTimeout(() => done() && commit(), UNDO_MS), commit });
}

/** Gửi hết việc đang chờ. */
export function flush() {
  const all = waiting;
  waiting = [];
  for (const w of all) {
    clearTimeout(w.timer);
    w.commit();
  }
}
if (typeof window !== "undefined") window.addEventListener("pagehide", flush);
