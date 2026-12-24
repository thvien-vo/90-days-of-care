# 90 Days of Care

Người bạn AI gọi điện cho người bệnh mạn tính giữa hai lần khám: nhắc uống thuốc, trò chuyện, hỏi thăm sức khỏe và phát hiện sớm thuốc có vấn đề.

Bản MVP dự thi VNPT AI Hackathon 2026, Track 1 The Dreamer, đội iamVIEN.

> **Dữ liệu trong repo là dữ liệu giả lập. Quy tắc y tế là bản nháp để demo, chưa được bác sĩ duyệt. Không dùng cho người bệnh thật.**

## Có gì trong bản này

| Trang | Làm được |
|---|---|
| Cuộc gọi | Đóng vai điện thoại của người bệnh. Giả lập cuộc gọi trên web. AI xin phép ghi âm, hỏi thuốc, nhắc chuyện cũ, hỏi rõ triệu chứng. Nói bằng micro hoặc gõ chữ. Người bệnh cũng tự gọi được bằng nút Gọi cho cháu, và nếu đồng ý thì AI soạn sẵn tin cho người nhà, chỉ hiện trên màn hình. |
| Cần gọi | Trang đầu tiên, dành cho điều dưỡng. Bảng tin ai cần gọi trước theo Đỏ, Vàng, Xanh. Nghe đúng đoạn người bệnh kể. Ghi đã gọi, ghi chú, đổi mức, tìm người bệnh. Có ca Đỏ thì hiện biểu ngữ và đổ chuông tới khi bấm "Tôi đã nhận". |
| Hồ sơ | Bấm tên người bệnh để mở: lịch 90 ngày, các cuộc gọi, điều AI nhớ (xóa được) và nhật ký chăm sóc. |
| Đơn thuốc | Đưa ảnh đơn vào, kiểm tra và sửa từng dòng, xác nhận người bệnh đồng ý rồi mới tạo 24 cuộc gọi. **Phần đọc ảnh là giả lập, luôn ra cùng một đơn mẫu.** |
| Lịch 90 ngày | Tua lịch của bà Hoa bằng đồng hồ giả: bận thì hẹn lại, lỡ 3 cuộc thì báo điều dưỡng. |
| Tín hiệu thuốc | So một thuốc với các thuốc còn lại bằng PRR và khi bình phương trên 1.040 người giả lập. |
| Kiểm thử | Điểm khi chạy bệnh nhân ảo, theo từng bộ và từng cấu hình, kèm các ca sai để đọc lại. |

Mức Đỏ, Vàng, Xanh do bộ luật trong `backend/app/triage` quyết định. AI không chẩn đoán, không khuyên đổi hay ngưng thuốc.

## Chưa có trong bản này

- Chưa gọi qua số điện thoại thật.
- Chưa nối VNPT AI. Đội chưa có tài liệu và khóa API, nên chọn `vnpt` sẽ báo lỗi.
- Phần hiểu lời kể mặc định là bản giả lập bằng từ khóa. Trên bộ thi mới 200 người, bản này **còn sót 4/50 ca Đỏ**, chưa đạt mục tiêu 0. Thêm mô hình gemma3:4b thì không sót nhưng báo Đỏ nhầm 31/150 ca. Xem [kết quả kiểm thử](docs/ket-qua-kiem-thu.md).
- Chưa đo tỉ lệ nghe sai chữ (WER).
- Cảnh báo Đỏ chỉ hiện và đổ chuông trên trang Cần gọi hoặc Hồ sơ đang mở, chưa nhắn tin hay gọi cho ai. Tin cho người nhà cũng chưa gửi thật.
- Lịch gọi được lưu và cập nhật, nhưng chưa tự bấm gọi theo giờ. Khi demo, người dùng tự bấm Nghe.
- Chưa có đăng nhập. Chỉ chạy trên máy cá nhân.

## Cài đặt

Cần Python 3.12, Node 22.12 trở lên và Chrome. Chạy trong PowerShell, từ thư mục gốc của repo:

```powershell
py -3.12 -m venv backend\.venv
backend\.venv\Scripts\python -m pip install -r backend\requirements.txt
cd frontend
npm ci
npm run build
cd ..
Copy-Item .env.example .env
```

## Chạy

```powershell
cd backend
.venv\Scripts\python -m uvicorn app.main:app
```

Mở http://127.0.0.1:8000 bằng Chrome. Lần đầu chạy, dữ liệu giả lập được tạo sẵn. **Đặt lại demo** nằm trong bảng mở ra khi bấm tên người trực, đưa dữ liệu về ban đầu.

`.env.example` chọn sẵn nghe và nói bằng Chrome. Tính năng nghe của Chrome gửi tiếng nói tới máy chủ của Google nên cần mạng. Không có mạng thì gõ chữ, mọi phần còn lại vẫn chạy. Máy cần có giọng đọc tiếng Việt, nếu không thì màn hình chỉ hiện chữ.

## Chạy thử thêm

Trong thư mục `backend`:

```powershell
.venv\Scripts\python -m app.agent.cli          # gõ vai bà Hoa trong terminal
.venv\Scripts\python -m app.agent.cli --mau    # chạy câu chuyện demo có sẵn
.venv\Scripts\python -m app.sim.run luyen_tap  # 120 bệnh nhân ảo để chỉnh
.venv\Scripts\python -m app.sim.run thi        # bộ thi cũ, 200 người
.venv\Scripts\python -m app.sim.run thi_2      # bộ thi mới, 200 người
```

Trang Kiểm thử hiện "Chưa đo" cho tới khi chạy ba lệnh cuối.

## Test

```powershell
cd backend
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
cd ..\frontend
npm test
```

## Đổi dịch vụ AI

Sửa trong `.env`: `STT_PROVIDER`, `TTS_PROVIDER`, `LLM_PROVIDER`, `OCR_PROVIDER`. Đặt `mock` thì không cần mạng và không cần khóa. `LLM_PROVIDER=openai` dùng được với dịch vụ có API tương thích OpenAI. Đã chạy thử với `gemma3:4b` trên Ollama, cấu hình mẫu nằm trong `.env.example`. Đọc đơn thuốc (OCR) mới có bản giả lập.

Dữ liệu tạo bằng phiên bản cũ của phần mềm được tự cất sang tệp `app-cu-*.db` trong `backend/data`, không bị xóa.

## Tài liệu

- [Kịch bản demo](docs/kich-ban-demo.md)
- [Kết quả kiểm thử](docs/ket-qua-kiem-thu.md)
- [Kiến trúc](docs/kien-truc.md)
- [Hỏi đáp với giám khảo](docs/hoi-dap-giam-khao.md)
- [Phiếu bác sĩ duyệt luật](docs/phieu-bac-si.md)
- [Câu cần hỏi VNPT AI](docs/vnpt/CAN-HOI.md)
- [Giấy phép thư viện](docs/giay-phep.md)
- [Luật xếp mức, chưa được bác sĩ duyệt](backend/app/triage/luat_xep_muc.json)
