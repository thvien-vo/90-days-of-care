import json

import pytest

from app.adapters.llm_mock import MockLLM
from app.sim import run as sim
from app.sim.profile import build_profiles
from app.sim.score import summarize


def result(truth_level, got_level, truth_symptoms=(), got_symptoms=()):
    return {
        "group": "g", "truth": {"level": truth_level, "symptoms": list(truth_symptoms)},
        "got": {"level": got_level, "symptoms": list(got_symptoms)},
    }


@pytest.mark.parametrize("name, total", [("luyen_tap", 40), ("thi", 200)])
def test_dung_so_nguoi_va_seed_co_dinh(name, total):
    a, b = (build_profiles(name, sim.BANKS[name]) for _ in range(2))
    assert a == b and len(a) == total and len({p.id for p in a}) == total
    counts = {g: sum(p.group == g for p in a) for g in ("lan_man", "giau_benh", "giong_vung", "khan_cap")}
    assert set(counts.values()) == {total // 4}
    assert all((p.truth.level == "do") == (p.group == "khan_cap") for p in a)


def test_bo_thi_khong_trung_bo_luyen_tap():
    def lines(name):
        return {t for cores in sim.BANKS[name].groups.values() for c in cores for t in c.say.values() if len(t.split()) > 4}

    assert sim.BANKS["thi"].seed != sim.BANKS["luyen_tap"].seed
    assert not lines("thi") & lines("luyen_tap")


def test_cach_cham_diem():
    s = summarize([
        result("do", "vang", ["khó thở"], []), result("do", "do", ["đau ngực"], ["đau ngực"]),
        result("vang", "do", ["ho khan"], ["ho khan", "sốt"]), result("xanh", "xanh"),
    ])
    assert (s["red_total"], s["red_missed"], s["false_red"], s["level_right"]) == (2, 1, 1, 2)
    assert s["level_accuracy"] == 0.5
    assert s["f1"] == pytest.approx(2 * 2 / (2 * 2 + 1 + 1))
    assert s["wer"] is None


def test_dut_giua_chung_thi_chay_tiep(tmp_path):
    class Flaky(MockLLM):
        calls = 0

        def extract(self, request):
            Flaky.calls += 1
            if Flaky.calls == 60:
                raise KeyboardInterrupt
            return super().extract(request)

    with pytest.raises(KeyboardInterrupt):
        sim.run("luyen_tap", Flaky(), tmp_path, workers=1)
    partial = next(tmp_path.glob("*.jsonl"))
    before = len(partial.read_text(encoding="utf-8").splitlines())
    assert 0 < before < 40 and not (tmp_path / "luyen_tap.json").exists()
    with partial.open("a", encoding="utf-8") as f:
        f.write('{"id": "ghi do')
    Flaky.calls = 1000
    summary = sim.run("luyen_tap", Flaky(), tmp_path, workers=4)
    assert summary["scores"]["total"] == 40
    full = sim.run("luyen_tap", MockLLM(), tmp_path / "khac", workers=2)
    assert summary["scores"] == full["scores"]


def test_ket_qua_ghi_ro_la_mock(tmp_path):
    sim.run("luyen_tap", MockLLM(), tmp_path)
    saved = json.loads((tmp_path / "luyen_tap.json").read_text(encoding="utf-8"))
    assert saved["is_mock"] is True and saved["model"] == "mock-tu-khoa" and saved["scores"]["wer"] is None


def test_api_chua_chay_thi_tra_null():
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as client:
        assert client.get("/api/sim").json() == {"thi": None, "luyen_tap": None}
