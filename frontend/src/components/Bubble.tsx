import type { ReactNode } from "react";

/** Bong bóng truyện tranh. Lời người bệnh luôn nền kem, lời AI nền trắng. */
export function Bubble({ from, children, live }: { from: "ai" | "nguoi_benh"; children: ReactNode; live?: boolean }) {
  return (
    <div className={`bubble bubble-${from}`} data-live={live || undefined}>
      <svg className="tail" viewBox="0 0 34 30" aria-hidden="true">
        <path d="M34 3L3 22L34 26" />
      </svg>
      {children}
    </div>
  );
}
