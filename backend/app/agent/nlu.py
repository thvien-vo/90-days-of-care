"""Hiểu các câu trả lời ngắn bằng luật: có hay không, bận, hỏi đổi thuốc, hỏi AI là ai."""

import re

from app.triage import lexicon
from app.triage.text import Status, normalize

_LEAD = r"^(?:(?:dạ|ờ|ừm|à|ừ|ừa|vâng|thì|thôi|cháu|con|ơi|bà|ông|tui|tôi|này|,|cũng)\s*,?\s*)*"
_NO = re.compile(
    _LEAD + r"(?:không|chưa|chẳng|chả|đâu có|có đâu|có gì đâu|có bị gì đâu|làm gì có|khỏi|đừng|hết rồi)\b"
)
_YES = re.compile(
    _LEAD + r"(?:có|đúng|phải|được|rồi|đồng ý|ok|okê|ô kê|tiện|nghe được|bị|hơi|chút|thỉnh thoảng|lâu lâu|cứ|nói đi|rảnh|đang rảnh)\b"
)
_ONLY_YES = re.compile(r"^(?:dạ|ờ|ừ|ừa|ừm|vâng|ạ|\s|,)+(?:cháu|con|ạ|nói đi)?$")


def yes_no(text: str) -> bool | None:
    t = normalize(text).rstrip(".!? ")
    if not t:
        return None
    if re.match(_LEAD + r"không (sao|có gì|vấn đề)\b", t) and re.search(r"\bcứ\b|\bđi\b|được", t):
        return True
    if re.match(_LEAD + r"(không|chưa|chẳng|chả) (biết|rõ|nhớ|chắc|để ý|hiểu)\b", t):
        return None
    if _NO.match(t):
        return False
    if _YES.match(t) or _ONLY_YES.match(t):
        return True
    return None


_ECHO_YES = re.compile(r"\b(đau|tức|nặng|khó|ngộp|yếu|tê|ngất|xỉu)( [^ ,]+){0,2} (lắm|quá|dữ|ghê|thật|thiệt)\b|\b(đúng|chính) (rồi|vậy|thế|là)\b")
_BUT = re.compile(r"\b(nhưng|có điều|được cái|chỉ có)\b")
_NOT_SURE = re.compile(r"\b(không|chưa|chẳng|chả) (biết|rõ|chắc|nhớ|hiểu|để ý)\b|\b(hình như|có khi|không hẳn|không thường|lâu lâu|thỉnh thoảng|đôi khi|đôi lúc)\b")


def confirms_sign(text: str) -> bool | None:
    """Trả lời câu hỏi lại dấu hiệu khẩn. Chỉ True hoặc False khi nói rõ, còn ngờ thì None."""
    t = normalize(text)
    signs = [f.status for f in lexicon.scan(text) if f.group == "do"]
    if Status.CO in signs:
        return True
    answer = yes_no(text)
    denied = answer is False or bool(signs)
    if answer is True:
        return None if signs else True
    if denied:
        if _NOT_SURE.search(t) or (_BUT.search(t) and not lexicon.symptoms(text)):
            return None
        return False
    if _ECHO_YES.search(t) and not re.search(r"\b(không|chẳng|chả|chưa|đâu)\b", t):
        return True
    return None


def consents(text: str) -> bool | None:
    """Đồng ý phải rõ ràng. Có ý từ chối ở bất kỳ đâu thì là không."""
    t = normalize(text)
    if re.search(r"\b(đừng|khỏi|không (cho|đồng|muốn|thích|ghi|được|nên)|ngại|thôi)\b", t):
        return False
    if re.search(r"\b(đồng ý|cứ ghi|ghi đi|cho ghi|ghi âm đi|cứ (nhắn|báo)|(nhắn|báo) (đi|giùm|giúp|dùm))\b", t):
        return True
    return yes_no(text)


def stops_recording(text: str) -> bool:
    """Đang gọi mà đổi ý, không cho ghi âm nữa."""
    t = normalize(text)
    return bool(re.search(r"\b(đừng|thôi|khỏi|ngừng|ngưng|dừng|tắt|không cho|không muốn|không thích)( [^ ,]+){0,3} (ghi âm|ghi tiếng|thu âm|thu tiếng)", t))


def is_busy(text: str) -> bool:
    t = normalize(text)
    if re.search(r"\b(không|chẳng|hết) bận\b", t):
        return False
    return bool(re.search(
        r"\bbận\b|(không|chưa|chẳng) (tiện|rảnh)|gọi lại|để khi khác|khi khác|"
        r"\bđang (ăn|nấu|ngủ|đi|tắm|họp|dở|coi|giặt|đón|ở ngoài|có khách)|\b(lát|tí|chút) nữa\b", t))


_CHANGE = r"(?:ngưng|ngừng|dừng|bỏ|nghỉ|giảm|tăng|đổi|bớt|thôi|uống (?:gấp|thêm|bớt|ít|nhiều)|uống)"


def asks_medication_change(text: str) -> bool:
    """Người bệnh hỏi có nên ngưng, đổi, tăng, giảm thuốc không."""
    t = normalize(text).rstrip(".!? ")
    ask = r"(?:được không|được chưa|có sao không|có được không|có được|không cháu|không con|hay sao|không|nhé cháu|cháu nhỉ)$"
    change = r"(?:ngưng|ngừng|dừng|bỏ|nghỉ|giảm|tăng|đổi|bớt|thôi|uống (?:gấp|thêm|bớt|ít|nhiều))"
    if re.search(rf"(có nên|nên|có cần|cần|hay là|hay)( [^ ,]+){{0,3}} {_CHANGE}( [^ ,]+){{0,5}}", t) and (
        "thuốc" in t or "liều" in t or "viên" in t or "uống" in t
    ) and re.search(r"(có nên|hay là)|" + ask, t):
        return True
    return bool(re.search(rf"\b{change}\b.{{0,30}}{ask}", t) and re.search(r"thuốc|liều|viên|uống", t))


def asks_identity(text: str) -> bool:
    t = normalize(text)
    return bool(re.search(
        r"(cháu|con|cô|ai) (là|tên)( [^ ,]+){0,2} (ai|gì|người|máy)|người thật|có phải (người|máy|robot)|ai (đấy|đó|vậy|thế|gọi)|"
        r"(là|hay) (máy|robot|người máy)", t))


def is_blank(text: str) -> bool:
    return not normalize(text).strip(" .!?")
