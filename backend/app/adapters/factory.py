"""Chọn nhà cung cấp theo biến môi trường."""

from collections.abc import Callable
from dataclasses import dataclass

from app.adapters import browser, local_voice, mocks, vnpt
from app.adapters.base import LLM, OCR, STT, TTS, AdapterError
from app.adapters.llm_mock import MockLLM
from app.adapters.llm_openai import OpenAICompatLLM
from app.config import Settings

STT_PROVIDERS: dict[str, Callable] = {
    "mock": lambda s: mocks.MockSTT(), "browser": lambda s: browser.BrowserSTT(), "local": local_voice.WhisperSTT,
    "vnpt": vnpt.SmartVoiceSTT,
}
TTS_PROVIDERS: dict[str, Callable] = {
    "mock": lambda s: mocks.MockTTS(), "browser": lambda s: browser.BrowserTTS(), "local": local_voice.PiperTTS,
    "vnpt": vnpt.SmartVoiceTTS,
}
LLM_PROVIDERS: dict[str, Callable] = {"mock": lambda s: MockLLM(), "openai": OpenAICompatLLM, "vnpt": vnpt.SmartBotLLM}
OCR_PROVIDERS: dict[str, Callable] = {"mock": lambda s: mocks.MockOCR(), "vnpt": vnpt.SmartReaderOCR}


@dataclass(frozen=True)
class Adapters:
    stt: STT
    tts: TTS
    llm: LLM
    ocr: OCR


def _pick(kind: str, table: dict[str, Callable], name: str, settings: Settings):
    if name not in table:
        raise AdapterError(f"{kind}_PROVIDER={name} không hợp lệ. Chọn một trong: {', '.join(table)}")
    return table[name](settings)


def build_adapters(settings: Settings) -> Adapters:
    return Adapters(
        stt=_pick("STT", STT_PROVIDERS, settings.stt_provider, settings),
        tts=_pick("TTS", TTS_PROVIDERS, settings.tts_provider, settings),
        llm=_pick("LLM", LLM_PROVIDERS, settings.llm_provider, settings),
        ocr=_pick("OCR", OCR_PROVIDERS, settings.ocr_provider, settings),
    )
