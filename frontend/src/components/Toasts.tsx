import { useSyncExternalStore } from "react";
import { getToasts, subscribeToasts } from "../lib/toast";

export function Toasts() {
  const toasts = useSyncExternalStore(subscribeToasts, getToasts);
  return (
    <div className="toasts" role="status" aria-live="polite">
      {toasts.map((t) => (
        <p key={t.id} className="toast" data-bad={t.bad || undefined}>
          {t.text}
          {t.undo && <button onClick={t.undo}>Hoàn tác</button>}
        </p>
      ))}
    </div>
  );
}
