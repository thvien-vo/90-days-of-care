"""Gọi LLM để bóc thông tin, kiểm tra schema và bằng chứng, rồi gộp vào thông tin cả cuộc gọi."""

import re

from pydantic import ValidationError

from app.adapters.base import LLM, AdapterError, ExtractRequest
from app.models.extraction import CallExtraction, CallRedFlag, CallSymptom, Mood, TurnExtraction
from app.triage.lexicon import canonical_symptom
from app.triage.text import normalize

MAX_ATTEMPTS = 2
FIELD_SLOT = {
    "missed_dose": "meds", "missed_days": "missed_days", "reason": "reason", "onset": "onset", "after_medication": "after_med",
}


class NeedHuman(Exception):
    """Mô hình lỗi hoặc trả sai schema hai lần: chuyển người thật."""


def extract_turn(llm: LLM, request: ExtractRequest) -> TurnExtraction:
    error: Exception | None = None
    for _ in range(MAX_ATTEMPTS):
        try:
            return drop_unsupported(TurnExtraction.model_validate_json(llm.extract(request)), request.utterance)
        except (ValidationError, AdapterError) as e:
            error = e
    raise NeedHuman(str(error)) from error


def drop_unsupported(x: TurnExtraction, utterance: str) -> TurnExtraction:
    """Mục nào không có câu gốc trong lời kể thì bỏ, vì mô hình có thể đã đoán. Riêng dấu hiệu Đỏ luôn giữ."""
    said = _plain(utterance)

    def supported(quote: str) -> bool:
        return bool(_plain(quote)) and _plain(quote) in said

    changes: dict = {}
    dropped = False
    for name in ("missed_dose", "missed_days", "reason", "onset", "after_medication", "mood"):
        item = getattr(x, name)
        if item is None or supported(item.quote):
            continue
        if name == "mood" and item.value == Mood.TUYET_VONG:
            changes[name] = item.model_copy(update={"quote": utterance})
            continue
        changes[name] = None
        dropped = True
    symptoms = [s for s in x.symptoms if supported(s.quote)]
    dropped = dropped or len(symptoms) < len(x.symptoms)
    changes["symptoms"] = symptoms
    changes["red_flags"] = [f if supported(f.quote) else f.model_copy(update={"quote": utterance}) for f in x.red_flags]
    if dropped:
        changes["confidence"] = min(x.confidence, 0.5)
    return x.model_copy(update=changes)


def _plain(text: str) -> str:
    return " ".join(re.sub(r"[^\w\s]", " ", normalize(text)).split())


def merge_turn(call: CallExtraction, turn: TurnExtraction, turn_no: int, red_source: str) -> None:
    """Gộp một lượt vào cuộc gọi. Đã nhận bỏ thuốc thì câu "uống đều" không xóa được."""
    if turn.missed_dose and not (call.missed_dose and call.missed_dose.value and not turn.missed_dose.value):
        _put(call, "missed_dose", turn.missed_dose, turn_no)
    for name in ("missed_days", "reason", "onset", "after_medication"):
        if (item := getattr(turn, name)) is not None:
            _put(call, name, item, turn_no)
    if turn.mood and not (call.mood and _mood_rank(call.mood.value) > _mood_rank(turn.mood.value)):
        _put(call, "mood", turn.mood, turn_no)

    known = {s.name for s in call.symptoms}
    for s in turn.symptoms:
        name = canonical_symptom(s.name)
        if name not in known:
            known.add(name)
            call.symptoms.append(CallSymptom(name=name, quote=s.quote, turn_no=turn_no))
    add_red_flags(call, [(f.code, f.quote) for f in turn.red_flags], turn_no, red_source)


def add_red_flags(call: CallExtraction, flags: list[tuple[str, str]], turn_no: int, source: str) -> None:
    known = {f.code for f in call.red_flags}
    for code, quote in flags:
        if code not in known:
            known.add(code)
            call.red_flags.append(CallRedFlag(code=code, quote=quote, turn_no=turn_no, source=source))


def _put(call: CallExtraction, name: str, item, turn_no: int) -> None:
    setattr(call, name, item)
    call.evidence_turns[name] = turn_no


def _mood_rank(mood: Mood) -> int:
    return {Mood.VUI: 0, Mood.BINH_THUONG: 0, Mood.BUON: 1, Mood.TUYET_VONG: 2}[mood]
