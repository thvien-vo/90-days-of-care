import { useSyncExternalStore } from "react";

const CHANGED = "doi-trang";

function subscribe(listener: () => void) {
  window.addEventListener("popstate", listener);
  window.addEventListener(CHANGED, listener);
  return () => {
    window.removeEventListener("popstate", listener);
    window.removeEventListener(CHANGED, listener);
  };
}

/** Chuyển trang trong web, có lưu vào lịch sử nên nút quay lại của trình duyệt chạy đúng. */
export function go(path: string, replace = false) {
  if (path === window.location.pathname) return;
  window.history[replace ? "replaceState" : "pushState"](null, "", path);
  window.dispatchEvent(new Event(CHANGED));
  if (!replace) window.scrollTo(0, 0);
}

/** "/nguoi-benh/1/cuoc-goi" thành ["nguoi-benh", "1", "cuoc-goi"]. */
export function parsePath(path: string): string[] {
  try {
    return path.split("/").filter(Boolean).map(decodeURIComponent);
  } catch {
    return ["khong-co-trang-nay"];
  }
}

export const makePath = (...parts: (string | number)[]) => `/${parts.map(encodeURIComponent).join("/")}`;

export function useRoute(): string[] {
  return parsePath(useSyncExternalStore(subscribe, () => window.location.pathname));
}
