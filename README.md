# 90 Days of Care

Người bạn AI gọi điện cho người bệnh mạn tính giữa hai lần khám: nhắc uống thuốc, trò chuyện, hỏi thăm sức khỏe và phát hiện sớm thuốc có vấn đề.

Bản MVP dự thi VNPT AI Hackathon 2026, Track 1 The Dreamer, đội iamVIEN.

> Dữ liệu trong repo là dữ liệu giả lập. Quy tắc y tế là bản nháp để demo, chưa được bác sĩ duyệt.

## Cài đặt

Cần Python 3.12. Chạy trong PowerShell, từ thư mục gốc của repo:

```powershell
py -3.12 -m venv backend\.venv
backend\.venv\Scripts\python -m pip install -r backend\requirements-dev.txt
```

## Chạy test

```powershell
cd backend
.venv\Scripts\python -m pytest
```

Mặc định mọi dịch vụ AI chạy bằng bản giả lập, không cần mạng và không cần khóa. Muốn đổi thì chép `.env.example` thành `.env` rồi điền.
