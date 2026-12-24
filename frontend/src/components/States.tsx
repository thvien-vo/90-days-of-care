import type { ReactNode } from "react";

/** Khung xám trong lúc chờ dữ liệu. */
export function Skeleton({ rows = 3, kind = "post" }: { rows?: number; kind?: "post" | "row" | "page" }) {
  return (
    <div className={`skeleton skeleton-${kind}`} role="status">
      <span className="sr-only">Đang tải</span>
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} aria-hidden="true">
          <i />
          <p>
            <b />
            <b />
            {kind === "post" && <b />}
          </p>
        </div>
      ))}
    </div>
  );
}

export function Empty({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="empty">
      <h2>{title}</h2>
      {children}
    </div>
  );
}

export function Failed({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div className="empty" role="alert">
      <h2>Chưa tải được</h2>
      <p>{message}. Kiểm tra máy chủ rồi thử lại.</p>
      <button className="pri" onClick={onRetry}>
        Thử lại
      </button>
    </div>
  );
}
