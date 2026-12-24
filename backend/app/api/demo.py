"""Đặt lại dữ liệu demo."""

from fastapi import APIRouter

from app import seed
from app.api.deps import Config, Conn, Now

router = APIRouter(prefix="/api")


@router.post("/reset")
def reset(conn: Conn, config: Config, now: Now):
    """Đưa người bệnh, lịch, cảnh báo, Radar về ban đầu và xóa ghi âm. Kết quả kiểm thử được giữ."""
    seed.reset(conn, now.date())
    for file in config.audio_dir.glob("*.wav"):
        file.unlink(missing_ok=True)
    return {"ok": True}
