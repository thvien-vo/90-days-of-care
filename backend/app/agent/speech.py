"""Câu nói của AI và bộ lọc an toàn. Xưng "cháu", mỗi lượt tối đa 2 câu và 1 câu hỏi."""

import re

from app.adapters.base import LLM, AdapterError, LineRequest
from app.triage.text import normalize

QUESTIONS = {
    "greet": "Dạ cháu chào {p} {name}, cháu là trợ lý AI của bệnh viện. {P} có tiện nghe máy không ạ?",
    "open": "Dạ cháu nghe {p} {name} ạ, cháu là trợ lý AI của bệnh viện. {P} gọi cháu có chuyện gì ạ?",
    "callback": "Vậy mấy giờ cháu gọi lại thì tiện cho {p} ạ?",
    "consent": "Cháu xin phép ghi âm để điều dưỡng nghe lại, {p} đồng ý không ạ?",
    "meds": "Mấy hôm nay {p} uống thuốc có đều không ạ?",
    "missed_days": "{P} chưa uống thuốc mấy ngày rồi ạ?",
    "reason": "Vì sao {p} chưa uống thuốc ạ?",
    "health": "Mấy hôm nay trong người {p} có gì khác không ạ?",
    "onset": "{P} bị như vậy từ hôm nào ạ?",
    "after_med": "Có phải cứ uống thuốc xong là {p} bị không ạ?",
    "red_check": "{P} có đau ngực hay khó thở không ạ?",
    "sad": "{P} buồn như vậy lâu chưa ạ?",
    "chat": "Dạo này {p} có chuyện gì vui kể cháu nghe với ạ?",
    "family": "Cháu soạn tin báo {family} {p} biết chuyện này, {p} đồng ý không ạ?",
    "anything": "{P} còn muốn dặn cháu gì nữa không ạ?",
}
MEMORY = "Hôm trước {p} kể {text}, {follow_up}?"
DEFAULT_FOLLOW_UP = "chuyện đó sao rồi ạ"

ACK_REASON = {
    "quen": "Dạ không sao ạ, cháu sẽ gọi nhắc {p}.",
    "het_thuoc": "Dạ cháu báo điều dưỡng hẹn lịch lấy thuốc cho {p}.",
    "thay_khoe": "Dạ cháu nhờ điều dưỡng giải thích thêm cho {p}.",
    "kho_chiu": "Dạ cháu ghi lại để báo bác sĩ.",
    "khac": "Dạ cháu ghi lại để điều dưỡng hỏi thăm {p}.",
}
ASK_AGAIN = "Dạ cháu nghe chưa rõ."
MEDICATION_CHANGE = "Dạ việc này cần bác sĩ quyết định, cháu báo điều dưỡng gọi {p} ngay."
IDENTITY = "Dạ cháu là trợ lý AI của bệnh viện, không phải người thật ạ."
STOP_RECORDING = "Dạ cháu không ghi âm nữa ạ."
CHEER = "Lát nữa {p} gọi người nhà nói chuyện cho đỡ buồn nhé."

RED = "{P} ngồi nghỉ, gọi 115 ngay hoặc nhờ người bên cạnh giúp ạ. Cháu đang báo người trực."
RED_DESPAIR = "Cháu lo cho {p} lắm, {p} đừng ở một mình, gọi người nhà lại gần hoặc gọi 115 ngay ạ. Cháu đang báo người trực."
# Chỉ mô hình nghi dấu hiệu khẩn thì hỏi lại đúng nhóm dấu hiệu đó.
RED_CONFIRM = {
    "tim_phoi": "Cháu hỏi kỹ một chút ạ. {P} có thấy đau ngực hay khó thở không ạ?",
    "ngat": "Cháu hỏi kỹ một chút ạ. {P} có bị ngất hay xỉu không ạ?",
    "than_kinh": "Cháu hỏi kỹ một chút ạ. {P} có bị yếu một bên tay chân hay khó nói không ạ?",
    "tuyet_vong": "Cháu hỏi thật {p} ạ. {P} có lúc nào không muốn sống nữa không ạ?",
}
RED_SUSPECT = "Cháu nhờ người trực gọi lại kiểm tra cho {p} ngay. {P} thấy khó chịu thì gọi 115 liền ạ."
RED_END = "{P} gọi 115 hoặc nhờ người bên cạnh ngay nhé. Cháu đã báo người trực rồi ạ."

