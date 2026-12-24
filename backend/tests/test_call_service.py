import json
from datetime import date, datetime, timedelta

import pytest

from app import db
from app.adapters.llm_mock import MockLLM
from app.agent import service
from app.agent.flow import NewMemory
from app.agent.memory import pick_for_next_call, save
from app.seed import seed
from app.triage.queue import build_queue

NOW = datetime(2027, 1, 21, 8, 0)
LLM = MockLLM()
DEMO = [
    "Ừ, bà nghe đây.", "Được, cháu ghi đi.", "Bà uống đều mà.",
    "Thi xong rồi. Mà mấy bữa nay bà chóng mặt, uống thuốc vào là bị.",
    "Từ ba hôm trước.", "Ừ, uống xong là chóng mặt.", "Không, không đau ngực, không khó thở.", "Không, cảm ơn cháu.",
]


@pytest.fixture
def conn(tmp_path):
    c = db.connect(tmp_path / "t.db")
    seed(c, date(2027, 1, 21))
    yield c
    c.close()


def call(conn, lines, patient_id=1, now=NOW):
    call_id = service.start_call(conn, patient_id, now)
    for line in lines:
        service.add_turn(conn, LLM, call_id, line, now)
    return call_id


def one(conn, sql, *args):
    return conn.execute(sql, args).fetchone()


def test_demo_luu_du_va_tao_canh_bao_vang(conn):
    call_id = call(conn, DEMO)
    row = one(conn, "SELECT * FROM calls WHERE id = ?", call_id)
    assert (row["outcome"], row["level"], row["recording_allowed"]) == ("hoan_thanh", "vang", 1)
    alert = one(conn, "SELECT * FROM alerts WHERE call_id = ?", call_id)
    reason = json.loads(alert["reasons"])[0]
    turn = one(conn, "SELECT * FROM turns WHERE call_id = ? AND turn_no = ?", call_id, reason["turn_no"])
    assert alert["level"] == "vang" and turn["speaker"] == "nguoi_benh" and "chóng mặt" in turn["text"]
    assert one(conn, "SELECT status FROM scheduled_calls WHERE id = ?", row["scheduled_call_id"])[0] == "hoan_thanh"
    assert one(conn, "SELECT COUNT(*) FROM scheduled_calls WHERE patient_id = 1 AND kind = 'goi_lai_som' AND day = 22")[0] == 1
    assert one(conn, "SELECT asked_at FROM memories WHERE patient_id = 1")[0], "chuyện đã hỏi thì lần sau không hỏi lại"


def test_luot_noi_co_moc_thoi_gian_tang_dan(conn):
    call_id = call(conn, DEMO)
    rows = conn.execute("SELECT start_ms, end_ms FROM turns WHERE call_id = ? ORDER BY turn_no", (call_id,)).fetchall()
    assert all(r["end_ms"] >= r["start_ms"] for r in rows)
    assert [r["start_ms"] for r in rows] == sorted(r["start_ms"] for r in rows)


def test_bao_do_ngay_giua_cuoc_goi(conn):
    call_id = call(conn, ["Ừ", "Bà đau ngực quá"])
    assert one(conn, "SELECT ended_at FROM calls WHERE id = ?", call_id)[0] is None
    assert one(conn, "SELECT level FROM alerts WHERE call_id = ?", call_id)[0] == "do"
    service.add_turn(conn, LLM, call_id, "bà khó thở nữa", NOW)
    alerts = conn.execute("SELECT * FROM alerts WHERE call_id = ?", (call_id,)).fetchall()
    assert len(alerts) == 1 and "khó thở" in alerts[0]["reasons"] and "đau ngực" in alerts[0]["reasons"]


class Suspicious(MockLLM):
    def extract(self, request):
        out = json.loads(super().extract(request))
        out["red_flags"] = [{"code": "kho_tho", "quote": request.utterance}]
        return json.dumps(out)


def test_hoi_lai_dau_hieu_khan_ma_mat_tin_hieu_thi_bao_som(conn):
    call_id = service.start_call(conn, 1, NOW)
    service.add_turn(conn, Suspicious(), call_id, "Bà thấy sao sao", NOW)
    service.close_stale(conn, NOW + timedelta(minutes=1))
    assert one(conn, "SELECT COUNT(*) FROM alerts")[0] == 0
    service.close_stale(conn, NOW + timedelta(minutes=3))
    alert = one(conn, "SELECT * FROM alerts WHERE call_id = ?", call_id)
    assert alert["level"] == "nghi_do" and "Gọi kiểm tra ngay" in alert["reasons"]
    item = build_queue(conn)["waiting"][0]
    assert item["level"] == "nghi_do" and item["urgent_unseen"] == [alert["id"]]


