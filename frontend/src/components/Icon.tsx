/** Biểu tượng nét mảnh, tự vẽ, cùng một bộ. */
const PATHS = {
  home: <path d="M3 11l9-8 9 8v9a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1z" />,
  phone: <path d="M5 3h4l2 5-2.500 1.500a11 11 0 0 0 6 6L16 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 5a2 2 0 0 1 2-2z" />,
  hangup: <path d="M3 14c5-5 13-5 18 0l-2.500 3-4-2v-3a12 12 0 0 0-5 0v3l-4 2z" fill="currentColor" />,
  file: <path d="M6 2h8l5 5v14a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V3a1 1 0 0 1 1-1zM14 2v6h5M8.500 13h7M8.500 17h5" />,
  calendar: <path d="M5 5h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2zM3 10h18M8 3v4M16 3v4" />,
  pulse: <path d="M2 12h5l3-8 4 16 3-8h5" />,
  check: <path d="M4 12.500l5 5L20 6.500" />,
  cross: <path d="M6 6l12 12M18 6L6 18" />,
  pen: <path d="M4 20l1-5L16 4l4 4L9 19z" />,
  swap: <path d="M4 8h14l-4-4M20 16H6l4 4" />,
  more: <path d="M5 12h.01M12 12h.01M19 12h.01" strokeWidth={4} />,
  search: <path d="M18 11a7 7 0 1 1-14 0 7 7 0 0 1 14 0zM21 21l-5-5" />,
  play: <path d="M7 4l13 8-13 8z" fill="currentColor" />,
  pause: <path d="M8 5v14M16 5v14" strokeWidth={4} />,
  mic: <path d="M12 2a3 3 0 0 1 3 3v6a3 3 0 0 1-6 0V5a3 3 0 0 1 3-3zM5 11a7 7 0 0 0 14 0M12 18v4" />,
  micOff: <path d="M12 2a3 3 0 0 1 3 3v6a3 3 0 0 1-6 0V5a3 3 0 0 1 3-3zM5 11a7 7 0 0 0 14 0M12 18v4M3 3l18 18" />,
  send: <path d="M21 3L10 14M21 3l-7 18-4-7-7-4z" />,
  back: <path d="M15 4l-8 8 8 8" />,
  bell: <path d="M5 17h14c-1.500-1.500-2-3-2-7a5 5 0 0 0-10 0c0 4-.5 5.500-2 7zM10 20.500a2.200 2.200 0 0 0 4 0" />,
  alert: <path d="M12 3L2 21h20zM12 10v5M12 18v.01" />,
  image: <path d="M5 4h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2zM3 17l5-5 4 4 3-3 6 5M15.500 9h.01" />,
} as const;
export type IconName = keyof typeof PATHS;

export function Icon({ name, size = 24 }: { name: IconName; size?: number }) {
  return (
    <svg viewBox="0 0 24 24" width={size} height={size} aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="var(--net, 1.9)" strokeLinecap="round" strokeLinejoin="round">
      {PATHS[name]}
    </svg>
  );
}
