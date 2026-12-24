"""Kịch bản cuộc gọi dạng máy trạng thái. Không đụng cơ sở dữ liệu, nên dùng chung cho web, terminal và bệnh nhân ảo."""

import json
import re
from datetime import datetime, timedelta

from pydantic import BaseModel, ValidationError

from app.adapters.base import LLM, AdapterError, ExtractRequest, MemoryRequest
from app.adapters.llm_mock import MockLLM
from app.agent import nlu, speech
from app.agent.keywords import HAPPY, extract_by_keywords
from app.agent.understand import FIELD_SLOT, ModelDown, NeedHuman, add_keywords, add_red_flags, extract_turn, merge_turn
from app.models.extraction import CallExtraction, Level, Mood, RedFlag, TurnExtraction
from app.schedule.plan import parse_callback_time
from app.triage import lexicon
from app.triage.rules import MIN_CONFIDENCE, SIGN_GROUP, TriageContext, TriageResult, triage
from app.triage.text import Status, normalize

MAX_PATIENT_TURNS = 30
MAX_BLANK = 2
LONG_CALL_MINUTES = 5
KEYWORDS = MockLLM()  # Mô hình hỏng thì phần còn lại của cuộc gọi chạy bằng từ khóa.
REASKABLE = {"meds", "missed_days", "reason", "red_check", "consent", "family"}


class KnownMemory(BaseModel):
    id: int | None = None
    text: str
    follow_up: str | None = None


class NewMemory(BaseModel):
    text: str
    sentiment: str


class Paused(BaseModel):
    """Câu trả lời đang xử lý dở, tạm dừng để hỏi lại một dấu hiệu khẩn."""

    slot: str
    question: str
    text: str
    turn: TurnExtraction


class CallState(BaseModel):
    name: str
    pronoun: str
    minutes: int = 2
    revisit_date: str | None = None
    memory: KnownMemory | None = None
    family: str | None = None
    self_call: bool = False

    slot: str = "greet"
    turn_no: int = 0
    last_line: str = ""
    asked: list[str] = []
    retried: list[str] = []
    blanks: int = 0
    slot_confidence: dict[str, float] = {}
    extraction: CallExtraction = CallExtraction()
    context: TriageContext = TriageContext()

    confirming: str | None = None  # Nhóm dấu hiệu khẩn đang hỏi lại.
    confirmed_groups: list[str] = []  # Nhóm đã hỏi rồi thì không hỏi nữa.
    paused: Paused | None = None

    recording_allowed: bool | None = None
    recording_revoked: bool = False
    callback_at: datetime | None = None
    new_memories: list[NewMemory] = []
    memory_asked: bool = False
    family_allowed: bool | None = None
    outcome: str | None = None  # hoan_thanh | hen_lai | khan_cap | nghi_khan_cap | chuyen_nguoi_that | ngat_giua_chung
    finished: bool = False

    def say(self, template: str, **kw) -> str:
        return template.format(p=self.pronoun, P=self.pronoun.capitalize(), name=self.name, family=self.family or "người nhà", **kw)


def start(state: CallState) -> str:
    slot = "open" if state.self_call else "greet"
    return _speak(state, slot, state.say(speech.QUESTIONS[slot]))


def step(state: CallState, text: str, llm: LLM, now: datetime) -> str:
    """Nhận một lượt nói của người bệnh, trả câu AI nói tiếp."""
    if state.finished:
        raise ValueError("Cuộc gọi đã kết thúc")
    state.turn_no += 1
    state.context.utterances.append(text)
    if state.slot != "consent" and nlu.stops_recording(text):
        state.recording_revoked = state.recording_revoked or state.recording_allowed is True
        state.recording_allowed = False

    if _check_red_by_rules(state, text):
        _merge_keywords(state, text)
        return _red_reply(state)
    if state.slot == "red_hold":
        return _finish(state, "khan_cap", state.say(speech.RED_END))
    if state.context.keywords_only:
        llm = KEYWORDS
    if state.slot == "red_confirm":
        return _handle_confirm(state, text, llm, now)
    if nlu.is_blank(text):
        return _blank_reply(state)
    state.blanks = 0

    request = ExtractRequest(slot=state.slot, question=state.last_line, utterance=text)
    try:
        try:
            turn = extract_turn(llm, request)
        except ModelDown:
            state.context.keywords_only = True
            llm = KEYWORDS
            turn = extract_turn(llm, request)
        turn = add_keywords(turn, state.slot, text)
    except NeedHuman:
        _merge_keywords(state, text)  # Mô hình hỏng vẫn giữ điều từ khóa nghe ra, để điều dưỡng có thông tin.
        state.context.handoff = True
        return _finish(state, "chuyen_nguoi_that", state.say(speech.CLOSE_HANDOFF))
    turn, signs = _split_signs(turn)
    merge_turn(state.extraction, turn, state.turn_no, "luat")
    _update_confidence(state, turn)
    _note_suspicions(state, signs, text)
    if state.context.suspected_red:
        state.paused = Paused(slot=state.slot, question=state.last_line, text=text, turn=turn)
        return _ask_confirm(state)
    return _proceed(state, turn, text, llm, now)


