"""Bóc thông tin bằng từ khóa. Dùng cho LLM giả lập và khi gặp dấu hiệu Đỏ, lúc không được chờ mô hình."""

import re

from app.agent.nlu import asks_medication_change, is_blank, yes_no
from app.schedule.plan import NUMBER, to_number
from app.triage import lexicon
from app.triage.text import Status, normalize, split_sentences

_TAKEN = re.compile(
    r"uống (đều|đủ|rồi|đúng|bình thường)|(vẫn|có) uống|ngày nào cũng uống|uống (thuốc )?(đều|đủ|rồi)|"
    r"(không|chưa) (quên|bỏ|sót)|không bữa nào (quên|bỏ)|đều (lắm|mà|đặn)|uống( [^ ,]+){0,3} (đều|đầy đủ|đủ cả)|uống (xong|miết|hết ráo)"
)
_MISSED = re.compile(
    r"\b(quên|bỏ (thuốc|uống|mất|\S+ (ngày|hôm|bữa|cữ|liều))|sót)|(ngưng|ngừng|dừng|nghỉ)(( [^ ,]+){0,2} (thuốc|uống|rồi|luôn)|,|$)|(cắt|cất|thôi)( [^ ,]+)? thuốc|bỏ( [^ ,]+)? (rồi|luôn|hẳn)|không( [^ ,]+)? đụng (tới|đến|vô)|"
    r""
    r"(chưa|không|chẳng|không có|không dám) uống|hết thuốc|(thuốc|vỉ)( [^ ,]+){0,6} (hết|cạn|sạch)|thôi uống|"
    r"bữa (uống )?bữa (không|quên)|bữa đực bữa cái|không (còn|có) thuốc"
)
_FORGOT_TO_SAY = re.compile(r"quên (nói|kể|dặn|khai|hỏi)")
_ALL_TAKEN = re.compile(r"\b(đủ|đều)( cả)? hết\b")  # "Uống đủ hết" nghĩa là uống đủ cả, không phải hết thuốc.
_NEVER_MISSED = re.compile(r"(quên|bỏ|sót)( [^ ,]+){0,2} (mô|đâu|nào)( mô| đâu)?(?=$|,)|(không|chưa|chẳng|chả|đâu)( có| hề| bao giờ| khi nào| dám)* (quên|bỏ|sót)")
_REASONS = [
    ("het_thuoc", r"hết thuốc|(thuốc|vỉ)( [^ ,]+){0,6} (hết|cạn|sạch)|hết trọi|hết (từ|hồi|hôm)|không (còn|có) thuốc|chưa (đi )?lấy thuốc|uống hết rồi"),
    ("kho_chiu", r"uống( [^ ,]+){0,4} (là|bị|thấy|nó)( [^ ,]+){0,3} (khó chịu|mệt|bị|chóng mặt|ói|nôn|đau|ngứa|ho|xót)|khó chịu|"
                 r"không chịu được thuốc|thuốc hành|sợ thuốc|uống( [^ ,]+){0,3} chóng mặt"),
    ("thay_khoe", r"(thấy|đang|người)( [^ ,]+){0,2} khỏe|khỏe (rồi|re|lại)|huyết áp( [^ ,]+){0,2} (ổn|bình thường)|đỡ rồi|hết bệnh|bình thường rồi"),
    ("quen", r"\bquên\b|không nhớ|lú lẫn|lẫn rồi|sót"),
    ("khac", r"bận|đi (chơi|xa|đám|quê)|tốn tiền|đắt|mắc quá|ngại|lười|chán uống|nghe (người ta|hàng xóm)|thuốc nam|lá cây|trên mạng|sợ hại|nhiều thuốc"),
]
_ONSET = re.compile(
    r"(từ|hồi|khoảng|cách đây|được|chừng)( [^ ,]+){0,2} (hôm qua|hôm kia|bữa kia|tuần trước|tháng trước|sáng nay|tối qua|đêm qua|hôm trước|"
    + NUMBER + r" (ngày|hôm|bữa|tuần|tháng))( (nay|trước|rồi))?|"
    r"(mấy|vài|" + NUMBER + r") (ngày|hôm|bữa|tuần|tháng)( (nay|trước|rồi))?|"
    r"hôm qua|hôm kia|tuần trước|sáng nay|tối qua|đêm qua|trưa nay|chiều qua|mới đây|lâu rồi|hôm nay"
)
_AFTER_MED = re.compile(
    r"(uống|thuốc)( [^ ,]+){0,4} (là|xong|thì|vào|vô)( [^ ,]+){0,4} (bị|chóng|đau|mệt|thấy|nôn|ói|ngứa|khó|liền|xây|choáng|ho)|"
    r"(sau|cứ) (khi )?uống( thuốc)?|uống( thuốc)? (vào|vô|xong) (là|thì)"
)
_NOT_AFTER_MED = re.compile(r"(không|chẳng)( [^ ,]+){0,2} (liên quan|tại|do|phải)( [^ ,]+){0,2} thuốc|chưa uống( thuốc)? (cũng|đã)")
_SAD = re.compile(r"\bbuồn\b(?! (nôn|ói|ngủ|cười))|\brầu\b|cô đơn|tủi thân|\bkhóc\b|chán đời|chán nản|cô quạnh|thui thủi|nản lắm|trống vắng")
HAPPY = re.compile(r"\bvui\b|\bmừng\b|phấn khởi|hạnh phúc|thích lắm|khỏe re")
_NEGATED_SAD = re.compile(r"(không|chẳng|chả|đâu có)( [^ ,]+){0,2} (buồn|cô đơn|khóc)")


