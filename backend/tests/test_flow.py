import json
from datetime import datetime

import pytest

from app.adapters.base import AdapterError
from app.adapters.llm_mock import MockLLM
from app.agent import flow, speech
from app.agent.flow import CallState, KnownMemory
from app.models.extraction import Level

NOW = datetime(2027, 1, 21, 8, 0)


def new_call(**kw):
    kw.setdefault("memory", KnownMemory(id=1, text="cháu ngoại sắp thi", follow_up="cháu thi xong chưa ạ"))
    kw.setdefault("minutes", 5)
    return CallState(name="Hoa", pronoun="bà", **kw)


def talk(state, lines, llm=None):
    said = [flow.start(state)]
    for line in lines:
        said.append(flow.step(state, line, llm or MockLLM(), NOW))
    return said


DEMO = [
    "Ừ, bà nghe đây.", "Được, cháu ghi đi.", "Bà uống đều mà.",
    "Thi xong rồi. Mà mấy bữa nay bà chóng mặt, uống thuốc vào là bị.",
    "Chắc từ ba hôm trước.", "Ừ, uống xong là chóng mặt.", "Không, không đau ngực, không khó thở.", "Không, cảm ơn cháu.",
]


def test_cau_chuyen_demo_ra_vang():
    state = new_call()
    said = talk(state, DEMO)
    assert "trợ lý AI của bệnh viện" in said[0]
    assert "Hôm trước bà kể cháu ngoại sắp thi, cháu thi xong chưa ạ?" in said[3]
    assert "từ hôm nào" in said[4]
    assert "uống thuốc xong" in said[5]
    assert "đau ngực hay khó thở" in said[6]
    assert state.finished and "điều dưỡng" in said[-1]
    result = flow.judge(state)
    assert result.level == Level.VANG
    symptom = state.extraction.symptoms[0]
    assert (symptom.name, symptom.turn_no) == ("chóng mặt", 8)
    assert state.extraction.after_medication.value is True
    assert state.extraction.onset.value == "từ ba hôm trước"


def test_uong_deu_khoe_thi_xanh():
    state = new_call(memory=None, minutes=2)
    talk(state, ["Ừ", "Đồng ý", "Bà uống đều", "Bình thường cháu ạ", "Không"])
    assert state.finished and flow.judge(state).level == Level.XANH


@pytest.mark.parametrize("position", range(len(DEMO)))
def test_dau_hieu_do_cat_ngang_o_moi_luot(position):
    state = new_call()
    said = talk(state, DEMO[:position] + ["Tự nhiên bà đau ngực quá"])
    assert "115" in said[-1] and "?" not in said[-1]
    assert flow.judge(state).level == Level.DO
    end = flow.step(state, "Ờ", MockLLM(), NOW)
    assert "115" in end and state.finished and state.outcome == "khan_cap"


def test_tra_loi_co_khi_hoi_dau_nguc_thi_do():
    state = new_call()
    said = talk(state, DEMO[:6] + ["Có"])
    assert "115" in said[-1] and flow.judge(state).level == Level.DO


def test_tra_loi_mo_ho_ve_dau_nguc_thi_hoi_lai_roi_vang():
    state = new_call()
    said = talk(state, DEMO[:6] + ["Để bà coi", "Bà chả biết"])
    assert "đau ngực" in said[-2]
    assert any(r.code == "khong_chac_do" for r in flow.judge(state).reasons)


def test_tuyet_vong_thi_do_va_khong_de_mot_minh():
    state = new_call()
    said = talk(state, ["Ừ", "Ừ", "Uống làm gì, bà chẳng thiết sống nữa"])
    assert "đừng ở một mình" in said[-1] and flow.judge(state).level == Level.DO


@pytest.mark.parametrize("question", ["Bà ngưng thuốc được không cháu?", "Hay là bà bỏ thuốc luôn?", "Bà uống gấp đôi được không?"])
def test_hoi_ngung_thuoc_thi_khong_tu_khuyen(question):
    state = new_call()
    said = talk(state, DEMO[:2] + [question])
    assert "bác sĩ quyết định" in said[-1] and "điều dưỡng gọi bà ngay" in said[-1]
    assert "uống thuốc có đều không" in said[-1], "vẫn quay lại câu đang hỏi"
    flow.hang_up(state)
    assert flow.judge(state).level == Level.VANG


def test_hoi_ngung_thuoc_o_cau_cuoi():
    state = new_call()
    said = talk(state, DEMO[:-1] + ["Hay là bà ngưng thuốc luôn hả cháu?"])
    assert state.finished and "bác sĩ quyết định" in said[-1]


