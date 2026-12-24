from datetime import date, datetime, timedelta

import pytest

from app import db
from app.schedule import service
from app.seed import reset, seed

TODAY = date(2027, 1, 21)
NOW = datetime(2027, 1, 21, 9, 0)


@pytest.fixture
def conn(tmp_path):
    c = db.connect(tmp_path / "t.db")
    seed(c, TODAY)
    yield c
    c.close()


def dump(c):
    return {t: [tuple(r) for r in c.execute(f"SELECT * FROM {t} ORDER BY 1")] for t in db.TABLES}


def pending(c, patient_id):
    return c.execute(
        "SELECT * FROM scheduled_calls WHERE patient_id = ? AND status = 'cho_goi' ORDER BY at", (patient_id,)
    ).fetchall()


def test_ba_hoa_va_9_nguoi_khac(conn):
    rows = conn.execute("SELECT * FROM patients ORDER BY id").fetchall()
    assert len(rows) == 10
    assert (rows[0]["name"], rows[0]["age"], rows[0]["condition"]) == ("Hoa", 67, "Tăng huyết áp")
    assert conn.execute("SELECT text FROM memories WHERE patient_id = 1").fetchone()["text"] == "cháu ngoại sắp thi"


def test_ba_hoa_co_cuoc_goi_hom_nay(conn):
    assert pending(conn, 1)[0]["at"] == "2027-01-21T08:00:00"


def test_moi_nguoi_24_cuoc_78_phut(conn):
    for r in conn.execute("SELECT COUNT(*) n, SUM(minutes) m FROM scheduled_calls GROUP BY patient_id"):
        assert (r["n"], r["m"]) == (24, 78)


def test_seed_co_dinh_va_dat_lai_giong_het(conn, tmp_path):
    first = dump(conn)
    other = db.connect(tmp_path / "t2.db")
    seed(other, TODAY)
    assert dump(other) == first
    other.close()
    service.mark_missed(conn, pending(conn, 1)[0]["id"], NOW)
    reset(conn, TODAY)
    counts = {t: len(v) for t, v in dump(conn).items()}
    assert counts == {t: len(v) for t, v in first.items()}
    assert conn.execute("SELECT MIN(id) FROM patients").fetchone()[0] == 1


def test_chi_nhan_nguoi_benh_gia_lap(conn):
    with pytest.raises(Exception, match="CHECK"):
        conn.execute("UPDATE patients SET is_simulated = 0")


def test_ban_thi_hen_lai_khong_tinh_lo(conn):
    first = pending(conn, 1)[0]
    new_id = service.reschedule(conn, first["id"], NOW + timedelta(hours=6))
    new = conn.execute("SELECT * FROM scheduled_calls WHERE id = ?", (new_id,)).fetchone()
    assert (new["at"], new["minutes"], new["status"], new["rescheduled_from"]) == ("2027-01-21T15:00:00", 5, "cho_goi", first["id"])
    assert conn.execute("SELECT status FROM scheduled_calls WHERE id = ?", (first["id"],)).fetchone()[0] == "hen_lai"


def test_ba_sau_da_lo_2_cuoc_lo_them_1_thi_canh_bao(conn):
    calls = pending(conn, 3)
    assert service.mark_missed(conn, calls[0]["id"], NOW) is True
    alert = conn.execute("SELECT * FROM alerts WHERE patient_id = 3").fetchone()
    assert alert["level"] == "vang" and "Lỡ 3 cuộc" in alert["reasons"]
    assert service.mark_missed(conn, calls[1]["id"], NOW) is False, "không tạo cảnh báo trùng khi cái cũ chưa xử lý"


def test_hen_lai_xen_giua_khong_lam_mat_chuoi_lo(conn):
    first = pending(conn, 3)[0]
    new_id = service.reschedule(conn, first["id"], NOW + timedelta(hours=1))
    assert conn.execute("SELECT COUNT(*) FROM alerts").fetchone()[0] == 0
    assert service.mark_missed(conn, new_id, NOW) is True


def test_them_cuoc_nhac_va_goi_lai_som(conn):
    assert service.add_early_callback(conn, 1, NOW) == 22
    assert service.add_early_callback(conn, 1, NOW) is None, "không đặt trùng"
    assert service.add_extra_reminders(conn, 1, NOW) == [23, 24, 25, 26, 27]


def test_giao_dich_loi_thi_khong_luu_gi(conn):
    with pytest.raises(ZeroDivisionError):
        with db.transaction(conn):
            conn.execute("DELETE FROM memories")
            1 / 0
    assert conn.execute("SELECT COUNT(*) FROM memories").fetchone()[0] > 0


def test_du_lieu_cau_truc_cu_thi_cat_sang_ben_khong_xoa(tmp_path):
    import sqlite3

    path = tmp_path / "app.db"
    assert db.set_aside_old(path) is None
    for count in (1, 2):
        old = sqlite3.connect(path)
        old.execute("CREATE TABLE patients (ten TEXT)")
        old.commit()
        old.close()
        assert db.set_aside_old(path) == tmp_path / f"app-cu-{count}.db"
        assert not path.exists()
    new = db.connect(path)
    seed(new, TODAY)
    new.close()
    assert db.set_aside_old(path) is None and path.exists()
