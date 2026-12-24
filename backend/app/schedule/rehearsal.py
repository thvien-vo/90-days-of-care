"""Tua nhanh 90 ngày của bà Hoa. Dùng cơ sở dữ liệu riêng và đồng hồ giả, còn luật lịch và cuộc gọi là code thật."""

import json
import sqlite3
from datetime import date, datetime, time, timedelta

from app import db
from app.adapters.base import LLM
from app.agent import service as calls
from app.schedule import plan, service
from app.schedule.service import iso

CALL_TIME = time(8, 0)
# Lời người bệnh theo từng tình huống. Hỏi tới đâu trả lời tới đó, thiếu thì dùng câu mặc định.
SCRIPTS: dict[str, dict[str, str]] = {
    "uong_deu": {},
    "quen": {"meds": "Hôm qua bà quên uống thuốc.", "missed_days": "Một ngày.", "reason": "Bà quên thôi."},
    "chong_mat": {"health": "Mấy bữa nay bà chóng mặt, uống thuốc vào là bị.", "onset": "Từ ba hôm trước.", "after_med": "Ừ, uống xong là bị."},
    "ban": {"greet": "Bà đang bận, 3 giờ chiều cháu gọi lại nhé."},
}
DEFAULTS = {
    "greet": "Ừ, bà nghe đây.", "consent": "Không, khỏi ghi âm.", "meds": "Bà uống đều mà.", "health": "Bà bình thường.",
    "chat": "Cũng vậy thôi cháu.", "red_check": "Không, không đau ngực, không khó thở.",
}


class NotAllowed(Exception):
    """Bấm không đúng lúc, ví dụ tua khi máy còn đang đổ chuông."""


def reset(conn: sqlite3.Connection, today: date) -> None:
    db.create_tables(conn)
    conn.execute("CREATE TABLE IF NOT EXISTS clock (now TEXT NOT NULL, last TEXT)")
    with db.transaction(conn):
        for table in ["clock", *db.TABLES]:
            conn.execute(f"DELETE FROM {table}")
        patient_id = db.insert(
            conn, "patients", name="Hoa", pronoun="bà", age=67, condition="Tăng huyết áp", start_date=today.isoformat(),
            call_time=f"{CALL_TIME:%H:%M}",
        )
        service.create_schedule(conn, patient_id, today, CALL_TIME)
        db.insert(conn, "clock", now=iso(datetime.combine(today, time(0, 0))))


def ensure(conn: sqlite3.Connection, today: date) -> None:
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'clock'").fetchone() or not conn.execute("SELECT 1 FROM clock").fetchone():
        reset(conn, today)


def view(conn: sqlite3.Connection) -> dict:
    p, now, last = _patient(conn), _now(conn), conn.execute("SELECT last FROM clock").fetchone()["last"]
    start = date.fromisoformat(p["start_date"])
    rows = [dict(r) for r in conn.execute("SELECT id, day, at, minutes, kind, status, remind_revisit FROM scheduled_calls ORDER BY at, id")]
    done = [r for r in rows if r["status"] == "hoan_thanh"]
    return {
        "patient": f"{p['pronoun']} {p['name']}", "now": iso(now), "day": plan.date_to_day(start, now.date()), "schedule": rows,
        "ringing": next((r for r in rows if r["status"] == "cho_goi" and r["at"] <= iso(now)), None),
        "missed_in_row": plan.count_consecutive_missed(r["status"] for r in rows if r["status"] not in ("cho_goi", "dang_goi")),
        "minutes_done": sum(r["minutes"] for r in done), "calls_done": len(done),
        "alerts": [
            {"at": a["created_at"], "level": a["level"], "reasons": [r["text"] for r in json.loads(a["reasons"])]}
            for a in conn.execute("SELECT * FROM alerts ORDER BY id DESC")
        ],
        "last": json.loads(last) if last else None,
        "finished": plan.date_to_day(start, now.date()) >= plan.REVISIT_DAY,
    }


def forward(conn: sqlite3.Connection, to_next_call: bool) -> None:
    """Sang ngày sau, hoặc tới thẳng cuộc kế tiếp. Không bao giờ nhảy qua một cuộc đang chờ."""
    state = view(conn)
    if state["ringing"]:
        raise NotAllowed("Máy đang đổ chuông, hãy trả lời trước")
    if state["finished"]:
        raise NotAllowed("Đã tới ngày tái khám")
    now = _now(conn)
    revisit = datetime.combine(plan.day_to_date(date.fromisoformat(_patient(conn)["start_date"]), plan.REVISIT_DAY), CALL_TIME)
    waiting = conn.execute("SELECT MIN(at) FROM scheduled_calls WHERE status = 'cho_goi'").fetchone()[0]
    stops = [revisit]
    if waiting:
        stops.append(datetime.fromisoformat(waiting))
    if not to_next_call:
        stops.append(datetime.combine(now.date() + timedelta(days=1), CALL_TIME))
    conn.execute("UPDATE clock SET now = ?, last = NULL", (iso(min(stops)),))


def answer(conn: sqlite3.Connection, llm: LLM, choice: str) -> None:
    state = view(conn)
    if not state["ringing"]:
        raise NotAllowed("Chưa có cuộc gọi nào tới")
    now, before = _now(conn), {r["id"] for r in state["schedule"]}
    lines: list[list[str]] = []
    if choice == "khong_nghe":
        calls.decline_call(conn, _patient(conn)["id"], now)
    else:
        lines = _talk(conn, llm, SCRIPTS[choice], now)
    after = view(conn)
    added = [r for r in after["schedule"] if r["id"] not in before]
    last = {"choice": choice, "day": state["day"], "lines": lines, "added": added, "alerted": len(after["alerts"]) > len(state["alerts"])}
    conn.execute("UPDATE clock SET last = ?", (json.dumps(last, ensure_ascii=False),))


def _talk(conn, llm: LLM, script: dict[str, str], now: datetime) -> list[list[str]]:
    call_id = calls.start_call(conn, _patient(conn)["id"], now)
    state = calls.load_state(conn, call_id)
    while not state.finished:
        state = calls.add_turn(conn, llm, call_id, (DEFAULTS | script).get(state.slot, "Không, cảm ơn cháu."), now)
    return [[r["speaker"], r["text"]] for r in conn.execute("SELECT speaker, text FROM turns WHERE call_id = ? ORDER BY turn_no", (call_id,))]


def _patient(conn) -> sqlite3.Row:
    return conn.execute("SELECT * FROM patients").fetchone()


def _now(conn) -> datetime:
    return datetime.fromisoformat(conn.execute("SELECT now FROM clock").fetchone()["now"])
