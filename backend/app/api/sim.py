"""API cho trang KiemThu. Chỉ đọc kết quả đã chạy, bộ nào chưa chạy thì danh sách rỗng."""

import json

from fastapi import APIRouter

from app.api.deps import Config
from app.sim.run import BANKS

router = APIRouter(prefix="/api")


@router.get("/sim")
def sim_results(config: Config):
    """Mỗi bộ có thể có nhiều kết quả: chỉ từ khóa, và từ khóa cộng từng mô hình. Chỉ từ khóa đứng trước."""
    out = {}
    for name in BANKS:
        files = [config.sim_dir / f"{name}.json", *sorted(config.sim_dir.glob(f"{name}--*.json"))]
        out[name] = [json.loads(f.read_text(encoding="utf-8")) for f in files if f.exists()]
    return out
