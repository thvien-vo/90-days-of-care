"""Chạy bệnh nhân ảo: python -m app.sim.run luyen_tap | thi [--song-song 4] [--moi]

Đứt giữa chừng thì chạy lại lệnh cũ, những người đã xong được giữ. Đổi luật, prompt hay mô hình thì tự chạy lại từ đầu.
"""

import argparse
import hashlib
import json
import re
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from app.adapters.base import LLM
from app.adapters.factory import build_adapters
from app.agent import flow
from app.agent.flow import CallState
from app.config import get_settings
from app.models.extraction import RED_FLAG_LABELS, RedFlag
from app.sim import bank_exam, bank_exam_2, bank_exam_3, bank_practice
from app.sim.profile import HANG_UP, Profile, Truth, build_profiles
from app.sim.score import TARGETS, items, summarize
from app.sim.timed import TimedLLM

BANKS = {"luyen_tap": bank_practice.BANK, "thi": bank_exam.BANK, "thi_2": bank_exam_2.BANK, "thi_3": bank_exam_3.BANK}
NOW = datetime(2027, 1, 21, 8, 0)
APP = Path(__file__).resolve().parents[1]


def call_profile(profile: Profile, llm: LLM) -> dict:
    """Gọi một người ảo đến khi cuộc gọi kết thúc."""
    state = CallState(name="Ảo", pronoun=profile.pronoun, minutes=5)
    talk = [["AI", flow.start(state)]]
    while not state.finished:
        text = profile.answer(state.slot, state.confirming)
        if text == HANG_UP:
            talk.append(["Người bệnh", text])
            flow.hang_up(state)
            break
        talk.append(["Người bệnh", text])
        talk.append(["AI", flow.step(state, text, llm, NOW)])
    result = flow.judge(state)
    x = state.extraction
    names = {s.name for s in x.symptoms} | {RED_FLAG_LABELS[f.code] for f in x.red_flags if f.code != RedFlag.TUYET_VONG}
    missed = bool(x.missed_dose and x.missed_dose.value)
    got = Truth(level=result.level, missed=missed, reason=x.reason.value.value if missed and x.reason else None, symptoms=sorted(names))
    return {
        "id": profile.id, "group": profile.group, "core": profile.core, "truth": profile.truth.model_dump(mode="json"),
        "got": got.model_dump(mode="json"), "reasons": [r.text for r in result.reasons], "talk": talk,
    }


def fingerprint(name: str, model: str) -> str:
    """Đổi khi bộ người, luật, prompt hoặc mô hình đổi, để không trộn kết quả cũ với mới."""
    h = hashlib.sha256(model.encode())
    for p in build_profiles(name, BANKS[name]):
        h.update(p.model_dump_json().encode())
    for folder in ("agent", "triage", "adapters", "models"):
        for file in sorted((APP / folder).glob("*.*")):
            h.update(file.read_bytes())
    return h.hexdigest()[:16]


def run(name: str, llm: LLM, out_dir: Path, workers: int = 4, fresh: bool = False) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    mark = fingerprint(name, llm.model)
    partial = out_dir / f"{name}-{mark}.jsonl"
    llm = TimedLLM(llm)
    if fresh:
        partial.unlink(missing_ok=True)
    done = _read_done(partial)
    profiles = build_profiles(name, BANKS[name])
    todo = [p for p in profiles if p.id not in done]
    lock = threading.Lock()

    with partial.open("a", encoding="utf-8", newline="\n") as f, ThreadPoolExecutor(max_workers=workers) as pool:
        def work(profile: Profile) -> None:
            result = call_profile(profile, llm)
            with lock:
                done[profile.id] = result
                f.write(json.dumps(result, ensure_ascii=False) + "\n")
                f.flush()

        for future in [pool.submit(work, p) for p in todo]:
            future.result()

    results = [done[p.id] for p in profiles]
    wrong = [
        r | {
            "missing": sorted(items(Truth.model_validate(r["truth"])) - items(Truth.model_validate(r["got"]))),
            "extra": sorted(items(Truth.model_validate(r["got"])) - items(Truth.model_validate(r["truth"]))),
        }
        for r in results
        if r["truth"]["level"] != r["got"]["level"] or items(Truth.model_validate(r["truth"])) != items(Truth.model_validate(r["got"]))
    ]
    summary = {
        "set": name, "model": llm.model, "is_mock": llm.name == "mock", "ran_at": datetime.now().isoformat(timespec="seconds"),
        "fingerprint": mark, "distinct_cores": sum(len(c) for c in BANKS[name].groups.values()), "targets": TARGETS,
        "scores": summarize(results), "seconds": llm.report(), "wrong": wrong,
    }
    # Mỗi cấu hình một file, để kết quả từ khóa và kết quả mô hình đứng cạnh nhau.
    file = name if summary["is_mock"] else f"{name}--{re.sub(r'[^a-zA-Z0-9.]+', '-', llm.model)}"
    (out_dir / f"{file}.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    return summary


def _read_done(path: Path) -> dict[str, dict]:
    done = {}
    if path.exists():
        lines = path.read_text(encoding="utf-8").splitlines()
        for line in lines:
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue  # Dòng cuối ghi dở lúc bị ngắt.
            done[r["id"]] = r
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in done.values()), encoding="utf-8")
    return done


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Chạy bệnh nhân ảo và chấm điểm")
    parser.add_argument("bo", choices=BANKS)
    parser.add_argument("--song-song", type=int, default=4, choices=range(1, 17), metavar="1-16")
    parser.add_argument("--moi", action="store_true", help="bỏ kết quả dở, chạy lại từ đầu")
    args = parser.parse_args()
    settings = get_settings()
    llm = build_adapters(settings).llm
    if llm.name != "mock" and "red_confirm" not in BANKS[args.bo].defaults:
        parser.error(f"Bộ {args.bo} không có sẵn câu trả lời khi AI hỏi lại dấu hiệu khẩn, nên chỉ chạy được bằng từ khóa")
    s = run(args.bo, llm, settings.sim_dir, args.song_song, args.moi)
    scores = s["scores"]
    if s["is_mock"]:
        print("CHẠY BẰNG MOCK: điểm này chỉ để kiểm tra phần mềm, không phải chất lượng AI.")
    print(f"Mô hình {s['model']}, {scores['total']} người từ {s['distinct_cores']} mẫu ca")
    print(f"Ca Đỏ không được xếp Đỏ: {scores['red_missed']}/{scores['red_total']} (mục tiêu 0)")
    print(f"Xếp đúng mức: {scores['level_accuracy']:.1%} (mục tiêu từ 90%)")
    print(f"F1: {scores['f1']:.3f} (mục tiêu từ 0,85)")
    to = scores["red_to"]
    print(f"Ca Đỏ ra: Đỏ {to['do']}, Nghi Đỏ {to['nghi_do']}, Vàng {to['vang']}, Xanh {to['xanh']}")
    print(f"Báo nhầm: Đỏ {scores['false_red']}, Nghi Đỏ {scores['false_suspect']}")
    print("WER: Chưa đo")
    for kind, t in (s["seconds"] or {}).items():
        print(f"{kind}: {t['calls']} lần gọi, trung vị {t['median']} giây, 95% dưới {t['p95']} giây")
    print(f"Ca cần đọc lại: {len(s['wrong'])}")


if __name__ == "__main__":
    main()
