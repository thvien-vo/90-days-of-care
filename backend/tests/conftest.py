import os

import pytest

os.environ["APP_SKIP_ENV_FILE"] = "1"


@pytest.fixture(autouse=True)
def isolated_env(monkeypatch, tmp_path):
    """Test không đọc .env thật, không đụng dữ liệu thật và luôn chạy bằng mock."""
    for name in ("STT", "TTS", "LLM", "OCR"):
        monkeypatch.setenv(f"{name}_PROVIDER", "mock")
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "data"))
