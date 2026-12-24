from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from app.adapters.base import Transcript
from app.main import app
from app.sim.wer import SENTENCES, errors, words
from tests.test_adapter_contract import wav


@pytest.mark.parametrize("truth, heard, wrong", [
    ("Bà đau ngực quá", "bà đau ngực quá.", 0), ("Bà đau ngực quá", "bà đau ngược quá", 1), ("Bà đau ngực quá", "bà đau", 2),
    ("Bà đau ngực quá", "", 4), ("Bà khỏe", "Bà khoẻ lắm", 1), ("Bỏ ba ngày", "Bỏ 3 ngày", 0),
])
def test_dem_tu_sai(truth, heard, wrong):
    assert errors(truth, heard) == wrong


class Ears:
    name, runs_in_browser = "local", False

    def __init__(self):
        self.n = 0

    def transcribe(self, audio, mime, client_text=None):
        self.n += 1
        return Transcript(text="" if self.n == 1 else SENTENCES[self.n - 1])


def test_doc_du_20_cau_moi_ra_so():
    with TestClient(app) as c:
        assert c.post("/api/wer/0", content=wav()).status_code == 409  # Bản giả lập không đo được.
        c.app.state.adapters = replace(c.app.state.adapters, stt=Ears())
        for i in range(19):
            assert c.post(f"/api/wer/{i}", content=wav()).json()["wer"] is None
        done = c.post("/api/wer/19", content=wav()).json()
        assert done["wer"] == len(words(SENTENCES[0])) / sum(len(words(s)) for s in SENTENCES)
        assert c.get("/api/wer").json()["word_errors"] == len(words(SENTENCES[0]))
        assert c.post("/api/wer/20", content=wav()).status_code == 404
        assert c.delete("/api/wer").json()["wer"] is None
