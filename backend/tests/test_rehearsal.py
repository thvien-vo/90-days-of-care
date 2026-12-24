"""Tua nhanh 90 ngày: đồng hồ giả, luật lịch thật."""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    with TestClient(app) as c:
        c.post("/api/rehearsal/reset")
        yield c


def forward(c, to_next_call=True):
    r = c.post("/api/rehearsal/forward", json={"to_next_call": to_next_call})
    assert r.status_code == 200, r.text
    return r.json()


def answer(c, choice):
    r = c.post("/api/rehearsal/answer", json={"choice": choice})
    assert r.status_code == 200, r.text
    return r.json()


def test_uong_deu_thi_du_24_cuoc_78_phut(client):
    view = client.get("/api/rehearsal").json()
    while not view["finished"]:
        view = forward(client)
        if view["ringing"]:
            view = answer(client, "uong_deu")
    assert (view["calls_done"], view["minutes_done"], view["day"]) == (24, 78, 90)
    assert view["alerts"] == []
    assert client.post("/api/rehearsal/forward", json={}).status_code == 409


def test_ban_thi_hen_lai_trong_ngay_va_khong_tinh_la_lo(client):
    forward(client)
    view = answer(client, "ban")
    assert [r["at"][11:16] for r in view["last"]["added"]] == ["15:00"]
    assert view["missed_in_row"] == 0 and view["ringing"] is None
    view = forward(client)
    assert view["day"] == 1 and view["now"][11:16] == "15:00" and view["ringing"]


def test_lo_ba_cuoc_lien_tiep_thi_bao_dieu_duong(client):
    for expected in (1, 2, 3):
        forward(client)
        view = answer(client, "khong_nghe")
        assert view["missed_in_row"] == expected
        assert view["last"]["alerted"] is (expected == 3)
    assert view["alerts"][0]["level"] == "vang"


def test_co_trieu_chung_sau_ngay_14_thi_goi_lai_som(client):
    view = client.get("/api/rehearsal").json()
    while view["day"] < 21 or not view["ringing"]:
        view = forward(client)
        if view["ringing"] and view["day"] < 21:
            view = answer(client, "uong_deu")
    view = answer(client, "chong_mat")
    assert [r["day"] for r in view["last"]["added"]] == [22]
    assert view["alerts"][0]["level"] == "vang"


def test_dang_do_chuong_thi_khong_tua_qua_duoc(client):
    assert client.post("/api/rehearsal/answer", json={"choice": "uong_deu"}).status_code == 409
    forward(client)
    assert client.post("/api/rehearsal/forward", json={}).status_code == 409


def test_khong_dung_toi_du_lieu_chinh(client):
    before = client.get("/api/patients/1").json()
    forward(client)
    answer(client, "khong_nghe")
    assert client.get("/api/patients/1").json() == before
