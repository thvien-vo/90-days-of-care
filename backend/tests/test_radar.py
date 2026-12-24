import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.radar.stats import Table, chi_square, is_signal, prr
from tests.test_api_calls import DEMO_LINES, talk

EXAMPLE = Table(8, 32, 20, 980)


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def row(client, drug="Thuốc A", symptom="chóng mặt"):
    rows = client.get("/api/radar").json()["rows"]
    return next((r for r in rows if (r["drug"], r["symptom"]) == (drug, symptom)), None)


def test_vi_du_bat_buoc():
    assert prr(EXAMPLE) == pytest.approx(10)
    assert round(chi_square(EXAMPLE), 1) == 47.6
    assert is_signal(EXAMPLE)


@pytest.mark.parametrize("table", [Table(5, 5, 0, 100), Table(0, 0, 5, 100), Table(0, 0, 0, 0), Table(5, 5, 0, 0), Table(5, 0, 5, 0)])
def test_mau_so_bang_0_thi_khong_bao(table):
    assert prr(table) is None or chi_square(table) is None
    assert not is_signal(table)


@pytest.mark.parametrize("table, why", [
    (Table(2, 8, 10, 990), "a dưới 3"), (Table(100, 900, 600, 9400), "PRR dưới 2"), (Table(3, 97, 12, 988), "khi bình phương dưới 4"),
])
def test_thieu_mot_dieu_kien_thi_khong_bao(table, why):
    failed = [table.a < 3, prr(table) < 2, chi_square(table) < 4]
    assert failed.count(True) == 1, why
    assert not is_signal(table)


def test_so_am_thi_bao_loi():
    with pytest.raises(ValueError):
        Table(-1, 1, 1, 1)


@pytest.mark.parametrize("t", [EXAMPLE, Table(9, 31, 20, 980), Table(3, 97, 12, 988), Table(10, 90, 60, 940)])
def test_doi_chieu_vigipy_va_scipy(t):
    pd = pytest.importorskip("pandas")
    vigipy = pytest.importorskip("vigipy")
    stats = pytest.importorskip("scipy.stats")
    # vigipy cộng theo báo cáo, nên thêm cột "không có" để tổng mỗi hàng bằng số người.
    frame = pd.DataFrame(
        [("A", "co", t.a), ("A", "khong", t.b), ("khac", "co", t.c), ("khac", "khong", t.d)], columns=["name", "AE", "count"]
    )
    result = vigipy.prr(vigipy.convert(frame), min_events=0, continuity_correction=False)
    assert float(result.inspect_pair("A", "co")["PRR"]) == pytest.approx(prr(t))
    chi2 = stats.chi2_contingency([[t.a, t.b], [t.c, t.d]], correction=False).statistic
    assert chi2 == pytest.approx(chi_square(t))


def test_du_lieu_1040_nguoi_khop_vi_du(client):
    body = client.get("/api/radar").json()
    assert body["people"] == 1040 and "chưa phải kết luận" in body["disclaimer"]
    r = row(client)
    assert (r["a"], r["b"], r["c"], r["d"]) == (8, 32, 20, 980) and r["signal"]
    assert [(x["drug"], x["symptom"]) for x in body["rows"] if x["signal"]] == [("Thuốc A", "chóng mặt")]


def test_cap_khong_co_nhom_so_sanh_thi_chua_du_du_lieu(client):
    r = row(client, "Thuốc C", "tiêu chảy")
    assert r["prr"] is None and not r["enough_data"] and not r["signal"]


def test_ba_hoa_cong_them_mot_ca_va_chi_mot_lan(client):
    talk(client, DEMO_LINES)
    r = row(client)
    assert (r["a"], r["b"], r["c"], r["d"], r["from_calls"]) == (9, 31, 20, 980, 1)
    talk(client, DEMO_LINES)
    assert row(client)["a"] == 9
    assert client.get("/api/radar").json()["people"] == 1040


def test_cuoc_khong_trieu_chung_thi_khong_cong(client):
    talk(client, ["Ừ", "Ừ", "Uống đều", "Thi xong rồi", "Không đau, không chóng mặt", "Bình thường", "Không"])
    assert row(client)["a"] == 8


def test_duoc_si_kiem_tra(client):
    body = {"drug": "Thuốc A", "symptom": "chóng mặt", "status": "da_kiem_tra", "note": "Đã xem 8 ca", "staff": "Dược sĩ Hà"}
    assert client.post("/api/radar/review", json=body | {"staff": "Điều dưỡng Lan"}).status_code == 403
    assert client.post("/api/radar/review", json=body | {"symptom": "abc"}).status_code == 404
    assert client.post("/api/radar/review", json=body).status_code == 200
    r = row(client)["review"]
    assert (r["status"], r["staff"], r["cases"]) == ("da_kiem_tra", "Dược sĩ Hà", 8)
