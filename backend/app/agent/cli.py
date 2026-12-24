"""Gọi thử trong terminal: python -m app.agent.cli [--mau]. Không ghi vào cơ sở dữ liệu."""

import argparse
import sys
from datetime import datetime

from app.adapters.factory import build_adapters
from app.agent import flow
from app.agent.flow import CallState, KnownMemory
from app.config import get_settings

SAMPLE = [
    "Ừ, bà nghe đây cháu.",
    "Được, cháu ghi đi.",
    "Bà uống đều mà.",
    "Thi xong rồi. Mà mấy bữa nay bà chóng mặt, uống thuốc vào là bị.",
    "Chắc từ ba hôm trước.",
    "Ừ, uống xong là chóng mặt.",
    "Không, không đau ngực, không khó thở.",
    "Không, cảm ơn cháu.",
]


def main() -> None:
    for stream in (sys.stdin, sys.stdout):
        stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Gõ vai bà Hoa để thử cuộc gọi")
    parser.add_argument("--mau", action="store_true", help="chạy câu chuyện demo có sẵn")
    sample = iter(SAMPLE) if parser.parse_args().mau else None

    llm = build_adapters(get_settings()).llm
    state = CallState(
        name="Hoa", pronoun="bà", minutes=5,
        memory=KnownMemory(text="cháu ngoại sắp thi", follow_up="cháu thi xong chưa ạ"),
    )
    print(f"[Dữ liệu giả lập, mô hình: {llm.model}]\n")
    print(f"AI:     {flow.start(state)}")
    while not state.finished:
        try:
            if sample:
                text = next(sample)
                print(f"Bà Hoa: {text}")
            else:
                text = input("Bà Hoa: ")
        except (EOFError, KeyboardInterrupt, StopIteration):
            flow.hang_up(state)
            print("\n[Cúp máy]")
            break
        print(f"AI:     {flow.step(state, text, llm, datetime.now())}")

    if not flow.worth_judging(state):
        print(f"\nKết quả: hẹn gọi lại lúc {state.callback_at:%H:%M %d/%m}")
        return
    result = flow.judge(state)
    print(f"\nMức: {result.level.value.upper()} (quy tắc nháp, chưa được bác sĩ duyệt)")
    for r in result.reasons:
        print(f"  - {r.text}" + (f' | bằng chứng: "{r.quote}"' if r.quote else ""))
    print("\nThông tin bóc được:")
    print(state.extraction.model_dump_json(indent=2, exclude_none=True))


if __name__ == "__main__":
    main()
