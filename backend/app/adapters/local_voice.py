"""Nghe và đọc ngay trên máy, không cần mạng. Dự phòng khi chưa có hoặc mất kết nối VNPT AI.

Đọc: Piper là chương trình riêng, chạy thành máy chủ nhỏ, ở đây chỉ gọi HTTP tới nó.
Nghe: faster-whisper. Mô hình tải về theo README, không nằm trong repo.
"""

import io
import re
import threading
import wave
from pathlib import Path

import httpx

from app.adapters.base import AdapterError, Speech, Transcript
from app.config import Settings

SETUP = "Xem mục Nghe và nói ngay trên máy trong README"
RATE = 16000
SLOWER = 1.15  # Người lớn tuổi nghe chậm hơn một chút.
# Whisper học từ phụ đề video nên khi chỉ có tiếng ồn hay bịa ra các câu này. Chỉ bỏ đúng câu đó, và chỉ lọc
# cụm chắc chắn không phải lời người bệnh: "bà xem video xong thì đau ngực" là câu thật, phải giữ.
_MADE_UP = re.compile(r"subscribe|đăng ký (kênh|cho kênh)|ghiền mì gõ|cảm ơn các bạn đã (theo dõi|xem)|hẹn gặp lại các bạn|phụ đề", re.IGNORECASE)


class PiperTTS:
    name = "local"
    runs_in_browser = False

    def __init__(self, settings: Settings, transport: httpx.BaseTransport | None = None):
        self._client = httpx.Client(base_url=settings.local_tts_url, timeout=10, transport=transport)

    def speak(self, text: str) -> Speech:
        try:
            response = self._client.post("/synthesize", json={"text": text, "length_scale": SLOWER})
            response.raise_for_status()
        except httpx.HTTPError as e:
            raise AdapterError(f"Bộ đọc trên máy chưa chạy ({type(e).__name__}). {SETUP}") from None
        if not response.content.startswith(b"RIFF"):
            raise AdapterError("Bộ đọc trên máy trả về thứ không phải âm thanh")
        return Speech(text=text, audio=response.content, mime="audio/wav")


class WhisperSTT:
    name = "local"
    runs_in_browser = False

    def __init__(self, settings: Settings):
        folder = Path(settings.local_stt_model)
        if not (folder / "model.bin").exists():
            raise AdapterError(f"Chưa có mô hình nghe ở {folder}. {SETUP}")
        try:
            from faster_whisper import WhisperModel
        except ImportError:
            raise AdapterError(f"Chưa cài faster-whisper. {SETUP}") from None
        self._model = _load(WhisperModel, folder, settings.local_stt_device)
        self._lock = threading.Lock()
        self.transcribe(_silence(), "audio/wav")  # Lần đầu chậm, nên chạy trước khi có cuộc gọi.

    def transcribe(self, audio: bytes, mime: str, client_text: str | None = None) -> Transcript:
        if not audio:
            raise AdapterError("Bộ nghe trên máy cần âm thanh")
        try:
            with self._lock:
                segments, _ = self._model.transcribe(
                    _samples(audio), language="vi", beam_size=2, vad_filter=True, condition_on_previous_text=False, without_timestamps=True,
                )
                parts = [s.text.strip() for s in segments]
        except Exception as e:  # Thư viện báo nhiều loại lỗi khác nhau: âm thanh hỏng, hết bộ nhớ card đồ họa.
            raise AdapterError(f"Bộ nghe trên máy lỗi: {type(e).__name__}") from None
        return Transcript(text=" ".join(p for p in parts if p and not _MADE_UP.search(p)))


def _load(model_class, folder: Path, device: str):
    """auto: thử card đồ họa trước, không được thì dùng CPU."""
    tries = {"auto": ["cuda", "cpu"]}.get(device, [device])
    for i, name in enumerate(tries):
        try:
            model = model_class(str(folder), device=name, compute_type="int8_float16" if name == "cuda" else "int8")
            list(model.transcribe(_samples(_silence()), language="vi")[0])
            return model
        except (RuntimeError, ValueError) as e:
            if i == len(tries) - 1:
                raise AdapterError(f"Không mở được bộ nghe trên {name}: {e}") from None


def _samples(audio: bytes):
    """WAV 16 bit thành mẫu 16 kHz. Tự đọc vì faster-whisper 1.2.1 không chạy với bản mới của thư viện giải mã âm thanh."""
    import numpy as np

    with wave.open(io.BytesIO(audio)) as w:
        if w.getsampwidth() != 2:
            raise ValueError("Chỉ nhận WAV 16 bit")
        rate, channels = w.getframerate(), w.getnchannels()
        data = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32) / 32768
    data = data.reshape(-1, channels).mean(axis=1)
    if rate != RATE:
        data = np.interp(np.arange(0, len(data), rate / RATE), np.arange(len(data)), data).astype(np.float32)
    return data


def _silence() -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setparams((1, 2, 16000, 16000, "NONE", ""))
        w.writeframes(b"\0\0" * 16000)
    return out.getvalue()
