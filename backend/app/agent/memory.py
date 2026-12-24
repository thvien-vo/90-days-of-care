"""Trí nhớ về người bệnh: tối đa 5 chuyện gần nhất, không tự khơi lại chuyện buồn."""

import sqlite3

from app.agent.flow import KnownMemory, NewMemory
from app.db import insert

MAX_MEMORIES = 5


def pick_for_next_call(conn: sqlite3.Connection, patient_id: int) -> KnownMemory | None:
    row = conn.execute(
        "SELECT * FROM memories WHERE patient_id = ? AND sentiment IN ('vui', 'trung_tinh') AND asked_at IS NULL ORDER BY id DESC LIMIT 1",
        (patient_id,),
    ).fetchone()
    return KnownMemory(id=row["id"], text=row["text"], follow_up=row["follow_up"]) if row else None


def save(conn: sqlite3.Connection, patient_id: int, call_id: int, items: list[NewMemory], at: str) -> None:
    for m in items:
        insert(conn, "memories", patient_id=patient_id, call_id=call_id, text=m.text, sentiment=m.sentiment, created_at=at)
    conn.execute(
        "DELETE FROM memories WHERE patient_id = ? AND id NOT IN (SELECT id FROM memories WHERE patient_id = ? ORDER BY id DESC LIMIT ?)",
        (patient_id, patient_id, MAX_MEMORIES),
    )


def mark_asked(conn: sqlite3.Connection, memory_id: int, at: str) -> None:
    conn.execute("UPDATE memories SET asked_at = ? WHERE id = ?", (at, memory_id))
