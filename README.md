# 90 Days of Care

Người bạn AI gọi điện cho người bệnh mạn tính giữa hai lần khám: nhắc uống thuốc, trò chuyện, hỏi thăm sức khỏe và phát hiện sớm thuốc có vấn đề.

Bản MVP dự thi VNPT AI Hackathon 2026, Track 1 The Dreamer, đội iamVIEN.

> **Dữ liệu trong repo là dữ liệu giả lập. Quy tắc y tế là bản nháp để demo, chưa được bác sĩ duyệt. Không dùng cho người bệnh thật.**

## Có gì trong bản này

| Trang | Làm được |
|---|---|
| Gọi điện | Giả lập cuộc gọi trên web. AI xin phép ghi âm, hỏi thuốc, nhắc chuyện cũ, hỏi rõ triệu chứng. Nói bằng micro hoặc gõ chữ. |
| Điều dưỡng | Danh sách ai cần gọi trước theo Đỏ, Vàng, Xanh. Nghe đúng đoạn người bệnh kể. Ghi chú, đổi mức, xem lịch 90 ngày, xóa trí nhớ. |
| Radar | So một thuốc với các thuốc còn lại bằng PRR và khi bình phương trên 1.040 người giả lập. |
| Kiểm thử | Điểm khi chạy 200 bệnh nhân ảo, kèm các ca sai để đọc lại. |

Mức Đỏ, Vàng, Xanh do bộ luật trong `backend/app/triage` quyết định. AI không chẩn đoán, không khuyên đổi hay ngưng thuốc.

## Chưa có trong bản này

- Chưa gọi qua số điện thoại thật.
- Chưa nối VNPT AI. Đội chưa có tài liệu và khóa API, nên chọn `vnpt` sẽ báo lỗi.
- Phần hiểu lời kể mặc định là bản giả lập bằng từ khóa. Trên bộ thi 200 người, bản này **còn sót 12/50 ca Đỏ**, chưa đạt mục tiêu 0. Xem [kết quả kiểm thử](docs/ket-qua-kiem-thu.md).
- Chưa đo tỉ lệ nghe sai chữ (WER).
- Cảnh báo Đỏ chỉ hiện trên bảng điều dưỡng, chưa nhắn tin hay gọi cho ai.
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

Mở http://127.0.0.1:8000 bằng Chrome. Lần đầu chạy, dữ liệu giả lập được tạo sẵn. Nút **Đặt lại demo** ở cuối trang đưa dữ liệu về ban đầu.

`.env.example` chọn sẵn nghe và nói bằng Chrome. Tính năng nghe của Chrome gửi tiếng nói tới máy chủ của Google nên cần mạng. Không có mạng thì gõ chữ, mọi phần còn lại vẫn chạy. Máy cần có giọng đọc tiếng Việt, nếu không thì màn hình chỉ hiện chữ.

## Chạy thử thêm

Trong thư mục `backend`:

```powershell
.venv\Scripts\python -m app.agent.cli          # gõ vai bà Hoa trong terminal
.venv\Scripts\python -m app.agent.cli --mau    # chạy câu chuyện demo có sẵn
.venv\Scripts\python -m app.sim.run luyen_tap  # 40 bệnh nhân ảo để chỉnh
.venv\Scripts\python -m app.sim.run thi        # 200 bệnh nhân ảo để chấm
```

Trang Kiểm thử hiện "Chưa đo" cho tới khi chạy hai lệnh cuối.

## Test

```powershell
cd backend
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
cd ..\frontend
npm test
```

## Đổi dịch vụ AI

Sửa trong `.env`: `STT_PROVIDER`, `TTS_PROVIDER`, `LLM_PROVIDER`, `OCR_PROVIDER`. Đặt `mock` thì không cần mạng và không cần khóa. `LLM_PROVIDER=openai` dùng được với dịch vụ có API tương thích OpenAI, phần này mới kiểm tra bằng máy chủ giả. Đọc đơn thuốc (OCR) mới có interface và bản giả lập, chưa có màn hình.

## Tài liệu

- [Kịch bản demo](docs/kich-ban-demo.md)
- [Kết quả kiểm thử](docs/ket-qua-kiem-thu.md)
- [Giấy phép thư viện](docs/giay-phep.md)
- [Luật xếp mức, chưa được bác sĩ duyệt](backend/app/triage/luat_xep_muc.json)
