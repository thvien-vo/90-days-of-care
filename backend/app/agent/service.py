"""Nối kịch bản cuộc gọi với cơ sở dữ liệu: mở cuộc gọi, lưu lượt nói, chốt mức và tạo cảnh báo."""

import json
import sqlite3
import threading
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from app.adapters.base import LLM
from app.agent import flow, memory
from app.agent.flow import CallState
from app.db import insert, transaction
from app.models.extraction import Level, Mood, Reason
from app.radar import service as radar
from app.schedule import plan
from app.schedule import service as schedule
from app.schedule.service import iso

STALE_AFTER = timedelta(minutes=10)
CONFIRM_STALE_AFTER = timedelta(minutes=2)  # Đang hỏi lại dấu hiệu khẩn mà mất tín hiệu thì không được chờ lâu.
MS_PER_CHAR = 65  # Ước lượng thời gian đọc khi trình duyệt chưa báo mốc thật.

_locks: dict[int, threading.Lock] = defaultdict(threading.Lock)


class CallError(Exception):
    """Yêu cầu không hợp với trạng thái cuộc gọi."""


class TurnConflict(CallError):
    """Lượt nói gửi trùng hoặc đến trễ."""


@dataclass
class Timing:
    start_ms: int
    end_ms: int


def load_state(conn: sqlite3.Connection, call_id: int) -> CallState:
    row = conn.execute("SELECT session FROM calls WHERE id = ?", (call_id,)).fetchone()
    if row is None:
        raise CallError("Không có cuộc gọi này")
    return CallState.model_validate_json(row["session"])


def active_call(conn: sqlite3.Connection, patient_id: int) -> int | None:
    row = conn.execute(
        "SELECT id FROM calls WHERE patient_id = ? AND ended_at IS NULL ORDER BY id DESC LIMIT 1", (patient_id,)
    ).fetchone()
    return row["id"] if row else None


def next_scheduled(conn: sqlite3.Connection, patient_id: int, today: date) -> sqlite3.Row | None:
    """Cuộc đang chờ của hôm nay. Không có thì None."""
    return conn.execute(
        "SELECT * FROM scheduled_calls WHERE patient_id = ? AND status = 'cho_goi' AND date(at) = ? ORDER BY at, id LIMIT 1",
        (patient_id, today.isoformat()),
    ).fetchone()


def start_call(
    conn: sqlite3.Connection, patient_id: int, now: datetime, providers: dict | None = None, by_patient: bool = False
) -> int:
    """Người bệnh bấm nghe, hoặc tự gọi (by_patient, không tính vào lịch). Đang có cuộc dở thì trả lại cuộc đó, nhờ vậy tải lại trang không mất."""
    close_stale(conn, now)
    with transaction(conn):
        patient = conn.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
        if patient is None:
            raise CallError("Không có người bệnh này")
        if existing := active_call(conn, patient_id):
            return existing
        planned = None if by_patient else next_scheduled(conn, patient_id, now.date())
        state = CallState(
            name=patient["name"], pronoun=patient["pronoun"], family=patient["family"], self_call=by_patient,
            minutes=planned["minutes"] if planned else plan.WEEKLY_MINUTES if by_patient else plan.DAILY_MINUTES,
            memory=memory.pick_for_next_call(conn, patient_id),
        )
        if planned and planned["remind_revisit"]:
            revisit = plan.day_to_date(date.fromisoformat(patient["start_date"]), plan.REVISIT_DAY)
            state.revisit_date = f"{revisit:%d/%m}"
        state.context.previous_mood_sad = _was_sad(conn, patient_id)
        line = flow.start(state)
        call_id = insert(
            conn, "calls", patient_id=patient_id, scheduled_call_id=planned["id"] if planned else None, started_at=iso(now),
            session=state.model_dump_json(), providers=json.dumps(providers or {}, ensure_ascii=False),
            started_by="nguoi_benh" if by_patient else "ai",
        )
        if planned:
            conn.execute("UPDATE scheduled_calls SET status = 'dang_goi' WHERE id = ?", (planned["id"],))
        _save_turn(conn, call_id, state.turn_no, "ai", line, state.slot, "ai", Timing(0, len(line) * MS_PER_CHAR))
        return call_id


