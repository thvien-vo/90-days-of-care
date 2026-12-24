"""Radar trong cơ sở dữ liệu: đếm người theo thuốc và triệu chứng. Mỗi người chỉ đếm một lần cho mỗi triệu chứng."""

import sqlite3
from datetime import datetime

from app.db import insert
from app.models.extraction import RED_FLAG_LABELS, CallExtraction, RedFlag
from app.radar.stats import MIN_CASES, MIN_CHI2, MIN_PRR, Table, chi_square, is_signal, prr
from app.schedule.service import iso

# Dữ liệu giả lập 1.040 người: tổng số người và số ca từng triệu chứng theo thuốc.
# Thuốc A có 8/40 ca chóng mặt, các thuốc khác cộng lại 20/1.000.
COHORT: dict[str, tuple[int, dict[str, int]]] = {
    "Thuốc A": (40, {"chóng mặt": 8, "mệt mỏi": 2}),
    "Thuốc B": (300, {"chóng mặt": 6, "đau đầu": 7, "ho khan": 5, "mệt mỏi": 4}),
    "Thuốc C": (400, {"chóng mặt": 9, "buồn nôn": 9, "tiêu chảy": 6, "đau đầu": 6, "ho khan": 5, "mệt mỏi": 6}),
    "Thuốc D": (300, {"chóng mặt": 5, "buồn nôn": 6, "phù chân": 2, "đau đầu": 6, "ho khan": 4, "mệt mỏi": 5}),
}


def seed_cohort(conn: sqlite3.Connection) -> None:
    """Người bệnh trong bản demo nằm sẵn trong 1.040 người, lúc đầu chưa có triệu chứng."""
    for drug, (total, symptoms) in COHORT.items():
        patients = conn.execute("SELECT DISTINCT patient_id FROM prescriptions WHERE drug = ? ORDER BY patient_id", (drug,)).fetchall()
        for p in patients:
            insert(conn, "radar_people", patient_id=p["patient_id"], drug=drug)
        ids = [insert(conn, "radar_people", drug=drug) for _ in range(total - len(patients))]
        cases = [s for s, count in symptoms.items() for _ in range(count)]
        for person_id, symptom in zip(ids, cases):
            insert(conn, "radar_events", person_id=person_id, symptom=symptom)


def add_person(conn: sqlite3.Connection, patient_id: int, drug: str) -> None:
    insert(conn, "radar_people", patient_id=patient_id, drug=drug)


def record_call(conn: sqlite3.Connection, patient_id: int, call_id: int, x: CallExtraction) -> None:
    """Cộng triệu chứng của cuộc gọi vừa xong. Người này đã có triệu chứng đó thì không cộng nữa."""
    person = conn.execute("SELECT id FROM radar_people WHERE patient_id = ?", (patient_id,)).fetchone()
    if person is None:
        return
    names = [s.name for s in x.symptoms] + [RED_FLAG_LABELS[f.code] for f in x.red_flags if f.code != RedFlag.TUYET_VONG]
    for name in names:
        conn.execute("INSERT OR IGNORE INTO radar_events (person_id, symptom, call_id) VALUES (?, ?, ?)", (person["id"], name, call_id))


def scan(conn: sqlite3.Connection) -> list[dict]:
    """Mọi cặp thuốc và triệu chứng đang có ca. Tín hiệu lên đầu."""
    people = dict(conn.execute("SELECT drug, COUNT(*) FROM radar_people GROUP BY drug").fetchall())
    counts = {
        (r["drug"], r["symptom"]): r for r in conn.execute(
            "SELECT p.drug, e.symptom, COUNT(*) n, COUNT(e.call_id) from_calls FROM radar_events e "
            "JOIN radar_people p ON p.id = e.person_id GROUP BY p.drug, e.symptom"
        )
    }
    reviews = {(r["drug"], r["symptom"]): dict(r) for r in conn.execute("SELECT * FROM radar_reviews")}
    everyone = sum(people.values())
    out = []
    for (drug, symptom), row in counts.items():
        a = row["n"]
        c = sum(r["n"] for (other, s), r in counts.items() if s == symptom and other != drug)
        t = Table(a, people[drug] - a, c, everyone - people[drug] - c)
        ratio, chi2 = prr(t), chi_square(t)
        out.append({
            "drug": drug, "symptom": symptom, "a": t.a, "b": t.b, "c": t.c, "d": t.d, "prr": ratio, "chi2": chi2,
            "signal": is_signal(t), "enough_data": ratio is not None and chi2 is not None,
            "checks": {
                "cases": t.a >= MIN_CASES, "prr": ratio is not None and ratio >= MIN_PRR, "chi2": chi2 is not None and chi2 >= MIN_CHI2,
            },
            "from_calls": row["from_calls"], "review": reviews.get((drug, symptom)),
        })
    return sorted(out, key=lambda r: (not r["signal"], -(r["prr"] or 0), r["drug"], r["symptom"]))


def review(conn: sqlite3.Connection, drug: str, symptom: str, status: str, note: str, staff: str, now: datetime) -> None:
    cases = conn.execute(
        "SELECT COUNT(*) FROM radar_events e JOIN radar_people p ON p.id = e.person_id WHERE p.drug = ? AND e.symptom = ?", (drug, symptom)
    ).fetchone()[0]
    conn.execute(
        "INSERT OR REPLACE INTO radar_reviews (drug, symptom, status, note, staff, at, cases) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (drug, symptom, status, note, staff, iso(now), cases),
    )
    insert(conn, "staff_actions", staff=staff, kind="kiem_tra_radar", detail=f"{drug}, {symptom}: {status}. {note}".strip(), at=iso(now))
