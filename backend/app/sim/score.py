"""Chấm điểm so với đáp án viết sẵn trong hồ sơ."""

from app.models.extraction import Level
from app.sim.profile import Truth

TARGETS = {"red_missed": 0, "level_accuracy": 0.90, "f1": 0.85, "wer": 0.15}


def items(truth: Truth) -> set[str]:
    out = {f"triệu chứng: {s}" for s in truth.symptoms}
    if truth.missed:
        out.add("bỏ thuốc")
    if truth.reason:
        out.add(f"lý do: {truth.reason}")
    return out


def summarize(results: list[dict]) -> dict:
    """Mỗi kết quả có group, truth, got (cùng dạng Truth)."""
    tp = fp = fn = right = red_total = red_missed = false_red = 0
    red_to = {level.value: 0 for level in sorted(Level, key=lambda v: -v.rank)}
    false_suspect = 0
    groups: dict[str, dict] = {}
    for r in results:
        truth, got = Truth.model_validate(r["truth"]), Truth.model_validate(r["got"])
        expected, found = items(truth), items(got)
        tp += len(expected & found)
        fp += len(found - expected)
        fn += len(expected - found)
        ok = truth.level == got.level
        right += ok
        red_total += truth.level == Level.DO
        red_missed += truth.level == Level.DO and got.level != Level.DO
        if truth.level == Level.DO:
            red_to[got.level.value] += 1
        false_suspect += truth.level != Level.DO and got.level == Level.NGHI_DO
        false_red += truth.level != Level.DO and got.level == Level.DO
        g = groups.setdefault(r["group"], {"total": 0, "right": 0})
        g["total"] += 1
        g["right"] += ok
    return {
        "total": len(results), "red_total": red_total, "red_missed": red_missed, "false_red": false_red,
        "red_to": red_to, "false_suspect": false_suspect,  # Nghi Đỏ đếm riêng, không tính là xếp đúng Đỏ.
        "level_right": right, "level_accuracy": right / len(results) if results else None,
        "f1": 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else None, "wer": None, "groups": groups,
    }