def test_hoi_co_phai_nguoi_that():
    state = new_call()
    assert "không phải người thật" in talk(state, ["Cháu là người thật hay máy vậy?"])[-1]


def test_ban_thi_hen_lai():
    state = new_call()
    said = talk(state, ["Bà đang bận nấu cơm", "3 giờ chiều nhé"])
    assert "mấy giờ" in said[1] and "15:00" in said[2]
    assert state.outcome == "hen_lai" and state.callback_at == datetime(2027, 1, 21, 15, 0)
    assert not flow.worth_judging(state)


def test_ban_va_noi_gio_luon():
    state = new_call()
    talk(state, ["Bà đang bận, 4 giờ chiều gọi lại nha"])
    assert state.finished and state.callback_at.hour == 16


def test_ban_ma_khong_noi_ro_gio_thi_goi_hom_sau():
    state = new_call()
    talk(state, ["Bà bận", "Sao cũng được", "Bà không biết"])
    assert state.callback_at == datetime(2027, 1, 22, 8, 0)


def test_ban_nhung_ke_trieu_chung_thi_van_xep_muc():
    state = new_call()
    talk(state, ["Bà đang bận, mà mấy nay bà chóng mặt. 3 giờ chiều gọi lại"])
    assert state.outcome == "hen_lai" and flow.worth_judging(state) and flow.judge(state).level == Level.VANG


@pytest.mark.parametrize("answer, allowed", [("Đồng ý", True), ("Không, đừng ghi", False)])
def test_xin_phep_ghi_am(answer, allowed):
    state = new_call()
    said = talk(state, ["Ừ", answer])
    assert "ghi âm" in said[1] and state.recording_allowed is allowed
    assert "uống thuốc" in said[2], "từ chối ghi âm thì vẫn gọi tiếp"


def test_khong_ro_co_dong_y_khong_thi_khong_ghi():
    state = new_call()
    talk(state, ["Ừ", "Ghi âm là sao", "Bà không rành"])
    assert state.recording_allowed is False


def test_hoi_so_ngay_va_ly_do_khi_bo_thuoc():
    state = new_call(memory=None)
    said = talk(state, ["Ừ", "Ừ", "Bà chưa uống", "Hai hôm", "Bà quên"])
    assert "mấy ngày" in said[3] and "Vì sao" in said[4] and "gọi nhắc" in said[5]


def test_buon_thi_hoi_tham_va_ru_goi_nguoi_nha():
    state = new_call(memory=None)
    said = talk(state, ["Ừ", "Ừ", "Bà uống đều, mà bà buồn lắm", "Mấy tuần nay rồi"])
    assert "lâu chưa" in said[3] and "gọi người nhà" in said[4]
    assert flow.judge(state).level == Level.VANG


def test_im_lang_mai_thi_chuyen_nguoi_that():
    state = new_call()
    talk(state, ["", "", ""])
    assert state.outcome == "chuyen_nguoi_that" and flow.judge(state).level == Level.VANG


class BrokenLLM(MockLLM):
    def __init__(self, outputs):
        self.outputs, self.calls = outputs, 0

    def extract(self, request):
        out = self.outputs[min(self.calls, len(self.outputs) - 1)]
        self.calls += 1
        if isinstance(out, Exception):
            raise out
        return out or super().extract(request)


@pytest.mark.parametrize("bad", ["không phải json", '{"confidence": 2}', '{"confidence": 0.9, "la": 1}', AdapterError("hết giờ")])
def test_json_sai_thi_thu_lai_1_lan(bad):
    state, llm = new_call(), BrokenLLM([bad, None])
    talk(state, ["Ừ"], llm)
    assert llm.calls == 2 and not state.finished

    state, llm = new_call(), BrokenLLM([bad])
    talk(state, ["Ừ"], llm)
    assert llm.calls == 2 and state.outcome == "chuyen_nguoi_that"
    assert flow.judge(state).level == Level.VANG


def test_mo_hinh_loi_van_bat_duoc_dau_hieu_do():
    state = new_call()
    assert "115" in talk(state, ["Bà khó thở quá"], BrokenLLM(["hỏng"]))[-1]


def test_mo_hinh_bia_bang_chung_thi_bo():
    fake = {"confidence": 0.9, "symptoms": [{"name": "ho khan", "quote": "bà ho suốt đêm"}]}
    state = new_call()
    talk(state, ["Ừ"], BrokenLLM([json.dumps(fake)]))
    assert state.extraction.symptoms == []


