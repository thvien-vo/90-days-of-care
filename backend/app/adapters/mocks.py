"""Bản giả lập cho nghe, nói và đọc đơn thuốc. Không gọi mạng, không cần khóa."""

from app.adapters.base import AdapterError, PrescriptionItem, Speech, Transcript


class MockSTT:
    """Không nhận giọng nói thật: trả lại đúng chữ được gõ kèm."""

    name = "mock"
    runs_in_browser = False

    def transcribe(self, audio: bytes, mime: str, client_text: str | None = None) -> Transcript:
        if client_text is None:
            raise AdapterError("STT giả lập cần chữ gõ kèm, không tự nghe được")
        return Transcript(text=client_text)


class MockTTS:
    """Không tạo tiếng: màn hình chỉ hiện chữ."""

    name = "mock"
    runs_in_browser = False

    def speak(self, text: str) -> Speech:
        return Speech(text=text)


class MockOCR:
    """Luôn trả về cùng một đơn thuốc giả lập."""

    name = "mock"

    def read_prescription(self, image: bytes, mime: str) -> list[PrescriptionItem]:
        return [PrescriptionItem(drug="Thuốc A", dose="1 viên buổi sáng", times_per_day=1, days=90)]
