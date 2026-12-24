import io
import wave

import pytest
from fastapi.testclient import TestClient

from app.main import app

DEMO_LINES = [
    "Ừ, bà nghe đây.", "Được, cháu ghi đi.", "Bà uống đều mà.",
    "Thi xong rồi. Mà mấy bữa nay bà chóng mặt, uống thuốc vào là bị.",
    "Từ ba hôm trước.", "Ừ, uống xong là chóng mặt.", "Không, không đau ngực, không khó thở.", "Không, cảm ơn cháu.",
]


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def wav(ms=1000, rate=16000):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(rate)
        w.writeframes(b"\0\0" * (rate * ms // 1000))
    return buf.getvalue()


def talk(client, lines, patient=1):
    call = client.post(f"/api/patients/{patient}/call").json()
    for line in lines:
        r = client.post(f"/api/calls/{call['id']}/turns", json={"text": line, "expected_turn": call["turn_no"]})
        assert r.status_code == 200, r.text
        call = r.json()
    return call


def test_info_khong_lo_khoa(client, monkeypatch):
    body = client.get("/api/info").json()
    assert body["llm"]["model"] == "mock-tu-khoa" and body["rules_status"] == "Chưa được bác sĩ duyệt"
    assert "key" not in str(body).lower()


def test_goi_va_tai_lai_trang(client):
    call = talk(client, ["Ừ"])
    again = client.get("/api/patients/1/active-call").json()
    assert again["id"] == call["id"] and again["turns"] == call["turns"] and not again["finished"]
    client.post(f"/api/calls/{call['id']}/end")
    assert client.get("/api/patients/1/active-call").json() is None


def test_luu_moc_thoi_gian_trinh_duyet_gui(client):
    call = client.post("/api/patients/1/call").json()
    body = {
        "text": "Ừ", "expected_turn": 1, "source": "giong_noi",
        "timing": {"start_ms": 5200, "end_ms": 6100}, "ai_timing": {"start_ms": 100, "end_ms": 4900},
    }
    turns = client.post(f"/api/calls/{call['id']}/turns", json=body).json()["turns"]
    assert (turns[0]["start_ms"], turns[0]["end_ms"]) == (100, 4900)
    assert (turns[1]["start_ms"], turns[1]["end_ms"]) == (5200, 6100)


def test_dong_y_thi_luu_duoc_tieng(client):
    call = talk(client, ["Ừ", "Đồng ý", "Bà uống đều"])
    url = f"/api/calls/{call['id']}/audio/6"
    r = client.put(url, params={"clip_start_ms": 9000}, content=wav(1500))
    assert r.status_code == 201 and r.json() == {"duration_ms": 1500}
    assert client.get(url).content == wav(1500)
    assert [t["turn_no"] for t in client.get(f"/api/calls/{call['id']}").json()["turns"] if t["has_audio"]] == [6]


@pytest.mark.parametrize("answer", ["Không, đừng ghi", "Bà không thích"])
def test_tu_choi_thi_khong_luu_tieng(client, answer):
    call = talk(client, ["Ừ", answer, "Bà uống đều"])
    r = client.put(f"/api/calls/{call['id']}/audio/6", params={"clip_start_ms": 0}, content=wav())
    assert r.status_code == 403
    assert not app.state.settings.audio_dir.exists(), "không có file nào được ghi"


def test_tieng_noi_truoc_khi_dong_y_cung_khong_luu(client):
    call = talk(client, ["Ừ", "Đồng ý"])
    for turn in (2, 4):
        assert client.put(f"/api/calls/{call['id']}/audio/{turn}", params={"clip_start_ms": 0}, content=wav()).status_code == 403


def test_am_thanh_hong_hoac_sai_luot(client):
    call = talk(client, ["Ừ", "Đồng ý", "Bà uống đều"])
    base = f"/api/calls/{call['id']}/audio"
    assert client.put(f"{base}/6", params={"clip_start_ms": 0}, content=b"abc").status_code == 415
    assert client.put(f"{base}/5", params={"clip_start_ms": 0}, content=wav()).status_code == 404
    assert client.get(f"{base}/6").status_code == 404


def test_yeu_cau_sai_thi_tra_ma_loi_ro(client):
    call = client.post("/api/patients/1/call").json()
    url = f"/api/calls/{call['id']}/turns"
    assert client.post(url, json={"text": "Ừ", "expected_turn": 9}).status_code == 409
    assert client.post(url, json={"text": "Ừ", "expected_turn": 1, "timing": {"start_ms": 5, "end_ms": 1}}).status_code == 422
    client.post(f"/api/calls/{call['id']}/end")
    assert client.post(url, json={"text": "Ừ", "expected_turn": 1}).status_code == 400
    assert client.post("/api/patients/999/call").status_code == 404
    assert client.get("/api/khong-co").status_code == 404


def test_tu_choi_cuoc_goi(client):
    assert client.post("/api/patients/3/decline").json() == {"alert_created": True}
    assert client.get("/api/patients").json()[2]["today_call"] is None


def test_doi_y_giua_cuoc_thi_xoa_het_tieng(client):
    call = talk(client, ["Ừ", "Đồng ý", "Bà uống đều"])
    base = f"/api/calls/{call['id']}"
    assert client.put(f"{base}/audio/6", params={"clip_start_ms": 0}, content=wav()).status_code == 201
    r = client.post(f"{base}/turns", json={"text": "Thôi cháu đừng ghi âm nữa.", "expected_turn": call["turn_no"]}).json()
    assert r["recording_allowed"] is False and "không ghi âm nữa" in r["turns"][-1]["text"]
    assert list(app.state.settings.audio_dir.iterdir()) == []
    for turn in (6, 8):
        assert client.put(f"{base}/audio/{turn}", params={"clip_start_ms": 0}, content=wav()).status_code == 403
    assert client.get(f"{base}/audio/6").status_code == 404


def test_noi_rat_dai_van_nhan(client):
    call = talk(client, ["Ừ", "Đồng ý", "Bà uống đều. " + "Hôm qua trời mưa to quá. " * 200 + "Mà bà đau ngực."])
    assert call["emergency"] is True


def test_bam_nghe_hai_lan_chi_mo_mot_cuoc(client):
    a, b = (client.post("/api/patients/1/call").json() for _ in range(2))
    assert a["id"] == b["id"] and len(b["turns"]) == 1


def test_hai_tab_cung_gui_mot_luot(client):
    call = client.post("/api/patients/1/call").json()
    url = f"/api/calls/{call['id']}/turns"
    codes = [client.post(url, json={"text": "Ừ", "expected_turn": 1}).status_code for _ in range(2)]
    assert codes == [200, 409]
    assert len(client.get(f"/api/calls/{call['id']}").json()["turns"]) == 3