def _proceed(state: CallState, turn: TurnExtraction, text: str, llm: LLM, now: datetime) -> str:
    """Đã hiểu câu trả lời và không có dấu hiệu khẩn: ghi lại rồi hỏi câu tiếp."""
    if state.context.body_unclear is None and not turn.symptoms and lexicon.unexplained_body(text):
        state.context.body_unclear = (text, state.turn_no)

    if len(state.context.utterances) >= MAX_PATIENT_TURNS:
        return _close(state)

    prefix = _answer_patient_question(state, text)
    if not prefix and state.slot != "consent" and nlu.stops_recording(text):
        prefix = speech.STOP_RECORDING
    if prefix and state.slot not in ("anything", "chat"):
        if _answered(state, turn, text):
            _record_answer(state, text, llm)
            return _next(state, llm, text, prefix)
        if (repeat := f"tra_loi_{state.slot}") not in state.retried:  # Chỉ hỏi lại một lần, không lặp mãi.
            state.retried.append(repeat)
            return _speak(state, state.slot, f"{prefix} {speech.sentences(_question(state, state.slot))[-1]}")
    if prefix:
        return _next(state, llm, text, prefix)
    return _handle_answer(state, turn, text, llm, now)


def hang_up(state: CallState) -> None:
    """Người bệnh cúp máy giữa chừng."""
    if state.finished:
        return
    red = state.slot == "red_hold"
    state.finished = True
    state.outcome = "khan_cap" if red else "nghi_khan_cap" if state.context.suspected_red else "ngat_giua_chung"
    if not red and "health" not in state.asked and not state.extraction.symptoms:
        state.context.incomplete = True


def judge(state: CallState) -> TriageResult:
    if state.slot_confidence:
        state.extraction.confidence = min(state.slot_confidence.values())
    return triage(state.extraction, state.context)


def worth_judging(state: CallState) -> bool:
    """Cuộc bận hẹn lại chỉ xếp mức khi người bệnh đã kể điều cần chú ý."""
    if state.outcome != "hen_lai":
        return True
    x, c = state.extraction, state.context
    return bool(c.denied_red or x.symptoms or x.red_flags or c.asked_to_change_medication or c.resolved_red or (x.missed_dose and x.missed_dose.value))


# --- Dấu hiệu Đỏ ---

def _check_red_by_rules(state: CallState, text: str) -> bool:
    found = [f for f in lexicon.scan(text) if f.group == "do"]
    add_red_flags(state.extraction, [(f.key, f.quote) for f in found if f.status == Status.CO], state.turn_no, "luat")
    state.context.resolved_red += [(f.key, f.quote) for f in found if f.status == Status.DA_HET]
    if any(f.status == Status.CO for f in found):
        state.context.suspected_red = []  # Đã chắc là Đỏ.
        return True
    if state.slot == "red_check" and not any(f.status == Status.DA_HET for f in found):
        if nlu.yes_no(text) is True and not _denies(text):
            state.context.red_check_yes = (text, state.turn_no)
            return True
    return False


def _denies(text: str) -> bool:
    """"Có chóng mặt thôi, không đau": có trả lời khác nhưng vẫn phủ nhận dấu hiệu được hỏi."""
    others = lexicon.symptoms(text)
    return bool(others) and bool(re.search(r"\b(thôi|chỉ|không)\b", normalize(text)))


def _split_signs(turn: TurnExtraction) -> tuple[TurnExtraction, list[tuple[RedFlag, str]]]:
    """Từ khóa đã báo Đỏ thì không tới đây, nên dấu hiệu khẩn còn lại đều chỉ do mô hình báo. Tách ra để hỏi lại."""
    signs = [(f.code, f.quote) for f in turn.red_flags]
    changes: dict = {"red_flags": []}
    if turn.mood and turn.mood.value == Mood.TUYET_VONG:
        if RedFlag.TUYET_VONG not in (code for code, _ in signs):
            signs.append((RedFlag.TUYET_VONG, turn.mood.quote))
        changes["mood"] = turn.mood.model_copy(update={"value": Mood.BUON})
    return turn.model_copy(update=changes), signs


