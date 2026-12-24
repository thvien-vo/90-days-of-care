import { useSyncExternalStore } from "react";
import { getToasts, subscribeToasts } from "../lib/toast";

/** Trang Cuộc gọi cần thấy mọi dòng chữ, nên ở đó thông báo có hàng riêng phía trên thay vì nổi lên trên lời thoại. */
export function Toasts({ inFlow }: { inFlow: boolean }) {
  const toasts = useSyncExternalStore(subscribeToasts, getToasts);
  return (
    <div className="toasts" data-in-flow={inFlow || undefined} role="status" aria-live="polite">
      {toasts.map((t) => (
        <p key={t.id} className="toast" data-bad={t.bad || undefined}>
          {t.text}
          {t.undo && <button onClick={t.undo}>Hoàn tác</button>}
        </p>
      ))}
    </div>
  );
}
