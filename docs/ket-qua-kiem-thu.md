# Kết quả bộ thi 200 bệnh nhân ảo

Chạy ngày 24/12/2026 bằng mô hình giả lập `mock-tu-khoa`, chỉ dùng chữ. **Điểm này để kiểm tra phần mềm, không phải chất lượng AI.**

| Chỉ số | Mục tiêu | Lần 1 | Lần 2 |
|---|---|---|---|
| Ca Đỏ bị bỏ sót trong 50 ca khẩn cấp | 0 | 21 | **12, chưa đạt** |
| Xếp đúng mức | từ 90% | 83,0% | **89,5%, chưa đạt** |
| F1 bóc thuốc và triệu chứng | từ 0,85 | 0,733 | 0,854, đạt |
| Báo Đỏ nhầm trong 150 ca còn lại | không đặt | 0 | 0 |
| WER | tối đa 15% | Chưa đo | Chưa đo |

- Giữa hai lần chỉ sửa một lỗi kịch bản: người bệnh hỏi "Alo ai đó?" thì AI lặp mãi câu chào. Lỗi này lộ ra nhờ bộ thi, nên lần 2 không còn là lần thi hoàn toàn mới. Từ khóa và đáp án không đổi.
- 12 ca Đỏ còn sót là các cách nói mà bộ từ khóa không có. Mức các ca này ra Vàng, không ca nào ra Xanh.
- 200 người được ghép từ 61 mẫu ca, nên không phải 200 lời kể khác nhau hoàn toàn. Hồ sơ do đội tự viết, chưa có bác sĩ xem.
- Không thêm từ khóa theo bộ thi. Muốn cải thiện thì bổ sung bộ luyện tập, nhờ bác sĩ góp từ, và dùng mô hình ngôn ngữ thật chạy song song.

Chạy lại, trong thư mục `backend`: `.venv\Scripts\python -m app.sim.run thi`
