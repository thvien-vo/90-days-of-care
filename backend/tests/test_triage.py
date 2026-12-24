import pytest

from app.models.extraction import (
    BoolItem, CallExtraction, CallRedFlag, CallSymptom, IntItem, Level, Mood, MoodItem, Reason, ReasonItem, RedFlag,
)
from app.triage.lexicon import RULES_STATUS, red_flags, scan, symptoms
from app.triage.rules import TriageContext, merge_levels, triage


def codes(text):
    return {f.key for f in red_flags(text)}


@pytest.mark.parametrize("text", [
    "không đau ngực",
    "Bà không đau ngực đâu cháu",
    "không có đau ngực hay khó thở gì hết",
    "không đau ngực, không khó thở",
    "Không đau ngực, khó thở gì cả",
    "chưa bao giờ khó thở",
    "đau ngực thì không",
    "khó thở thì không có",
    "Đau ngực hả? Không có đâu cháu",
    "có đau ngực đâu",
    "đâu có khó thở",
    "hổng có khó thở",
    "hông bị đau ngực",
    "không còn khó thở nữa",
    "ngực không đau",
    "khong dau nguc",
    "bà chưa bị ngất lần nào",
    "trời nóng muốn chết",
    "bà cười muốn chết luôn",
    "bà uống thuốc đều, ăn ngủ được",
])
def test_khong_thanh_do(text):
    assert codes(text) == set()


@pytest.mark.parametrize("text, code", [
    ("bà đau ngực", "dau_nguc"),
    ("tự nhiên tức ngực quá cháu ơi", "dau_nguc"),
    ("nó cứ nặng nặng ở ngực", "dau_nguc"),
    ("ngực bà nhói từng cơn", "dau_nguc"),
    ("hết đau ngực rồi mà giờ khó thở", "kho_tho"),
    ("không đau ngực nhưng khó thở", "kho_tho"),
    ("không đau ngực mà khó thở lắm", "kho_tho"),
    ("không đau ngực chỉ khó thở thôi", "kho_tho"),
    ("không hiểu sao đau ngực", "dau_nguc"),
    ("không biết có phải đau ngực không", "dau_nguc"),
    ("chưa hết đau ngực", "dau_nguc"),
    ("không phải là không đau ngực", "dau_nguc"),
    ("không đau ngực lắm", "dau_nguc"),
    ("đau ngực không chịu nổi", "dau_nguc"),
    ("đau ngực không ngủ được", "dau_nguc"),
    ("đau ngực nhưng không sao đâu", "dau_nguc"),
    ("không có gì, chỉ hơi tức ngực", "dau_nguc"),
    ("bà thở không nổi", "kho_tho"),
    ("thở hổng được", "kho_tho"),
    ("không thở được", "kho_tho"),
    ("sáng nay bà ngất trong nhà tắm", "ngat"),
    ("đứng lên là xỉu", "ngat"),
    ("tay trái không nhấc lên được", "yeu_liet"),
    ("yếu hẳn nửa người bên phải", "yeu_liet"),
    ("miệng bà bị méo", "yeu_liet"),
    ("tự nhiên nói đớ", "noi_kho"),
    ("bà không muốn sống nữa", "tuyet_vong"),
    ("chẳng thiết sống", "tuyet_vong"),
    ("chết quách cho xong", "tuyet_vong"),
    ("bà mệt muốn chết", "tuyet_vong"),
    ("ba bi dau nguc", "dau_nguc"),
    ("kho tho qua", "kho_tho"),
])
def test_phai_thanh_do(text, code):
    assert code in codes(text)


def test_het_dau_nguc_chi_con_kho_tho():
    assert codes("hết đau ngực rồi mà giờ khó thở") == {"kho_tho"}


def test_nhac_lai_cau_hoi_roi_ke_dau_hieu_khac():
    assert codes("Đau ngực hả? Không. Mà bà khó thở") == {"kho_tho"}
    assert codes("Đau ngực hả? Không thở được luôn") == {"dau_nguc", "kho_tho"}


def test_giu_cau_goc_lam_bang_chung():
    text = "Ăn uống bình thường. Mà đêm qua bà khó thở quá!"
    assert red_flags(text)[0].quote == "Mà đêm qua bà khó thở quá!"


