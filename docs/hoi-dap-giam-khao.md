# 15 câu giám khảo dễ hỏi

Chỉ trả lời điều bản MVP này làm được. Số lấy từ [kết quả kiểm thử](ket-qua-kiem-thu.md), xem lại trước khi nói.

**1. AI này có chẩn đoán bệnh không?**
Không. AI chỉ hỏi, ghi lại và chuyển cho điều dưỡng. Người bệnh hỏi có nên ngưng thuốc thì AI trả lời việc này cần bác sĩ quyết định, rồi báo điều dưỡng gọi lại.

**2. Ai quyết định mức Đỏ, Vàng, Xanh?**
Bộ luật viết bằng code, đọc được từng dòng. Mô hình ngôn ngữ chỉ giúp hiểu lời kể. Máy chỉ được nâng mức, muốn hạ phải là nhân viên y tế và phải ghi lý do.

**3. Luật y tế này bác sĩ nào duyệt?**
Chưa ai duyệt. Màn hình và file luật đều ghi rõ điều đó. Đội đã soạn sẵn phiếu duyệt từng dòng và cần bác sĩ xem trước khi thử với người thật.

**4. Bỏ sót ca nguy hiểm thì sao?**
Có bỏ sót, và chưa đạt mục tiêu. Trên bộ thi mới, 21 trên 50 ca khẩn cấp không được xếp Đỏ. Với bản chỉ dùng từ khóa, 20 ca trong đó ra Vàng, 1 ca ra Xanh. Thêm mô hình gemma3:4b thì vẫn 21 ca: 19 ra Vàng, 2 ra Nghi Đỏ, không ca nào ra Xanh. Vàng thì vẫn có điều dưỡng gọi, nhưng không gọi ngay. Vì vậy AI không thay người trực. Câu nào nhắc tới cơ thể mà máy không hiểu thì lên Vàng để điều dưỡng gọi, không cho Xanh.

**5. Mô hình ngôn ngữ bịa thì sao?**
Mỗi thông tin phải kèm câu gốc của người bệnh, không khớp thì bỏ. Trả sai định dạng hai lần thì chuyển người thật. Riêng dấu hiệu khẩn mà chỉ mô hình nghe ra thì AI hỏi lại người bệnh một câu. Trả lời không rõ thì lên Nghi Đỏ để người trực gọi kiểm tra ngay.

**6. Đã dùng VNPT AI chưa?**
Chưa, vì đội chưa có tài liệu và khóa. Chỗ gắn SmartVoice, SmartBot, SmartReader đã tách riêng, có bộ test chung chờ sẵn. Phần nghe nói dùng Chrome, hoặc faster-whisper và Piper chạy ngay trên máy. Đọc đơn thuốc đang là giả lập.

**7. Vậy AI trong bản demo là gì?**
Mặc định, phần hiểu lời kể chạy bằng từ khóa, chưa phải mô hình ngôn ngữ. Đội đã thử thêm mô hình nhỏ chạy trên máy (gemma3:4b), mỗi lượt chậm hơn khoảng 2 đến 3 giây. Trên bộ thi mới nó không bắt thêm được ca Đỏ nào và xếp đúng mức 77,5%, chỉ từ khóa là 78,0%. Vì vậy chưa bật mặc định.

**8. Có gọi được qua điện thoại thật không?**
Chưa. Cuộc gọi đang giả lập trên trang web. Lịch gọi tính thật, nhưng khi demo người dùng tự bấm nghe.

**9. Bà cụ nói giọng địa phương, nói lan man có hiểu không?**
Có thử bằng chữ: 50 người lan man và 50 người giọng ba miền trong mỗi bộ thi. Kết quả bằng chữ trên bộ thi mới: đúng mức 36 trên 50 người lan man, 43 trên 50 người giọng ba miền, tính theo bản chỉ từ khóa. Chưa đo trên tiếng nói thật, nên tỉ lệ nghe sai chữ ghi là "Chưa đo".

**10. Bệnh nhân ảo tự viết thì có khách quan không?**
Có giới hạn. Đáp án được viết trước, bộ thi mới được khóa bằng mã băm và chỉ chạy một lần mỗi cấu hình. Nhưng đề do chính đội viết, chưa có bác sĩ xem, nên không thay được thử nghiệm với người thật.

**11. Dữ liệu người bệnh được bảo vệ thế nào?**
Bản này chỉ có dữ liệu giả lập, chạy trên một máy. AI xin phép trước khi ghi âm, từ chối thì vẫn gọi nhưng không lưu tiếng, đổi ý thì xóa. Khi dùng tính năng nghe của Chrome, tiếng nói đi qua máy chủ Google, màn hình có ghi. Bật nghe trên máy thì tiếng không rời khỏi máy. Chưa có đăng nhập, nên chưa dùng được ở bệnh viện.

**12. Radar chứng minh được thuốc gây tác dụng phụ không?**
Không. Radar chỉ cho thấy một triệu chứng gặp ở người dùng thuốc này nhiều hơn thuốc khác. Dược sĩ kiểm tra trước. Số trên màn hình tính từ 1.040 người giả lập.

**13. Sao không để điều dưỡng gọi luôn?**
Mỗi người có 24 cuộc, tổng 78 phút trong 90 ngày. AI gọi thay phần đó, điều dưỡng chỉ gọi những người lên danh sách. Đội chưa đo tiết kiệm được bao nhiêu thời gian trong thực tế.

**14. Ca Đỏ lúc nửa đêm thì ai nhận?**
AI chỉ gọi từ 7 giờ tới trước 21 giờ. Có ca Đỏ thì trang Cần gọi hiện biểu ngữ và đổ chuông tới khi có người bấm "Tôi đã nhận". Chưa có nhắn tin hay gọi tự động cho người trực, nên phải có người mở trang đó.

**15. Bước tiếp theo là gì?**
Nối VNPT AI khi có khóa, đo nghe sai chữ trên giọng thật, nhờ bác sĩ duyệt luật, rồi mới tính tới thử nghiệm nhỏ có bệnh viện giám sát.