def _note_suspicions(state: CallState, signs: list[tuple[RedFlag, str]], text: str) -> None:
    c = state.context
    said = {f.key: f.status for f in lexicon.scan(text) if f.group == "do"}
    for code, quote in signs:
        group, item = SIGN_GROUP[code], (code, quote, state.turn_no)
        if said.get(code) == Status.DA_HET:
            continue  # Đã ghi ở resolved_red.
        just_denied = said.get(code) == Status.KHONG or (state.slot == "red_check" and group == "tim_phoi" and nlu.yes_no(text) is False)
        if just_denied or group in state.confirmed_groups:
            if code not in (d[0] for d in c.denied_red):
                c.denied_red.append(item)
        else:
            c.suspected_red.append(item)


def _ask_confirm(state: CallState) -> str:
    state.confirming = SIGN_GROUP[state.context.suspected_red[0][0]]
    state.confirmed_groups.append(state.confirming)
    return _speak(state, "red_confirm", state.say(speech.RED_CONFIRM[state.confirming]))


def _handle_confirm(state: CallState, text: str, llm: LLM, now: datetime) -> str:
    """Xác nhận thì Đỏ. Nói rõ là không thì Vàng. Không rõ hoặc im lặng thì Nghi Đỏ, báo người trực gọi ngay."""
    c = state.context
    asked = [s for s in c.suspected_red if SIGN_GROUP[s[0]] == state.confirming]
    answer = nlu.confirms_sign(text)
    if answer is None:
        return _finish(state, "nghi_khan_cap", state.say(speech.RED_SUSPECT))
    _merge_keywords(state, text)
    if answer:
        for code, quote, turn_no in asked:
            add_red_flags(state.extraction, [(code, quote)], turn_no, "hoi_lai")
        c.suspected_red = []
        return _red_reply(state)

    c.suspected_red = [s for s in c.suspected_red if s not in asked]
    c.denied_red += asked
    if state.confirming == "tim_phoi":
        state.asked.append("red_check")  # Vừa hỏi đúng câu này rồi.
    if c.suspected_red:
        return _ask_confirm(state)
    paused, state.paused, state.confirming = state.paused, None, None
    state.slot, state.last_line = paused.slot, paused.question
    return _proceed(state, paused.turn, paused.text, llm, now)


def _merge_keywords(state: CallState, text: str) -> None:
    turn = TurnExtraction.model_validate(extract_by_keywords(state.slot, text))
    merge_turn(state.extraction, turn, state.turn_no, "luat")
    _update_confidence(state, turn)


def _red_reply(state: CallState) -> str:
    if state.slot == "red_hold":
        return _finish(state, "khan_cap", state.say(speech.RED_END))
    codes = {f.code for f in state.extraction.red_flags}
    despair = RedFlag.TUYET_VONG in codes or (state.extraction.mood and state.extraction.mood.value == Mood.TUYET_VONG)
    return _speak(state, "red_hold", state.say(speech.RED_DESPAIR if despair else speech.RED))


# --- Xử lý câu trả lời theo từng câu hỏi ---

def _handle_answer(state: CallState, turn: TurnExtraction, text: str, llm: LLM, now: datetime) -> str:
    slot = state.slot
    if slot == "callback":
        return _handle_callback(state, text, now)
    if slot == "greet" and (nlu.is_busy(text) or nlu.yes_no(text) is False):
        return _handle_callback(state, text, now, first=True)
    if slot in ("consent", "meds", "memory", "health", "chat") and _wants_to_leave(text) and not turn.symptoms:
        return _handle_callback(state, text, now, first=True)

    if slot in REASKABLE and slot not in state.retried and not _answered(state, turn, text):
        state.retried.append(slot)
        return _speak(state, slot, f"{speech.ASK_AGAIN} {_question(state, slot)}")
    _record_answer(state, text, llm)
    return _next(state, llm, text, _acknowledge(state, turn, text))


def _wants_to_leave(text: str) -> bool:
    return bool(re.search(r"\b(đang bận|bận rồi|bận lắm|bận quá|gọi lại sau|lát gọi lại|phải đi|cúp máy)\b", normalize(text)))


