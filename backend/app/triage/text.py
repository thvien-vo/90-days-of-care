"""Chuẩn hóa tiếng Việt và xét phủ định quanh một cụm từ."""

import re
import unicodedata
from enum import StrEnum

# Kiểu bỏ dấu cũ và mới ở cuối âm tiết: hoà/hòa, khoẻ/khỏe, thuỷ/thủy.
_TONE = {
    "oà": "òa", "oá": "óa", "oả": "ỏa", "oã": "õa", "oạ": "ọa",
    "oè": "òe", "oé": "óe", "oẻ": "ỏe", "oẽ": "õe", "oẹ": "ọe",
}
_TONE_RE = re.compile("(" + "|".join(_TONE) + r")\b")

_DIALECT = [
    (r"\b(hổng|hỏng|hong|hok|ko|khum|nỏ)\b", "không"),
    # "hông" vừa là "không" vừa là phần hông, nên chỉ đổi khi đi trước động từ.
    (r"\bhông(?= (có|bị|đau|thấy|khó|thở|còn|được|nổi|uống|biết|sao|muốn|dám|quên|nhấc|nói)\b)", "không"),
    (r"\b(xỉu|xĩu)\b", "xỉu"),
    (r"\b(uốn|uốg)\b", "uống"),
]


def normalize(text: str) -> str:
    t = unicodedata.normalize("NFC", text).lower()
    t = _TONE_RE.sub(lambda m: _TONE[m[1]], t)
    t = re.sub(r"[\"“”'’()\[\]…]", " ", t)
    for pattern, repl in _DIALECT:
        t = re.sub(pattern, repl, t)
    t = re.sub(r"\s*([,;:]|[.!?]+(?=\s))\s*", ", ", t)
    return " ".join(t.split()).strip(" ,")


def strip_accents(text: str) -> str:
    t = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in t if not unicodedata.combining(c))


def split_sentences(text: str) -> list[str]:
    """Tách câu, giữ nguyên chữ gốc để làm bằng chứng."""
    parts = [p.strip() for p in re.findall(r"[^.!?\n]+[.!?]*", text) if p.strip(" .!?\n")]
    out: list[str] = []
    for part in parts:
        # "Đau ngực hả? Không có đâu.": nhắc lại câu hỏi rồi mới trả lời, phải đọc liền nhau.
        if out and out[-1].endswith("?") and re.match(r"(?i)(dạ |ờ )?(không|chưa|đâu có|hổng|hông)\b", part):
            out[-1] += " " + part
        else:
            out.append(part)
    return out


class Status(StrEnum):
    CO = "co"
    KHONG = "khong"
    DA_HET = "da_het"


_NEGATOR = r"(?:không|chưa|chẳng|chả|đâu có|đâu bị|đâu thấy|làm gì có|nào có)"
_ENDED = r"(?:hết|khỏi|dứt)"
_FILLER = (
    r"(?:có|bị|thấy|còn|hề|cảm|giác|nghe|phải|là|bao giờ|khi nào|lần nào|cái|cơn|cũng|triệu chứng|dấu hiệu|"
    r"bà|ông|tui|tôi|bác|cô|chú|mình|người|trong|hẳn|được|cả)"
)
_CONNECTOR = r"(?:hay là|hay|hoặc là|hoặc|và|với|lẫn|cũng không|,)"
_FILLERS_ONLY = re.compile(rf"^(?:\s*{_FILLER})*\s*$")
_UNSURE = re.compile(r"(không|chẳng|chả|chưa) (biết|rõ|chắc)|hình như")
_TAIL_NONE = re.compile(r"^[^,]{0,12}?\b(gì|chi|đâu)\b( (cả|hết|đâu|ráo|sất))?")
_MILD = re.compile(r"^\s*(lắm|mấy|nhiều|dữ)\b")
_POST_NEG = re.compile(
    r"^\s*(?:hả|à|ạ|hở|hử|ấy|á)?\s*,?\s*(?:dạ|thì|là|cũng|bà|ông)?\s*"
    r"(?:không|chưa|đâu có|làm gì có|chẳng có)"
    r"(?:\s+(?:có|bị|thấy|hề|đâu|gì|cả|hết|cháu|con|ạ|nhé|nha|nghen|à|bao giờ))*\s*(?:$|,|\b(?:mà|nhưng|chỉ)\b)"
)
_POST_NOT_AT_ALL = re.compile(r"^\s*(?:gì\s+)?đâu(?!\s+(?:đó|đấy))\b")
_POST_ENDED = re.compile(
    r"^\s*,?\s*(?:nhưng|mà)?\s*(?:giờ|nay|bây giờ|hôm nay)?\s*(?:thì)?\s*(?:cũng|đã)?\s*(?:hết|khỏi|dứt)\s*(?:rồi|hẳn|$|,)"
)


