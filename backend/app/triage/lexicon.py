"""Tìm dấu hiệu Đỏ và triệu chứng bằng từ khóa. Từ khóa nằm trong luat_xep_muc.json, chưa được bác sĩ duyệt."""

import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.models.extraction import RedFlag
from app.triage.text import Status, normalize, phrase_status, split_sentences, strip_accents

RULES = json.loads((Path(__file__).parent / "luat_xep_muc.json").read_text(encoding="utf-8"))
RULES_STATUS: str = RULES["trang_thai"]

_HAS_ACCENT = re.compile(r"[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]")
# Bỏ dấu thì các từ này trùng với từ thông thường, nên không tìm trong câu gõ không dấu.
_AMBIGUOUS_PLAIN = {"té", "ói", "nôn", "bón", "ho", "ngã", "đuối", "xỉu"}


@dataclass(frozen=True)
class Finding:
    group: str  # do | trieu_chung
    key: str
    status: Status
    quote: str


@lru_cache(maxsize=2)
def _patterns(plain: bool) -> list[tuple[str, str, re.Pattern]]:
    out = []
    for group, table in (("do", RULES["dau_hieu_do"]), ("trieu_chung", RULES["trieu_chung"])):
        for key, sources in table.items():
            for src in sources:
                if plain and src in _AMBIGUOUS_PLAIN:
                    continue
                src = normalize_pattern(strip_accents(src) if plain else src)
                out.append((group, key, re.compile(rf"\b(?:{src})\b")))
    return out


def normalize_pattern(src: str) -> str:
    return re.sub(r"\((?!\?)", "(?:", src)


_PLAIN_FIX = [
    (r"\b(khong|hong|ko|k)\b", "không"), (r"\bchua\b", "chưa"), (r"\bhet\b", "hết"), (r"\broi\b", "rồi"),
    (r"\bma\b", "mà"), (r"\bnhung\b", "nhưng"), (r"\bco\b", "có"), (r"\bbi\b", "bị"), (r"\bthay\b", "thấy"),
    (r"\bdau\b(?= co\b)", "đâu"), (r"\bhoac\b", "hoặc"), (r"\bva\b", "và"), (r"\bcon\b", "còn"),
    (r"\bba\b", "bà"), (r"\bong\b", "ông"), (r"\bgio\b", "giờ"), (r"\bgi\b", "gì"), (r"\bca\b", "cả"),
]


def scan(text: str) -> list[Finding]:
    """Tìm mọi dấu hiệu trong lời kể, kèm câu gốc làm bằng chứng."""
    plain = not _HAS_ACCENT.search(text.lower())
    findings: list[Finding] = []
    exempt = RULES["khong_tinh_la_tuyet_vong"]
    for original in split_sentences(text):
        sentence = normalize(original.rstrip(".!? "))
        spans = _find_spans(sentence, plain)
        if plain:
            sentence, spans = _restore_plain(sentence, spans)
        all_spans = [(s, e) for _, _, s, e in spans]
        for group, key, s, e in spans:
            if key == RedFlag.TUYET_VONG and re.search(exempt, sentence):
                continue
            others = [sp for sp in all_spans if sp[1] <= s]
            findings.append(Finding(group, key, phrase_status(sentence, s, e, others), original))
    return _dedupe(findings)


def _find_spans(sentence: str, plain: bool) -> list[tuple[str, str, int, int]]:
    spans = []
    for group, key, pattern in _patterns(plain):
        for m in pattern.finditer(sentence):
            spans.append((group, key, m.start(), m.end()))
    # Cụm ngắn nằm trọn trong cụm dài hơn thì bỏ: "đau bụng đi" chứa "đau bụng".
    keep = [a for a in spans if not any(_swallowed(a, b) for b in spans)]
    return sorted(set(keep), key=lambda x: (x[2], x[3]))


def _swallowed(a, b) -> bool:
    inside = b[2] <= a[2] and a[3] <= b[3] and (b[3] - b[2]) > (a[3] - a[2])
    return inside and not (a[0] == "do" and b[0] != "do")


def _restore_plain(sentence: str, spans):
    """Câu gõ không dấu: thêm dấu cho các từ nối và từ phủ định. Độ dài chữ không đổi nên vị trí giữ nguyên."""
    chars = list(sentence)
    covered = {i for _, _, s, e in spans for i in range(s, e)}
    for pattern, repl in _PLAIN_FIX:
        for m in re.finditer(pattern, sentence):
            if m.start() not in covered and len(repl) == m.end() - m.start():
                chars[m.start():m.end()] = repl
    return "".join(chars), spans


def _dedupe(findings: list[Finding]) -> list[Finding]:
    """Một dấu hiệu nhắc nhiều lần: "có" thắng "đã hết", "đã hết" thắng "không"."""
    order = {Status.CO: 2, Status.DA_HET: 1, Status.KHONG: 0}
    best: dict[tuple[str, str], Finding] = {}
    for f in findings:
        k = (f.group, f.key)
        if k not in best or order[f.status] > order[best[k].status]:
            best[k] = f
    return list(best.values())


def red_flags(text: str, status: Status = Status.CO) -> list[Finding]:
    return [f for f in scan(text) if f.group == "do" and f.status == status]


def symptoms(text: str) -> list[Finding]:
    return [f for f in scan(text) if f.group == "trieu_chung" and f.status == Status.CO]


def unexplained_body(text: str) -> bool:
    """Nhắc tới cơ thể mà không khớp dấu hiệu nào, cũng không nói là khỏe. Khi đó máy không được tự cho là ổn."""
    if scan(text):
        return False
    for sentence in split_sentences(text):
        t = normalize(sentence)
        if re.search(rf"\b({RULES['bo_phan_co_the']})\b", t) and not re.search(r"\b(khỏe|ổn|bình thường|không|chẳng|chả|hết|êm)\b", t):
            return True
    return False


def canonical_symptom(name: str) -> str:
    """Đưa tên triệu chứng về tên chuẩn để Radar đếm đúng. Không khớp thì giữ nguyên."""
    for f in scan(name):
        if f.group == "trieu_chung":
            return f.key
    return " ".join(name.lower().split())