def test_ca_do_da_xu_ly_thi_khong_tao_lai(conn):
    call_id = call(conn, ["Ừ", "Bà đau ngực quá"])
    conn.execute("UPDATE alerts SET resolved_at = 'x'")
    service.end_call(conn, call_id, NOW)
    assert one(conn, "SELECT COUNT(*) FROM alerts")[0] == 1


def test_ban_thi_hen_lai_va_khong_canh_bao(conn):
    call(conn, ["Bà đang bận", "3 giờ chiều"])
    new = one(conn, "SELECT * FROM scheduled_calls WHERE patient_id = 1 AND rescheduled_from IS NOT NULL")
    assert (new["at"], new["status"]) == ("2027-01-21T15:00:00", "cho_goi")
    assert one(conn, "SELECT COUNT(*) FROM alerts")[0] == 0


def test_tu_choi_ghi_am_duoc_luu(conn):
    call_id = call(conn, ["Ừ", "Không, đừng ghi"])
    assert one(conn, "SELECT recording_allowed FROM calls WHERE id = ?", call_id)[0] == 0
    assert one(conn, "SELECT granted FROM consents WHERE call_id = ?", call_id)[0] == 0


def test_tu_choi_nghe_3_lan_thi_canh_bao(conn):
    assert service.decline_call(conn, 3, NOW) is True, "bà Sáu đã lỡ 2 cuộc"
    assert service.decline_call(conn, 1, NOW) is False


def test_tai_lai_trang_van_la_cuoc_cu(conn):
    call_id = call(conn, ["Ừ"])
    assert service.start_call(conn, 1, NOW + timedelta(minutes=1)) == call_id


def test_gui_trung_luot_noi_thi_bao_xung_dot(conn):
    call_id = service.start_call(conn, 1, NOW)
    service.add_turn(conn, LLM, call_id, "Ừ", NOW, expected_turn=1)
    with pytest.raises(service.TurnConflict):
        service.add_turn(conn, LLM, call_id, "Ừ", NOW, expected_turn=1)


def test_dong_trinh_duyet_thi_sau_10_phut_tu_chot(conn):
    call_id = call(conn, ["Ừ", "Ừ"])
    service.close_stale(conn, NOW + timedelta(minutes=5))
    assert one(conn, "SELECT ended_at FROM calls WHERE id = ?", call_id)[0] is None
    service.close_stale(conn, NOW + timedelta(minutes=30))
    assert one(conn, "SELECT level FROM calls WHERE id = ?", call_id)[0] == "vang"


def test_nghe_may_ma_khong_noi_gi_thi_tinh_la_lo(conn):
    call_id = service.start_call(conn, 1, NOW)
    service.end_call(conn, call_id, NOW)
    service.end_call(conn, call_id, NOW)
    row = one(conn, "SELECT * FROM calls WHERE id = ?", call_id)
    assert one(conn, "SELECT status FROM scheduled_calls WHERE id = ?", row["scheduled_call_id"])[0] == "lo"


def test_con_quen_thuoc_ngay_14_thi_keo_dai_lich(conn):
    call(conn, ["Ừ", "Ừ", "Bà quên", "Hai hôm", "Con gái về rồi", "Khỏe", "Không"], patient_id=7)
    days = [r["day"] for r in conn.execute("SELECT day FROM scheduled_calls WHERE patient_id = 7 AND kind = 'nhac_them' ORDER BY day")]
    assert days == [15, 16, 17, 18, 19, 20]


def test_tri_nho_toi_da_5_va_khong_khoi_chuyen_buon(conn):
    assert pick_for_next_call(conn, 5) is None, "bà Mận chỉ có chuyện buồn"
    save(conn, 5, 1, [NewMemory(text=f"chuyện {i}", sentiment="vui") for i in range(7)], "2027-01-21")
    texts = [r["text"] for r in conn.execute("SELECT text FROM memories WHERE patient_id = 5 ORDER BY id")]
    assert texts == [f"chuyện {i}" for i in range(2, 7)]
    assert pick_for_next_call(conn, 5).text == "chuyện 6"


def test_buon_hai_cuoc_lien_thi_vang(conn):
    call(conn, ["Ừ", "Ừ", "Uống đều, mà bà buồn", "Mới hôm nay thôi", "Thi xong rồi", "Bình thường", "Không"])
    assert one(conn, "SELECT level FROM calls ORDER BY id DESC")[0] == "xanh"
    call_id = call(conn, ["Ừ", "Ừ", "Uống đều, mà bà buồn", "Mới thôi", "Bình thường", "Không"], now=NOW + timedelta(days=1))
    assert "Buồn kéo dài" in one(conn, "SELECT reasons FROM calls WHERE id = ?", call_id)[0]
