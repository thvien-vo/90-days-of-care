"""Tải giọng đọc và mô hình nghe để chạy không cần mạng: python -m app.tai_giong

Khoảng 1,7 GB, để trong backend/data/mo-hinh, không vào git. Bản tải được chốt cố định và so mã băm.
Giấy phép từng thứ: docs/giay-phep.md
"""

import hashlib
import sys
from pathlib import Path

import httpx

from app.config import MODELS_DIR

VOICE = "https://huggingface.co/rhasspy/piper-voices/resolve/6f75de497640247e030d7607ac2a5fe335b6f8e9/vi/vi_VN/vais1000/medium/"
WHISPER = "https://huggingface.co/deepdml/faster-whisper-large-v3-turbo-ct2/resolve/4df90f75321148c3a29a9e2351b7ddf8f5b115a8/"
FILES = [
    ("", VOICE, "vi_VN-vais1000-medium.onnx.json", "19240ab1eb13e5eb9c7dd00f9d1de5db08ff88d591c5008cbd24f1a25f51e13a"),
    ("", VOICE, "vi_VN-vais1000-medium.onnx", "0567643f67b8329a46b3f0b549befc58e1e7e21ef558677768068d23a41d8471"),
    ("whisper-turbo", WHISPER, "config.json", "b0253ea6c0d3bea6b1e19e91a02acfd3b53f4467362efcb5a3e6b16c9b3a9b7e"),
    ("whisper-turbo", WHISPER, "preprocessor_config.json", "7ccc62c6f2765af1f3b46c00c9b5894426835a05021c8b9c01eecb6dfb542711"),
    ("whisper-turbo", WHISPER, "tokenizer.json", "297b13372ac43916285644fb9687add3cc62ee2a1adb60da3dc25cc94c1871fd"),
    ("whisper-turbo", WHISPER, "vocabulary.json", "c69260f2ab26d659b7c398f9a2b2b48ed0df16c3b47d7326782fd9cba71690c1"),
    ("whisper-turbo", WHISPER, "model.bin", "e76620f83d5f5b69efd3d87e3dc180c1bd21df9fbebacfd4335e5e1efcc018da"),
]


def digest(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def fetch(url: str, target: Path, expected: str) -> None:
    """Tải vào tệp tạm, đúng mã băm mới đổi tên. Đứt giữa chừng thì không để lại tệp hỏng."""
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_name(target.name + ".part")
    with httpx.stream("GET", url, follow_redirects=True, timeout=60) as response, part.open("wb") as out:
        response.raise_for_status()
        for chunk in response.iter_bytes(1 << 20):
            out.write(chunk)
    if digest(part) != expected:
        part.unlink()
        raise ValueError(f"{target.name}: tệp tải về không đúng mã băm")
    part.replace(target)


def main() -> int:
    for folder, base, name, expected in FILES:
        target = MODELS_DIR / folder / name
        if target.exists() and digest(target) == expected:
            print(f"Đã có {name}")
            continue
        print(f"Đang tải {name}...", flush=True)
        try:
            fetch(base + name, target, expected)
        except (httpx.HTTPError, ValueError, OSError) as e:
            print(f"Chưa tải được {name}: {e}. Kiểm tra mạng rồi chạy lại lệnh này.")
            return 1
    print("Xong. Mở hệ thống bằng: .\\chay.ps1 -TrenMay")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
