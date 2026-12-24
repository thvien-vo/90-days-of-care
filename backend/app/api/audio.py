"""Nhận tiếng gửi lên, dùng chung cho cuộc gọi và trang đo WER."""

import io
import wave

from fastapi import HTTPException, Request

MAX_AUDIO_BYTES = 10 * 1024 * 1024


async def read_wav(request: Request) -> tuple[bytes, int]:
    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > MAX_AUDIO_BYTES:
            raise HTTPException(413, "Đoạn ghi âm quá dài")
    try:
        with wave.open(io.BytesIO(bytes(data))) as w:
            return bytes(data), int(w.getnframes() * 1000 / w.getframerate())
    except (wave.Error, EOFError, ZeroDivisionError):
        raise HTTPException(415, "Chỉ nhận âm thanh WAV") from None
