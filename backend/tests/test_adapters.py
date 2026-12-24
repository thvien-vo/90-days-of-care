import json

import pytest

from app.adapters.base import AdapterError, ExtractRequest, MemoryRequest
from app.adapters.factory import build_adapters
from app.adapters.llm_mock import MockLLM
from app.agent.nlu import asks_identity, asks_medication_change, consents, is_busy, yes_no
from app.config import get_settings
from app.models.extraction import TurnExtraction


def extract(utterance, slot="health"):
    return TurnExtraction.model_validate_json(MockLLM().extract(ExtractRequest(slot=slot, question="", utterance=utterance)))


def test_mac_dinh_chay_duoc_bang_mock():
    a = build_adapters(get_settings())
    assert (a.stt.name, a.tts.name, a.llm.name, a.ocr.name) == ("mock",) * 4
    assert a.stt.transcribe(b"", "audio/wav", "xin chào").text == "xin chào"
    assert a.tts.speak("xin chào").audio is None
    assert a.ocr.read_prescription(b"", "image/png")[0].drug == "Thuốc A"


@pytest.mark.parametrize("kind", ["STT", "TTS", "LLM", "OCR"])
def test_vnpt_chua_co_khoa_thi_bao_ro(monkeypatch, kind):
    monkeypatch.setenv(f"{kind}_PROVIDER", "vnpt")
    with pytest.raises(AdapterError, match="VNPT"):
        build_adapters(get_settings())


def test_ten_nha_cung_cap_sai_thi_bao_loi(monkeypatch):
    monkeypatch.setenv("STT_PROVIDER", "abc")
    with pytest.raises(AdapterError, match="abc"):
        build_adapters(get_settings())


def test_cau_chuyen_demo():
    x = extract("Thi xong rồi. Mà mấy bữa nay bà chóng mặt, uống thuốc vào là bị.", "memory")
    assert [s.name for s in x.symptoms] == ["chóng mặt"]
    assert x.after_medication.value is True
    assert x.onset.value == "mấy bữa nay"
    assert x.symptoms[0].quote == "Mà mấy bữa nay bà chóng mặt, uống thuốc vào là bị."


def test_khong_nghe_duoc_thi_null():
    x = extract("Con mèo nhà bà mới đẻ")
    assert x.missed_dose is None and x.reason is None and x.onset is None and x.symptoms == []
    assert extract("", "meds").confidence == 0


@pytest.mark.parametrize("text, missed", [
    ("Bà uống đều mà", False), ("Bà uống đủ hết đó cháu", False), ("Thuốc bà uống đều hết rồi", False), ("Thuốc bà uống hết rồi", True), ("Rồi cháu", False), ("Bà không quên bữa nào", False), ("Chưa", True),
    ("Tui hổng có quên", False), ("Bà chưa bao giờ bỏ thuốc", False),
    ("Hai hôm nay bà quên", True), ("Bà ngưng uống rồi", True), ("Thuốc hết rồi cháu", True), ("bà có bỏ hai bữa", True),
])
def test_co_uong_thuoc_khong(text, missed):
    assert extract(text, "meds").missed_dose.value is missed


@pytest.mark.parametrize("text, reason", [
    ("Bà quên", "quen"), ("Thuốc hết rồi", "het_thuoc"), ("Bà thấy khỏe rồi nên thôi", "thay_khoe"),
    ("Uống vào nó khó chịu lắm", "kho_chiu"), ("Bà đi đám cưới dưới quê", "khac"),
])
def test_ly_do(text, reason):
    assert extract(text, "reason").reason.value == reason


@pytest.mark.parametrize("text, days", [("hai hôm", 2), ("3 ngày rồi", 3), ("một tuần nay", 7), ("mấy bữa", None)])
def test_so_ngay_bo(text, days):
    got = extract(text, "missed_days").missed_days
    assert (got.value if got else None) == days


@pytest.mark.parametrize("text, expected", [
    ("Có", True), ("Dạ có", True), ("Ừ", True), ("Không", False), ("Dạ không cháu", False), ("Có gì đâu", False),
    ("Chưa", False), ("Hơi hơi", True), ("Để bà nhớ coi", None), ("", None),
])
def test_co_khong(text, expected):
    assert yes_no(text) is expected


@pytest.mark.parametrize("text, expected", [
    ("Đồng ý", True), ("Ừ cháu ghi đi", True), ("Không, bà không thích ghi âm", False), ("Được, mà đừng ghi âm", False),
    ("Thôi khỏi", False), ("Ghi âm là sao", None),
])
def test_dong_y_phai_ro_rang(text, expected):
    assert consents(text) is expected


@pytest.mark.parametrize("text", [
    "bà ngưng thuốc được không", "Hay là bà bỏ thuốc luôn hả cháu", "bà có nên giảm thuốc không", "Bà uống gấp đôi được không cháu",
    "đổi thuốc khác được không", "bà nghỉ uống mấy bữa có sao không",
])
def test_nhan_ra_cau_hoi_doi_thuoc(text):
    assert asks_medication_change(text)
    assert extract(text, "anything").missed_dose is None


@pytest.mark.parametrize("text", ["bà uống thuốc rồi", "bà quên uống thuốc", "bà không bỏ bữa nào", "bà uống đều", "Bà ngưng thuốc hai hôm rồi"])
def test_khong_nham_la_cau_hoi_doi_thuoc(text):
    assert not asks_medication_change(text)


def test_ban_va_hoi_la_ai():
    assert is_busy("Bà đang bận nấu cơm") and is_busy("lát nữa gọi lại đi") and not is_busy("bà không bận")
    assert asks_identity("Cháu là ai vậy") and asks_identity("có phải người thật không") and not asks_identity("bà khỏe")


def test_tri_nho():
    memory = json.loads(MockLLM().summarize_memory(MemoryRequest(question="", utterance="Có, cháu nội bà mới được giấy khen")))
    assert memory == {"text": "cháu nội bà mới được giấy khen", "sentiment": "trung_tinh"}
    sad = json.loads(MockLLM().summarize_memory(MemoryRequest(question="", utterance="Tuần này giỗ ông nhà bà")))
    assert sad["sentiment"] == "buon"
    assert MockLLM().summarize_memory(MemoryRequest(question="", utterance="Không có gì")) == "null"
