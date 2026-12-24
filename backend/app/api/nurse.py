"""API cho trang DieuDuong."""

import json
from datetime import date
from typing import Annotated

from fastapi import APIRouter, HTTPException
from pydantic import AfterValidator, BaseModel, Field, StringConstraints

from app.agent.service import close_stale
from app.api.calls import family_message
from app.api.deps import Conn, Now
from app.db import insert, transaction
from app.models.extraction import Level
from app.schedule.plan import REVISIT_DAY, date_to_day, day_to_date
from app.schedule.service import iso
from app.triage import queue

router = APIRouter(prefix="/api")


def _known_staff(name: str) -> str:
    if name not in queue.STAFF:
        raise ValueError("Không có nhân viên này")
    return name


Staff = Annotated[str, AfterValidator(_known_staff)]
Required = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=500)]


class CalledIn(BaseModel):
    staff: Staff
    alert_ids: list[int] = Field(min_length=1)
    note: str = Field(default="", max_length=500)


class SeenIn(BaseModel):
    staff: Staff
    alert_ids: list[int] = Field(min_length=1)


class NoteIn(BaseModel):
    staff: Staff
    note: Required


class LevelIn(BaseModel):
    staff: Staff
    alert_ids: list[int]
    level: Level
    reason: Required


@router.get("/staff")
def staff():
    return queue.STAFF


@router.get("/queue")
def get_queue(conn: Conn, now: Now):
    close_stale(conn, now)
    return queue.build_queue(conn) | {"now": iso(now)}


@router.get("/patients/{patient_id}")
def patient_detail(patient_id: int, conn: Conn, now: Now):
    p = _patient(conn, patient_id)

    def rows(sql: str) -> list[dict]:
        return [dict(r) for r in conn.execute(sql, (patient_id,))]

    calls = rows(
        "SELECT id, started_at, ended_at, started_by, outcome, level, reasons, recording_allowed FROM calls WHERE patient_id = ? ORDER BY started_at DESC, id DESC"
    )
    turns: dict[int, list] = {}
    for t in rows(
        "SELECT t.call_id, t.turn_no, t.speaker, t.text FROM turns t JOIN calls c ON c.id = t.call_id WHERE c.patient_id = ? ORDER BY t.turn_no"
    ):
        turns.setdefault(t["call_id"], []).append(t | {"evidence": queue.evidence(conn, t["call_id"], t["turn_no"])})
    for c in calls:
        c["reasons"] = json.loads(c["reasons"])
        c["turns"] = turns.get(c["id"], [])
        c["family_message"] = family_message(conn, c["id"])
    start = date.fromisoformat(p["start_date"])
    return {
        "id": p["id"], "name": f"{p['pronoun']} {p['name']}", "age": p["age"], "condition": p["condition"],
        "today_day": date_to_day(start, now.date()), "revisit_date": day_to_date(start, REVISIT_DAY).isoformat(),
        "prescriptions": rows("SELECT drug, dose, days FROM prescriptions WHERE patient_id = ?"),
        "schedule": rows("SELECT id, day, at, minutes, kind, status FROM scheduled_calls WHERE patient_id = ? ORDER BY at, id"),
        "calls": calls,
        "memories": rows("SELECT id, call_id, text, sentiment, created_at FROM memories WHERE patient_id = ? ORDER BY id DESC"),
        "actions": rows("SELECT staff, kind, detail, level_from, level_to, at FROM staff_actions WHERE patient_id = ? ORDER BY id DESC"),
        "open_alert_ids": [a["id"] for a in queue.open_alerts(conn, patient_id)],
    }


@router.post("/patients/{patient_id}/called")
def mark_called(patient_id: int, body: CalledIn, conn: Conn, now: Now):
    _patient(conn, patient_id)
    with transaction(conn):
        closed = queue.mark_called(conn, patient_id, body.alert_ids, body.staff, body.note.strip(), now)
    if not closed:
        raise HTTPException(409, "Cảnh báo này đã có người xử lý")
    return {"closed": closed}


@router.post("/patients/{patient_id}/seen")
def mark_seen(patient_id: int, body: SeenIn, conn: Conn, now: Now):
    _patient(conn, patient_id)
    with transaction(conn):
        seen = queue.mark_seen(conn, patient_id, body.alert_ids, body.staff, now)
    if not seen:
        raise HTTPException(409, "Ca này đã có người nhận")
    return {"seen": seen}


@router.post("/patients/{patient_id}/notes", status_code=201)
def add_note(patient_id: int, body: NoteIn, conn: Conn, now: Now):
    _patient(conn, patient_id)
    insert(conn, "staff_actions", patient_id=patient_id, staff=body.staff, kind="ghi_chu", detail=body.note, at=iso(now))
    return {"ok": True}


@router.post("/patients/{patient_id}/level")
def change_level(patient_id: int, body: LevelIn, conn: Conn, now: Now):
    _patient(conn, patient_id)
    with transaction(conn):
        queue.change_level(conn, patient_id, body.alert_ids, body.level, body.reason, body.staff, now)
    return {"ok": True}


@router.delete("/memories/{memory_id}")
def delete_memory(memory_id: int, staff: str, conn: Conn, now: Now):
    if staff not in queue.STAFF:
        raise HTTPException(422, "Không có nhân viên này")
    with transaction(conn):
        row = conn.execute("DELETE FROM memories WHERE id = ? RETURNING patient_id", (memory_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "Chuyện này đã được xóa")
        # Không chép lại nội dung đã xóa vào nhật ký.
        insert(conn, "staff_actions", patient_id=row["patient_id"], staff=staff, kind="xoa_tri_nho", at=iso(now))
    return {"ok": True}


def _patient(conn, patient_id: int):
    row = conn.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Không có người bệnh này")
    return row
