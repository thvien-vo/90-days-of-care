"""PRR và khi bình phương Pearson cho bảng 2x2. Hàm thuần, không đụng cơ sở dữ liệu."""

from dataclasses import dataclass

MIN_CASES = 3
MIN_PRR = 2.0
MIN_CHI2 = 4.0
DISCLAIMER = "Tín hiệu chưa phải kết luận. Dược sĩ kiểm tra trước."


@dataclass(frozen=True)
class Table:
    a: int  # dùng thuốc này, có triệu chứng
    b: int  # dùng thuốc này, không có
    c: int  # thuốc khác, có
    d: int  # thuốc khác, không có

    def __post_init__(self):
        if min(self.a, self.b, self.c, self.d) < 0:
            raise ValueError("Số người không được âm")


def prr(t: Table) -> float | None:
    """(a/(a+b)) / (c/(c+d)). Mẫu số bằng 0 thì None."""
    if t.a + t.b == 0 or t.c == 0:
        return None
    return t.a * (t.c + t.d) / ((t.a + t.b) * t.c)


def chi_square(t: Table) -> float | None:
    """Khi bình phương Pearson, không hiệu chỉnh Yates. Có hàng hoặc cột trống thì None."""
    denominator = (t.a + t.b) * (t.c + t.d) * (t.a + t.c) * (t.b + t.d)
    if denominator == 0:
        return None
    n = t.a + t.b + t.c + t.d
    return n * (t.a * t.d - t.b * t.c) ** 2 / denominator


def is_signal(t: Table) -> bool:
    """Đủ cả ba điều kiện mới báo. Chưa đủ dữ liệu thì không báo."""
    ratio, chi2 = prr(t), chi_square(t)
    if ratio is None or chi2 is None:
        return False
    return t.a >= MIN_CASES and ratio >= MIN_PRR and chi2 >= MIN_CHI2
