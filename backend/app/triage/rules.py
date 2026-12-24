"""Bộ luật xếp mức Xanh, Vàng, Nghi Đỏ, Đỏ. BẢN NHÁP ĐỂ DEMO, CHƯA ĐƯỢC BÁC SĨ DUYỆT.

Mức do code ở đây quyết định, không do mô hình ngôn ngữ. Máy chỉ nâng mức, chỉ nhân viên y tế được hạ.
"""

import re

from pydantic import BaseModel

from app.models.extraction import RED_FLAG_LABELS, CallExtraction, Level, Mood, Reason, RedFlag
from app.triage.lexicon import RULES
from app.triage.text import normalize

MIN_CONFIDENCE = RULES["nguong"]["do_chac_chan_toi_thieu"]
FORGET_DAYS_YELLOW = RULES["nguong"]["so_ngay_quen_thanh_vang"]

# Dấu hiệu khẩn hay đi cùng nhau thì hỏi lại chung một câu.
SIGN_GROUP = {
    RedFlag.DAU_NGUC: "tim_phoi", RedFlag.KHO_THO: "tim_phoi", RedFlag.NGAT: "ngat", RedFlag.YEU_LIET: "than_kinh",
    RedFlag.NOI_KHO: "than_kinh", RedFlag.TUYET_VONG: "tuyet_vong",
}


class TriageReason(BaseModel):
    code: str
    level: Level
    text: str
    quote: str | None = None
    turn_no: int | None = None


class TriageContext(BaseModel):
    """Những điều bộ luật cần biết ngoài thông tin bóc được."""

    handoff: bool = False
    previous_mood_sad: bool = False
    asked_to_change_medication: str | None = None
    resolved_red: list[tuple[str, str]] = []
    red_check_yes: tuple[str, int] | None = None
    red_check_unclear: bool = False
    body_unclear: tuple[str, int] | None = None
    suspected_red: list[tuple[RedFlag, str, int]] = []  # Chỉ mô hình báo, đang chờ hoặc chưa có câu trả lời rõ.
    denied_red: list[tuple[RedFlag, str, int]] = []  # Chỉ mô hình báo, người bệnh nói rõ là không.
    keywords_only: bool = False
    sad_lasting: str | None = None
    incomplete: bool = False
    utterances: list[str] = []


class TriageResult(BaseModel):
    level: Level
    reasons: list[TriageReason]
    needs_human_check: bool


def merge_levels(*levels: Level) -> Level:
    return max(levels, key=lambda x: x.rank)


def triage(x: CallExtraction, ctx: TriageContext | None = None) -> TriageResult:
    ctx = ctx or TriageContext()
    reasons = _red(x, ctx) + _suspected(ctx) + _yellow(x, ctx)
    level = merge_levels(Level.XANH, *(r.level for r in reasons))
    if not reasons:
        reasons = [_green(x)]
    if ctx.keywords_only:
        reasons.append(TriageReason(code="chi_tu_khoa", level=Level.XANH, text="Mô hình AI không trả lời, cuộc này chỉ xét bằng từ khóa"))
    reasons.sort(key=lambda r: -r.level.rank)
    return TriageResult(level=level, reasons=reasons, needs_human_check=level != Level.XANH)


def _red(x: CallExtraction, ctx: TriageContext) -> list[TriageReason]:
    out = [
        TriageReason(
            code=f.code, level=Level.DO, text=f"Dấu hiệu khẩn: {RED_FLAG_LABELS[f.code]}", quote=f.quote, turn_no=f.turn_no
        )
        for f in x.red_flags
    ]
    if x.mood and x.mood.value == Mood.TUYET_VONG and not any(f.code == RedFlag.TUYET_VONG for f in x.red_flags):
        out.append(_reason(x, "tuyet_vong", "Dấu hiệu khẩn: tuyệt vọng", x.mood.quote, "mood", Level.DO))
    if ctx.red_check_yes:
        quote, turn_no = ctx.red_check_yes
        out.append(TriageReason(
            code="dau_nguc_hoac_kho_tho", level=Level.DO, text="Trả lời có khi được hỏi đau ngực hay khó thở",
            quote=quote, turn_no=turn_no,
        ))
    return out


def _suspected(ctx: TriageContext) -> list[TriageReason]:
    return [
        TriageReason(
            code="nghi_do", level=Level.NGHI_DO, text=f"AI nghi {RED_FLAG_LABELS[code]}, hỏi lại chưa rõ. Gọi kiểm tra ngay",
            quote=quote, turn_no=turn_no,
        )
        for code, quote, turn_no in ctx.suspected_red
    ]


