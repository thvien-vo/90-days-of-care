"""Bộ test chung: nhà cung cấp nào cũng phải qua, kể cả VNPT AI khi đã viết phần nối.

Mặc định không gọi mạng: bản chưa có khóa thì bỏ qua và ghi rõ lý do. Khi đã có khóa, gọi dịch vụ thật bằng
cấu hình trong .env (PowerShell):  $env:THU_DICH_VU_THAT="1"; .venv\\Scripts\\python -m pytest tests/test_adapter_contract.py -rs
"""

import json
import os
import struct
import zlib

import httpx
import pytest

from app.adapters import factory
from app.adapters.base import AdapterError, ExtractRequest, LineRequest, MemoryRequest, PrescriptionItem, Speech, Transcript
from app.adapters.local_voice import PiperTTS
from app.adapters.llm_openai import OpenAICompatLLM
from app.config import REPO_ROOT, get_settings, load_env_file
from app.models.extraction import TurnExtraction

REAL = os.environ.get("THU_DICH_VU_THAT") == "1"
NEEDS_KEY = {"openai", "vnpt"}


def wav(ms=300):
    data = b"\0\0" * (16 * ms)
    return b"RIFF" + struct.pack("<I", 36 + len(data)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, 16000, 32000, 2, 16) + b"data" + struct.pack("<I", len(data)) + data


def png():
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    row = b"\0" + b"\xff" * 32
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 32, 32, 8, 0, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(row * 32)) + chunk(b"IEND", b"")


def fake_openai(request: httpx.Request) -> httpx.Response:
    system = json.loads(request.content)["messages"][0]["content"]
    text = '{"confidence": 0.9}' if "JSON schema" in system else '{"text": "", "sentiment": "vui"}' if "sentiment" in system else "Bà khỏe không ạ?"
    return httpx.Response(200, json={"choices": [{"message": {"content": text}}]})


def build(kind, table, name, monkeypatch):
    if name in NEEDS_KEY and REAL:
        load_env_file(REPO_ROOT / ".env")
    elif name == "openai":
        for key, value in {"BASE_URL": "http://may-chu-gia/v1", "API_KEY": "khoa-gia", "MODEL": "mo-hinh-gia"}.items():
            monkeypatch.setenv(f"OPENAI_{key}", value)
        return OpenAICompatLLM(get_settings(), httpx.MockTransport(fake_openai))
    elif name == "local" and kind == "TTS":
        return PiperTTS(get_settings(), None if REAL else httpx.MockTransport(lambda r: httpx.Response(200, content=wav())))
    try:
        return table[name](get_settings())
    except AdapterError as e:
        pytest.skip(f"{kind} {name}: {e}")


@pytest.mark.parametrize("name", factory.STT_PROVIDERS)
def test_stt(name, monkeypatch):
    stt = build("STT", factory.STT_PROVIDERS, name, monkeypatch)
    assert stt.name == name and isinstance(stt.runs_in_browser, bool)
    out = stt.transcribe(wav(), "audio/wav", "xin chào")
    assert isinstance(out, Transcript)
    assert out.confidence is None or 0 <= out.confidence <= 1


@pytest.mark.parametrize("name", factory.TTS_PROVIDERS)
def test_tts(name, monkeypatch):
    tts = build("TTS", factory.TTS_PROVIDERS, name, monkeypatch)
    assert tts.name == name and isinstance(tts.runs_in_browser, bool)
    out = tts.speak("Dạ cháu chào bà.")
    assert isinstance(out, Speech) and out.text == "Dạ cháu chào bà."
    assert (out.audio is None) == (out.mime is None)


@pytest.mark.parametrize("name", factory.LLM_PROVIDERS)
def test_llm(name, monkeypatch):
    llm = build("LLM", factory.LLM_PROVIDERS, name, monkeypatch)
    assert llm.name == name and llm.model
    TurnExtraction.model_validate_json(llm.extract(ExtractRequest(slot="health", question="Bà thấy sao ạ?", utterance="Bà khỏe.")))
    line = llm.write_line(LineRequest(slot="health", draft="Bà thấy trong người sao ạ?", pronoun="bà"))
    assert isinstance(line, str) and line.strip()
    memory = json.loads(llm.summarize_memory(MemoryRequest(question="Có gì vui không ạ?", utterance="Cháu bà mới đi học.")))
    assert memory is None or memory["sentiment"] in ("vui", "trung_tinh", "buon")


@pytest.mark.parametrize("name", factory.OCR_PROVIDERS)
def test_ocr(name, monkeypatch):
    ocr = build("OCR", factory.OCR_PROVIDERS, name, monkeypatch)
    assert ocr.name == name
    items = ocr.read_prescription(png(), "image/png")
    assert all(isinstance(i, PrescriptionItem) for i in items)
