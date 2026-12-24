import { useEffect, type RefObject } from "react";

/** Có thêm lời, hoặc khung thấp đi vì thông báo hiện ra, thì vẫn thấy câu mới nhất. */
export function useStickToEnd(box: RefObject<HTMLElement | null>, deps: unknown[]) {
  useEffect(() => {
    const el = box.current;
    if (!el) return;
    const toEnd = () => el.scrollTo({ top: el.scrollHeight });
    toEnd();
    const watcher = new ResizeObserver(toEnd);
    watcher.observe(el);
    return () => watcher.disconnect();
  }, deps);
}