def add_turn(
    conn: sqlite3.Connection, llm: LLM, call_id: int, text: str, now: datetime, expected_turn: int | None = None,
    timing: Timing | None = None, ai_timing: Timing | None = None, source: str = "chu",
) -> CallState:
    """Lưu lời người bệnh, tính câu trả lời, và báo Đỏ ngay nếu có."""
    with _locks[call_id]:
        state = load_state(conn, call_id)
        if state.finished:
            raise CallError("Cuộc gọi đã kết thúc")
        if expected_turn is not None and expected_turn != state.turn_no:
            raise TurnConflict("Lượt nói này đã được nhận hoặc đến trễ")

        previous_ai, answered_slot = state.turn_no, state.slot
        line = flow.step(state, text, llm, now)
        patient_turn = state.turn_no - 1

        with transaction(conn):
            if ai_timing:
                conn.execute(
                    "UPDATE turns SET start_ms = ?, end_ms = ? WHERE call_id = ? AND turn_no = ?",
                    (ai_timing.start_ms, ai_timing.end_ms, call_id, previous_ai),
                )
            timing = timing or _guess_timing(conn, call_id, text)
            _save_turn(conn, call_id, patient_turn, "nguoi_benh", text, answered_slot, source, timing)
            ai = Timing(timing.end_ms, timing.end_ms + len(line) * MS_PER_CHAR)
            _save_turn(conn, call_id, state.turn_no, "ai", line, state.slot, "ai", ai)
            _save_consent(conn, call_id, state, now)
            if state.finished:
                _finalize(conn, call_id, state, now)
            else:
                _save_state(conn, call_id, state)
                if state.slot == "red_hold":
                    _raise_alert(conn, call_id, state, now)
        return state


def end_call(conn: sqlite3.Connection, call_id: int, now: datetime) -> CallState:
    """Bấm kết thúc hoặc mất kết nối. Gọi lại nhiều lần vẫn an toàn."""
    with _locks[call_id]:
        state = load_state(conn, call_id)
        if conn.execute("SELECT ended_at FROM calls WHERE id = ?", (call_id,)).fetchone()["ended_at"]:
            return state
        flow.hang_up(state)
        with transaction(conn):
            _finalize(conn, call_id, state, now)
        return state


def decline_call(conn: sqlite3.Connection, patient_id: int, now: datetime) -> bool:
    """Không nghe máy hoặc bấm từ chối: ghi cuộc lỡ. Trả True nếu vừa tạo cảnh báo."""
    with transaction(conn):
        if active_call(conn, patient_id):
            raise CallError("Đang trong cuộc gọi")
        planned = next_scheduled(conn, patient_id, now.date())
        if planned is None:
            return False
        return schedule.mark_missed(conn, planned["id"], now)


def close_stale(conn: sqlite3.Connection, now: datetime) -> None:
    """Cuộc bỏ dở quá 10 phút, ví dụ đóng trình duyệt: chốt lại để điều dưỡng vẫn thấy."""
    for row in conn.execute("SELECT id, started_at, session FROM calls WHERE ended_at IS NULL").fetchall():
        last = conn.execute("SELECT MAX(end_ms) FROM turns WHERE call_id = ?", (row["id"],)).fetchone()[0] or 0
        limit = CONFIRM_STALE_AFTER if json.loads(row["session"]).get("slot") == "red_confirm" else STALE_AFTER
        if now - (datetime.fromisoformat(row["started_at"]) + timedelta(milliseconds=last)) > limit:
            end_call(conn, row["id"], now)


def _finalize(conn: sqlite3.Connection, call_id: int, state: CallState, now: datetime) -> None:
    call = conn.execute("SELECT * FROM calls WHERE id = ?", (call_id,)).fetchone()
    patient_id = call["patient_id"]
    _save_state(conn, call_id, state)

    if not state.context.utterances:
        conn.execute("UPDATE calls SET ended_at = ?, outcome = 'khong_noi_chuyen' WHERE id = ?", (iso(now), call_id))
        if call["scheduled_call_id"]:
            schedule.mark_missed(conn, call["scheduled_call_id"], now)
        return

    result = flow.judge(state) if flow.worth_judging(state) else None
    reasons = [r.model_dump(mode="json") for r in result.reasons] if result else []
    conn.execute(
        "UPDATE calls SET ended_at = ?, outcome = ?, level = ?, reasons = ? WHERE id = ?",
        (iso(now), state.outcome, result.level.value if result else None, json.dumps(reasons, ensure_ascii=False), call_id),
    )
    insert(conn, "extractions", call_id=call_id, data=state.extraction.model_dump_json())
    radar.record_call(conn, patient_id, call_id, state.extraction)
    if result and result.level != Level.XANH:
        _raise_alert(conn, call_id, state, now)

    if state.family_allowed is not None:
        insert(conn, "consents", patient_id=patient_id, call_id=call_id, kind="nhan_nguoi_nha", granted=int(state.family_allowed), at=iso(now))
    if text := flow.family_message(state):
        insert(conn, "family_messages", call_id=call_id, recipient=state.family, text=text, created_at=iso(now))

    if state.memory_asked and state.memory and state.memory.id:
        memory.mark_asked(conn, state.memory.id, iso(now))
    memory.save(conn, patient_id, call_id, state.new_memories, iso(now))
    _update_schedule(conn, call, state, now)


