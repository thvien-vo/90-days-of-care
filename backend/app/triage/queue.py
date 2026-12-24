"""Danh sách "Ai cần gọi trước" và các thao tác của điều dưỡng."""

import json
import sqlite3
from datetime import datetime

from app.db import insert
from app.models.extraction import Level
from app.schedule.service import iso

STAFF = ["Điều dưỡng Lan", "Điều dưỡng Minh", "Dược sĩ Hà"]  # Tên giả lập, bản demo chưa có đăng nhập.


def sort_queue(items: list[dict]) -> list[dict]:
    """Đỏ, Nghi Đỏ, Vàng, rồi Xanh. Cùng mức thì ai chờ lâu hơn lên trước."""
    return sorted(items, key=lambda i: (-Level(i["level"]).rank, i["since"], i["patient_id"]))


def build_queue(conn: sqlite3.Connection) -> dict:
    waiting, handled, stable = [], [], []
    for p in conn.execute("SELECT * FROM patients ORDER BY id").fetchall():
        base = {"patient_id": p["id"], "name": f"{p['pronoun']} {p['name']}", "age": p["age"], "condition": p["condition"]}
        alerts = open_alerts(conn, p["id"])
        if alerts:
            waiting.append(base | _summary(conn, alerts))
            continue
        last = conn.execute(
            "SELECT * FROM calls WHERE patient_id = ? AND ended_at IS NOT NULL AND level IS NOT NULL ORDER BY ended_at DESC, id DESC LIMIT 1",
            (p["id"],),
        ).fetchone()
        done = conn.execute(
            "SELECT resolved_at, resolved_by, level FROM alerts WHERE patient_id = ? ORDER BY resolved_at DESC LIMIT 1", (p["id"],)
        ).fetchone()
        if done and (last is None or done["resolved_at"] >= last["ended_at"]):
            handled.append(base | {"at": done["resolved_at"], "by": done["resolved_by"], "level": done["level"]})
        elif last:
            reasons = [r["text"] for r in json.loads(last["reasons"])]
            stable.append(base | {"at": last["ended_at"], "level": last["level"], "reasons": reasons})
    return {
        "waiting": sort_queue(waiting),
        "handled": sorted(handled, key=lambda i: i["at"], reverse=True),
        "stable": sorted(stable, key=lambda i: i["at"], reverse=True),
    }


def open_alerts(conn: sqlite3.Connection, patient_id: int) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM alerts WHERE patient_id = ? AND resolved_at IS NULL ORDER BY created_at, id", (patient_id,)
    ).fetchall()


def _summary(conn: sqlite3.Connection, alerts: list[sqlite3.Row]) -> dict:
    level = max((Level(a["level"]) for a in alerts), key=lambda v: v.rank)
    same_level = [a for a in alerts if a["level"] == level]
    reasons = [r | {"evidence": evidence(conn, a["call_id"], r.get("turn_no"))} for a in alerts for r in json.loads(a["reasons"])]
    reasons.sort(key=lambda r: -Level(r["level"]).rank)
    changed = conn.execute(
        "SELECT staff, detail, at FROM staff_actions WHERE patient_id = ? AND kind = 'doi_muc' AND at >= ? ORDER BY id DESC LIMIT 1",
        (alerts[0]["patient_id"], alerts[0]["created_at"]),
    ).fetchone()
    in_call = conn.execute(
        "SELECT 1 FROM calls WHERE patient_id = ? AND ended_at IS NULL", (alerts[0]["patient_id"],)
    ).fetchone()
    return {
        "level": level.value, "since": min(a["created_at"] for a in same_level), "alert_ids": [a["id"] for a in alerts],
        "urgent_unseen": [a["id"] for a in alerts if a["level"] in (Level.DO, Level.NGHI_DO) and a["seen_at"] is None],
        "seen": next(({"by": a["seen_by"], "at": a["seen_at"]} for a in reversed(alerts) if a["seen_at"]), None),
        "reasons": reasons, "changed": dict(changed) if changed else None, "in_call": in_call is not None,
    }


