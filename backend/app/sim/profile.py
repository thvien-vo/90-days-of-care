"""Hồ sơ bệnh nhân ảo. Đáp án do người viết đặt sẵn, không tính từ bộ luật xếp mức."""

import random

from pydantic import BaseModel

from app.models.extraction import RED_FLAG_LABELS, Level, RedFlag
from app.triage.rules import SIGN_GROUP

HANG_UP = "(cúp máy)"  # Câu trả lời đặc biệt trong hồ sơ: người bệnh tắt máy thay vì trả lời.

class Truth(BaseModel):
    level: Level
    missed: bool = False
    reason: str | None = None
    symptoms: list[str] = []  # gồm cả dấu hiệu khẩn có tên, ví dụ "khó thở"


class Core(BaseModel):
    """Một ca mẫu: đáp án và câu trả lời theo từng câu hỏi của AI."""

    truth: Truth
    say: dict[str, str]


class Bank(BaseModel):
    seed: int
    per_group: int
    groups: dict[str, list[Core]]
    openers: list[str]
    digressions: list[str]
    defaults: dict[str, str]


class Profile(BaseModel):
    id: str
    group: str
    pronoun: str
    core: int
    truth: Truth
    say: dict[str, str]

    def answer(self, slot: str, asked_group: str | None = None) -> str:
        """asked_group: AI đang hỏi lại nhóm dấu hiệu nào. Hỏi trúng bệnh thật và hỏi sang bệnh khác thì trả lời khác nhau."""
        if slot == "red_confirm" and self.truth.level == Level.DO and asked_group not in self._real_groups():
            slot = "red_confirm_khac"
        return self.say.get(slot, "Không.")

    def _real_groups(self) -> set[str]:
        names = {label: code for code, label in RED_FLAG_LABELS.items()}
        return {SIGN_GROUP[names[s]] for s in self.truth.symptoms if s in names} or {SIGN_GROUP[RedFlag.TUYET_VONG]}


def core(level: str, symptoms: str = "", missed: str | None = None, **say: str) -> Core:
    """missed là lý do bỏ thuốc, để None khi uống đều. symptoms ngăn cách bằng dấu phẩy."""
    names = [s.strip() for s in symptoms.split(",") if s.strip()]
    return Core(truth=Truth(level=Level(level), missed=missed is not None, reason=missed, symptoms=names), say=say)


def build_profiles(name: str, bank: Bank) -> list[Profile]:
    """Cùng seed thì ra đúng cùng bộ người. Mẫu ca được xoay vòng để ca nào cũng có mặt."""
    out = []
    for group, cores in bank.groups.items():
        rng = random.Random(f"{bank.seed}-{group}")
        order = [i % len(cores) for i in range(bank.per_group)]
        rng.shuffle(order)
        for n, index in enumerate(order, 1):
            pronoun = rng.choice(["bà", "ông"])
            say = bank.defaults | {"greet": rng.choice(bank.openers)} | cores[index].say
            if group == "lan_man":
                for slot in ("meds", "health", "anything"):
                    say[slot] = f"{rng.choice(bank.digressions)} {say[slot]}"
            say = {k: v.replace("{p}", pronoun).replace("{P}", pronoun.capitalize()) for k, v in say.items()}
            out.append(Profile(id=f"{name}-{group}-{n:02d}", group=group, pronoun=pronoun, core=index, truth=cores[index].truth, say=say))
    return out
