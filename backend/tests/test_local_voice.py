import httpx
import pytest
from fastapi.testclient import TestClient

from app.adapters.base import AdapterError, Speech, Transcript
from app.adapters.local_voice import _MADE_UP, PiperTTS, WhisperSTT
from app.config import get_settings
from app.main import app
from tests.test_adapter_contract import wav


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


class Voice:
    name, runs_in_browser = "local", False

    def __init__(self, error=None):
        self.error, self.heard = error, []

    def speak(self, text):
        if self.error:
            raise AdapterError(self.error)
        return Speech(text=text, audio=wav(), mime="audio/wav")

    def transcribe(self, audio, mime, client_text=None):
        if self.error:
            raise AdapterError(self.error)
        self.heard.append(audio)
        return Transcript(text="Bà khỏe")


def use(client, voice):
    from dataclasses import replace

    client.app.state.adapters = replace(client.app.state.adapters, stt=voice, tts=voice)
    return client.post("/api/patients/1/call").json()


def test_chua_tai_mo_hinh_hoac_chua_bat_bo_doc_thi_bao_ro():
    with pytest.raises(AdapterError, match="README"):
        WhisperSTT(get_settings())

    def refuse(request):
        raise httpx.ConnectError("x")

    with pytest.raises(AdapterError, match="chưa chạy"):
        PiperTTS(get_settings(), httpx.MockTransport(refuse)).speak("Dạ")
    with pytest.raises(AdapterError):
        PiperTTS(get_settings(), httpx.MockTransport(lambda r: httpx.Response(200, text="lỗi"))).speak("Dạ")


def test_nghe_o_may_chu_khong_luu_tieng(client):
    voice = Voice()
    call = use(client, voice)
    r = client.post(f"/api/calls/{call['id']}/transcribe", content=wav())
    assert r.json() == {"text": "Bà khỏe"} and voice.heard == [wav()]
    settings = client.app.state.settings
    assert not settings.audio_dir.exists() or not list(settings.audio_dir.iterdir())
    assert client.post(f"/api/calls/{call['id']}/transcribe", content=b"khong phai wav").status_code == 415
    client.post(f"/api/calls/{call['id']}/end")
    assert client.post(f"/api/calls/{call['id']}/transcribe", content=wav()).status_code == 400


def test_chi_doc_cau_cua_ai(client):
    call = use(client, Voice())
    assert client.get(f"/api/calls/{call['id']}/speech/1").headers["content-type"] == "audio/wav"
    after = client.post(f"/api/calls/{call['id']}/turns", json={"text": "Ừ", "expected_turn": 1}).json()
    assert client.get(f"/api/calls/{call['id']}/speech/{after['turn_no'] - 1}").status_code == 404


def test_bo_nghe_doc_hong_thi_bao_502(client):
    call = use(client, Voice("hỏng"))
    assert client.get(f"/api/calls/{call['id']}/speech/1").status_code == 502
    assert client.post(f"/api/calls/{call['id']}/transcribe", content=wav()).status_code == 502


def test_ban_gia_lap_khong_co_tieng(client):
    call = client.post("/api/patients/1/call").json()
    assert client.get(f"/api/calls/{call['id']}/speech/1").status_code == 204


@pytest.mark.parametrize("text, made_up", [
    ("Hãy subscribe cho kênh Ghiền Mì Gõ để không bỏ lỡ những video hấp dẫn", True), ("Cảm ơn các bạn đã theo dõi video", True),
    ("Bà đau ngực quá cháu ơi", False), ("Bà vẫn theo dõi huyết áp mỗi sáng", False),
    ("Bà xem video xong thì đau ngực", False),
])
def test_loc_cau_whisper_hay_bia(text, made_up):
    assert bool(_MADE_UP.search(text)) is made_up


def test_doc_wav_moi_tan_so_ve_16khz():
    np = pytest.importorskip("numpy")
    import io
    import wave

    from app.adapters.local_voice import _samples

    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setparams((2, 2, 22050, 0, "NONE", ""))
        w.writeframes(np.full(22050 * 2, 16384, dtype="<i2").tobytes())
    samples = _samples(out.getvalue())
    assert len(samples) == 16000 and samples.dtype == np.float32 and abs(samples.mean() - 0.5) < 0.001
