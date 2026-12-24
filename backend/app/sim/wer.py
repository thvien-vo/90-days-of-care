"""Tính WER: số từ phải thêm, bớt, đổi để chữ nghe được thành câu đúng, chia cho số từ của câu đúng."""

import re

# Viết trước khi đo, không chọn theo câu nào bộ nghe làm tốt. Không có tên thuốc thật.
SENTENCES = [
    "Alo, bà nghe đây cháu ơi.",
    "Ừ, bà rảnh, cháu cứ nói đi.",
    "Sáng nào bà cũng uống thuốc sau khi ăn cháo.",
    "Hôm qua bà quên mất một viên buổi tối.",
    "Bà bỏ thuốc ba ngày nay rồi vì hết thuốc.",
    "Thuốc gần hết rồi mà bà chưa đi lấy được.",
    "Mấy bữa nay bà chóng mặt, uống thuốc vào là bị.",
    "Bà bị từ hôm thứ hai, sáng ngủ dậy là choáng.",
    "Không, bà không đau ngực, cũng không khó thở.",
    "Tối qua bà đau ngực, vã mồ hôi, sợ lắm.",
    "Tự nhiên tay trái bà yếu hẳn, cầm cái chén cũng rớt.",
    "Bà ho khan cả đêm, không ngủ được.",
    "Hai cổ chân bà sưng lên, đi dép không vừa.",
    "Cháu ngoại bà thi xong rồi, nó mừng lắm.",
    "Chiều chiều bà ra vườn tưới rau với ông hàng xóm.",
    "Con cái đi làm xa, nhà vắng, bà cũng buồn.",
    "Bà thấy trong người khỏe rồi nên thôi không uống nữa.",
    "Giờ bà đang bận nấu cơm, chiều cháu gọi lại nghe.",
    "Bà có nên ngưng cái thuốc này không cháu?",
    "Thôi bà cảm ơn cháu, bà đi nghỉ đây.",
]
_NUMBERS = {"1": "một", "2": "hai", "3": "ba", "4": "bốn", "5": "năm", "6": "sáu", "7": "bảy", "8": "tám", "9": "chín", "10": "mười"}
# Hai cách bỏ dấu của cùng một chữ thì không tính là nghe sai.
_SAME = {"hoà": "hòa", "khoẻ": "khỏe", "a lô": "alo", "uỷ": "ủy"}


def words(text: str) -> list[str]:
    t = text.lower()
    for a, b in _SAME.items():
        t = t.replace(a, b)
    return [_NUMBERS.get(w, w) for w in re.findall(r"\w+", t)]


def errors(truth: str, heard: str) -> int:
    a, b = words(truth), words(heard)
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        before, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            before, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, before + (x != y))
    return row[-1]