def extract_by_keywords(slot: str, utterance: str) -> dict:
    out: dict = {
        "missed_dose": None, "missed_days": None, "reason": None, "symptoms": [], "onset": None,
        "after_medication": None, "red_flags": [], "mood": None, "confidence": 0.9,
    }
    if is_blank(utterance):
        return out | {"confidence": 0.0}

    for f in lexicon.scan(utterance):
        if f.status != Status.CO:
            continue
        if f.group == "do":
            out["red_flags"].append({"code": f.key, "quote": f.quote})
        else:
            out["symptoms"].append({"name": f.key, "quote": f.quote})

    question_about_meds = asks_medication_change(utterance)
    for sentence in split_sentences(utterance):
        t = _FORGOT_TO_SAY.sub(" ", normalize(sentence.rstrip(".!? ")))
        t = _ALL_TAKEN.sub(r"\1", t)
        if not question_about_meds:
            _medication(out, slot, t, sentence)
        _details(out, slot, t, sentence)
        _mood(out, t, sentence)

    _short_answers(out, slot, utterance)
    if not _understood(out, slot, utterance):
        out["confidence"] = 0.4
    return out


def _set(out: dict, field: str, value, quote: str) -> None:
    if out[field] is None:
        out[field] = {"value": value, "quote": quote}


def _medication(out: dict, slot: str, t: str, sentence: str) -> None:
    missed = _MISSED.search(_NEVER_MISSED.sub(" ", t))
    if missed:
        out["missed_dose"] = {"value": True, "quote": sentence}
    elif _TAKEN.search(t) or _NEVER_MISSED.search(t):
        _set(out, "missed_dose", False, sentence)

    if missed or slot in ("missed_days", "reason"):
        for code, pattern in _REASONS:
            if re.search(pattern, t):
                _set(out, "reason", code, sentence)
                break
    if missed or slot == "missed_days":
        if m := re.search(NUMBER + r" (ngày|hôm|bữa|tuần|cữ|lần)", t):
            _set(out, "missed_days", min(to_number(m[1]) * (7 if m[2] == "tuần" else 1), 90), sentence)
        elif re.search(r"\b(hôm qua|hôm nay|sáng nay|tối qua)\b", t):
            _set(out, "missed_days", 1, sentence)


def _details(out: dict, slot: str, t: str, sentence: str) -> None:
    has_symptom = bool(out["symptoms"])
    if has_symptom or slot == "onset":
        if m := _ONSET.search(t):
            _set(out, "onset", m[0].strip(), sentence)
    if has_symptom or slot in ("after_med", "onset", "reason"):
        if _NOT_AFTER_MED.search(t):
            _set(out, "after_medication", False, sentence)
        elif _AFTER_MED.search(t):
            _set(out, "after_medication", True, sentence)


def _mood(out: dict, t: str, sentence: str) -> None:
    if _SAD.search(t) and not _NEGATED_SAD.search(t):
        out["mood"] = {"value": "buon", "quote": sentence}
    elif HAPPY.search(t) and "không vui" not in t:
        _set(out, "mood", "vui", sentence)
    if any(f["code"] == "tuyet_vong" for f in out["red_flags"]):
        out["mood"] = {"value": "tuyet_vong", "quote": sentence}


def _short_answers(out: dict, slot: str, utterance: str) -> None:
    answer = yes_no(utterance)
    if slot == "meds" and out["missed_dose"] is None and answer is not None:
        out["missed_dose"] = {"value": not answer, "quote": utterance}
    if slot == "meds" and out["missed_dose"] is None and re.search(r"(^|, |\. )((à|mà|thì) )*hết (rồi|trơn|sạch)", normalize(utterance)):
        out["missed_dose"] = {"value": True, "quote": utterance}
        _set(out, "reason", "het_thuoc", utterance)
    if slot == "reason" and out["symptoms"] and re.search(r"uống|thuốc", normalize(utterance)):
        out["reason"] = {"value": "kho_chiu", "quote": utterance}  # Kể uống vào là bị triệu chứng.
    if slot == "after_med" and answer is not None:
        _set(out, "after_medication", answer, utterance)


def _understood(out: dict, slot: str, utterance: str) -> bool:
    needed = {
        "meds": out["missed_dose"], "missed_days": out["missed_days"], "reason": out["reason"],
        "onset": out["onset"], "after_med": out["after_medication"],
    }
    if slot in needed:
        return needed[slot] is not None
    if slot == "health":
        return bool(out["symptoms"] or out["red_flags"] or yes_no(utterance) is not None or re.search(
            r"bình thường|khỏe|ổn|như (mọi|thường)|không( [^ ,]+){0,2} (sao|gì)|vẫn vậy", normalize(utterance)))
    return True
