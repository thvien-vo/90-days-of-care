"""LLM giả lập: bóc thông tin bằng từ khóa. Dùng để chạy và test phần mềm, không đại diện chất lượng AI."""

import json
import re

from app.adapters.base import ExtractRequest, LineRequest, MemoryRequest
from app.agent.keywords import HAPPY, extract_by_keywords
from app.triage import lexicon
from app.triage.text import normalize, split_sentences

_STORY = re.compile(
    r"\b(cháu (ngoại|nội|gái|trai)|con (gái|trai|dâu|rể)|đứa (cháu|con)|thằng|con bé|vườn|cây|hoa|chùa|đám cưới|cưới|thi|"
    r"du lịch|sinh nhật|tết|hàng xóm|chợ|nấu|bánh|gà|chó|mèo|hát|cờ|câu cá|về quê|giỗ|tốt nghiệp|thăm)\b"
)
_STORY_SAD = re.compile(r"\b(mất|qua đời|giỗ|bệnh|ốm|nhập viện|ly dị|ly hôn|cãi|buồn|khóc|tai nạn|đám tang|nợ)\b")


class MockLLM:
    name = "mock"
    model = "mock-tu-khoa"

    def extract(self, request: ExtractRequest) -> str:
        return json.dumps(extract_by_keywords(request.slot, request.utterance), ensure_ascii=False)

    def write_line(self, request: LineRequest) -> str:
        return request.draft

    def summarize_memory(self, request: MemoryRequest) -> str:
        for sentence in split_sentences(request.utterance):
            t = normalize(sentence.rstrip(".!? "))
            if not _STORY.search(t) or lexicon.scan(sentence) or len(t.split()) < 3:
                continue
            text = re.sub(r"^((dạ|ờ|ừ|à|thì|mà|cháu ơi|có|vui lắm)\b,?\s*)+", "", t)
            sentiment = "buon" if _STORY_SAD.search(t) else "vui" if HAPPY.search(t) else "trung_tinh"
            return json.dumps({"text": " ".join(text.split()[:14]), "sentiment": sentiment}, ensure_ascii=False)
        return "null"
