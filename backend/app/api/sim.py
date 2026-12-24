"""API cho trang KiemThu. Chỉ đọc kết quả đã chạy, chưa chạy thì trả null."""

import json

from fastapi import APIRouter

from app.api.deps import Config

router = APIRouter(prefix="/api")


@router.get("/sim")
def sim_results(config: Config):
    out = {}
    for name in ("thi", "luyen_tap"):
        path = config.sim_dir / f"{name}.json"
        out[name] = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
    return out
