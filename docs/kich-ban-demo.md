# Kịch bản video 3 phút

## Chuẩn bị

1. Bấm đúp `chay.bat` để nghe nói bằng Chrome, hoặc chạy `.\chay.ps1 -TrenMay` để nghe nói ngay trên máy, không cần mạng.
2. Bấm tên người trực ở góc dưới bên trái, chọn **Đặt lại demo**, rồi **Đặt lại**. Làm việc này ngay trong ngày quay, vì lịch tính theo ngày hiện tại.
3. Mở hai cửa sổ: **Cuộc gọi** (http://127.0.0.1:8000/cuoc-goi/1) đóng vai điện thoại bà Hoa, và **Cần gọi** (http://127.0.0.1:8000) của điều dưỡng.
4. Cho phép micro, gọi thử một lần, nghe lại một đoạn, rồi đặt lại demo lần nữa.
5. Trang Kiểm thử phải có sẵn số của **Bộ thi mới**. Nếu hiện "Chưa đo" thì chạy lệnh ghi ngay trên trang.
6. Vào trang **Lịch 90 ngày**, bấm **Tua lại từ đầu**.
7. Bấm một lần vào cửa sổ Cần gọi, để Chrome cho phép chuông kêu.

## Từng bước

| Thời gian | Bấm | Nói |
|---|---|---|
| 0:00 | Trang Cuộc gọi, bà Hoa, máy đang đổ chuông | "Bà Hoa 67 tuổi, tăng huyết áp, được phát thuốc 90 ngày. Hôm nay là ngày 21. Mọi dữ liệu ở đây là giả lập." |
| 0:15 | **Nghe** | Để AI tự giới thiệu là trợ lý AI |
| 0:22 | | Bà Hoa: "Ừ, bà nghe đây." |
| 0:28 | | Bà Hoa: "Được, cháu ghi đi." |
| 0:35 | | Bà Hoa: "Bà uống đều mà." |
| 0:42 | | AI hỏi chuyện cháu ngoại thi. Bà Hoa: "Thi xong rồi. Mà mấy bữa nay bà chóng mặt, uống thuốc vào là bị." |
| 0:55 | | Bà Hoa: "Từ ba hôm trước." |
| 1:02 | | Bà Hoa: "Ừ, uống xong là chóng mặt." |
| 1:10 | | Bà Hoa: "Không, không đau ngực, không khó thở." |
| 1:18 | | Bà Hoa: "Không, cảm ơn cháu." |
| 1:25 | Sang cửa sổ **Cần gọi**, không cần tải lại | "Bà Hoa hiện lên đầu bảng tin ở mức Vàng, kèm lý do và đúng câu bà nói. Mức do luật quyết định, không do mô hình. Luật còn là bản nháp, chưa được bác sĩ duyệt." |
| 1:35 | Nút phát dưới "Triệu chứng mới: chóng mặt" | Để người xem nghe giọng bà Hoa. Thanh sóng vẽ từ chính đoạn ghi âm đó. |
| 1:43 | Trang **Lịch 90 ngày**: **Tới cuộc kế tiếp**, **Bà đang bận** | "Bà bận thì AI hẹn lại trong ngày, không tính là lỡ." |
| 1:52 | **Tới cuộc kế tiếp**, **Không ai nghe**, làm 3 lần | "Lỡ ba cuộc liên tiếp thì báo điều dưỡng. Cả 90 ngày là 24 cuộc, 78 phút." |
| 2:05 | Trang **Tín hiệu thuốc** | "Thuốc A từ 8 lên 9 ca chóng mặt trên 40 người, các thuốc khác 20 trên 1.000. Đây là tín hiệu, chưa phải kết luận, dược sĩ kiểm tra trước." |
| 2:22 | Trang **Kiểm thử**, **Bộ thi mới** | "Chúng tôi viết đề trước, khóa lại, rồi chấm một lần với 200 bệnh nhân ảo. Kết quả chưa đạt: xếp đúng mức 78%, và 21 trên 50 ca khẩn cấp chưa được xếp Đỏ. Chúng tôi nói rõ để biết phải sửa gì. AI không thay người trực." |
| 2:45 | | "90 Days of Care, để không ai phải một mình giữa hai lần khám." |

## Phần thêm, dùng khi giám khảo hỏi

| Muốn cho xem | Làm |
|---|---|
| Ca Đỏ | Trang Cuộc gọi, chọn **Ông Tư**, bấm **Nghe**, nói "Ừ, ông nghe", rồi "Ông đau ngực quá". Sang trang Cần gọi: có biểu ngữ đỏ và chuông, bấm **Tôi đã nhận**. |
| Nghi Đỏ | Chạy `.\chay.ps1 -TrenMay -MoHinh`. Mức này chỉ có khi mô hình nghi mà từ khóa không thấy, nên không chắc lần nào cũng ra. Nên giải thích bằng lời. |
| Người bệnh tự gọi | Trang Cuộc gọi, chọn bà Hoa, bấm **Gọi cho cháu**, kể "Mấy bữa nay bà chóng mặt". Khi AI hỏi báo con gái, nói "Ừ, nhắn đi". Cuối cuộc gọi hiện tin soạn sẵn, chưa gửi cho ai. |
| Nhập đơn thuốc | Trang Đơn thuốc, **Dùng đơn mẫu**, so với ảnh bên trái, đánh dấu đã so, **Tiếp tục**, nhập người bệnh, **Tạo lịch gọi**. Nói rõ phần đọc ảnh là giả lập. |
| Ghi chép của điều dưỡng | Ngay dưới bài của bà Hoa: **Gọi lại** rồi **Đã gọi xong** (có Hoàn tác trong 7 giây), **Ghi chú**, **Đổi mức** kèm lý do. Bấm tên bà để mở hồ sơ: lịch 90 ngày, các cuộc gọi, điều AI nhớ, nhật ký. |
| Tìm người bệnh | Ô tìm ở góc phải trang Cần gọi. Gõ "man" hay "Mận" đều ra bà Mận. |

Đọc lại các con số trên màn hình trước khi quay. Lời nói phải khớp với số đang hiện.

## Khi có sự cố

| Sự cố | Cách xử lý |
|---|---|
| Mất mạng | Tắt hệ thống, chạy lại bằng `.\chay.ps1 -TrenMay`. Nếu chưa tải mô hình: Chrome không nghe được giọng nói. Màn hình báo và chuyển sang ô gõ chữ, gõ đúng các câu ở trên. Các trang khác vẫn chạy. |
| Micro bị chặn | Bấm biểu tượng cạnh thanh địa chỉ, cho phép micro, rồi bấm nút micro. Hoặc gõ chữ. |
| Máy không đọc tiếng Việt | Chạy bằng `.\chay.ps1 -TrenMay`. Hoặc chữ vẫn hiện, người dẫn đọc thay. |
| Chrome nghe sai | Bấm nút micro để tắt, rồi gõ câu tiếp theo. |
| Lỡ tải lại trang | Bấm **Nghe tiếp**, cuộc gọi vẫn còn. |
| Gõ chữ nên không có thanh nghe lại | Đúng thiết kế: gõ chữ thì không có tiếng. Dùng đoạn video đã quay sẵn. |
| Chuông ca Đỏ không kêu | Bấm vào chỗ bất kỳ trên trang Cần gọi. Chuông không kêu ở trang Cuộc gọi, để không lẫn vào micro. |
| Muốn làm lại | **Đặt lại demo**, và **Tua lại từ đầu** ở trang Lịch 90 ngày. |

Nên quay sẵn một video chạy trọn để dự phòng khi trình bày trực tiếp.
