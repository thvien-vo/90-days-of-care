# Kết quả kiểm thử với bệnh nhân ảo

Chạy ngày 24/12/2026, chỉ dùng chữ, chưa có âm thanh. Mọi người bệnh đều là giả lập, hồ sơ do đội tự viết, chưa có bác sĩ xem.

## Bộ thi `thi_3`: đã khóa, chưa chạy

Viết trước khi thêm câu hỏi lại dấu hiệu khẩn. 200 người, 4 nhóm, mỗi nhóm 50, câu nói không trùng các bộ trước. Hồ sơ có sẵn câu trả lời khi AI hỏi lại, gồm cả người ậm ờ, im lặng, cúp máy và người bệnh nặng mà chối.

File `backend/app/sim/bank_exam_3.py`, SHA-256 tính trên xuống dòng kiểu LF:

```
cbd247cd0d29ce6eb1c9357314bee5ea37a2db7e141bd52942d1d022905edb36
```

## Bộ thi `thi_2`, mỗi cấu hình chạy đúng một lần

| Chỉ số | Mục tiêu | Chỉ từ khóa | Từ khóa và gemma3:4b |
|---|---|---|---|
| Ca Đỏ bị bỏ sót trong 50 ca khẩn cấp | 0 | **4, chưa đạt** | 0, đạt |
| Xếp đúng mức | từ 90% | 92,0%, đạt | **77,5%, chưa đạt** |
| F1 bóc thuốc và triệu chứng | từ 0,85 | 0,910, đạt | **0,832, chưa đạt** |
| Báo Đỏ nhầm trong 150 ca còn lại | không đặt | 1 | **31** |
| WER | tối đa 15% | Chưa đo | Chưa đo |

**Chưa cấu hình nào đạt đủ ba mục tiêu đã đo.**

- Luật, từ khóa và lời nhắc được chốt ở commit `6915ba2` trước khi chạy, sau đó không sửa.
- Gemma không sót ca Đỏ nào, nhưng báo Đỏ nhầm cứ 5 ca thì có 1. Một phần lý do không sót là nó báo Đỏ quá tay, nên chưa thể coi là hiểu tốt hơn.
- **Khi chỉ dùng từ khóa, trong 4 ca Đỏ bị sót, 2 ca ra Vàng và 2 ca ra Xanh.** Ca ra Xanh là loại nguy hiểm nhất vì không ai được báo.
- Cấu hình chỉ từ khóa không có mô hình AI, nên điểm này không phải chất lượng AI.

## Thời gian trả lời của gemma3:4b

Đo trên một máy có RTX 3060 6 GB, gọi lần lượt 49 lượt nói của bộ luyện tập, tính trọn từ lúc nhận chữ tới lúc có câu tiếp theo: trung vị 1,5 giây, 95% dưới 2,0 giây, chậm nhất 2,1 giây. Dưới mức 4 giây, đủ nhanh để gọi trực tiếp. Chưa tính thời gian nghe và đọc thành tiếng.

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

Từ khóa và gemma3:4b: sót 0/30, đúng mức 79,2%, F1 0,867, báo Đỏ nhầm 25/90. Đã thử một lời nhắc chi tiết hơn nhưng F1 tụt còn 0,698, nên giữ lời nhắc cũ.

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

Trong thư mục `backend`: `.venv\Scripts\python -m app.sim.run thi_2`. Cùng luật thì ra đúng các số của cột chỉ từ khóa. Cột Gemma cần cấu hình như trong `.env.example`.
