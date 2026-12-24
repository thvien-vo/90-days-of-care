"""Nghe và nói bằng tính năng có sẵn của Chrome. Máy chủ chỉ nhận chữ từ trình duyệt."""

from app.adapters.base import AdapterError, Speech, Transcript


class BrowserSTT:
    name = "browser"
    runs_in_browser = True

    def transcribe(self, audio: bytes, mime: str, client_text: str | None = None) -> Transcript:
        if client_text is None:
            raise AdapterError("Trình duyệt chưa gửi chữ nhận được")
        return Transcript(text=client_text)


class BrowserTTS:
    name = "browser"
    runs_in_browser = True

    def speak(self, text: str) -> Speech:
        return Speech(text=text)
