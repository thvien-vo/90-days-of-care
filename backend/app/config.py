"""Đọc cấu hình từ biến môi trường và file .env ở gốc repo."""

import os
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
MODELS_DIR = REPO_ROOT / "backend" / "data" / "mo-hinh"


def load_env_file(path: Path) -> None:
    """Nạp file .env. Biến đã có sẵn trong môi trường được giữ nguyên."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


@dataclass(frozen=True)
class Settings:
    stt_provider: str
    tts_provider: str
    llm_provider: str
    ocr_provider: str
    openai_base_url: str
    openai_api_key: str
    openai_model: str
    openai_timeout: float
    openai_json_mode: str
    local_tts_url: str
    local_stt_model: str
    local_stt_device: str
    data_dir: Path

    @property
    def db_path(self) -> Path:
        return self.data_dir / "app.db"

    @property
    def audio_dir(self) -> Path:
        return self.data_dir / "audio"

    @property
    def sim_dir(self) -> Path:
        return self.data_dir / "sim"

    @property
    def wer_path(self) -> Path:
        return self.data_dir / "wer.json"


def get_settings() -> Settings:
    if os.environ.get("APP_SKIP_ENV_FILE") != "1":
        load_env_file(REPO_ROOT / ".env")

    def env(name: str, default: str = "") -> str:
        return os.environ.get(name, "").strip() or default

    return Settings(
        stt_provider=env("STT_PROVIDER", "mock"),
        tts_provider=env("TTS_PROVIDER", "mock"),
        llm_provider=env("LLM_PROVIDER", "mock"),
        ocr_provider=env("OCR_PROVIDER", "mock"),
        openai_base_url=env("OPENAI_BASE_URL"),
        openai_api_key=env("OPENAI_API_KEY"),
        openai_model=env("OPENAI_MODEL"),
        openai_timeout=float(env("OPENAI_TIMEOUT_SECONDS", "4")),
        openai_json_mode=env("OPENAI_JSON_MODE", "json_object"),
        local_tts_url=env("LOCAL_TTS_URL", "http://127.0.0.1:5001"),
        local_stt_model=env("LOCAL_STT_MODEL", str(MODELS_DIR / "whisper-turbo")),
        local_stt_device=env("LOCAL_STT_DEVICE", "auto"),
        data_dir=Path(env("DATA_DIR", str(REPO_ROOT / "backend" / "data"))),
    )
