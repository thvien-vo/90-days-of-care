"""Lịch gọi trong cơ sở dữ liệu: đặt lịch, hẹn lại, ghi cuộc lỡ, thêm cuộc nhắc."""

import json
import sqlite3
from datetime import date, datetime, time

from app.db import insert
from app.schedule import plan


def iso(at: datetime) -> str:
    return at.isoformat(timespec="seconds")


def create_schedule(conn: sqlite3.Connection, patient_id: int, start: date, call_time: time) -> None:
    for c in plan.build_schedule(start, call_time):
        insert(
            conn, "scheduled_calls", patient_id=patient_id, day=c.day, at=iso(c.at), minutes=c.minutes, kind=c.kind,
            remind_revisit=int(c.remind_revisit),
        )


def reschedule(conn: sqlite3.Connection, scheduled_id: int, new_at: datetime) -> int:
    """Người bệnh bận: đánh dấu hẹn lại và đặt cuộc mới. Không tính là lỡ."""
    old = conn.execute("SELECT * FROM scheduled_calls WHERE id = ?", (scheduled_id,)).fetchone()
    start = _start_date(conn, old["patient_id"])
    conn.execute("UPDATE scheduled_calls SET status = 'hen_lai' WHERE id = ?", (scheduled_id,))
    return insert(
        conn, "scheduled_calls", patient_id=old["patient_id"], day=plan.date_to_day(start, new_at.date()), at=iso(new_at),
        minutes=old["minutes"], kind=old["kind"], remind_revisit=old["remind_revisit"], rescheduled_from=scheduled_id,
    )


def mark_missed(conn: sqlite3.Connection, scheduled_id: int, now: datetime) -> bool:
    """Ghi cuộc lỡ. Lỡ 3 cuộc liên tiếp thì tạo cảnh báo Vàng, trả True."""
    conn.execute("UPDATE scheduled_calls SET status = 'lo' WHERE id = ?", (scheduled_id,))
    patient_id = conn.execute("SELECT patient_id FROM scheduled_calls WHERE id = ?", (scheduled_id,)).fetchone()[0]
    history = [
        r["status"] for r in conn.execute(
            "SELECT status FROM scheduled_calls WHERE patient_id = ? AND status NOT IN ('cho_goi', 'dang_goi') ORDER BY at, id",
            (patient_id,),
        )
    ]
    if not plan.needs_missed_alert(history):
        return False
    already = conn.execute(
        "SELECT 1 FROM alerts WHERE patient_id = ? AND resolved_at IS NULL AND reasons LIKE '%\"lo_3_cuoc\"%'", (patient_id,)
    ).fetchone()
    if already:
        return False
    count = plan.count_consecutive_missed(history)
    reason = {"code": "lo_3_cuoc", "level": "vang", "text": f"Lỡ {count} cuộc gọi liên tiếp", "quote": None, "turn_no": None}
    insert(
        conn, "alerts", patient_id=patient_id, level="vang", reasons=json.dumps([reason], ensure_ascii=False), created_at=iso(now),
    )
    return True


def add_extra_reminders(conn: sqlite3.Connection, patient_id: int, now: datetime) -> list[int]:
    """Còn quên thuốc sau ngày 14: thêm cuộc nhắc mỗi ngày trong 7 ngày tới."""
    start, call_time, booked = _booking(conn, patient_id)
    days = plan.extra_reminder_days(plan.date_to_day(start, now.date()), booked)
    for day in days:
        _add(conn, patient_id, start, call_time, day, "nhac_them")
    return days


def add_early_callback(conn: sqlite3.Connection, patient_id: int, now: datetime) -> int | None:
    """Có triệu chứng: gọi lại ngay hôm sau nếu chưa có lịch."""
    start, call_time, booked = _booking(conn, patient_id)
    day = plan.early_callback_day(plan.date_to_day(start, now.date()), booked)
    if day is not None:
        _add(conn, patient_id, start, call_time, day, "goi_lai_som")
    return day


def _add(conn, patient_id, start, call_time, day, kind) -> None:
    at = datetime.combine(plan.day_to_date(start, day), call_time)
    insert(conn, "scheduled_calls", patient_id=patient_id, day=day, at=iso(at), minutes=plan.DAILY_MINUTES, kind=kind)


def _booking(conn, patient_id) -> tuple[date, time, set[int]]:
    p = conn.execute("SELECT start_date, call_time FROM patients WHERE id = ?", (patient_id,)).fetchone()
    booked = {
        r["day"] for r in conn.execute(
            "SELECT day FROM scheduled_calls WHERE patient_id = ? AND status <> 'hen_lai'", (patient_id,)
        )
    }
    return date.fromisoformat(p["start_date"]), time.fromisoformat(p["call_time"]), booked


def _start_date(conn, patient_id) -> date:
    return date.fromisoformat(conn.execute("SELECT start_date FROM patients WHERE id = ?", (patient_id,)).fetchone()[0])


def add_adhoc(conn: sqlite3.Connection, patient_id: int, at: datetime, minutes: int) -> int:
    """Cuộc hẹn lại từ một cuộc gọi thử không nằm trong lịch."""
    day = plan.date_to_day(_start_date(conn, patient_id), at.date())
    return insert(conn, "scheduled_calls", patient_id=patient_id, day=day, at=iso(at), minutes=minutes, kind="nhac_them")
