"""Từ khóa chạy song song với mô hình: gộp hai bên. Dấu hiệu khẩn chỉ mô hình báo thì hỏi lại, xem test_flow."""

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


def test_mo_hinh_nghi_ra_trieu_chung_khong_co_trong_danh_muc_thi_bo():
    text = "Hôm qua mưa to, nhà dột một góc."
    assert merge(text, symptoms=[item("dột", text)]) == (set(), set())
    assert merge("Người cứ nôn nao.", symptoms=[item("buon_non", "Người cứ nôn nao.")])[0] <= {"buồn nôn"}


def test_trieu_chung_la_co_that_thi_khong_duoc_cho_la_chac_chan():
    text = "Môi bà cứ châm chích."
    turn = TurnExtraction.model_validate({"confidence": 0.95, "symptoms": [item("châm chích môi", text)]})
    assert add_keywords(turn, "health", text).confidence < 0.6