def evidence(conn: sqlite3.Connection, call_id: int | None, turn_no: int | None) -> dict | None:
    """Chỗ nghe lại: đoạn [start_ms, end_ms) của lượt nói. clip là None khi không có ghi âm."""
    if call_id is None or turn_no is None:
        return None
    row = conn.execute(
        "SELECT t.start_ms, t.end_ms, a.clip_start_ms, a.duration_ms FROM turns t LEFT JOIN audio_clips a "
        "ON a.call_id = t.call_id AND a.turn_no = t.turn_no WHERE t.call_id = ? AND t.turn_no = ?", (call_id, turn_no)
    ).fetchone()
    if row is None:
        return None
    clip = None
    if row["clip_start_ms"] is not None:
        clip = {
            "from_ms": max(0, row["start_ms"] - row["clip_start_ms"]),
            "to_ms": min(row["duration_ms"], max(0, row["end_ms"] - row["clip_start_ms"])),
        }
    return {"call_id": call_id, "turn_no": turn_no, "start_ms": row["start_ms"], "end_ms": row["end_ms"], "clip": clip}


def mark_seen(conn: sqlite3.Connection, patient_id: int, alert_ids: list[int], staff: str, now: datetime) -> int:
    """Người trực bấm "Tôi đã nhận": tắt chuông, cảnh báo vẫn mở tới khi gọi xong. Người bấm trước được ghi tên."""
    count = 0
    for alert_id in alert_ids:
        count += conn.execute(
            "UPDATE alerts SET seen_at = ?, seen_by = ? WHERE id = ? AND patient_id = ? AND seen_at IS NULL AND resolved_at IS NULL",
            (iso(now), staff, alert_id, patient_id),
        ).rowcount
    if count:
        insert(conn, "staff_actions", patient_id=patient_id, staff=staff, kind="nhan_ca", at=iso(now))
    return count


def mark_called(conn: sqlite3.Connection, patient_id: int, alert_ids: list[int], staff: str, note: str, now: datetime) -> int:
    """Đóng đúng các cảnh báo điều dưỡng đang nhìn thấy. Cảnh báo mới tới sau đó vẫn mở."""
    level = _level_of(conn, patient_id, alert_ids)
    count = 0
    for alert_id in alert_ids:
        count += conn.execute(
            "UPDATE alerts SET resolved_at = ?, resolved_by = ? WHERE id = ? AND patient_id = ? AND resolved_at IS NULL",
            (iso(now), staff, alert_id, patient_id),
        ).rowcount
    if count:
        insert(conn, "staff_actions", patient_id=patient_id, staff=staff, kind="da_goi", detail=note, level_from=level, at=iso(now))
    return count


def change_level(
    conn: sqlite3.Connection, patient_id: int, alert_ids: list[int], level: Level, reason: str, staff: str, now: datetime
) -> None:
    """Chỉ nhân viên y tế được đổi mức, kể cả hạ. Luôn lưu ai đổi, lúc nào, vì sao."""
    before = _level_of(conn, patient_id, alert_ids)
    if before is None:
        item = {"code": "dieu_duong", "level": level.value, "text": f"{staff} đặt mức: {reason}", "quote": None, "turn_no": None}
        insert(
            conn, "alerts", patient_id=patient_id, level=level.value, reasons=json.dumps([item], ensure_ascii=False), created_at=iso(now),
        )
    for alert_id in alert_ids:
        conn.execute(
            "UPDATE alerts SET level = ? WHERE id = ? AND patient_id = ? AND resolved_at IS NULL", (level.value, alert_id, patient_id)
        )
    insert(
        conn, "staff_actions", patient_id=patient_id, staff=staff, kind="doi_muc", detail=reason, level_from=before or "xanh",
        level_to=level.value, at=iso(now),
    )


def _level_of(conn, patient_id: int, alert_ids: list[int]) -> str | None:
    levels = [Level(a["level"]) for a in open_alerts(conn, patient_id) if a["id"] in alert_ids]
    return max(levels, key=lambda v: v.rank).value if levels else None
