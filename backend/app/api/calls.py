"""API cho trang GoiDien: mở cuộc gọi, gửi lượt nói, gửi ghi âm, kết thúc."""

import io
import json
import sqlite3
import wave
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, model_validator

from app.adapters.base import AdapterError
from app.agent import service
from app.api.deps import Config, Conn, Now, Services
from app.db import transaction

router = APIRouter(prefix="/api")
MAX_AUDIO_BYTES = 10 * 1024 * 1024
MAX_TEXT = 8000  # Khoảng 10 phút nói liền. Trình duyệt cắt ở cùng mức này để không kẹt cuộc gọi.


class Span(BaseModel):
    start_ms: int = Field(ge=0)
    end_ms: int = Field(ge=0)

    @model_validator(mode="after")
    def in_order(self):
        if self.end_ms < self.start_ms:
            raise ValueError("end_ms phải sau start_ms")
        return self


class TurnIn(BaseModel):
    text: str = Field(max_length=MAX_TEXT)
    expected_turn: int
    source: Literal["chu", "giong_noi"] = "chu"
    timing: Span | None = None
    ai_timing: Span | None = None


def call_view(conn: sqlite3.Connection, call_id: int, now: datetime) -> dict:
    call = conn.execute(
        "SELECT c.*, p.name, p.pronoun FROM calls c JOIN patients p ON p.id = c.patient_id WHERE c.id = ?", (call_id,)
    ).fetchone()
    if call is None:
        raise HTTPException(404, "Không có cuộc gọi này")
    turns = conn.execute(
        "SELECT t.*, a.id IS NOT NULL AS has_audio FROM turns t LEFT JOIN audio_clips a "
        "ON a.call_id = t.call_id AND a.turn_no = t.turn_no WHERE t.call_id = ? ORDER BY t.turn_no", (call_id,)
    ).fetchall()
    elapsed = (now - datetime.fromisoformat(call["started_at"])).total_seconds() * 1000
    return {
        "id": call_id,
        "patient_id": call["patient_id"],
        "patient_name": f"{call['pronoun']} {call['name']}",
        "finished": call["ended_at"] is not None,
        "outcome": call["outcome"],
        "recording_allowed": None if call["recording_allowed"] is None else bool(call["recording_allowed"]),
        "elapsed_ms": max(0, int(elapsed)),
        "turn_no": turns[-1]["turn_no"] if turns else 0,
        "emergency": bool(turns) and any(t["slot"] == "red_hold" for t in turns),
        "family_message": family_message(conn, call_id),
        "unwell": _is_unwell(call["session"]),
        "keywords_only": bool(json.loads(call["session"]).get("context", {}).get("keywords_only")),
        "providers": json.loads(call["providers"]),
        "turns": [
            {
                "turn_no": t["turn_no"], "speaker": t["speaker"], "text": t["text"], "start_ms": t["start_ms"],
                "end_ms": t["end_ms"], "has_audio": bool(t["has_audio"]),
            }
            for t in turns
        ],
    }


def family_message(conn: sqlite3.Connection, call_id: int) -> dict | None:
    row = conn.execute("SELECT recipient, text FROM family_messages WHERE call_id = ?", (call_id,)).fetchone()
    return dict(row) if row else None


def _is_unwell(session: str) -> bool:
    """Đã kể triệu chứng hoặc dấu hiệu khẩn, để màn hình đổi nét mặt."""
    x = json.loads(session).get("extraction") or {}
    return bool(x.get("symptoms") or x.get("red_flags"))


@router.get("/patients")
def list_patients(conn: Conn, now: Now):
    rows = conn.execute("SELECT * FROM patients ORDER BY id").fetchall()
    out = []
    for p in rows:
        planned = service.next_scheduled(conn, p["id"], now.date())
        out.append({
            "id": p["id"], "name": f"{p['pronoun']} {p['name']}", "age": p["age"], "condition": p["condition"],
            "today_call": {"at": planned["at"], "minutes": planned["minutes"], "day": planned["day"]} if planned else None,
        })
    return out


@router.get("/patients/{patient_id}/active-call")
def get_active_call(patient_id: int, conn: Conn, now: Now):
    service.close_stale(conn, now)
    call_id = service.active_call(conn, patient_id)
    return call_view(conn, call_id, now) if call_id else None


@router.post("/patients/{patient_id}/call")
def answer_call(patient_id: int, conn: Conn, services: Services, now: Now, by_patient: bool = False):
    providers = {"nghe": services.stt.name, "noi": services.tts.name, "hieu": services.llm.model}
    try:
        call_id = service.start_call(conn, patient_id, now, providers, by_patient)
    except service.CallError as e:
        raise HTTPException(404, str(e)) from None
    return call_view(conn, call_id, now)


@router.post("/patients/{patient_id}/decline")
def decline_call(patient_id: int, conn: Conn, now: Now):
    try:
        return {"alert_created": service.decline_call(conn, patient_id, now)}
    except service.CallError as e:
        raise HTTPException(409, str(e)) from None


@router.get("/calls/{call_id}")
def get_call(call_id: int, conn: Conn, now: Now):
    return call_view(conn, call_id, now)


@router.post("/calls/{call_id}/turns")
def add_turn(call_id: int, body: TurnIn, conn: Conn, services: Services, config: Config, now: Now):
    text = body.text.strip()
    try:
        state = service.add_turn(
            conn, services.llm, call_id, text, now, expected_turn=body.expected_turn, source=body.source,
            timing=service.Timing(**body.timing.model_dump()) if body.timing else None,
            ai_timing=service.Timing(**body.ai_timing.model_dump()) if body.ai_timing else None,
        )
    except service.TurnConflict as e:
        raise HTTPException(409, str(e)) from None
    except service.CallError as e:
        raise HTTPException(400, str(e)) from None
    if state.recording_revoked:
        delete_audio(conn, config, call_id)
    return call_view(conn, call_id, now)


