"""Bọc quanh mô hình khi chạy bệnh nhân ảo: đo thời gian từng lần gọi, và không hỏi lại câu y hệt."""

import threading
import time

from app.adapters.base import LLM


class TimedLLM:
    """Nhiệt độ bằng 0 nên cùng câu hỏi thì dùng lại câu trả lời cũ. Chỉ lần gọi thật mới tính thời gian."""

    def __init__(self, llm: LLM):
        self.name, self.model = llm.name, llm.model
        self.seconds: dict[str, list[float]] = {}
        self._llm, self._cache, self._lock = llm, {}, threading.Lock()

    def extract(self, request):
        return self._call("extract", request)

    def write_line(self, request):
        return self._call("write_line", request)

    def summarize_memory(self, request):
        return self._call("summarize_memory", request)

    def _call(self, kind: str, request):
        key = (kind, request.model_dump_json())
        if key in self._cache:
            return self._cache[key]
        started = time.perf_counter()
        answer = getattr(self._llm, kind)(request)
        with self._lock:
            self.seconds.setdefault(kind, []).append(time.perf_counter() - started)
            self._cache[key] = answer
        return answer

    def report(self) -> dict | None:
        """Trung vị và mức chậm nhất trong 95% số lần gọi, tính theo giây."""
        if self.name == "mock" or not self.seconds:
            return None
        out = {}
        for kind, values in self.seconds.items():
            v = sorted(values)
            out[kind] = {"calls": len(v), "median": round(v[len(v) // 2], 2), "p95": round(v[min(len(v) - 1, int(len(v) * 0.95))], 2)}
        return out