def _update_schedule(conn, call: sqlite3.Row, state: CallState, now: datetime) -> None:
    patient_id, scheduled_id = call["patient_id"], call["scheduled_call_id"]
    if state.outcome == "hen_lai":
        if scheduled_id:
            schedule.reschedule(conn, scheduled_id, state.callback_at)
        else:
            schedule.add_adhoc(conn, patient_id, state.callback_at, state.minutes)
        return
    if scheduled_id:
        conn.execute("UPDATE scheduled_calls SET status = 'hoan_thanh' WHERE id = ?", (scheduled_id,))
    if state.outcome in ("khan_cap", "nghi_khan_cap"):
        return  # Ca Đỏ và Nghi Đỏ để người thật lo, máy không tự đặt lịch gọi thêm.
    x = state.extraction
    if x.symptoms:
        schedule.add_early_callback(conn, patient_id, now)
    if x.missed_dose and x.missed_dose.value and x.reason and x.reason.value == Reason.QUEN:
        schedule.add_extra_reminders(conn, patient_id, now)


def _raise_alert(conn, call_id: int, state: CallState, now: datetime) -> None:
    """Mỗi cuộc gọi một cảnh báo. Có thêm lý do thì cập nhật, mức chỉ được giữ hoặc nâng."""
    result = flow.judge(state)
    reasons = json.dumps([r.model_dump(mode="json") for r in result.reasons], ensure_ascii=False)
    row = conn.execute("SELECT * FROM alerts WHERE call_id = ? AND resolved_at IS NULL", (call_id,)).fetchone()
    if row is None:
        patient_id = conn.execute("SELECT patient_id FROM calls WHERE id = ?", (call_id,)).fetchone()[0]
        already = conn.execute("SELECT 1 FROM alerts WHERE call_id = ?", (call_id,)).fetchone()
        if not already:
            insert(
                conn, "alerts", patient_id=patient_id, call_id=call_id, level=result.level.value, reasons=reasons,
                created_at=iso(now),
            )
        return
    level = max(Level(row["level"]), result.level, key=lambda v: v.rank)
    conn.execute("UPDATE alerts SET level = ?, reasons = ? WHERE id = ?", (level.value, reasons, row["id"]))


def _save_consent(conn, call_id: int, state: CallState, now: datetime) -> None:
    if state.recording_allowed is None:
        return
    before = conn.execute("SELECT recording_allowed FROM calls WHERE id = ?", (call_id,)).fetchone()[0]
    if before is not None and bool(before) == state.recording_allowed:
        return
    patient_id = conn.execute("SELECT patient_id FROM calls WHERE id = ?", (call_id,)).fetchone()[0]
    conn.execute("UPDATE calls SET recording_allowed = ? WHERE id = ?", (int(state.recording_allowed), call_id))
    insert(
        conn, "consents", patient_id=patient_id, call_id=call_id, kind="ghi_am", granted=int(state.recording_allowed), at=iso(now),
    )


def _save_state(conn, call_id: int, state: CallState) -> None:
    conn.execute("UPDATE calls SET session = ? WHERE id = ?", (state.model_dump_json(), call_id))


def _save_turn(conn, call_id, turn_no, speaker, text, slot, source, timing: Timing) -> None:
    insert(
        conn, "turns", call_id=call_id, turn_no=turn_no, speaker=speaker, text=text, slot=slot, source=source,
        start_ms=timing.start_ms, end_ms=max(timing.start_ms, timing.end_ms),
    )


def _guess_timing(conn, call_id: int, text: str) -> Timing:
    last = conn.execute("SELECT MAX(end_ms) FROM turns WHERE call_id = ?", (call_id,)).fetchone()[0] or 0
    return Timing(last + 300, last + 300 + len(text) * MS_PER_CHAR)


def _was_sad(conn, patient_id: int) -> bool:
    row = conn.execute(
        "SELECT e.data FROM extractions e JOIN calls c ON c.id = e.call_id WHERE c.patient_id = ? ORDER BY c.started_at DESC, c.id DESC LIMIT 1",
        (patient_id,),
    ).fetchone()
    mood = json.loads(row["data"]).get("mood") if row else None
    return bool(mood and mood["value"] in (Mood.BUON, Mood.TUYET_VONG))