def delete_audio(conn: sqlite3.Connection, config: Config, call_id: int) -> None:
    """Người bệnh đổi ý giữa cuộc: xóa cả những đoạn đã ghi trước đó."""
    with transaction(conn):
        rows = conn.execute("DELETE FROM audio_clips WHERE call_id = ? RETURNING file", (call_id,)).fetchall()
    for row in rows:
        (config.audio_dir / row["file"]).unlink(missing_ok=True)


@router.post("/calls/{call_id}/end")
def end_call(call_id: int, conn: Conn, now: Now):
    try:
        service.end_call(conn, call_id, now)
    except service.CallError as e:
        raise HTTPException(404, str(e)) from None
    return call_view(conn, call_id, now)


async def _read_wav(request: Request) -> tuple[bytes, int]:
    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > MAX_AUDIO_BYTES:
            raise HTTPException(413, "Đoạn ghi âm quá dài")
    try:
        with wave.open(io.BytesIO(bytes(data))) as w:
            return bytes(data), int(w.getnframes() * 1000 / w.getframerate())
    except (wave.Error, EOFError, ZeroDivisionError):
        raise HTTPException(415, "Chỉ nhận âm thanh WAV") from None


@router.post("/calls/{call_id}/transcribe")
async def transcribe(call_id: int, request: Request, conn: Conn, services: Services):
    """Đổi tiếng nói thành chữ khi bộ nghe chạy ở máy chủ. Tiếng chỉ nằm trong bộ nhớ, không ghi xuống đĩa."""
    call = conn.execute("SELECT ended_at FROM calls WHERE id = ?", (call_id,)).fetchone()
    if call is None:
        raise HTTPException(404, "Không có cuộc gọi này")
    if call["ended_at"]:
        raise HTTPException(400, "Cuộc gọi đã kết thúc")
    data, _ = await _read_wav(request)
    try:
        return {"text": (await run_in_threadpool(services.stt.transcribe, data, "audio/wav")).text}
    except AdapterError as e:
        raise HTTPException(502, str(e)) from None


@router.get("/calls/{call_id}/speech/{turn_no}")
def speech(call_id: int, turn_no: int, conn: Conn, services: Services):
    """Tiếng đọc câu của AI. Chỉ đọc đúng câu đã lưu, không nhận chữ tùy ý. 204 là nhà cung cấp này không tạo tiếng."""
    row = conn.execute("SELECT text FROM turns WHERE call_id = ? AND turn_no = ? AND speaker = 'ai'", (call_id, turn_no)).fetchone()
    if row is None:
        raise HTTPException(404, "Không có câu này")
    try:
        said = services.tts.speak(row["text"])
    except AdapterError as e:
        raise HTTPException(502, str(e)) from None
    if said.audio is None:
        return Response(status_code=204)
    return Response(said.audio, media_type=said.mime, headers={"Cache-Control": "no-store"})


@router.put("/calls/{call_id}/audio/{turn_no}", status_code=201)
async def upload_audio(call_id: int, turn_no: int, clip_start_ms: int, request: Request, conn: Conn, config: Config):
    """Nhận tiếng nói của một lượt. Chưa đồng ý ghi âm thì từ chối, không ghi gì xuống đĩa."""
    call = conn.execute("SELECT recording_allowed FROM calls WHERE id = ?", (call_id,)).fetchone()
    turn = conn.execute(
        "SELECT speaker, slot FROM turns WHERE call_id = ? AND turn_no = ?", (call_id, turn_no)
    ).fetchone()
    if call is None or turn is None or turn["speaker"] != "nguoi_benh":
        raise HTTPException(404, "Không có lượt nói này")
    if not call["recording_allowed"] or turn["slot"] in ("greet", "consent"):
        raise HTTPException(403, "Người bệnh chưa đồng ý ghi âm")
    if clip_start_ms < 0:
        raise HTTPException(422, "clip_start_ms không hợp lệ")

    data, duration_ms = await _read_wav(request)

    config.audio_dir.mkdir(parents=True, exist_ok=True)
    name = f"{call_id}-{turn_no}.wav"
    (config.audio_dir / name).write_bytes(data)
    with transaction(conn):
        # Kiểm tra lại: người bệnh có thể vừa rút lại đồng ý trong lúc tiếng đang gửi lên.
        if not conn.execute("SELECT recording_allowed FROM calls WHERE id = ?", (call_id,)).fetchone()[0]:
            (config.audio_dir / name).unlink(missing_ok=True)
            raise HTTPException(403, "Người bệnh chưa đồng ý ghi âm")
        conn.execute(
            "INSERT OR REPLACE INTO audio_clips (call_id, turn_no, file, clip_start_ms, duration_ms) VALUES (?, ?, ?, ?, ?)",
            (call_id, turn_no, name, clip_start_ms, duration_ms),
        )
    return {"duration_ms": duration_ms}


@router.get("/calls/{call_id}/audio/{turn_no}")
def get_audio(call_id: int, turn_no: int, conn: Conn, config: Config):
    row = conn.execute("SELECT file FROM audio_clips WHERE call_id = ? AND turn_no = ?", (call_id, turn_no)).fetchone()
    if row is None or not (config.audio_dir / row["file"]).exists():
        raise HTTPException(404, "Lượt nói này không có ghi âm")
    return FileResponse(config.audio_dir / row["file"], media_type="audio/wav", headers={"Cache-Control": "no-store"})
