# Câu cần hỏi VNPT AI

Đội chưa có tài liệu và khóa API. File này chỉ ghi câu hỏi, không đoán câu trả lời. Tìm được thì ghi câu trả lời kèm tên tài liệu hoặc người trả lời.

## Hỏi trước tiên, vì quyết định cách làm

1. SmartVoice nhận giọng nói theo luồng (vừa nói vừa ra chữ) hay phải gửi cả đoạn ghi âm?
2. SmartBot có cho gửi lời nhắc riêng và nhận về JSON đúng schema của mình không? Hay chỉ dùng kịch bản dựng sẵn?
3. Khóa dùng thử có giới hạn bao nhiêu lượt gọi, bao nhiêu phút âm thanh, dùng tới ngày nào?
4. Gọi API từ máy cá nhân được không, hay phải đăng ký địa chỉ IP?

## Xác thực

5. Xác thực bằng gì: khóa cố định, hay mã tạm phải xin lại? Mã tạm sống bao lâu?
6. Ba dịch vụ dùng chung một khóa hay mỗi dịch vụ một khóa?
7. Có môi trường thử riêng với môi trường thật không?

## SmartVoice, phần nghe

8. Nhận định dạng nào? Bản này đang ghi WAV PCM 16 bit, 16 kHz, một kênh.
9. Một lần gửi dài tối đa bao nhiêu giây, bao nhiêu MB?
10. Có trả về mốc thời gian từng từ và độ chắc chắn không?
11. Hỗ trợ giọng Bắc, Trung, Nam thế nào? Có số đo WER cho người cao tuổi không?
12. Có cho thêm danh sách từ riêng như tên thuốc, tên triệu chứng không?
13. Im lặng hoặc không nghe được thì trả về gì?

## SmartVoice, phần nói

14. Có những giọng đọc nào, thuộc miền nào? Có chỉnh được tốc độ cho người lớn tuổi không?
15. Trả về tệp âm thanh hay đường dẫn? Định dạng gì?
16. Một câu dài tối đa bao nhiêu chữ? Có phát dần trong lúc đang tạo không?

## SmartBot

17. Tên mô hình là gì, độ dài tối đa của lời nhắc và câu trả lời?
18. Có đặt được mức ngẫu nhiên bằng 0 để chạy lại ra cùng kết quả không?
19. API có tương thích kiểu OpenAI không? Nếu có, đội dùng lại được phần nối đã viết.
20. Gặp nội dung về tự hại, dịch vụ có tự chặn hay đổi câu trả lời không? Điều này ảnh hưởng tới ca Đỏ.

## SmartReader

21. Có mẫu đọc đơn thuốc sẵn không, hay phải tự tách dòng từ chữ thô?
22. Nhận PNG, JPEG, WebP, PDF? Kích thước tối đa?
23. Có đọc được chữ viết tay và trả về độ chắc chắn từng ô không?

## Tốc độ, lỗi và dữ liệu

24. Thời gian trả lời thường gặp là bao nhiêu? Đội cần dưới 4 giây mỗi lượt để gọi trực tiếp.
25. Gọi được mấy yêu cầu cùng lúc? Vượt mức thì nhận mã lỗi nào?
26. Danh sách mã lỗi, và lỗi nào nên thử lại?
27. Âm thanh, ảnh và chữ gửi lên được lưu ở đâu, bao lâu? Có dùng để huấn luyện không? Tắt được không?

## Khi đã có câu trả lời

1. Điền khóa vào `.env`, không gửi khóa qua tin nhắn hay đưa vào repo.
2. Viết phần nối trong `backend/app/adapters/vnpt.py`.
3. Chạy bộ test chung `backend/tests/test_adapter_contract.py` với dịch vụ thật, cách chạy ghi ở đầu file.
4. Đo WER và thời gian trả lời, rồi mới cập nhật số trên slide.
