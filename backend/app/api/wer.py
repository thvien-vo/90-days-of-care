"""API cho trang đọc 20 câu: đo chữ nghe sai (WER) bằng giọng người thật đi qua bộ nghe đang bật.

Chỉ lưu chữ nghe được và số từ sai. Không lưu tiếng.
"""

import json
from datetime import datetime

from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool

from app.adapters.base import AdapterError
from app.api.audio import read_wav
from app.api.deps import Config, Now, Services
from app.sim.wer import SENTENCES, errors, words

router = APIRouter(prefix="/api/wer")


def _load(config, stt_name: str) -> dict:
    """Đổi bộ nghe thì đo lại từ đầu, không trộn hai bộ."""
    if config.wer_path.exists():
        saved = json.loads(config.wer_path.read_text(encoding="utf-8"))
        if saved["stt"] == stt_name:
            return saved
    return {"stt": stt_name, "read": {}}


def _view(saved: dict, on_server: bool) -> dict:
    read = saved["read"]
    done = len(read) == len(SENTENCES)
    wrong = sum(r["errors"] for r in read.values())
    total = sum(len(words(SENTENCES[int(i)])) for i in read)
    return {
        "stt": saved["stt"], "on_server": on_server, "measured_at": saved.get("measured_at"),
        "sentences": [{"text": s, "read": read.get(str(i))} for i, s in enumerate(SENTENCES)],
        "word_errors": wrong, "word_total": total, "wer": wrong / total if done else None,
    }


def _on_server(services) -> bool:
    return services.stt.name != "mock" and not services.stt.runs_in_browser


@router.get("")
def show(config: Config, services: Services):
    return _view(_load(config, services.stt.name), _on_server(services))


@router.post("/{index}")
async def read_one(index: int, request: Request, config: Config, services: Services, now: Now):
    if not 0 <= index < len(SENTENCES):
        raise HTTPException(404, "Không có câu này")
    if not _on_server(services):
        raise HTTPException(409, "Chưa bật bộ nghe ở máy chủ. Đặt STT_PROVIDER=local trong .env rồi chạy lại")
    data, _ = await read_wav(request)
    try:
        heard = (await run_in_threadpool(services.stt.transcribe, data, "audio/wav")).text
    except AdapterError as e:
        raise HTTPException(502, str(e)) from None
    saved = _load(config, services.stt.name)
    saved["read"][str(index)] = {"heard": heard, "errors": errors(SENTENCES[index], heard)}
    saved["measured_at"] = _stamp(now)
    config.wer_path.write_text(json.dumps(saved, ensure_ascii=False, indent=2), encoding="utf-8")
    return _view(saved, True)


@router.delete("")
def start_over(config: Config, services: Services):
    config.wer_path.unlink(missing_ok=True)
    return _view(_load(config, services.stt.name), _on_server(services))


def _stamp(now: datetime) -> str:
    return now.isoformat(timespec="seconds")
