"""Dữ liệu giả lập, seed cố định. Tên và hồ sơ đều tự đặt, không phải người bệnh thật."""

import json
import random
import sqlite3
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta

from app import db
from app.radar.service import seed_cohort
from app.schedule import service

SEED = 2026


@dataclass(frozen=True)
class Person:
    name: str
    pronoun: str
    age: int
    condition: str
    drug: str
    day: int  # hôm nay là ngày thứ mấy của đơn thuốc
    call_time: str
    memory: tuple[str, str, str | None] | None = None  # câu ngắn, cảm xúc, câu hỏi tiếp
    missed_days: tuple[int, ...] = field(default=())
    family: str | None = None  # người nhà để soạn tin nhắn, không lưu số điện thoại


PEOPLE = [
    Person("Hoa", "bà", 67, "Tăng huyết áp", "Thuốc A", 21, "08:00",
           ("cháu ngoại sắp thi", "trung_tinh", "cháu thi xong chưa ạ"), family="con gái"),
    Person("Tư", "ông", 72, "Tăng huyết áp", "Thuốc B", 9, "09:00", ("mới trồng giàn mướp sau nhà", "vui", None)),
    Person("Sáu", "bà", 70, "Đái tháo đường", "Thuốc C", 13, "07:30", missed_days=(11, 12)),
    Person("Bình", "ông", 65, "Tăng huyết áp", "Thuốc A", 35, "16:00", ("hay đánh cờ với bạn đầu ngõ", "vui", None)),
    Person("Mận", "bà", 74, "Suy tim", "Thuốc D", 6, "08:30", ("mới giỗ ông nhà tuần trước", "buon", None), family="con trai"),
    Person("Lâm", "ông", 69, "Đái tháo đường", "Thuốc C", 49, "10:00"),
    Person("Cúc", "bà", 63, "Tăng huyết áp", "Thuốc B", 14, "15:00", ("con gái sắp về thăm", "vui", "con gái bà về chơi chưa ạ")),
    Person("Hai Lúa", "ông", 78, "Bệnh phổi tắc nghẽn mạn tính", "Thuốc D", 28, "09:30"),
    Person("Thảo", "bà", 66, "Đái tháo đường", "Thuốc C", 84, "14:00", ("đang tập múa với hội phụ nữ", "vui", None)),
    Person("Năm", "ông", 71, "Tăng huyết áp", "Thuốc B", 3, "17:00"),
]


def seed(conn: sqlite3.Connection, today: date) -> None:
    db.create_tables(conn)
    with db.transaction(conn):
        for person in PEOPLE:
            _add_person(conn, person, today)
        seed_cohort(conn)


def reset(conn: sqlite3.Connection, today: date) -> None:
    """Đưa dữ liệu về ban đầu trong một lần ghi."""
    db.create_tables(conn)
    with db.transaction(conn):
        for table in db.TABLES:
            conn.execute(f"DELETE FROM {table}")
        for person in PEOPLE:
            _add_person(conn, person, today)
        seed_cohort(conn)


def _add_person(conn: sqlite3.Connection, p: Person, today: date) -> int:
    start = today - timedelta(days=p.day - 1)
    patient_id = db.insert(
        conn, "patients", name=p.name, pronoun=p.pronoun, age=p.age, condition=p.condition,
        start_date=start.isoformat(), call_time=p.call_time, family=p.family,
    )
    db.insert(conn, "prescriptions", patient_id=patient_id, drug=p.drug, dose="1 viên buổi sáng", days=90)
    service.create_schedule(conn, patient_id, start, time.fromisoformat(p.call_time))
    last_call = _add_past_calls(conn, patient_id, p)
    if p.memory:
        text, sentiment, follow_up = p.memory
        db.insert(
            conn, "memories", patient_id=patient_id, call_id=last_call, text=text, sentiment=sentiment, follow_up=follow_up,
            created_at=conn.execute("SELECT ended_at FROM calls WHERE id = ?", (last_call,)).fetchone()[0],
        )
    return patient_id


def _add_past_calls(conn: sqlite3.Connection, patient_id: int, p: Person) -> int | None:
    """Các cuộc trước hôm nay: đã gọi xong và ổn, hoặc lỡ."""
    rng = random.Random(f"{SEED}-{p.name}")
    last = None
    rows = conn.execute("SELECT * FROM scheduled_calls WHERE patient_id = ? AND day < ? ORDER BY day", (patient_id, p.day)).fetchall()
    for r in rows:
        if r["day"] in p.missed_days:
            conn.execute("UPDATE scheduled_calls SET status = 'lo' WHERE id = ?", (r["id"],))
            continue
        conn.execute("UPDATE scheduled_calls SET status = 'hoan_thanh' WHERE id = ?", (r["id"],))
        last = _add_quiet_call(conn, patient_id, p, r, rng)
    return last


def _add_quiet_call(conn, patient_id, p: Person, scheduled, rng: random.Random) -> int:
    started = datetime.fromisoformat(scheduled["at"])
    seconds = rng.randint(70, 110) if scheduled["minutes"] == 2 else rng.randint(200, 280)
    answer = rng.choice([f"{p.pronoun.capitalize()} uống đều mà cháu.", "Uống rồi cháu ơi.", f"{p.pronoun.capitalize()} uống đủ, không quên bữa nào."])
    reason = {"code": "on_dinh", "level": "xanh", "text": "Uống thuốc đều, không có gì lạ", "quote": answer, "turn_no": 2}
    call_id = db.insert(
        conn, "calls", patient_id=patient_id, scheduled_call_id=scheduled["id"], started_at=scheduled["at"],
        ended_at=service.iso(started + timedelta(seconds=seconds)), outcome="hoan_thanh", level="xanh",
        reasons=json.dumps([reason], ensure_ascii=False), recording_allowed=0, session="{}",
        providers=json.dumps({"nguon": "du_lieu_gia_lap"}),
    )
    question = f"Mấy hôm nay {p.pronoun} uống thuốc có đều không ạ?"
    db.insert(conn, "turns", call_id=call_id, turn_no=1, speaker="ai", text=question, slot="meds", start_ms=9000, end_ms=12000)
    db.insert(conn, "turns", call_id=call_id, turn_no=2, speaker="nguoi_benh", text=answer, slot="meds", start_ms=12500, end_ms=15000)
    extraction = {
        "missed_dose": {"value": False, "quote": answer}, "confidence": 0.9, "evidence_turns": {"missed_dose": 2},
    }
    db.insert(conn, "extractions", call_id=call_id, data=json.dumps(extraction, ensure_ascii=False))
    return call_id