def _answered(state: CallState, turn: TurnExtraction, text: str) -> bool:
    x = state.extraction
    match state.slot:
        case "consent" | "family":
            return nlu.consents(text) is not None
        case "meds":
            return x.missed_dose is not None
        case "missed_days":
            return x.missed_days is not None
        case "reason":
            return x.reason is not None
        case "red_check":
            return nlu.yes_no(text) is not None or any(f.group == "do" for f in lexicon.scan(text))
        case "greet":
            return nlu.yes_no(text) is not None
    return True


def _record_answer(state: CallState, text: str, llm: LLM) -> None:
    match state.slot:
        case "consent":
            state.recording_allowed = nlu.consents(text) is True
        case "family":
            state.family_allowed = nlu.consents(text) is True
        case "red_check":
            denied = any(f.group == "do" for f in lexicon.scan(text))
            state.context.red_check_unclear = nlu.yes_no(text) is None and not denied
        case "sad":
            if re.search(lexicon.RULES["buon_keo_dai"], normalize(text)):
                state.context.sad_lasting = text
        case "chat" | "open":
            _remember(state, text, llm)


def _remember(state: CallState, text: str, llm: LLM) -> None:
    try:
        raw = json.loads(llm.summarize_memory(MemoryRequest(question=state.last_line, utterance=text)))
        if raw is None:
            return
        memory = NewMemory.model_validate(raw)
    except (AdapterError, ValueError, ValidationError):
        return
    # Chuyện sức khỏe đã có chỗ lưu riêng, không cất vào trí nhớ.
    if memory.sentiment in ("vui", "trung_tinh", "buon") and memory.text.strip() and not lexicon.scan(memory.text):
        state.new_memories.append(NewMemory(text=memory.text.strip()[:120], sentiment=memory.sentiment))


def _handle_callback(state: CallState, text: str, now: datetime, first: bool = False) -> str:
    at = parse_callback_time(text, now)
    if at is None and first:
        return _speak(state, "callback", "Dạ vâng ạ. " + _question(state, "callback"))
    if at is None and "callback" not in state.retried:
        state.retried.append("callback")
        return _speak(state, "callback", f"{speech.ASK_AGAIN} {_question(state, 'callback')}")
    if at is None:
        at = (now + timedelta(days=1)).replace(second=0, microsecond=0)
    state.callback_at = at
    day = "" if at.date() == now.date() else f" ngày {at:%d/%m}"
    return _finish(state, "hen_lai", state.say(speech.CLOSE_CALLBACK, time=f"{at:%H:%M}{day}"))


def _answer_patient_question(state: CallState, text: str) -> str:
    if nlu.asks_medication_change(text):
        state.context.asked_to_change_medication = text
        return state.say(speech.MEDICATION_CHANGE)
    if nlu.asks_identity(text):
        return speech.IDENTITY
    return ""


def _acknowledge(state: CallState, turn: TurnExtraction, text: str) -> str:
    x = state.extraction
    if turn.reason and x.missed_dose and x.missed_dose.value and "ack_reason" not in state.asked:
        state.asked.append("ack_reason")
        return state.say(speech.ACK_REASON[turn.reason.value.value])
    if state.slot == "sad":
        return state.say(speech.CHEER)
    if turn.symptoms and state.slot not in ("onset", "after_med"):
        return "Dạ cháu ghi lại rồi ạ."
    return {"onset": "Dạ vâng ạ.", "after_med": "Dạ cháu hiểu rồi ạ.", "consent": "Dạ cháu cảm ơn ạ.", "meds": "Dạ vâng ạ.", "memory": "Dạ cháu cảm ơn {p} đã kể ạ.", "chat": "Dạ nghe thích quá ạ." if HAPPY.search(normalize(text)) and nlu.yes_no(text) is not False else "Dạ vâng ạ."}.get(
        state.slot, ""
    ).format(p=state.pronoun)


# --- Chọn câu hỏi tiếp theo ---

def _next(state: CallState, llm: LLM, last_utterance: str, prefix: str = "") -> str:
    slot = _choose_next(state)
    if slot is None:
        return _close(state, prefix if prefix.startswith("Dạ việc này") else "")
    line = speech.polish(llm, slot, _question(state, slot), state.pronoun, last_utterance)
    if prefix and len(speech.sentences(line)) == 1:
        line = f"{prefix} {line}"
    return _speak(state, slot, line)


