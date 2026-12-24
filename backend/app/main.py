"""Khởi động máy chủ: python -m uvicorn app.main:app"""

import threading
from contextlib import asynccontextmanager
from datetime import date
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app import db
from app.adapters.factory import build_adapters
from app.api import calls, demo, intake, nurse, radar, rehearsal, sim, wer
from app.config import REPO_ROOT, get_settings
from app.seed import seed
from app.triage.lexicon import RULES_STATUS

LOCAL_NAMES = ("127.0.0.1", "localhost", "testserver")
WARM_EVERY = 240  # giây
DIST = REPO_ROOT / "frontend" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    app.state.settings = settings
    app.state.adapters = build_adapters(settings)
    db.set_aside_old(settings.db_path)
    conn = db.connect(settings.db_path)
    try:
        db.create_tables(conn)
        if conn.execute("SELECT COUNT(*) FROM patients").fetchone()[0] == 0:
            seed(conn, date.today())
    finally:
        conn.close()
    stop = threading.Event()
    llm = app.state.adapters.llm
    if getattr(llm, "on_this_machine", False):
        threading.Thread(target=_keep_warm, args=(llm, stop), daemon=True).start()
    yield
    stop.set()


def _keep_warm(llm, stop: threading.Event) -> None:
    llm.warm()
    while not stop.wait(WARM_EVERY):
        llm.warm()


app = FastAPI(title="90 Days of Care (dữ liệu giả lập)", lifespan=lifespan)


@app.middleware("http")
async def only_this_machine(request: Request, call_next):
    """Chưa có đăng nhập, nên chỉ nhận yêu cầu từ trang mở trên chính máy này.

    Không có bước này thì một trang web lạ mở trong cùng trình duyệt có thể gửi lệnh, hoặc đọc dữ liệu bằng cách trỏ tên miền về 127.0.0.1.
    """
    origin = request.headers.get("origin")
    if request.url.hostname not in LOCAL_NAMES or (origin and urlsplit(origin).hostname not in LOCAL_NAMES):
        return JSONResponse({"detail": "Chỉ mở được từ trang trên máy này"}, 403)
    return await call_next(request)


app.include_router(calls.router)
app.include_router(nurse.router)
app.include_router(radar.router)
app.include_router(sim.router)
app.include_router(wer.router)
app.include_router(intake.router)
app.include_router(rehearsal.router)
app.include_router(demo.router)


@app.get("/api/info")
def info():
    a = app.state.adapters
    return {
        "simulated": True,
        "rules_status": RULES_STATUS,
        "stt": {"name": a.stt.name, "in_browser": a.stt.runs_in_browser, "on_server": _on_server(a.stt)},
        "tts": {"name": a.tts.name, "in_browser": a.tts.runs_in_browser, "on_server": _on_server(a.tts)},
        "llm": {"name": a.llm.name, "model": a.llm.model},
        "ocr": {"name": a.ocr.name},
    }


def _on_server(service) -> bool:
    return service.name != "mock" and not service.runs_in_browser


@app.get("/api/{path:path}", include_in_schema=False)
def unknown_api(path: str):
    raise HTTPException(404, "Không có địa chỉ này")


for folder in ("assets", "hinh"):
    if (DIST / folder).is_dir():
        app.mount(f"/{folder}", StaticFiles(directory=DIST / folder), name=folder)


@app.get("/{path:path}", include_in_schema=False)
def index(path: str):
    """Mỗi trang có địa chỉ riêng, trình duyệt tự chọn trang. Vì vậy địa chỉ nào cũng trả về cùng một tệp."""
    if not (DIST / "index.html").exists():
        raise HTTPException(404, "Chưa build giao diện. Chạy: npm run build trong thư mục frontend")
    return FileResponse(DIST / "index.html", headers={"Cache-Control": "no-cache"})
