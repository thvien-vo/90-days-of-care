import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.mark.parametrize("headers, status", [
    ({}, 200), ({"origin": "http://127.0.0.1:8000"}, 200), ({"origin": "http://localhost:5173"}, 200),
    ({"origin": "https://trang-la.example"}, 403), ({"origin": "null"}, 403), ({"host": "trang-la.example"}, 403),
])
def test_trang_web_la_khong_gui_duoc_lenh(headers, status):
    with TestClient(app) as c:
        assert c.post("/api/reset", headers=headers).status_code == status
        assert c.get("/api/info", headers=headers).status_code == status
