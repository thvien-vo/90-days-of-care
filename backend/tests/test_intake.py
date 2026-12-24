import pytest
from fastapi.testclient import TestClient

from app.main import app

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 50
BODY = {
    "staff": "Điều dưỡng Lan", "name": "Mẫu", "pronoun": "ông", "age": 70, "condition": "Tăng huyết áp", "call_time": "08:30",
    "items": [{"drug": "Thuốc A", "dose": "1 viên buổi sáng", "days": 90}], "checked": True, "consent": True,
}


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def test_doc_don_gia_lap_phai_ghi_ro_la_gia_lap(client):
    r = client.post("/api/prescriptions/read", content=PNG).json()
    assert r["is_mock"] is True and r["items"]


@pytest.mark.parametrize("data, status", [(b"khong phai anh", 415), (b"", 415), (PNG + b"0" * 10 * 1024 * 1024, 413)])
def test_anh_hong_hoac_qua_lon_thi_bao_ro(client, data, status):
    assert client.post("/api/prescriptions/read", content=data).status_code == status


@pytest.mark.parametrize(
    "change", [{"checked": False}, {"consent": False}, {"call_time": "23:00"}, {"name": "  "}, {"items": []},
               {"items": [{"drug": "Thuốc A", "dose": "1 viên", "days": 30}]}],
)
def test_thieu_kiem_tra_hoac_dong_y_thi_khong_tao_lich(client, change):
    before = len(client.get("/api/patients").json())
    assert client.post("/api/patients", json=BODY | change).status_code == 422
    assert len(client.get("/api/patients").json()) == before


def test_du_dieu_kien_thi_tao_24_cuoc(client):
    r = client.post("/api/patients", json=BODY)
    assert r.status_code == 201 and r.json()["calls"] == 24
    detail = client.get(f"/api/patients/{r.json()['id']}").json()
    assert len(detail["schedule"]) == 24 and detail["schedule"][0]["at"].endswith("08:30:00")
    assert detail["actions"][0]["kind"] == "nhap_don"
    assert detail["prescriptions"][0]["drug"] == "Thuốc A"