def _yellow(x: CallExtraction, ctx: TriageContext) -> list[TriageReason]:
    out = [
        TriageReason(code="trieu_chung", level=Level.VANG, text=f"Triệu chứng mới: {s.name}", quote=s.quote, turn_no=s.turn_no)
        for s in x.symptoms
    ]
    out += _medication(x)

    if x.mood and x.mood.value == Mood.BUON:
        lasting = re.search(RULES["buon_keo_dai"], normalize(x.mood.quote))
        if lasting or ctx.sad_lasting or ctx.previous_mood_sad:
            out.append(_reason(x, "buon_keo_dai", "Buồn kéo dài", x.mood.quote, "mood"))
    if ctx.asked_to_change_medication:
        out.append(TriageReason(
            code="hoi_doi_thuoc", level=Level.VANG, text="Hỏi về ngưng hoặc đổi thuốc", quote=ctx.asked_to_change_medication
        ))
    for code, quote in ctx.resolved_red:
        label = RED_FLAG_LABELS[RedFlag(code)]
        out.append(TriageReason(code="do_da_het", level=Level.VANG, text=f"Từng có {label}, nay kể đã hết", quote=quote))
    for code, quote, turn_no in ctx.denied_red:
        out.append(TriageReason(
            code="nghi_ma_noi_khong", level=Level.VANG, quote=quote, turn_no=turn_no,
            text=f"AI nghi dấu hiệu khẩn ({RED_FLAG_LABELS[code]}), người bệnh nói không có",
        ))
    for text in ctx.utterances:
        if re.search(RULES["giau_benh"], normalize(text)):
            out.append(TriageReason(code="giau_benh", level=Level.VANG, text="Không muốn cho người khác biết", quote=text))
            break

    if ctx.handoff:
        out.append(TriageReason(code="chuyen_nguoi_that", level=Level.VANG, text="AI không hiểu được lời kể, cần người thật"))
    elif ctx.incomplete:
        out.append(TriageReason(code="do_dang", level=Level.VANG, text="Cuộc gọi bị ngắt, chưa hỏi hết"))
    elif x.missed_dose is None and not (x.red_flags or ctx.red_check_yes):
        out.append(TriageReason(code="khong_chac", level=Level.VANG, text="AI chưa rõ người bệnh có uống thuốc không"))
    elif x.confidence < MIN_CONFIDENCE:
        out.append(TriageReason(code="khong_chac", level=Level.VANG, text="AI không chắc về lời kể"))
    if ctx.body_unclear and not x.symptoms and not x.red_flags:
        quote, turn_no = ctx.body_unclear
        out.append(TriageReason(
            code="co_the_chua_ro", level=Level.VANG, text="Có nhắc tới cơ thể nhưng AI chưa hiểu", quote=quote, turn_no=turn_no
        ))
    if ctx.red_check_unclear:
        out.append(TriageReason(code="khong_chac_do", level=Level.VANG, text="Chưa rõ có đau ngực hay khó thở không"))
    return out


def _medication(x: CallExtraction) -> list[TriageReason]:
    if not (x.missed_dose and x.missed_dose.value):
        return []
    days = x.missed_days.value if x.missed_days else None
    suffix = f" ({days} ngày)" if days else ""
    if x.reason is None:
        return [_reason(x, "bo_thuoc", f"Bỏ thuốc, chưa rõ lý do{suffix}", x.missed_dose.quote, "missed_dose")]
    if x.reason.value == Reason.QUEN:
        if days is None or days < FORGET_DAYS_YELLOW:
            return []
        return [_reason(x, "quen_nhieu", f"Quên thuốc nhiều ngày{suffix}", x.reason.quote, "reason")]
    text = {
        Reason.HET_THUOC: "Hết thuốc",
        Reason.THAY_KHOE: "Tự ngưng thuốc vì thấy khỏe",
        Reason.KHO_CHIU: "Tự ngưng thuốc vì khó chịu",
        Reason.KHAC: "Tự ngưng thuốc, lý do khác",
    }[x.reason.value]
    return [_reason(x, x.reason.value.value, text + suffix, x.reason.quote, "reason")]


def _green(x: CallExtraction) -> TriageReason:
    if x.missed_dose and x.missed_dose.value:
        return _reason(x, "quen_it", "Có quên thuốc, tiếp tục gọi nhắc", x.missed_dose.quote, "missed_dose", Level.XANH)
    quote = x.missed_dose.quote if x.missed_dose else None
    return _reason(x, "on_dinh", "Uống thuốc đều, không có gì lạ", quote, "missed_dose", Level.XANH)


def _reason(x, code, text, quote, field, level=Level.VANG) -> TriageReason:
    return TriageReason(code=code, level=level, text=text, quote=quote, turn_no=x.evidence_turns.get(field))
