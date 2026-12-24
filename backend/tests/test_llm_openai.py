"""Kiểm tra cách gọi API tương thích OpenAI bằng máy chủ giả trong bộ nhớ. Không gọi mạng."""

import json

import httpx
import pytest

from app.adapters.base import AdapterError, ExtractRequest, LineRequest
from app.adapters.factory import build_adapters
from app.adapters.llm_openai import OpenAICompatLLM
from app.config import get_settings


@pytest.fixture
def make(monkeypatch):
    monkeypatch.setenv("OPENAI_BASE_URL", "http://may-chu-gia/v1")
    monkeypatch.setenv("OPENAI_API_KEY", "khoa-gia")
    monkeypatch.setenv("OPENAI_MODEL", "mo-hinh-gia")
    return lambda handler: OpenAICompatLLM(get_settings(), httpx.MockTransport(handler))


def reply(content):
    return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})


def test_gui_dung_dia_chi_khoa_va_mo_hinh(make):
    seen = {}

    def handler(request):
        seen.update(url=str(request.url), auth=request.headers["authorization"], body=json.loads(request.content))
        return reply('```json\n{"confidence": 0.9}\n```')

    out = make(handler).extract(ExtractRequest(slot="health", question="Bà khỏe không?", utterance="Bà khỏe"))
    assert json.loads(out) == {"confidence": 0.9}
    assert seen["url"] == "http://may-chu-gia/v1/chat/completions"
    assert seen["auth"] == "Bearer khoa-gia"
    assert seen["body"]["model"] == "mo-hinh-gia"
    assert seen["body"]["response_format"] == {"type": "json_object"}
    assert "Bà khỏe" in seen["body"]["messages"][1]["content"]


def timeout(request):
    raise httpx.ReadTimeout("chậm")


@pytest.mark.parametrize("handler", [
    lambda r: httpx.Response(500), lambda r: httpx.Response(200, text="hỏng"), lambda r: httpx.Response(200, json={}), timeout,
])
def test_loi_nao_cung_thanh_adapter_error_va_khong_lo_khoa(make, handler):
    with pytest.raises(AdapterError) as e:
        make(handler).write_line(LineRequest(slot="chat", draft="a", pronoun="bà"))
    assert "khoa-gia" not in str(e.value)


def test_thieu_cau_hinh_thi_bao_ro(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    with pytest.raises(AdapterError, match="OPENAI_BASE_URL"):
        build_adapters(get_settings())


def test_mo_hinh_nho_thi_ep_theo_schema_va_chan_do_dai(make, monkeypatch):
    monkeypatch.setenv("OPENAI_JSON_MODE", "json_schema")
    seen = {}

    def handler(request):
        seen.update(json.loads(request.content))
        return reply('{"confidence": 0.9}')

    make(handler).extract(ExtractRequest(slot="health", question="", utterance="Bà khỏe"))
    assert seen["response_format"]["type"] == "json_schema"
    assert "red_flags" in seen["response_format"]["json_schema"]["schema"]["properties"]
    assert seen["max_tokens"] > 0


def test_kieu_json_la_thi_bao_loi(make, monkeypatch):
    monkeypatch.setenv("OPENAI_JSON_MODE", "xml")
    with pytest.raises(AdapterError):
        make(lambda r: reply("{}"))


def test_chi_giu_am_mo_hinh_chay_tren_may(monkeypatch):
    def refuse(request):
        raise httpx.ConnectError("x")

    for url, local in (("http://127.0.0.1:11434/v1", True), ("https://dich-vu.example/v1", False)):
        for key, value in {"BASE_URL": url, "API_KEY": "khoa-gia", "MODEL": "mo-hinh-gia"}.items():
            monkeypatch.setenv(f"OPENAI_{key}", value)
        llm = OpenAICompatLLM(get_settings(), httpx.MockTransport(refuse))
        assert llm.on_this_machine is local
        llm.warm()  # Mô hình chưa bật thì không được làm hỏng máy chủ.
