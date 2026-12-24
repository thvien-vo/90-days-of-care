import { useEffect, type CSSProperties } from "react";
import { Icon, type IconName } from "./components/Icon";
import { Link } from "./components/Link";
import { StaffMenu } from "./components/StaffMenu";
import { Empty, Failed, Skeleton } from "./components/States";
import { Toasts } from "./components/Toasts";
import { CareProvider, useCare } from "./lib/care";
import type { Info } from "./lib/api";
import { useRoute } from "./lib/route";
import { DieuDuong } from "./pages/DieuDuong";
import { GoiDien } from "./pages/GoiDien";
import { HoSo } from "./pages/HoSo";
import { KiemThu } from "./pages/KiemThu";
import { NhapDon } from "./pages/NhapDon";
import { Radar } from "./pages/Radar";
import { TimKiem } from "./pages/TimKiem";
import { TuaNhanh } from "./pages/TuaNhanh";

const NAV: { to: string; label: string; icon: IconName; color: string }[] = [
  { to: "/", label: "Cần gọi", icon: "home", color: "#E1306C" },
  { to: "/cuoc-goi", label: "Cuộc gọi", icon: "phone", color: "#0A8F4A" },
  { to: "/don-thuoc", label: "Đơn thuốc", icon: "file", color: "#D9560B" },
  { to: "/lich-90-ngay", label: "Lịch 90 ngày", icon: "calendar", color: "#8B2FF0" },
  { to: "/tin-hieu-thuoc", label: "Tín hiệu thuốc", icon: "pulse", color: "#3355FF" },
  { to: "/kiem-thu", label: "Kiểm thử", icon: "check", color: "#0E7490" },
];

export function App() {
  return (
    <>
      <CareProvider>
        {({ ready, error, retry }) =>
          ready ? (
            <Shell error={error} retry={retry} />
          ) : (
            <div className="app">
              <nav className="side" aria-label="Trang">
                <span className="logo">90 Days of Care</span>
              </nav>
              <main className="main">
                <div className="feed">{error ? <Failed message={error} onRetry={retry} /> : <Skeleton rows={4} />}</div>
              </main>
            </div>
          )
        }
      </CareProvider>
      <Toasts />
    </>
  );
}

function Shell({ error, retry }: { error: string; retry: () => void }) {
  const { info, queue, radar } = useCare();
  const [page = "", ...rest] = useRoute();
  const { nav, title, content } = pick(page, rest, info);
  useEffect(() => {
    document.title = `${title} | 90 Days of Care`;
  }, [title]);
  const badge: Record<string, number> = {
    "/": queue.waiting.length,
    "/tin-hieu-thuoc": radar?.rows.filter((r) => r.signal && r.review?.status !== "da_kiem_tra").length ?? 0,
  };
  return (
    <div className="app" data-page={nav}>
      <nav className="side" aria-label="Trang">
        <Link to="/" className="logo" aria-label="90 Days of Care, về trang đầu">
          90<span> Days of Care</span>
        </Link>
        {NAV.map((n) => (
          <Link key={n.to} to={n.to} className="nav" title={n.label} aria-current={nav === n.to ? "page" : undefined} style={{ "--mau": n.color } as CSSProperties}>
            <Icon name={n.icon} />
            <span>{n.label}</span>
            {badge[n.to] > 0 && <i>{badge[n.to]}</i>}
          </Link>
        ))}
        <p className="ft">Dữ liệu giả lập. Quy tắc y tế chưa được bác sĩ duyệt.</p>
        <StaffMenu />
      </nav>
      <main className="main">
        <p className="sim">Dữ liệu giả lập. Quy tắc y tế chưa được bác sĩ duyệt.</p>
        {error && (
          <p className="offline" role="alert">
            {error}. Số liệu có thể đã cũ. <button onClick={retry}>Thử lại</button>
          </p>
        )}
        {content}
      </main>
    </div>
  );
}

function pick(page: string, rest: string[], info: Info) {
  const id = Number(rest[0]) || null;
  switch (page) {
    case "":
    case "dang-on":
    case "da-goi":
      return { nav: "/", title: "Cần gọi", content: <DieuDuong tab={page} /> };
    case "tim":
      return { nav: "", title: "Tìm người bệnh", content: <TimKiem /> };
    case "nguoi-benh":
      return { nav: "/lich-90-ngay", title: "Hồ sơ", content: <HoSo key={id} id={id ?? 0} tab={rest[1]} /> };
    case "cuoc-goi":
      return { nav: "/cuoc-goi", title: "Cuộc gọi", content: <GoiDien patientId={id} /> };
    case "don-thuoc":
      return { nav: "/don-thuoc", title: "Đơn thuốc", content: <NhapDon isMock={info.ocr.name === "mock"} /> };
    case "lich-90-ngay":
      return { nav: "/lich-90-ngay", title: "Lịch 90 ngày", content: <TuaNhanh /> };
    case "tin-hieu-thuoc":
      return { nav: "/tin-hieu-thuoc", title: "Tín hiệu thuốc", content: <Radar drug={rest[0]} symptom={rest[1]} /> };
    case "kiem-thu":
      return { nav: "/kiem-thu", title: "Kiểm thử", content: <KiemThu /> };
    default:
      return {
        nav: "",
        title: "Không có trang này",
        content: (
          <Empty title="Không có trang này">
            <p>Địa chỉ có thể đã đổi.</p>
            <Link className="btn pri" to="/">
              Về trang Cần gọi
            </Link>
          </Empty>
        ),
      };
  }
}
