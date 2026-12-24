"""Máy chủ phải trả trang web cho mọi địa chỉ của giao diện, và không nuốt lỗi của API."""

import pytest
from fastapi.testclient import TestClient

from app import main


@pytest.fixture
def client(monkeypatch, tmp_path):
    (tmp_path / "index.html").write_text("<title>90 Days of Care</title>", encoding="utf-8")
    monkeypatch.setattr(main, "DIST", tmp_path)
    with TestClient(main.app) as c:
        yield c


@pytest.mark.parametrize("path", ["/", "/cuoc-goi/1", "/nguoi-benh/1/dieu-ai-nho", "/tin-hieu-thuoc/Thuốc A/chóng mặt"])
def test_tai_lai_trang_o_dia_chi_nao_cung_duoc(client, path):
    response = client.get(path)
    assert response.status_code == 200 and "90 Days of Care" in response.text


def test_api_sai_dia_chi_van_bao_404(client):
    assert client.get("/api/khong-co").status_code == 404
