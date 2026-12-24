"""Từ khóa chạy song song với mô hình: gộp hai bên, một bên báo Đỏ là Đỏ."""

from app.agent.understand import add_keywords
from app.models.extraction import TurnExtraction


def merge(utterance, **from_model):
    turn = add_keywords(TurnExtraction.model_validate({"confidence": 0.9, **from_model}), "health", utterance)
    return {s.name for s in turn.symptoms}, {f.code.value for f in turn.red_flags}


def item(name, quote):
    return {"name": name, "quote": quote}


def test_mo_hinh_bo_sot_thi_tu_khoa_bu_vao():
    assert merge("Bà chóng mặt với đau ngực.") == ({"chóng mặt"}, {"dau_nguc"})


def test_mo_hinh_nghe_ra_ma_tu_khoa_khong_co_thi_van_giu():
    text = "Trong ngực cứ như lửa đốt."
    assert merge(text, red_flags=[{"code": "dau_nguc", "quote": text}])[1] == {"dau_nguc"}


def test_mo_hinh_xep_dau_hieu_khan_vao_trieu_chung_thi_van_la_do():
    text = "Nó cứ làm sao ấy cháu."
    assert merge(text, symptoms=[item("khó thở", text)]) == (set(), {"kho_tho"})


def test_mo_hinh_ghi_nham_dieu_vua_phu_nhan_thi_bo():
    text = "Bà không chóng mặt đâu."
    assert merge(text, symptoms=[item("chóng mặt", text)]) == (set(), set())
