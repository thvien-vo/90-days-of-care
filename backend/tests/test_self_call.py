"""Người bệnh tự gọi, và tin nhắn soạn sẵn cho người nhà."""

import pytest
from fastapi.testclient import TestClient

from app.main import app

STORY = ["Mấy bữa nay bà chóng mặt."]
REPLIES = {
    "ghi âm": "Không, khỏi ghi.", "uống thuốc có đều": "Bà uống đều mà.", "từ khi nào": "Từ ba hôm trước.", "sau khi uống": "Không, lúc nào cũng vậy.",
    "đau ngực": "Không, không đau ngực, không khó thở.",
}


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def self_call(c, first, family, patient=1):
    """Trả lời theo câu AI vừa hỏi, để đổi thứ tự câu hỏi thì test vẫn đúng."""
    r = c.post(f"/api/patients/{patient}/call", params={"by_patient": True})
    assert r.status_code == 200, r.text
    call, say = r.json(), first
    for _ in range(15):
        if call["finished"]:
            return call
        call = c.post(f"/api/calls/{call['id']}/turns", json={
            "text": say, "expected_turn": call["turn_no"], "source": "chu", "timing": {"start_ms": 0, "end_ms": 1}, "ai_timing": None,
        }).json()
        asked = call["turns"][-1]["text"]
        say = family if "soạn tin" in asked else next((v for k, v in REPLIES.items() if k in asked), "Không, cảm ơn cháu.")
    raise AssertionError("Cuộc gọi không kết thúc")


def test_tu_goi_khong_dung_toi_lich(client):
    before = client.get("/api/patients/1").json()["schedule"]
    call = self_call(client, "Bà gọi chơi thôi.", "Ừ.")
    assert "trợ lý AI" in call["turns"][0]["text"]
    detail = client.get("/api/patients/1").json()
    assert detail["schedule"] == before
    assert detail["calls"][0]["started_by"] == "nguoi_benh"


def test_dong_y_thi_soan_tin_chi_noi_dieu_ba_ke(client):
    message = self_call(client, STORY[0], "Ừ, cháu nhắn đi.")["family_message"]
    assert message["recipient"] == "con gái"
    assert "chóng mặt" in message["text"]


@pytest.mark.parametrize("reply", ["Không, đừng nói cho con bà.", "Thôi khỏi cháu."])
def test_tu_choi_thi_khong_soan(client, reply):
    assert self_call(client, STORY[0], reply)["family_message"] is None


def test_ba_khoe_thi_khong_hoi_chuyen_bao_nguoi_nha(client):
    call = self_call(client, "Bà gọi chơi thôi.", "Ừ.")
    assert not any("soạn tin" in t["text"] for t in call["turns"])
    assert call["family_message"] is None


def test_tu_goi_ma_dau_nguc_thi_van_la_do(client):
    call = self_call(client, "Cháu ơi bà đau ngực quá.", "Ừ.")
    assert call["emergency"] and call["family_message"] is None
