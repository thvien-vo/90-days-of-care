import { useEffect, useState } from "react";
import { Icon } from "./components/Icon";
import { ResetDemo } from "./components/ResetDemo";
import { request, type Info } from "./lib/api";
import { useRoute } from "./lib/useRoute";
import { DieuDuong } from "./pages/DieuDuong";
import { GoiDien } from "./pages/GoiDien";
import { KiemThu } from "./pages/KiemThu";
import { NhapDon } from "./pages/NhapDon";
import { Radar } from "./pages/Radar";
import { TuaNhanh } from "./pages/TuaNhanh";

const PAGES = [
  { id: "goi-dien", label: "Gọi điện" },
  { id: "dieu-duong", label: "Điều dưỡng" },
  { id: "nhap-don", label: "Nhập đơn" },
  { id: "tua-nhanh", label: "Tua 90 ngày" },
  { id: "radar", label: "Radar" },
  { id: "kiem-thu", label: "Kiểm thử" },
];

export function App() {
  const { page, params } = useRoute();
  const [info, setInfo] = useState<Info | null>(null);
  const [error, setError] = useState("");
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    request<Info>("/info").then(setInfo, (e: Error) => setError(e.message));
  }, []);

  return (
    <>
      <header className="top">
        <a className="brand" href="#/goi-dien">
          90 Days of Care
        </a>
        <nav id="trang" aria-label="Trang" data-open={menuOpen} onClick={() => setMenuOpen(false)}>
          <ul>
            {PAGES.map((p) => (
              <li key={p.id}>
                <a href={`#/${p.id}`} aria-current={page === p.id ? "page" : undefined}>
                  {p.label}
                </a>
              </li>
            ))}
          </ul>
        </nav>
        <strong className="simulated">Dữ liệu giả lập</strong>
        <button className="menu-button" aria-expanded={menuOpen} aria-controls="trang" aria-label="Chọn trang" onClick={() => setMenuOpen(!menuOpen)}>
          <Icon name="menu" /> <span>Trang</span>
        </button>
      </header>
      <main>
        {error && (
          <p className="notice notice-red" role="alert">
            {error}. Hãy kiểm tra máy chủ rồi tải lại trang.
          </p>
        )}
        {info && page === "goi-dien" && <GoiDien key={params.get("bn")} info={info} patientId={Number(params.get("bn")) || null} />}
        {info && page === "dieu-duong" && <DieuDuong patientId={Number(params.get("bn")) || null} />}
        {info && page === "nhap-don" && <NhapDon isMock={info.ocr.name === "mock"} />}
        {info && page === "tua-nhanh" && <TuaNhanh />}
        {info && page === "kiem-thu" && <KiemThu />}
        {info && page === "radar" && <Radar />}
      </main>
      {info && (
        <footer>
          <ResetDemo />
          <span>
            Quy tắc y tế: <strong>{info.rules_status}</strong>
          </span>
          <span>
            Nghe: {serviceName(info.stt.name)}. Nói: {serviceName(info.tts.name)}. Hiểu lời kể: {info.llm.name === "mock" ? "giả lập bằng từ khóa" : info.llm.model}
          </span>
        </footer>
      )}
    </>
  );
}

function serviceName(name: string) {
  return { mock: "giả lập", browser: "Chrome", vnpt: "VNPT SmartVoice" }[name] ?? name;
}
