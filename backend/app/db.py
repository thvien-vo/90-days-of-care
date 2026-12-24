"""SQLite: tạo bảng và mở kết nối."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

SCHEMA_VERSION = 3
SCHEMA = """
CREATE TABLE IF NOT EXISTS patients (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  pronoun TEXT NOT NULL CHECK (pronoun IN ('bà', 'ông')),
  age INTEGER NOT NULL,
  condition TEXT NOT NULL,
  start_date TEXT NOT NULL,
  call_time TEXT NOT NULL,
  family TEXT,
  is_simulated INTEGER NOT NULL DEFAULT 1 CHECK (is_simulated = 1)
);
CREATE TABLE IF NOT EXISTS prescriptions (
  id INTEGER PRIMARY KEY,
  patient_id INTEGER NOT NULL REFERENCES patients(id),
  drug TEXT NOT NULL,
  dose TEXT NOT NULL,
  days INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS scheduled_calls (
  id INTEGER PRIMARY KEY,
  patient_id INTEGER NOT NULL REFERENCES patients(id),
  day INTEGER NOT NULL,
  at TEXT NOT NULL,
  minutes INTEGER NOT NULL,
  kind TEXT NOT NULL,
  remind_revisit INTEGER NOT NULL DEFAULT 0,
  status TEXT NOT NULL DEFAULT 'cho_goi' CHECK (status IN ('cho_goi', 'dang_goi', 'hoan_thanh', 'lo', 'hen_lai')),
  rescheduled_from INTEGER REFERENCES scheduled_calls(id)
);
CREATE TABLE IF NOT EXISTS calls (
  id INTEGER PRIMARY KEY,
  patient_id INTEGER NOT NULL REFERENCES patients(id),
  scheduled_call_id INTEGER REFERENCES scheduled_calls(id),
  started_at TEXT NOT NULL,
  ended_at TEXT,
  outcome TEXT,
  level TEXT CHECK (level IN ('xanh', 'vang', 'nghi_do', 'do')),
  reasons TEXT NOT NULL DEFAULT '[]',
  recording_allowed INTEGER,
  session TEXT NOT NULL,
  providers TEXT NOT NULL DEFAULT '{}',
  started_by TEXT NOT NULL DEFAULT 'ai' CHECK (started_by IN ('ai', 'nguoi_benh'))
);
CREATE TABLE IF NOT EXISTS turns (
  id INTEGER PRIMARY KEY,
  call_id INTEGER NOT NULL REFERENCES calls(id),
  turn_no INTEGER NOT NULL,
  speaker TEXT NOT NULL CHECK (speaker IN ('ai', 'nguoi_benh')),
  text TEXT NOT NULL,
  slot TEXT NOT NULL DEFAULT '',
  source TEXT NOT NULL DEFAULT 'chu',
  start_ms INTEGER NOT NULL,
  end_ms INTEGER NOT NULL CHECK (end_ms >= start_ms),
  UNIQUE (call_id, turn_no)
);
CREATE TABLE IF NOT EXISTS audio_clips (
  id INTEGER PRIMARY KEY,
  call_id INTEGER NOT NULL REFERENCES calls(id),
  turn_no INTEGER NOT NULL,
  file TEXT NOT NULL,
  clip_start_ms INTEGER NOT NULL,
  duration_ms INTEGER NOT NULL,
  UNIQUE (call_id, turn_no)
);
CREATE TABLE IF NOT EXISTS extractions (
  call_id INTEGER PRIMARY KEY REFERENCES calls(id),
  data TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS memories (
  id INTEGER PRIMARY KEY,
  patient_id INTEGER NOT NULL REFERENCES patients(id),
  call_id INTEGER REFERENCES calls(id),
  text TEXT NOT NULL,
  sentiment TEXT NOT NULL CHECK (sentiment IN ('vui', 'trung_tinh', 'buon')),
  follow_up TEXT,
  created_at TEXT NOT NULL,
  asked_at TEXT
);
CREATE TABLE IF NOT EXISTS alerts (
  id INTEGER PRIMARY KEY,
  patient_id INTEGER NOT NULL REFERENCES patients(id),
  call_id INTEGER REFERENCES calls(id),
  level TEXT NOT NULL CHECK (level IN ('xanh', 'vang', 'nghi_do', 'do')),
  reasons TEXT NOT NULL,
  created_at TEXT NOT NULL,
  seen_at TEXT,
  seen_by TEXT,
  resolved_at TEXT,
  resolved_by TEXT
);
CREATE TABLE IF NOT EXISTS consents (
  id INTEGER PRIMARY KEY,
  patient_id INTEGER NOT NULL REFERENCES patients(id),
  call_id INTEGER REFERENCES calls(id),
  kind TEXT NOT NULL CHECK (kind IN ('ghi_am', 'nhan_nguoi_nha', 'nhan_cuoc_goi')),
  granted INTEGER NOT NULL,
  at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS staff_actions (
  id INTEGER PRIMARY KEY,
  patient_id INTEGER REFERENCES patients(id),
  staff TEXT NOT NULL,
  kind TEXT NOT NULL CHECK (kind IN ('da_goi', 'ghi_chu', 'doi_muc', 'xoa_tri_nho', 'kiem_tra_radar', 'nhan_ca', 'nhap_don')),
  detail TEXT NOT NULL DEFAULT '',
  level_from TEXT,
  level_to TEXT,
  at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS family_messages (
  call_id INTEGER PRIMARY KEY REFERENCES calls(id),
  recipient TEXT NOT NULL,
  text TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS radar_people (
  id INTEGER PRIMARY KEY,
  patient_id INTEGER UNIQUE REFERENCES patients(id),
  drug TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS radar_events (
  person_id INTEGER NOT NULL REFERENCES radar_people(id),
  symptom TEXT NOT NULL,
  call_id INTEGER REFERENCES calls(id),
  PRIMARY KEY (person_id, symptom)
);
CREATE TABLE IF NOT EXISTS radar_reviews (
  drug TEXT NOT NULL,
  symptom TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('chua_kiem_tra', 'dang_kiem_tra', 'da_kiem_tra')),
  note TEXT NOT NULL DEFAULT '',
  staff TEXT NOT NULL,
  at TEXT NOT NULL,
  cases INTEGER NOT NULL,
  PRIMARY KEY (drug, symptom)
);
CREATE INDEX IF NOT EXISTS ix_sched_patient ON scheduled_calls(patient_id, at);
CREATE INDEX IF NOT EXISTS ix_calls_patient ON calls(patient_id);
CREATE INDEX IF NOT EXISTS ix_alerts_open ON alerts(patient_id, resolved_at);
"""

TABLES = [
    "radar_reviews", "radar_events", "radar_people", "staff_actions", "family_messages", "consents", "alerts", "memories", "extractions",
    "audio_clips", "turns", "calls", "scheduled_calls", "prescriptions", "patients",
]


def connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=30, check_same_thread=False, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA synchronous = NORMAL")
    return conn


def create_tables(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")


def set_aside_old(path: Path) -> Path | None:
    """Dữ liệu tạo bằng cấu trúc bảng cũ: cất sang file khác rồi tạo lại, không xóa."""
    if not path.exists():
        return None
    conn = sqlite3.connect(path)
    try:
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        has_tables = conn.execute("SELECT COUNT(*) FROM sqlite_master WHERE type = 'table'").fetchone()[0] > 0
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    finally:
        conn.close()
    if version == SCHEMA_VERSION or not has_tables:
        return None
    count = 1
    while (kept := path.with_name(f"{path.stem}-cu-{count}.db")).exists():
        count += 1
    path.replace(kept)
    return kept


@contextmanager
def transaction(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Ghi trọn gói: có lỗi giữa chừng thì không lưu gì."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    conn.execute("COMMIT")


def insert(conn: sqlite3.Connection, table: str, **values) -> int:
    columns = ", ".join(values)
    marks = ", ".join("?" for _ in values)
    return conn.execute(f"INSERT INTO {table} ({columns}) VALUES ({marks})", tuple(values.values())).lastrowid
