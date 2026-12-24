import { useState } from "react";
import { send } from "../lib/api";

/** Hỏi lại một lần ngay trên nút, không dùng hộp thoại của trình duyệt. */
export function ResetDemo() {
  const [asking, setAsking] = useState(false);
  const [message, setMessage] = useState("");

  async function reset() {
    try {
      await send("/reset");
      window.location.hash = "#/goi-dien";
      window.location.reload();
    } catch (e) {
      setMessage((e as Error).message);
      setAsking(false);
    }
  }
  if (!asking)
    return (
      <span className="reset">
        <button onClick={() => setAsking(true)}>Đặt lại demo</button> {message}
      </span>
    );
  return (
    <span className="reset" role="group" aria-label="Xác nhận đặt lại demo">
      Xóa hết cuộc gọi thử và ghi âm?
      <button className="primary" onClick={() => void reset()}>
        Đặt lại
      </button>
      <button onClick={() => setAsking(false)}>Thôi</button>
    </span>
  );
}