def _choose_next(state: CallState) -> str | None:
    x, asked = state.extraction, state.asked
    missed = bool(x.missed_dose and x.missed_dose.value)
    sad = bool(x.mood and x.mood.value == Mood.BUON)
    vague_onset = x.onset is None or bool(re.search(r"\b(mấy|vài|lâu)\b", x.onset.value))
    steps = [
        ("consent", state.recording_allowed is None),
        ("meds", x.missed_dose is None),
        ("missed_days", missed and x.missed_days is None),
        ("reason", missed and x.reason is None),
        ("sad", sad),
        ("memory", state.memory is not None and not x.symptoms),
        ("health", not x.symptoms),
        ("onset", bool(x.symptoms) and vague_onset),
        ("after_med", bool(x.symptoms)),
        ("red_check", bool(x.symptoms) or _health_unclear(state)),
        ("chat", state.minutes >= LONG_CALL_MINUTES and not (x.symptoms or missed or sad)),
        ("anything", True),
        ("family", state.self_call and state.family is not None and _worth_telling(state)),
    ]
    return next((slot for slot, needed in steps if needed and slot not in asked), None)


def _worth_telling(state: CallState) -> bool:
    x = state.extraction
    return bool(x.symptoms or (x.mood and x.mood.value == Mood.BUON) or (x.missed_dose and x.missed_dose.value))


def family_message(state: CallState) -> str | None:
    """Tin nhắn soạn sẵn cho người nhà. Chỉ có khi người bệnh đồng ý, chỉ nhắc điều người bệnh đã kể."""
    if not (state.family and state.family_allowed):
        return None
    x, parts = state.extraction, []
    if x.symptoms:
        parts.append("bị " + ", ".join(s.name for s in x.symptoms))
    if x.missed_dose and x.missed_dose.value:
        parts.append("mấy hôm nay chưa uống thuốc đều")
    if x.mood and x.mood.value == Mood.BUON:
        parts.append("đang thấy buồn")
    return state.say(speech.FAMILY_MESSAGE, story=f"{state.pronoun} kể " + ", ".join(parts)) if parts else None


def _health_unclear(state: CallState) -> bool:
    """Không hiểu lời kể về sức khỏe thì hỏi thẳng dấu hiệu nguy hiểm, không bỏ qua."""
    return state.context.body_unclear is not None or state.slot_confidence.get("health", 1.0) < MIN_CONFIDENCE


def _question(state: CallState, slot: str) -> str:
    if slot == "memory":
        state.memory_asked = True
        return state.say(speech.MEMORY, text=state.memory.text, follow_up=state.memory.follow_up or speech.DEFAULT_FOLLOW_UP)
    return state.say(speech.QUESTIONS[slot])


def _speak(state: CallState, slot: str, line: str) -> str:
    state.slot = slot
    if slot not in state.asked:
        state.asked.append(slot)
    state.turn_no += 1
    state.last_line = line
    return line


def _blank_reply(state: CallState) -> str:
    state.blanks += 1
    if state.blanks > MAX_BLANK:
        state.context.handoff = True
        return _finish(state, "chuyen_nguoi_that", state.say(speech.CLOSE_HANDOFF))
    return _speak(state, state.slot, f"{speech.ASK_AGAIN} {speech.sentences(state.last_line)[-1]}")


def _update_confidence(state: CallState, turn: TurnExtraction) -> None:
    """Giữ độ chắc chắn theo từng câu hỏi. Hỏi lại mà trả lời rõ thì lấy giá trị mới."""
    if state.slot in {*FIELD_SLOT.values(), "health"}:
        state.slot_confidence[state.slot] = turn.confidence
    for field, slot in FIELD_SLOT.items():
        if getattr(turn, field) is not None:
            state.slot_confidence[slot] = turn.confidence


def _close(state: CallState, prefix: str = "") -> str:
    level = judge(state).level
    if prefix:
        return _finish(state, "hoan_thanh", f"{prefix} {state.say('Cháu chào {p} ạ.')}")
    yellow = level != Level.XANH
    if state.revisit_date:
        template = speech.CLOSE_YELLOW_REVISIT if yellow else speech.CLOSE_GREEN_REVISIT
        return _finish(state, "hoan_thanh", state.say(template, date=state.revisit_date))
    return _finish(state, "hoan_thanh", state.say(speech.CLOSE_YELLOW if yellow else speech.CLOSE_GREEN))


def _finish(state: CallState, outcome: str, line: str) -> str:
    state.finished = True
    state.outcome = outcome
    return _speak(state, "end", line)
