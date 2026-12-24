"""Chỗ gắn VNPT AI (SmartVoice, SmartBot, SmartReader).

Chưa có tài liệu API nên chưa có dòng gọi nào. Chọn "vnpt" lúc này sẽ báo lỗi rõ ràng thay vì chạy giả.
"""

from app.adapters.base import AdapterError


class VnptNotReady:
    def __init__(self, *_args, **_kwargs):
        raise AdapterError("Chưa có tài liệu và khóa VNPT AI. Tạm dùng mock hoặc browser.")


SmartVoiceSTT = SmartVoiceTTS = SmartBotLLM = SmartReaderOCR = VnptNotReady
