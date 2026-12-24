import { ago, fullTime } from "../lib/format";

/** "2 phút trước", rê chuột thấy giờ đầy đủ. Màn hình hẹp thì bỏ chữ "trước". */
export function Ago({ at, now }: { at: string; now: string }) {
  const text = ago(at, now);
  const short = text.replace(" trước", "");
  return (
    <time dateTime={at} title={fullTime(at)}>
      {short}
      {short !== text && <span className="wide"> trước</span>}
    </time>
  );
}
