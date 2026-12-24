# Kết quả kiểm thử với bệnh nhân ảo

Chạy ngày 24 và 25/12/2026, chỉ dùng chữ, chưa có âm thanh. Mọi người bệnh đều là giả lập, hồ sơ do đội tự viết, chưa có bác sĩ xem.

## Bộ thi `thi_3`, mỗi cấu hình chạy đúng một lần, ngày 25/12/2026

| Chỉ số | Mục tiêu | Chỉ từ khóa | Từ khóa và gemma3:4b, có hỏi lại |
|---|---|---|---|
| Ca Đỏ không được xếp Đỏ, trong 50 ca khẩn cấp | 0 | **21, chưa đạt** | **21, chưa đạt** |
| Xếp đúng mức | từ 90% | **78,0%, chưa đạt** | **77,5%, chưa đạt** |
| F1 bóc thuốc và triệu chứng | từ 0,85 | **0,471, chưa đạt** | **0,465, chưa đạt** |
| Báo Đỏ nhầm trong 150 ca còn lại | không đặt | 1 | 1 |
| Báo Nghi Đỏ nhầm trong 150 ca còn lại | không đặt | 0 | 1 |
| WER | tối đa 15% | Chưa đo | Chưa đo |

50 ca Đỏ được máy xếp vào đâu:

| | Đỏ | Nghi Đỏ | Vàng | Xanh |
|---|---|---|---|---|
| Chỉ từ khóa | 29 | 0 | 20 | **1** |
| Từ khóa và gemma3:4b, có hỏi lại | 29 | 2 | 19 | 0 |

**Không cấu hình nào đạt mục tiêu nào.** Nghi Đỏ không được tính là xếp đúng Đỏ.

- Luật, từ khóa và lời nhắc được chốt ở commit `c64bd1a` trước khi chạy.
- **Thêm mô hình không làm tăng số ca ra Đỏ.** Trong 21 ca Đỏ không ra Đỏ của cấu hình kết hợp, 12 ca mô hình cũng không nghi gì. 9 ca mô hình có nghi và AI đã hỏi lại: 7 người nói không có nên ra Vàng, 2 người trả lời không rõ nên ra Nghi Đỏ.
- 7 ca đó là cái giá của việc hỏi lại: theo luật cũ "một bên báo Đỏ là Đỏ" thì chúng ra Đỏ. Đổi lại, số ca báo Đỏ nhầm là 1 trên 150. Ở `thi_2`, luật cũ báo nhầm 31 trên 150, nhưng hai bộ đề khác nhau nên không so trực tiếp được. Chọn bên nào cần bác sĩ quyết định.
- F1 rất thấp chủ yếu do một lỗi: 151 người có mục "hết thuốc" bị bóc thừa, vì máy hiểu câu "uống đủ hết đó cháu" là hết thuốc. Lỗi này **đã sửa sau khi thi**. Bảng trên là điểm trước khi sửa và **không chấm lại**, vì đề đã lộ. Bộ thi viết câu này lặp lại ở nhiều người nên một lỗi bị nhân lên nhiều lần.
- Từ khóa và lời nhắc không chỉnh thêm theo các ca Đỏ sót của bộ này. Muốn biết bản đã sửa tốt tới đâu phải có đề mới, nên do người ngoài đội viết.

File `backend/app/sim/bank_exam_3.py` viết trước khi thêm câu hỏi lại, câu nói không trùng các bộ trước. SHA-256 tính trên xuống dòng kiểu LF:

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

## Thời gian một lượt khi nghe, hiểu, đọc đều chạy trên máy

Đo trên RTX 3060 6 GB với 20 câu, whisper large-v3-turbo, gemma3:4b và Piper cùng chạy:

| Phần | Trung vị | Chậm nhất |
|---|---|---|
| Nghe ra chữ | 0,35 giây | 0,40 giây |
| Hiểu lời kể | 0,97 giây | 1,74 giây |
| Viết câu trả lời | 0,37 giây | 0,47 giây |
| Đọc thành tiếng | 0,13 giây | 0,19 giây |

Đo trọn vòng trên Chrome, từ lúc người bệnh nói xong tới lúc AI bắt đầu nói. Đã gồm 1,3 giây im lặng để chắc là người bệnh nói xong:

| Cấu hình | Số lượt | Kết quả | Mục tiêu dưới 3 giây |
|---|---|---|---|
| Nghe, đọc trên máy, hiểu bằng từ khóa | 16 | trung vị 1,56 giây, chậm nhất 1,65 giây | Đạt |
| Thêm gemma3:4b | 3 | 3,7 tới 5,0 giây | **Chưa đạt** |

Tiếng dùng để đo là do máy đọc, nên chỉ kiểm tra được phần mềm và thời gian. **WER vẫn là "Chưa đo"** cho tới khi người thật đọc 20 câu ở trang Kiểm thử, mục Đo nghe.

## Thời gian trả lời của gemma3:4b, bản trước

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

Chỉ từ khóa, bản mới nhất: sót 0/30 ca Đỏ, đúng mức 100%, F1 0,992. Luật được chỉnh theo chính bộ này nên **số này không nói lên chất lượng**. Chênh lệch lớn với `thi_3` cho thấy luật khớp quá sát bộ luyện tập.

Từ khóa và gemma3:4b, có hỏi lại: sót 0/30, đúng mức 98,3%, F1 0,966, báo Đỏ nhầm 0/90. Trước khi có hỏi lại: đúng mức 79,2%, F1 0,867, báo Đỏ nhầm 25/90. Đã thử một lời nhắc chi tiết hơn nhưng F1 tụt còn 0,698, nên giữ lời nhắc cũ.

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

Trong thư mục `backend`: `.venv\Scripts\python -m app.sim.run thi_3`. Luật đã sửa thêm sau khi thi, nên chạy lại sẽ ra số khác bảng trên và số đó không dùng để báo cáo. Cột Gemma cần cấu hình như trong `.env.example`.
