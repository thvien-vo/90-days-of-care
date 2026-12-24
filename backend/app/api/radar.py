"""API cho trang Radar."""

from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.api.deps import Conn, Now
from app.api.nurse import Staff
from app.db import transaction
from app.radar import service, stats

router = APIRouter(prefix="/api")


class ReviewIn(BaseModel):
    drug: str
    symptom: str
    status: Literal["chua_kiem_tra", "dang_kiem_tra", "da_kiem_tra"]
    staff: Staff
    note: str = Field(default="", max_length=500)


@router.get("/radar")
def radar(conn: Conn):
    return {
        "people": conn.execute("SELECT COUNT(*) FROM radar_people").fetchone()[0],
        "thresholds": {"cases": stats.MIN_CASES, "prr": stats.MIN_PRR, "chi2": stats.MIN_CHI2},
        "disclaimer": stats.DISCLAIMER,
        "rows": service.scan(conn),
    }


@router.post("/radar/review")
def review(body: ReviewIn, conn: Conn, now: Now):
    if not body.staff.startswith("Dược sĩ"):
        raise HTTPException(403, "Chỉ dược sĩ được ghi kết quả kiểm tra")
    if not any(r["drug"] == body.drug and r["symptom"] == body.symptom for r in service.scan(conn)):
        raise HTTPException(404, "Không có cặp thuốc và triệu chứng này")
    with transaction(conn):
        service.review(conn, body.drug, body.symptom, body.status, body.note.strip(), body.staff, now)
    return {"ok": True}
