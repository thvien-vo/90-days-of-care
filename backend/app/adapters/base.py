"""Giao diện chung cho dịch vụ AI. Phần còn lại của code chỉ biết các lớp ở đây."""

from typing import Protocol

from pydantic import BaseModel


class AdapterError(RuntimeError):
    """Dịch vụ lỗi, hết giờ chờ hoặc chưa cấu hình."""


class Transcript(BaseModel):
    text: str
    confidence: float | None = None


class Speech(BaseModel):
    """audio là None khi trình duyệt tự đọc câu trả lời."""

    text: str
    audio: bytes | None = None
    mime: str | None = None


class ExtractRequest(BaseModel):
    slot: str
    question: str
    utterance: str


class LineRequest(BaseModel):
    slot: str
    draft: str
    pronoun: str
    last_utterance: str = ""


class MemoryRequest(BaseModel):
    question: str
    utterance: str


class PrescriptionItem(BaseModel):
    drug: str
    dose: str
    times_per_day: int
    days: int


class STT(Protocol):
    name: str
    runs_in_browser: bool

    def transcribe(self, audio: bytes, mime: str, client_text: str | None = None) -> Transcript: ...


class TTS(Protocol):
    name: str
    runs_in_browser: bool

    def speak(self, text: str) -> Speech: ...


class LLM(Protocol):
    name: str
    model: str

    def extract(self, request: ExtractRequest) -> str:
        """Trả về chuỗi JSON theo TurnExtraction. Người gọi tự kiểm tra schema."""

    def write_line(self, request: LineRequest) -> str:
        """Viết lại câu nói cho tự nhiên. Người gọi tự kiểm tra an toàn."""

    def summarize_memory(self, request: MemoryRequest) -> str:
        """Trả về chuỗi JSON {"text": ..., "sentiment": vui|trung_tinh|buon} hoặc "null"."""


class OCR(Protocol):
    name: str

    def read_prescription(self, image: bytes, mime: str) -> list[PrescriptionItem]: ...
