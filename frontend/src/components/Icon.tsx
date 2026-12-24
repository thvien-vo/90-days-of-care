/** Biểu tượng nét dày, cùng kiểu với hình trong bộ slide. */
const PATHS = {
  phone: <path d="M8 5l4 6-3 4c2 4 4 6 8 8l4-3 6 4c0 4-3 6-6 6C12 29 3 20 3 11c0-3 2-6 5-6z" />,
  hangup: <path d="M8 5l4 6-3 4c2 4 4 6 8 8l4-3 6 4c0 4-3 6-6 6C12 29 3 20 3 11c0-3 2-6 5-6z" transform="rotate(135 16 16)" />,
  mic: <path d="M16 3a5 5 0 0 1 5 5v7a5 5 0 0 1-10 0V8a5 5 0 0 1 5-5zM6 15a10 10 0 0 0 20 0M16 25v4" />,
  micOff: <path d="M16 3a5 5 0 0 1 5 5v7a5 5 0 0 1-10 0V8a5 5 0 0 1 5-5zM6 15a10 10 0 0 0 20 0M16 25v4M4 4l24 24" />,
  play: <path d="M9 5l17 11L9 27z" fill="currentColor" />,
  stop: <path d="M8 8h16v16H8z" fill="currentColor" />,
  check: <path d="M5 17l8 8L27 8" />,
  cross: <path d="M7 7l18 18M25 7L7 25" />,
  alert: <path d="M16 4L2 28h28zM16 13v7M16 24v.5" />,
  dash: <path d="M7 16h18" />,
  send: <path d="M4 16h22M17 7l9 9-9 9" />,
  menu: <path d="M4 8h24M4 16h24M4 24h24" />,
  bell: <path d="M6 23h20c-2-2-3-4-3-10a7 7 0 0 0-14 0c0 6-1 8-3 10zM13 27a3 3 0 0 0 6 0" />,
} as const;
export type IconName = keyof typeof PATHS;

export function Icon({ name, size = 24 }: { name: IconName; size?: number }) {
  return (
    <svg className="icon" viewBox="0 0 32 32" width={size} height={size} aria-hidden="true" fill="none" stroke="currentColor" strokeWidth={4} strokeLinecap="round" strokeLinejoin="round">
      {PATHS[name]}
    </svg>
  );
}
