import random
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_now
from app.main import app
from app.triage.queue import sort_queue
from tests.test_api_calls import DEMO_LINES, talk, wav

LAN = "Điều dưỡng Lan"


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def waiting(client):
    return client.get("/api/queue").json()["waiting"]


def alarm(client, patient, words="Ông đau ngực quá"):
    call = talk(client, ["Ừ", words], patient)
    client.post(f"/api/calls/{call['id']}/end")
    return call


def test_thu_tu_do_vang_xanh_roi_cho_lau_hon():
    items = [
        {"patient_id": 1, "level": "xanh", "since": "2027-01-21T06:00:00"},
        {"patient_id": 2, "level": "vang", "since": "2027-01-21T09:00:00"},
        {"patient_id": 3, "level": "vang", "since": "2027-01-21T08:00:00"},
        {"patient_id": 4, "level": "do", "since": "2027-01-21T10:00:00"},
        {"patient_id": 5, "level": "do", "since": "2027-01-21T09:30:00"},
    ]
    for seed in range(5):
        shuffled = random.Random(seed).sample(items, len(items))
        assert [i["patient_id"] for i in sort_queue(shuffled)] == [5, 4, 3, 2, 1]


def test_ca_do_den_sau_van_dung_dau(client):
    now = datetime.now()
    app.dependency_overrides[get_now] = lambda: now
    talk(client, DEMO_LINES)
    app.dependency_overrides[get_now] = lambda: now + timedelta(minutes=5)
    alarm(client, 2)
    assert [(i["patient_id"], i["level"]) for i in waiting(client)] == [(2, "do"), (1, "vang")]


def test_ca_do_len_bang_khi_cuoc_goi_chua_xong(client):
    talk(client, ["Ừ", "Ông đau ngực quá"], 2)
    item = waiting(client)[0]
    assert item["level"] == "do" and item["in_call"]


def test_bam_trieu_chung_thi_ra_dung_doan_ba_ke(client):
    call = client.post("/api/patients/1/call").json()
    at = 1000
    for line in DEMO_LINES:
        body = {"text": line, "expected_turn": call["turn_no"], "source": "giong_noi", "timing": {"start_ms": at, "end_ms": at + 2000}}
        call = client.post(f"/api/calls/{call['id']}/turns", json=body).json()
        if "chóng mặt, uống" in line:
            symptom_turn, symptom_start = call["turn_no"] - 1, at
            client.put(f"/api/calls/{call['id']}/audio/{symptom_turn}", params={"clip_start_ms": at - 700}, content=wav(4000))
        at += 5000
    evidence = waiting(client)[0]["reasons"][0]["evidence"]
    assert evidence == {
        "call_id": call["id"], "turn_no": symptom_turn, "start_ms": symptom_start, "end_ms": symptom_start + 2000,
        "clip": {"from_ms": 700, "to_ms": 2700},
    }


def test_khong_co_ghi_am_thi_noi_ro(client):
    talk(client, DEMO_LINES)
    reason = waiting(client)[0]["reasons"][0]
    assert reason["evidence"]["clip"] is None and "chóng mặt" in reason["quote"]


def test_da_goi_thi_roi_danh_sach_va_luu_ai_goi(client):
    talk(client, DEMO_LINES)
    ids = waiting(client)[0]["alert_ids"]
    body = {"staff": LAN, "alert_ids": ids, "note": "Đã hẹn bà đến khám"}
    assert client.post("/api/patients/1/called", json=body).status_code == 200
    queue = client.get("/api/queue").json()
    assert queue["waiting"] == [] and queue["handled"][0]["by"] == LAN
    action = client.get("/api/patients/1").json()["actions"][0]
    assert (action["kind"], action["staff"], action["detail"]) == ("da_goi", LAN, "Đã hẹn bà đến khám") and action["at"]
    assert client.post("/api/patients/1/called", json=body).status_code == 409


def test_canh_bao_moi_den_sau_khong_bi_dong_nham(client):
    talk(client, DEMO_LINES)
    seen = waiting(client)[0]["alert_ids"]
    alarm(client, 1, "Bà khó thở quá")
    client.post("/api/patients/1/called", json={"staff": LAN, "alert_ids": seen})
    assert waiting(client)[0]["level"] == "do"


def test_doi_muc_phai_co_ly_do_va_luu_lai(client):
    talk(client, DEMO_LINES)
    ids = waiting(client)[0]["alert_ids"]
    base = {"staff": LAN, "alert_ids": ids, "level": "xanh"}
    assert client.post("/api/patients/1/level", json=base | {"reason": "  "}).status_code == 422
    assert client.post("/api/patients/1/level", json=base | {"reason": "Bà đã đỡ", "staff": "Người lạ"}).status_code == 422
    assert client.post("/api/patients/1/level", json=base | {"reason": "Bà đã đỡ"}).status_code == 200
    item = waiting(client)[0]
    assert item["level"] == "xanh" and item["changed"]["staff"] == LAN
    action = client.get("/api/patients/1").json()["actions"][0]
    assert (action["level_from"], action["level_to"], action["detail"]) == ("vang", "xanh", "Bà đã đỡ")


def test_nang_muc_nguoi_dang_xanh(client):
    client.post("/api/patients/2/level", json={"staff": LAN, "alert_ids": [], "level": "vang", "reason": "Nghe giọng ông mệt"})
    assert waiting(client)[0]["patient_id"] == 2


def test_cuoc_xanh_moi_khong_xoa_canh_bao_vang_cu(client):
    talk(client, DEMO_LINES)
    talk(client, ["Ừ", "Ừ", "Uống đều", "Khỏe", "Không"])
    assert waiting(client)[0]["level"] == "vang"


def test_xoa_tri_nho(client):
    memory = client.get("/api/patients/1").json()["memories"][0]
    assert memory["text"] == "cháu ngoại sắp thi" and memory["call_id"]
    assert client.delete(f"/api/memories/{memory['id']}", params={"staff": LAN}).status_code == 200
    detail = client.get("/api/patients/1").json()
    assert detail["memories"] == [] and detail["actions"][0]["kind"] == "xoa_tri_nho"
    assert "thi" not in detail["actions"][0]["detail"]
    call = talk(client, ["Ừ", "Ừ", "Uống đều"])
    assert "Hôm trước" not in call["turns"][-1]["text"], "đã xóa thì AI không nhắc lại"


def test_chi_tiet_nguoi_benh(client):
    d = client.get("/api/patients/1").json()
    assert d["today_day"] == 21 and len(d["schedule"]) == 24 and len(d["calls"]) == 14
    assert client.post("/api/patients/1/notes", json={"staff": LAN, "note": "Gọi con gái bà"}).status_code == 201
    assert client.get("/api/patients/999").status_code == 404


def test_ca_do_phai_co_nguoi_bam_da_nhan(client):
    alarm(client, 2)
    item = waiting(client)[0]
    assert item["urgent_unseen"] and item["seen"] is None
    body = {"staff": LAN, "alert_ids": item["urgent_unseen"]}
    assert client.post("/api/patients/2/seen", json=body).status_code == 200
    item = waiting(client)[0]
    assert item["urgent_unseen"] == [] and item["seen"]["by"] == LAN
    assert item["level"] == "do"  # Nhận rồi vẫn phải gọi, không tự biến mất.
    assert client.post("/api/patients/2/seen", json=body).status_code == 409


def test_ca_vang_khong_keu_chuong(client):
    talk(client, DEMO_LINES)
    assert waiting(client)[0]["urgent_unseen"] == []
