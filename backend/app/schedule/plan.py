"""Lịch gọi 90 ngày: các hàm thuần, không đụng tới cơ sở dữ liệu."""

import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

DAILY_DAYS = range(1, 15)
WEEKLY_DAYS = range(21, 85, 7)
REVISIT_DAY = 90
DAILY_MINUTES = 2
WEEKLY_MINUTES = 5
MISSED_LIMIT = 3
EXTRA_REMINDER_SPAN = 7
EARLIEST_HOUR = 7
LATEST_HOUR = 21


@dataclass(frozen=True)
class PlannedCall:
    day: int
    at: datetime
    minutes: int
    kind: str  # nhac_thuoc | tro_chuyen | nhac_them | goi_lai_som
    remind_revisit: bool = False


def day_to_date(start: date, day: int) -> date:
    return start + timedelta(days=day - 1)


def date_to_day(start: date, current: date) -> int:
    return (current - start).days + 1


def build_schedule(start: date, call_time: time) -> list[PlannedCall]:
    calls = [
        PlannedCall(d, datetime.combine(day_to_date(start, d), call_time), DAILY_MINUTES, "nhac_thuoc")
        for d in DAILY_DAYS
    ]
    calls += [
        PlannedCall(
            d,
            datetime.combine(day_to_date(start, d), call_time),
            WEEKLY_MINUTES,
            "tro_chuyen",
            remind_revisit=d == WEEKLY_DAYS[-1],
        )
        for d in WEEKLY_DAYS
    ]
    return calls


def count_consecutive_missed(history: Iterable[str]) -> int:
    """Đếm số cuộc lỡ liền nhau tính từ cuộc mới nhất. Cuộc hẹn lại không tính và không ngắt chuỗi."""
    count = 0
    for status in reversed(list(history)):
        if status == "hen_lai":
            continue
        if status != "lo":
            break
        count += 1
    return count


def needs_missed_alert(history: Iterable[str]) -> bool:
    return count_consecutive_missed(history) >= MISSED_LIMIT


def extra_reminder_days(today: int, booked_days: set[int]) -> list[int]:
    """Còn quên thuốc từ ngày 14 trở đi: thêm nhắc mỗi ngày trong 7 ngày tới, bỏ ngày đã có lịch."""
    if today < DAILY_DAYS[-1]:
        return []
    days = range(today + 1, min(today + EXTRA_REMINDER_SPAN, REVISIT_DAY - 1) + 1)
    return [d for d in days if d not in booked_days]


def early_callback_day(today: int, booked_days: set[int]) -> int | None:
    """Có triệu chứng: gọi lại ngay hôm sau. Hôm sau đã có lịch thì không cần thêm."""
    tomorrow = today + 1
    if tomorrow in booked_days or tomorrow >= REVISIT_DAY:
        return None
    return tomorrow


NUMBER_WORDS = {
    "mười hai": 12, "mười một": 11, "mười": 10, "một": 1, "hai": 2, "ba": 3, "bốn": 4, "tư": 4,
    "năm": 5, "sáu": 6, "bảy": 7, "bẩy": 7, "tám": 8, "chín": 9,
}
NUMBER = r"(\d{1,2}|" + "|".join(NUMBER_WORDS) + r")"
DEFAULT_HOUR = {"sáng": 8, "trưa": 11, "chiều": 15, "tối": 19}


def to_number(text: str) -> int:
    return int(text) if text.isdigit() else NUMBER_WORDS[text]


def parse_callback_time(text: str, now: datetime) -> datetime | None:
    """Hiểu giờ người bệnh hẹn. Không chắc hoặc ngoài khung 7 giờ đến 21 giờ thì trả None để hỏi lại."""
    t = " ".join(text.lower().split())
    now = now.replace(second=0, microsecond=0)

    result = _relative_time(t, now)
    if result is None:
        result = _clock_time(t, now)
    if result is None or not _in_calling_hours(result):
        return None
    return result


def _in_calling_hours(at: datetime) -> bool:
    return time(EARLIEST_HOUR) <= at.time() <= time(LATEST_HOUR)


def _relative_time(t: str, now: datetime) -> datetime | None:
    if re.search(r"nửa (tiếng|giờ)", t):
        return now + timedelta(minutes=30)
    if m := re.search(NUMBER + r" phút nữa", t):
        return now + timedelta(minutes=to_number(m[1]))
    if m := re.search(NUMBER + r" (tiếng|giờ)( đồng hồ)? nữa", t):
        return now + timedelta(hours=to_number(m[1]))
    if re.search(r"\b(lát|tí|chút|xíu)( nữa)?\b", t) and not re.search(r"\d|giờ", t):
        return now + timedelta(hours=1)
    return None


def _clock_time(t: str, now: datetime) -> datetime | None:
    part = next((p for p in ("sáng", "trưa", "chiều", "tối", "đêm") if re.search(rf"\b{p}\b", t)), None)
    tomorrow = bool(re.search(r"\b(mai|bữa sau|hôm sau)\b", t))
    m = re.search(NUMBER + r"\s*(?:giờ|h)\s*(rưỡi|\d{1,2})?", t)

    if m:
        hour = to_number(m[1])
        minute = 30 if m[2] == "rưỡi" else int(m[2] or 0)
        if hour > 23 or minute > 59:
            return None
        if part in ("chiều", "tối", "đêm") and hour < 12:
            hour += 12
        elif part == "trưa" and hour <= 2:
            hour += 12
    elif part and part != "đêm":
        hour, minute = DEFAULT_HOUR[part], 0
    elif tomorrow:
        return now + timedelta(days=1)
    else:
        return None

    at = now.replace(hour=hour, minute=minute) + timedelta(days=int(tomorrow))
    if at > now or tomorrow:
        # "4 giờ" không nói buổi: 4 giờ sáng không ai gọi, hiểu là 4 giờ chiều.
        if part is None and hour < EARLIEST_HOUR:
            at += timedelta(hours=12)
        return at
    if part is None and hour < 12 and at + timedelta(hours=12) > now:
        return at + timedelta(hours=12)
    return at + timedelta(days=1)