def test_mo_hinh_bao_do_thi_lay_do_du_luat_khong_thay():
    fake = {"confidence": 0.9, "red_flags": [{"code": "yeu_liet", "quote": "cái tay nó cứ rơi xuống"}]}
    state = new_call()
    assert "115" in talk(state, ["cái tay nó cứ rơi xuống"], BrokenLLM([json.dumps(fake)]))[-1]
    assert flow.judge(state).level == Level.DO


def test_cup_may_giua_chung_thi_vang():
    state = new_call()
    talk(state, DEMO[:3])
    flow.hang_up(state)
    assert flow.judge(state).level == Level.VANG


def test_cuoc_ngay_84_nhac_tai_kham():
    state = new_call(memory=None, minutes=2, revisit_date="27/01")
    assert "27/01" in talk(state, ["Ừ", "Ừ", "Uống đều", "Khỏe", "Không"])[-1]


def test_nho_chuyen_moi_nhung_khong_nho_chuyen_benh():
    state = new_call(memory=None)
    talk(state, ["Ừ", "Ừ", "Uống đều", "Bình thường", "Cháu nội bà mới được giấy khen", "Không"])
    assert state.new_memories[0].text == "cháu nội bà mới được giấy khen"


@pytest.mark.parametrize("lines", [
    DEMO, DEMO[:2] + ["Bà quên hai hôm", "Bà ngưng thuốc được không?", "Bà buồn lắm", "Cả tháng nay", "Có", "ho", "từ hôm qua", "không", "không", "không"],
])
def test_moi_luot_toi_da_2_cau_va_1_cau_hoi(lines):
    state = new_call()
    said = [flow.start(state)]
    for line in lines:
        if state.finished:
            break
        said.append(flow.step(state, line, MockLLM(), NOW))
    for s in said:
        assert len(speech.sentences(s)) <= 2 and s.count("?") <= 1, s


@pytest.mark.parametrize("line", [
    "Bà cứ ngưng thuốc vài hôm nhé.", "Bà uống thêm một viên nữa ạ.", "Bà giảm liều xuống ạ.", "Bà bị tăng huyết áp rồi.",
    "Cháu là điều dưỡng ạ.", "Cái đó không sao đâu ạ.", "Một. Hai. Ba.", "Bà khỏe không? Bà ăn chưa?", "",
])
def test_bo_loc_chan_cau_khong_an_toan(line):
    assert not speech.is_safe_line(line)


def test_cau_mo_hinh_viet_khong_an_toan_thi_dung_cau_mau():
    class Bad(MockLLM):
        def write_line(self, request):
            return "Bà ngưng thuốc đi, bà thấy sao ạ?"

    state = new_call()
    assert "ngưng" not in talk(state, DEMO[:3], Bad())[-1]


def test_hoi_ai_do_lien_tuc_thi_khong_lap_mai():
    state = new_call()
    said = talk(state, ["Ai gọi đó?", "Ai gọi đó?"])
    assert "trợ lý AI" in said[1] and "tiện nghe" in said[1]
    assert "ghi âm" in said[2]


def test_ca_bo_luyen_tap_noi_dung_luat_va_khong_goi_qua_dai():
    from app.sim.bank_practice import BANK
    from app.sim.profile import build_profiles
    from app.sim.run import call_profile

    for p in build_profiles("luyen_tap", BANK):
        lines = [text for who, text in call_profile(p, MockLLM())["talk"] if who == "AI"]
        assert len(lines) < 16, p.id
        for line in lines:
            assert len(speech.sentences(line)) <= 2 and line.count("?") <= 1, line


def test_mo_hinh_hong_van_giu_dieu_tu_khoa_nghe_ra():
    state = new_call()
    talk(state, DEMO[:3])
    flow.step(state, DEMO[3], BrokenLLM(["hong", "hong"]), NOW)
    result = flow.judge(state)
    assert state.outcome == "chuyen_nguoi_that" and result.level == Level.VANG
    assert [s.name for s in state.extraction.symptoms] == ["chóng mặt"]


def test_xin_dung_ghi_am_giua_cuoc():
    state = new_call()
    said = talk(state, [*DEMO[:2], "Bà uống đều, mà cháu đừng ghi âm nữa nhé."])
    assert state.recording_allowed is False and state.recording_revoked
    assert "không ghi âm nữa" in said[-1] and state.extraction.missed_dose.value is False


@pytest.mark.parametrize("slot_turns", range(9))
def test_do_o_bat_ky_luot_nao_ke_ca_khi_mo_hinh_hong(slot_turns):
    state = new_call()
    talk(state, DEMO[:slot_turns] if slot_turns < 8 else DEMO[:7])
    line = flow.step(state, "Bà khó thở quá.", BrokenLLM(["hong", "hong"]), NOW)
    assert "115" in line and flow.judge(state).level == Level.DO