def phrase_status(sentence: str, start: int, end: int, other_spans: list[tuple[int, int]]) -> Status:
    """Cụm từ ở [start, end) trong câu đã chuẩn hóa là có, không có, hay đã hết.

    Nguyên tắc an toàn: chỉ coi là phủ định khi từ phủ định nối thẳng tới cụm từ. Còn ngờ thì coi là có.
    other_spans là vị trí các triệu chứng khác, để hiểu "không đau ngực hay khó thở".
    """
    before, after = sentence[:start], sentence[end:]
    if _UNSURE.search(before):
        return Status.CO

    # "ngực không đau": từ phủ định nằm giữa cụm.
    if re.search(r"\S (không|chưa|chẳng|chả) (đau|tức|nặng|nhói|bị|nhức|sưng|phù|yếu|tê)", sentence[start:end]):
        return Status.KHONG

    if m := _last(rf"\b{_NEGATOR}\b", before):
        if _reaches(before[m.end():], m.end(), after, other_spans) and not _MILD.match(after):
            return Status.CO if _is_negated(before[: m.start()]) else Status.KHONG
    if m := _last(rf"\b{_ENDED}\b", before):
        if _reaches(before[m.end():], m.end(), after, other_spans):
            return Status.CO if _is_negated(before[: m.start()]) else Status.DA_HET

    if _POST_ENDED.match(after):
        return Status.DA_HET
    if _POST_NEG.match(after) or _POST_NOT_AT_ALL.match(after):
        return Status.KHONG
    return Status.CO


def _last(pattern: str, text: str) -> re.Match | None:
    found = None
    for found in re.finditer(pattern, text):
        pass
    return found


def _is_negated(prefix: str) -> bool:
    """Ngay trước từ phủ định lại có một từ phủ định nữa: "chưa hết đau", "không phải là không đau"."""
    m = _last(rf"\b{_NEGATOR}\b", prefix)
    return bool(m and _FILLERS_ONLY.match(prefix[m.end():]))


def _reaches(between: str, offset: int, after: str, other_spans: list[tuple[int, int]]) -> bool:
    if _FILLERS_ONLY.match(between):
        return True
    # Bỏ các triệu chứng nằm giữa, chỉ khi chúng được nối bằng "hay", "và" hoặc câu kết bằng "gì cả".
    chars = list(between)
    passed = False
    for s, e in other_spans:
        s, e = s - offset, e - offset
        if s >= 0 and e <= len(between):
            chars[s:e] = "\x00" * (e - s)
            passed = True
    if not passed:
        return False
    rest = re.sub("\x00+", " | ", "".join(chars))
    pieces = [p.strip() for p in rest.split("|")]
    listed_none = bool(_TAIL_NONE.match(after))
    if not _FILLERS_ONLY.match(pieces[0]):
        return False
    for piece in pieces[1:]:
        if piece in ("", ",") and not listed_none:
            return False
        if not re.fullmatch(rf"(?:{_CONNECTOR}|{_FILLER}|\s)*", piece):
            return False
    return True