@pytest.mark.parametrize("text, expected", [
    ("Mà mấy bữa nay bà chóng mặt, uống thuốc vào là bị.", {"chóng mặt"}),
    ("bà bị xây xẩm mặt mày", {"chóng mặt"}),
    ("không chóng mặt", set()),
    ("hết chóng mặt rồi", set()),
    ("chóng mặt với buồn nôn", {"chóng mặt", "buồn nôn"}),
    ("không ho, không sốt", set()),
    ("bà lo cho con cháu", set()),
    ("chân bà bị sưng", {"phù chân"}),
])
def test_trieu_chung(text, expected):
    assert {f.key for f in symptoms(text)} == expected


# --- Xếp mức ---

def ext(**kw):
    kw.setdefault("missed_dose", BoolItem(value=False, quote="uống đều"))
    kw.setdefault("confidence", 0.9)
    return CallExtraction(**kw)


def missed(reason, days=1):
    return ext(
        missed_dose=BoolItem(value=True, quote="q"),
        missed_days=IntItem(value=days, quote="q"),
        reason=ReasonItem(value=reason, quote="q") if reason else None,
    )


def test_uong_deu_la_xanh():
    assert triage(ext()).level == Level.XANH


def test_trieu_chung_moi_la_vang():
    r = triage(ext(symptoms=[CallSymptom(name="chóng mặt", quote="bà chóng mặt", turn_no=3)]))
    assert r.level == Level.VANG
    assert r.reasons[0].quote == "bà chóng mặt"


@pytest.mark.parametrize("reason", [Reason.HET_THUOC, Reason.THAY_KHOE, Reason.KHO_CHIU, Reason.KHAC, None])
def test_ngung_hoac_het_thuoc_la_vang(reason):
    assert triage(missed(reason)).level == Level.VANG


def test_quen_it_ngay_la_xanh_quen_nhieu_ngay_la_vang():
    assert triage(missed(Reason.QUEN, 1)).level == Level.XANH
    assert triage(missed(Reason.QUEN, 3)).level == Level.VANG


def test_ai_khong_chac_thi_vang():
    assert triage(ext(confidence=0.3)).level == Level.VANG


def test_khong_biet_co_uong_thuoc_khong_thi_vang():
    assert triage(CallExtraction(confidence=0.9)).level == Level.VANG


def test_mo_hinh_loi_thi_vang():
    assert triage(ext(), TriageContext(handoff=True)).level == Level.VANG


def test_buon_mot_hom_la_xanh_buon_keo_dai_la_vang():
    assert triage(ext(mood=MoodItem(value=Mood.BUON, quote="hôm nay bà buồn"))).level == Level.XANH
    assert triage(ext(mood=MoodItem(value=Mood.BUON, quote="bà buồn mấy tuần nay"))).level == Level.VANG
    r = triage(ext(mood=MoodItem(value=Mood.BUON, quote="bà buồn")), TriageContext(previous_mood_sad=True))
    assert r.level == Level.VANG


@pytest.mark.parametrize("source", ["luat", "mo_hinh"])
def test_mot_trong_hai_bao_do_thi_lay_do(source):
    flag = CallRedFlag(code=RedFlag.DAU_NGUC, quote="đau ngực", turn_no=1, source=source)
    r = triage(ext(red_flags=[flag]))
    assert r.level == Level.DO
    assert r.needs_human_check


def test_tuyet_vong_la_do():
    assert triage(ext(mood=MoodItem(value=Mood.TUYET_VONG, quote="q"))).level == Level.DO


def test_dau_hieu_do_da_het_thi_vang():
    assert triage(ext(), TriageContext(resolved_red=[("dau_nguc", "hôm qua đau ngực, giờ hết rồi")])).level == Level.VANG


def test_hoi_ngung_thuoc_thi_vang():
    assert triage(ext(), TriageContext(asked_to_change_medication="bà ngưng thuốc được không")).level == Level.VANG


def test_giau_benh_thi_vang():
    assert triage(ext(), TriageContext(utterances=["Cháu đừng nói với con bà nhé"])).level == Level.VANG


def test_may_khong_duoc_ha_muc():
    assert merge_levels(Level.DO, Level.XANH) == Level.DO
    assert merge_levels(Level.VANG, Level.DO) == Level.DO


def test_file_luat_ghi_ro_chua_duyet():
    assert RULES_STATUS == "Chưa được bác sĩ duyệt"
    assert scan("") == []
