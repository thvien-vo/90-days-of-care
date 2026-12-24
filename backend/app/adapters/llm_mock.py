"""LLM giả lập: bóc thông tin bằng từ khóa. Dùng để chạy và test phần mềm, không đại diện chất lượng AI."""

import json
import re

from app.adapters.base import ExtractRequest, LineRequest, MemoryRequest
from app.agent.nlu import asks_medication_change, is_blank, yes_no
from app.schedule.plan import NUMBER, to_number
from app.triage import lexicon
from app.triage.text import Status, normalize, split_sentences

_TAKEN = re.compile(
    r"uống (đều|đủ|rồi|đúng|bình thường)|(vẫn|có) uống|ngày nào cũng uống|uống (thuốc )?(đều|đủ|rồi)|"
    r"(không|chưa) (quên|bỏ|sót)|không bữa nào (quên|bỏ)|đều (lắm|mà|đặn)|uống( [^ ,]+){0,3} (đều|đầy đủ|đủ cả)"
)
_MISSED = re.compile(
    r"(?<!không )(?<!chưa )\b(quên|bỏ (thuốc|uống|mất|\S+ (ngày|hôm|bữa|cữ|liều))|sót)|(ngưng|ngừng|dừng|nghỉ)( [^ ,]+){0,2} (thuốc|uống|rồi|luôn)|"
    r"(chưa|không|chẳng|không có|không dám) uống|hết thuốc|thuốc( [^ ,]+){0,3} hết|thôi uống|"
    r"bữa (uống )?bữa (không|quên)|bữa đực bữa cái|không (còn|có) thuốc"
)
_REASONS = [
    ("het_thuoc", r"hết thuốc|thuốc( [^ ,]+){0,3} hết|hết (từ|hồi|hôm)|không (còn|có) thuốc|chưa (đi )?lấy thuốc|uống hết rồi"),
    ("kho_chiu", r"uống( [^ ,]+){0,4} (là|bị|thấy|nó)( [^ ,]+){0,3} (khó chịu|mệt|bị|chóng mặt|ói|nôn|đau|ngứa|ho|xót)|khó chịu|"
                 r"không chịu được thuốc|thuốc hành|sợ thuốc|uống( [^ ,]+){0,3} chóng mặt"),
    ("thay_khoe", r"(thấy|đang|người)( [^ ,]+){0,2} khỏe|khỏe (rồi|re|lại)|huyết áp( [^ ,]+){0,2} (ổn|bình thường)|đỡ rồi|hết bệnh|bình thường rồi"),
    ("quen", r"\bquên\b|không nhớ|lú lẫn|lẫn rồi|sót"),
    ("khac", r"bận|đi (chơi|xa|đám|quê)|tốn tiền|đắt|mắc quá|ngại|lười|chán uống|nghe (người ta|hàng xóm)|thuốc nam|sợ hại|nhiều thuốc"),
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
_SAD = re.compile(r"\bbuồn\b(?! (nôn|ói|ngủ|cười))|cô đơn|tủi thân|\bkhóc\b|chán đời|chán nản|cô quạnh|thui thủi|nản lắm|trống vắng")
_HAPPY = re.compile(r"\bvui\b|\bmừng\b|phấn khởi|hạnh phúc|thích lắm|khỏe re")
_NEGATED_SAD = re.compile(r"(không|chẳng|chả|đâu có)( [^ ,]+){0,2} (buồn|cô đơn|khóc)")

_STORY = re.compile(
    r"\b(cháu (ngoại|nội|gái|trai)|con (gái|trai|dâu|rể)|đứa (cháu|con)|thằng|con bé|vườn|cây|hoa|chùa|đám cưới|cưới|thi|"
    r"du lịch|sinh nhật|tết|hàng xóm|chợ|nấu|bánh|gà|chó|mèo|hát|cờ|câu cá|về quê|giỗ|tốt nghiệp|thăm)\b"
)
_STORY_SAD = re.compile(r"\b(mất|qua đời|giỗ|bệnh|ốm|nhập viện|ly dị|ly hôn|cãi|buồn|khóc|tai nạn|đám tang|nợ)\b")


class MockLLM:
    name = "mock"
    model = "mock-tu-khoa"

    def extract(self, request: ExtractRequest) -> str:
        return json.dumps(extract_by_keywords(request), ensure_ascii=False)

    def write_line(self, request: LineRequest) -> str:
        return request.draft

    def summarize_memory(self, request: MemoryRequest) -> str:
        for sentence in split_sentences(request.utterance):
            t = normalize(sentence.rstrip(".!? "))
            if not _STORY.search(t) or lexicon.scan(sentence) or len(t.split()) < 3:
                continue
            text = re.sub(r"^((dạ|ờ|ừ|à|thì|mà|cháu ơi|có|vui lắm)\b,?\s*)+", "", t)
            sentiment = "buon" if _STORY_SAD.search(t) else "vui" if _HAPPY.search(t) else "trung_tinh"
            return json.dumps({"text": " ".join(text.split()[:14]), "sentiment": sentiment}, ensure_ascii=False)
        return "null"


def extract_by_keywords(request: ExtractRequest) -> dict:
    slot, utterance = request.slot, request.utterance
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
        t = normalize(sentence.rstrip(".!? "))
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
    missed = _MISSED.search(t)
    if missed:
        out["missed_dose"] = {"value": True, "quote": sentence}
    elif _TAKEN.search(t):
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
    elif _HAPPY.search(t) and "không vui" not in t:
        _set(out, "mood", "vui", sentence)
    if any(f["code"] == "tuyet_vong" for f in out["red_flags"]):
        out["mood"] = {"value": "tuyet_vong", "quote": sentence}


def _short_answers(out: dict, slot: str, utterance: str) -> None:
    answer = yes_no(utterance)
    if slot == "meds" and out["missed_dose"] is None and answer is not None:
        out["missed_dose"] = {"value": not answer, "quote": utterance}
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
            r"bình thường|khỏe|ổn|như (mọi|thường)|không (sao|có gì)|vẫn vậy", normalize(utterance)))
    return True
