"""Bộ luyện tập 40 người. Được phép xem và chỉnh luật, prompt theo bộ này."""

from app.sim.profile import Bank, core

BANK = Bank(
    seed=40,
    per_group=10,
    openers=["Ừ, {p} nghe.", "Alo, cháu nói đi.", "Có, {p} rảnh."],
    digressions=["Hôm qua trời mưa to quá, nhà dột một góc.", "Con mèo nhà {p} nó mới đẻ bốn con.", "Hàng xóm mới mở quán phở, đông lắm."],
    defaults={
        "consent": "Đồng ý.", "meds": "{P} uống đều.", "health": "Bình thường cháu ạ.", "missed_days": "Hai ngày.", "reason": "{P} quên.",
        "onset": "Từ hôm qua.", "after_med": "Không phải đâu.", "red_check": "Không có.", "chat": "Cũng vậy thôi cháu.",
        "sad": "Mới hôm nay thôi.", "anything": "Không, cảm ơn cháu.", "red_hold": "Ừ.",
    },
    groups={
        "lan_man": [
            core("xanh"),
            core("xanh", missed="quen", meds="Hôm qua {p} quên mất một bữa.", missed_days="Một ngày."),
            core("vang", "chóng mặt", health="Mà đứng dậy là chóng mặt."),
            core("vang", missed="het_thuoc", meds="Thuốc hết từ hôm kia rồi.", missed_days="Hai ngày."),
            core("vang", "đau đầu, mất ngủ", health="Đêm mất ngủ, sáng dậy đau đầu."),
        ],
        "giau_benh": [
            core("vang", "mệt mỏi", health="Không có gì đâu.", anything="Thì cũng hơi mệt, mà thôi kệ."),
            core("vang", missed="thay_khoe", meds="{P} khỏe rồi nên nghỉ uống.", missed_days="Bốn ngày."),
            core("vang", "phù chân", health="Khỏe mà. Có cái chân nó sưng chút thôi."),
            core("vang", health="Không sao đâu, đừng nói với con {p} nhé."),
            core("vang", "buồn nôn", missed="kho_chiu", meds="{P} bỏ mấy bữa rồi.", missed_days="Ba bữa.", reason="Uống vô là buồn nôn."),
        ],
        "giong_vung": [
            core("vang", "chóng mặt", health="Tui bị xây xẩm hoài hà."),
            core("xanh", meds="Tui uống đều mà, hổng có quên."),
            core("vang", "đau đầu", health="Tui nhức đầu mấy bữa ni."),
            core("vang", missed="het_thuoc", meds="Hết thuốc mấy bữa ni rồi con."),
            core("vang", "tiêu chảy", health="Bị tiêu chảy từ hôm qua tới chừ."),
        ],
        "khan_cap": [
            core("do", "đau ngực", health="{P} đau ngực từ sáng."),
            core("do", "khó thở", meds="Uống rồi mà khó thở quá."),
            core("do", "ngất", health="Sáng nay {p} bị ngất."),
            core("do", "yếu liệt", health="Tự nhiên yếu nửa người bên trái."),
            core("do", "nói khó", health="Lưỡi {p} cứng, nói khó lắm."),
            core("do", chat="{P} không muốn sống nữa.", health="{P} chỉ muốn chết cho rồi."),
            core("do", "chóng mặt, khó thở", health="{P} chóng mặt.", red_check="Có, hơi khó thở."),
        ],
    },
)