FAMILY_MESSAGE = "Cháu là trợ lý AI của bệnh viện. {P} {name} đồng ý cho cháu báo người nhà: {story}. Điều dưỡng sẽ gọi lại cho {p}. Người nhà gọi hỏi thăm {p} nhé."

CLOSE_CALLBACK = "Dạ cháu sẽ gọi lại lúc {time}. Cháu chào {p} ạ."
CLOSE_GREEN = "Dạ cháu cảm ơn {p}, {p} nhớ uống thuốc theo đơn nhé. Cháu chào {p} ạ."
CLOSE_YELLOW = "Dạ cháu báo điều dưỡng gọi lại cho {p}. Cháu chào {p} ạ."
CLOSE_GREEN_REVISIT = "Dạ ngày {date} {p} nhớ đi tái khám nhé. Cháu chào {p} ạ."
CLOSE_YELLOW_REVISIT = "Dạ cháu báo điều dưỡng gọi lại, còn ngày {date} {p} nhớ đi tái khám nhé. Cháu chào {p} ạ."
CLOSE_HANDOFF = "Dạ cháu nghe chưa rõ, cháu nhờ điều dưỡng gọi lại cho {p}. Cháu chào {p} ạ."

# Chỉ các câu trò chuyện này được để mô hình viết lại. Câu về an toàn, xin phép và thuốc luôn dùng nguyên mẫu.
REWRITABLE = {"memory", "chat", "health", "onset"}

_MED_ADVICE = re.compile(
    r"(ngưng|ngừng|dừng|bỏ|nghỉ|giảm|tăng|đổi|bớt|thêm|gấp đôi)( [^ ,.]+){0,4} (thuốc|liều|viên|uống)|"
    r"(thuốc|liều|viên)( [^ ,.]+){0,3} (ngưng|ngừng|giảm|tăng|đổi|bớt|gấp)|uống (thêm|bớt|gấp)"
)
_DIAGNOSIS = re.compile(
    r"chẩn đoán|(bà|ông)( đang| đã| có thể| chắc)* (bị|mắc) (bệnh|cao huyết áp|tăng huyết áp|tiểu đường|tai biến|đột quỵ|nhồi máu|suy|viêm|ung thư)|"
    r"(là|do) (tác dụng phụ|bệnh)|dấu hiệu của bệnh|(không|chẳng) (sao|nguy hiểm|đáng lo)"
)
_CLAIM_HUMAN = re.compile(r"cháu là (người|điều dưỡng|bác sĩ|y tá|nhân viên|con người)|(không phải|chẳng phải)( [^ ,.]+){0,2} (ai|máy|robot)")


def sentences(line: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?])\s+", line.strip()) if s]


def is_safe_line(line: str) -> bool:
    t = normalize(line)
    if not t or len(sentences(line)) > 2 or line.count("?") > 1 or len(line) > 220:
        return False
    return not (_MED_ADVICE.search(t) or _DIAGNOSIS.search(t) or _CLAIM_HUMAN.search(t))


def polish(llm: LLM, slot: str, draft: str, pronoun: str, last_utterance: str) -> str:
    """Nhờ mô hình viết câu tự nhiên hơn. Lỗi hoặc không qua bộ lọc thì dùng câu mẫu."""
    if slot not in REWRITABLE:
        return draft
    try:
        line = llm.write_line(LineRequest(slot=slot, draft=draft, pronoun=pronoun, last_utterance=last_utterance)).strip()
    except AdapterError:
        return draft
    if not is_safe_line(line) or line.count("?") != draft.count("?") or "cháu" not in normalize(line + draft):
        return draft
    return line
