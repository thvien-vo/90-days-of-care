import { useEffect, useState } from "react";
import { hasVietnameseVoice } from "../lib/voice";

/** Máy không có giọng tiếng Việt thì AI không phát ra tiếng. Phải nói rõ và chỉ cách cài, không im lặng. */
export function VoiceHelp() {
  const [ok, setOk] = useState<boolean | null>(null);
  const [checked, setChecked] = useState(false);
  const check = () => hasVietnameseVoice().then(setOk);
  useEffect(() => void check(), []);

  if (ok !== false) return checked && ok ? <p className="notice notice-ok" role="status">Đã có giọng đọc tiếng Việt.</p> : null;
  return (
    <div className="notice voice-help" role="alert">
      <strong>Máy này chưa có giọng đọc tiếng Việt, nên AI chỉ hiện chữ, không phát ra tiếng.</strong>
      <details>
        <summary>Cách cài trên Windows</summary>
        <ol>
          <li>Mở Settings, chọn Time &amp; language, rồi Speech.</li>
          <li>Ở mục Manage voices, bấm Add voices.</li>
          <li>Tìm Vietnamese, chọn, bấm Add và chờ cài xong.</li>
          <li>Đóng hết cửa sổ Chrome rồi mở lại trang này.</li>
        </ol>
      </details>
      <button
        onClick={() => {
          setChecked(true);
          void check();
        }}
      >
        Kiểm tra lại
      </button>
      {checked && <span role="status">Vẫn chưa thấy giọng tiếng Việt.</span>}
    </div>
  );
}
