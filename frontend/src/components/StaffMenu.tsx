import { useState } from "react";
import { send } from "../lib/api";
import { useCare } from "../lib/care";
import { splitStaff } from "../lib/people";
import { toastError } from "../lib/toast";
import { Link } from "./Link";
import { Menu } from "./Menu";

const SERVICE: Record<string, string> = { mock: "giả lập", browser: "Chrome", vnpt: "VNPT SmartVoice" };

/** Ai đang trực, và các việc của người trình bày. Bản demo chưa có đăng nhập. */
export function StaffMenu({ compact }: { compact?: boolean }) {
  const { info, staff, staffList, setStaff } = useCare();
  const { role, name } = splitStaff(staff);
  return (
    <Menu
      label={`Người trực: ${staff}. Mở tùy chọn`}
      className={compact ? "me me-compact" : "me"}
      button={
        <>
          <span className="av av-staff" aria-hidden="true">
            <b>{name.charAt(0)}</b>
          </span>
          {!compact && (
            <span className="me-name">
              <b>{name}</b>
              <small>{role} trực</small>
            </span>
          )}
        </>
      }
    >
      <p className="menu-title">Người trực</p>
      {staffList.map((s) => (
        <button key={s} data-close aria-pressed={s === staff} onClick={() => setStaff(s)}>
          {s}
        </button>
      ))}
      <hr />
      <Link to="/kiem-thu" data-close>
        Kiểm thử
      </Link>
      <ResetDemo />
      <hr />
      <p className="menu-note">
        Nghe: {SERVICE[info.stt.name] ?? info.stt.name}. Nói: {SERVICE[info.tts.name] ?? info.tts.name}. Hiểu lời kể: {info.llm.name === "mock" ? "giả lập bằng từ khóa" : info.llm.model}.
      </p>
    </Menu>
  );
}

function ResetDemo() {
  const [asking, setAsking] = useState(false);
  async function reset() {
    try {
      await send("/reset");
      window.location.assign("/");
    } catch (e) {
      toastError(e);
      setAsking(false);
    }
  }
  if (!asking) return <button onClick={() => setAsking(true)}>Đặt lại demo</button>;
  return (
    <div className="menu-ask" role="group" aria-label="Xác nhận đặt lại demo">
      <p>Xóa hết cuộc gọi thử và ghi âm?</p>
      <button className="danger" autoFocus onClick={() => void reset()}>
        Đặt lại
      </button>
      <button onClick={() => setAsking(false)}>Thôi</button>
    </div>
  );
}
