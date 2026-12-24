import { useEffect, useRef, useState, type ReactNode } from "react";

/** Bảng chọn nhỏ. Bấm ra ngoài hoặc phím Esc thì đóng. Bấm một mục có data-close cũng đóng. */
export function Menu({ label, button, className = "", children }: { label: string; button: ReactNode; className?: string; children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const root = useRef<HTMLDivElement>(null);
  const opener = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (!open) return;
    const outside = (e: Event) => !root.current?.contains(e.target as Node) && setOpen(false);
    const escape = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      setOpen(false);
      opener.current?.focus();
    };
    document.addEventListener("pointerdown", outside);
    document.addEventListener("focusin", outside);
    document.addEventListener("keydown", escape);
    return () => {
      document.removeEventListener("pointerdown", outside);
      document.removeEventListener("focusin", outside);
      document.removeEventListener("keydown", escape);
    };
  }, [open]);
  return (
    <div className={`menu ${className}`} ref={root}>
      <button ref={opener} className="menu-open" aria-label={label} aria-expanded={open} onClick={() => setOpen(!open)}>
        {button}
      </button>
      {open && (
        <div className="menu-box" onClick={(e) => (e.target as Element).closest("[data-close]") && setOpen(false)}>
          {children}
        </div>
      )}
    </div>
  );
}
