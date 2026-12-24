import "@fontsource/be-vietnam-pro/500.css";
import "@fontsource/be-vietnam-pro/700.css";
import "@fontsource/be-vietnam-pro/800.css";
import { createRoot } from "react-dom/client";
import { App } from "./App";
import "./styles/base.css";
import "./styles/goi-dien.css";
import "./styles/dieu-duong.css";
import "./styles/vi-thuoc.css";
import "./styles/bang-so.css";
import "./styles/nhap-don.css";
import "./styles/tua-nhanh.css";

createRoot(document.getElementById("root")!).render(<App />);
