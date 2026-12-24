from datetime import date, datetime, time, timedelta

import pytest

from app.schedule.plan import (
    build_schedule,
    count_consecutive_missed,
    early_callback_day,
    extra_reminder_days,
    needs_missed_alert,
    parse_callback_time,
)

START = date(2027, 1, 1)


def test_dung_24_cuoc_va_78_phut():
    calls = build_schedule(START, time(8, 0))
    assert len(calls) == 24
    assert sum(c.minutes for c in calls) == 78


def test_dung_ngay_va_do_dai():
    calls = build_schedule(START, time(8, 0))
    assert [c.day for c in calls] == list(range(1, 15)) + list(range(21, 85, 7))
    assert {c.minutes for c in calls if c.day <= 14} == {2}
    assert {c.minutes for c in calls if c.day > 14} == {5}


def test_dung_gio_nguoi_benh_chon():
    calls = build_schedule(START, time(16, 30))
    assert calls[0].at == datetime(2027, 1, 1, 16, 30)
    assert calls[-1].at == datetime(2027, 1, 1, 16, 30) + timedelta(days=83)


def test_chi_cuoc_ngay_84_nhac_tai_kham():
    calls = build_schedule(START, time(8, 0))
    assert [c.day for c in calls if c.remind_revisit] == [84]


@pytest.mark.parametrize(
    "history, expected",
    [
        (["lo", "lo", "lo"], 3),
        (["lo", "lo", "hoan_thanh", "lo"], 1),
        (["lo", "lo", "hen_lai", "lo"], 3),
        (["lo", "hen_lai", "hen_lai"], 1),
        (["hen_lai", "hen_lai", "hen_lai"], 0),
        ([], 0),
    ],
)
def test_dem_cuoc_lo_lien_tiep(history, expected):
    assert count_consecutive_missed(history) == expected


def test_lo_3_cuoc_lien_moi_canh_bao():
    assert not needs_missed_alert(["lo", "lo"])
    assert needs_missed_alert(["lo", "lo", "lo"])
    assert not needs_missed_alert(["hen_lai", "hen_lai", "hen_lai"])


def test_con_quen_thuoc_sau_ngay_14_thi_keo_dai():
    assert extra_reminder_days(14, {21, 28}) == [15, 16, 17, 18, 19, 20]
    assert extra_reminder_days(21, {21, 28}) == [22, 23, 24, 25, 26, 27]


def test_chua_het_14_ngay_thi_khong_can_keo_dai():
    assert extra_reminder_days(5, set(range(1, 15))) == []


def test_keo_dai_khong_vuot_ngay_tai_kham():
    assert extra_reminder_days(84, {84}) == [85, 86, 87, 88, 89]


def test_co_trieu_chung_thi_goi_lai_ngay_hom_sau():
    assert early_callback_day(21, {21, 28}) == 22
    assert early_callback_day(3, set(range(1, 15))) is None
    assert early_callback_day(89, {84}) is None


NOW = datetime(2027, 1, 21, 9, 0)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("3 giờ chiều nhé cháu", datetime(2027, 1, 21, 15, 0)),
        ("ba giờ chiều", datetime(2027, 1, 21, 15, 0)),
        ("chiều 3 giờ rưỡi gọi lại", datetime(2027, 1, 21, 15, 30)),
        ("8 giờ sáng mai", datetime(2027, 1, 22, 8, 0)),
        ("bảy giờ tối", datetime(2027, 1, 21, 19, 0)),
        ("mười một giờ trưa", datetime(2027, 1, 21, 11, 0)),
        ("1 giờ trưa", datetime(2027, 1, 21, 13, 0)),
        ("nửa tiếng nữa", datetime(2027, 1, 21, 9, 30)),
        ("hai tiếng nữa", datetime(2027, 1, 21, 11, 0)),
        ("15 phút nữa", datetime(2027, 1, 21, 9, 15)),
        ("16h", datetime(2027, 1, 21, 16, 0)),
        ("16h30", datetime(2027, 1, 21, 16, 30)),
        ("4 giờ", datetime(2027, 1, 21, 16, 0)),
        ("8 giờ", datetime(2027, 1, 21, 20, 0)),
        ("chiều nay", datetime(2027, 1, 21, 15, 0)),
        ("mai gọi lại", datetime(2027, 1, 22, 9, 0)),
        ("lát nữa", datetime(2027, 1, 21, 10, 0)),
    ],
)
def test_hieu_gio_hen_lai(text, expected):
    assert parse_callback_time(text, NOW) == expected


@pytest.mark.parametrize("text", ["bà đang bận lắm", "", "11 giờ đêm", "2 giờ sáng", "99 giờ"])
def test_khong_hieu_hoac_ngoai_gio_goi_thi_tra_none(text):
    assert parse_callback_time(text, NOW) is None


def test_gio_sang_da_qua_thi_sang_hom_sau():
    assert parse_callback_time("8 giờ sáng", NOW) == datetime(2027, 1, 22, 8, 0)
