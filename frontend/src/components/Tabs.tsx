import { Link } from "./Link";

export function Tabs({ label, items, current }: { label: string; items: { to: string; text: string; count?: number }[]; current: string }) {
  return (
    <nav className="tabs" aria-label={label}>
      {items.map((t) => (
        <Link key={t.to} to={t.to} aria-current={t.to === current ? "page" : undefined}>
          {t.text}
          {t.count !== undefined && <b> {t.count}</b>}
        </Link>
      ))}
    </nav>
  );
}
