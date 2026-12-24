import { useSyncExternalStore } from "react";

function subscribe(listener: () => void) {
  window.addEventListener("hashchange", listener);
  return () => window.removeEventListener("hashchange", listener);
}

/** Địa chỉ dạng #/goi-dien?bn=1, nên tải lại trang vẫn đúng chỗ. */
export function useRoute(): { page: string; params: URLSearchParams } {
  const hash = useSyncExternalStore(subscribe, () => window.location.hash);
  const [page, query] = hash.replace(/^#\/?/, "").split("?");
  return { page: page || "goi-dien", params: new URLSearchParams(query) };
}
