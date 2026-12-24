# Kết quả kiểm thử với bệnh nhân ảo

Chạy ngày 24/12/2026, chỉ dùng chữ, chưa có âm thanh. Mọi người bệnh đều là giả lập, hồ sơ do đội tự viết, chưa có bác sĩ xem.

## Bộ thi mới `thi_2`, mỗi cấu hình chạy đúng một lần

| Chỉ số | Mục tiêu | Chỉ từ khóa |
|---|---|---|
| Ca Đỏ bị bỏ sót trong 50 ca khẩn cấp | 0 | **4, chưa đạt** |
| Xếp đúng mức | từ 90% | 92,0%, đạt |
| F1 bóc thuốc và triệu chứng | từ 0,85 | 0,910, đạt |
| Báo Đỏ nhầm trong 150 ca còn lại | không đặt | 1 |
| WER | tối đa 15% | Chưa đo |

- Luật, từ khóa và lời nhắc được chốt ở commit `6915ba2` trước khi chạy, sau đó không sửa.
- **Trong 4 ca Đỏ bị sót, 2 ca ra Vàng và 2 ca ra Xanh.** Ca ra Xanh là loại nguy hiểm nhất vì không ai được báo.
- Cấu hình chỉ từ khóa không có mô hình AI, nên điểm này không phải chất lượng AI.

## Cách làm để số không bị đẹp giả

1. Bộ thi mới viết trước khi chỉnh thêm luật, rồi khóa bằng mã băm. Có một test so mã này, sửa file là test hỏng.
2. Từ khóa chỉ chỉnh theo bộ luyện tập 120 người và kiến thức chung, không mở ca sai của hai bộ thi.
3. Giới hạn còn lại: người viết đề cũng là người viết luật, nên đề không hoàn toàn khách quan. Cần bác sĩ hoặc người ngoài đội viết thêm đề.

File `backend/app/sim/bank_exam_2.py`, SHA-256 tính trên xuống dòng kiểu LF:

```
fb817135b1cd41fd996bdb87a8cee6354782de524e2602a432c42e1c0ad81f09
```

200 người, 4 nhóm, mỗi nhóm 50, mỗi người một ca viết riêng, không câu nào trùng bộ luyện tập hay bộ thi cũ.

## Bộ luyện tập 120 người

Chỉ từ khóa: sót 0/30 ca Đỏ, đúng mức 100%, F1 0,983. Luật được chỉnh theo chính bộ này nên **số này không nói lên chất lượng**.

## Bộ thi cũ `thi`

Đã lộ sau nhiều lần chạy, giữ lại để theo dõi. Ghép từ 61 mẫu ca nên không phải 200 lời kể khác nhau hoàn toàn.

| Chỉ số | Lần 1 | Lần 2 | Lần 3, sau khi mở bộ luyện tập |
|---|---|---|---|
| Ca Đỏ bị bỏ sót trong 50 | 21 | 12 | **4, chưa đạt**, đều ra Vàng |
| Xếp đúng mức | 83,0% | 89,5% | 95,5% |
| F1 | 0,733 | 0,854 | 0,902 |
| Báo Đỏ nhầm trong 150 | 0 | 0 | 0 |

Giữa lần 1 và lần 2 chỉ sửa một lỗi kịch bản: người bệnh hỏi "Alo ai đó?" thì AI lặp mãi câu chào.

## Chạy lại

Trong thư mục `backend`: `.venv\Scripts\python -m app.sim.run thi_2`. Cùng luật thì ra đúng các số trên.
