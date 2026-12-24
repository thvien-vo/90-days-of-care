# Phiếu duyệt luật xếp mức

**Bản nháp, chưa được bác sĩ duyệt. Chỉ dùng cho dữ liệu giả lập.**

AI gọi điện cho người bệnh tăng huyết áp giữa hai lần khám. AI chỉ hỏi và ghi lại. Bộ luật dưới đây quyết định ai được điều dưỡng gọi trước. Nhờ bác sĩ đánh dấu từng dòng.

Người duyệt: ........................................ Chuyên khoa: .............................. Ngày: ....................

## Mức Đỏ: dặn gọi 115 hoặc nhờ người bên cạnh, báo người trực ngay

| # | Đang dùng | Đồng ý | Sửa thành |
|---|---|---|---|
| 1 | Đau, tức, nặng ngực hoặc tim | ☐ | |
| 2 | Khó thở, hụt hơi, ngộp | ☐ | |
| 3 | Ngất, xỉu | ☐ | |
| 4 | Yếu, tê hoặc liệt một bên người, méo miệng | ☐ | |
| 5 | Nói khó đột ngột | ☐ | |
| 6 | Tuyệt vọng, muốn chết | ☐ | |
| 7 | Trả lời "có" khi được hỏi có đau ngực hay khó thở không | ☐ | |
| 8 | Ca tuyệt vọng: dặn đừng ở một mình, gọi người nhà lại gần hoặc gọi 115 | ☐ | |
| 9 | Thiếu dấu hiệu nào cần thêm? | | |

## Mức Nghi Đỏ: dưới Đỏ, trên Vàng, báo người trực gọi kiểm tra ngay

Dùng khi chỉ mô hình AI nghi có dấu hiệu khẩn, còn bộ từ khóa không thấy. AI hỏi lại đúng một câu.

| # | Đang dùng | Đồng ý | Sửa thành |
|---|---|---|---|
| 9a | Người bệnh xác nhận: Đỏ | ☐ | |
| 9b | Người bệnh nói rõ là không: Vàng, ghi "AI nghi dấu hiệu khẩn, người bệnh nói không có". Có nên giữ Nghi Đỏ vì người bệnh có thể giấu không? | ☐ | |
| 9c | Trả lời không rõ, im lặng hoặc cúp máy: Nghi Đỏ | ☐ | |

## Mức Vàng: điều dưỡng gọi lại

| # | Đang dùng | Đồng ý | Sửa thành |
|---|---|---|---|
| 10 | Mọi triệu chứng mới, dù nhẹ: chóng mặt, đau đầu, buồn nôn, ho khan, phù chân, mệt, đau bụng, tiêu chảy, táo bón, mất ngủ, phát ban, hồi hộp, run tay, chuột rút, đau cơ, khô miệng, mờ mắt, sốt, té ngã, chán ăn | ☐ | |
| 11 | Có triệu chứng nào trong dòng 10 cần lên Đỏ? | | |
| 12 | Từng đau ngực hay khó thở, nay kể đã hết: Vàng, không phải Đỏ | ☐ | |
| 13 | Tự ngưng thuốc vì thấy khỏe, vì khó chịu, hoặc lý do khác | ☐ | |
| 14 | Hết thuốc, dù mới một ngày | ☐ | |
| 15 | Hỏi về ngưng, đổi, tăng, giảm thuốc | ☐ | |
| 16 | Không muốn con cái hay bác sĩ biết | ☐ | |
| 17 | AI không hiểu, không chắc, hoặc cuộc gọi bị ngắt giữa chừng | ☐ | |

## Mức Xanh: lưu lại, chưa cần gọi

| # | Đang dùng | Đồng ý | Sửa thành |
|---|---|---|---|
| 18 | Uống đều, không có gì lạ | ☐ | |
| 19 | Quên thuốc 1 đến 2 ngày: vẫn Xanh, AI gọi nhắc thêm | ☐ | |

## Các con số đội tự chọn

| # | Đang dùng | Đồng ý | Sửa thành |
|---|---|---|---|
| 20 | Quên thuốc từ **3 ngày** thì lên Vàng | ☐ | |
| 21 | Buồn được coi là kéo dài khi kể từ **mấy ngày** trở lên, hoặc buồn ở **2 cuộc gọi liền nhau** | ☐ | |
| 22 | Lỡ **3 cuộc** liên tiếp thì báo điều dưỡng | ☐ | |
| 23 | Có triệu chứng thì AI gọi lại **ngày hôm sau** | ☐ | |
| 24 | Còn quên thuốc sau ngày 14 thì kéo dài lịch nhắc thêm **7 ngày** | ☐ | |
| 25 | AI tự chấm độ chắc chắn dưới **0,6** thì chuyển điều dưỡng | ☐ | |
| 26 | Chỉ gọi từ **7 giờ đến trước 21 giờ** | ☐ | |
| 27 | Ca Vàng cần được gọi lại trong bao lâu? Hiện chưa đặt | | |
| 28 | Ca Đỏ cần có người nhận trong bao lâu? Hiện chưa đặt | | |

## Hai câu AI nói với người bệnh

| # | Đang dùng | Đồng ý | Sửa thành |
|---|---|---|---|
| 29 | Khi hỏi ngưng thuốc: "Việc này cần bác sĩ quyết định, cháu báo điều dưỡng gọi bà ngay." | ☐ | |
| 30 | Khi có dấu hiệu Đỏ: dặn gọi 115 ngay hoặc nhờ người bên cạnh | ☐ | |

Ý kiến khác: ..........................................................................................................

Chữ ký: ........................................
