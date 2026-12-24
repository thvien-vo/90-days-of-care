# Thư viện và giấy phép

Kiểm tra trên PyPI, npm và GitHub ngày 24/12/2026.

## Đang dùng

| Gói | Phiên bản | Giấy phép | Bản phát hành gần nhất | Dùng để |
|---|---|---|---|---|
| fastapi | 0.168.4 | MIT | 21/12/2026 | API |
| uvicorn | 0.58.0 | BSD-3-Clause | 16/12/2026 | Chạy máy chủ |
| pydantic | 2.14.4 | MIT | 19/11/2026 | Kiểm tra schema |
| httpx | 0.29.0 | BSD-3-Clause | 26/11/2026 | Gọi dịch vụ AI, test API |
| pytest | 9.2.0 | MIT | 27/10/2026 | Test |
| vigipy | 3.5.1 | MIT | 21/10/2026 | Đối chiếu PRR của Radar, chỉ dùng trong test |
| scipy | 1.18.1 | BSD | 21/08/2026 | Đối chiếu khi bình phương, chỉ dùng trong test |
| react, react-dom | 19.3.1 | MIT | 22/12/2026 | Giao diện |
| vite | 8.4.6 | MIT | 24/12/2026 | Build giao diện |
| @vitejs/plugin-react | 6.4.0 | MIT | 22/12/2026 | Build giao diện |
| typescript | 7.1.2 | Apache-2.0 | 17/12/2026 | Kiểm tra kiểu |
| vitest | 5.1.2 | MIT | 16/12/2026 | Test giao diện |
| @fontsource/be-vietnam-pro | 5.3.1 | OFL-1.1 | 06/12/2026 | Phông chữ, không cần mạng |

Với các gói npm, cột ngày là lần cập nhật gần nhất trên npm.

## Mô hình đã dùng để thử, không nằm trong repo

| Mô hình | Điều khoản | Dùng để |
|---|---|---|
| gemma3:4b, chạy bằng Ollama trên máy | Gemma Terms of Use của Google, không phải giấy phép mã nguồn mở. Có danh sách mục đích bị cấm. | Thử phần hiểu lời kể mà không gửi dữ liệu ra ngoài. Cần đọc kỹ điều khoản nếu dùng ngoài phạm vi thử. |

## Đã xem nhưng không đưa vào bản MVP

| Gói | Giấy phép | Kết quả |
|---|---|---|
| pipecat-ai 1.19.0 | BSD-2-Clause | Đã thử ở môi trường riêng: pipeline chạy được kịch bản cuộc gọi bằng chữ trên Windows. Chưa thử với âm thanh vì cần dịch vụ nhận giọng nói tiếng Việt theo luồng, đội chưa có khóa. Bản MVP dùng cách ghi âm từng lượt nói. |
| hassanabbas16/gauntlet | MIT | Chỉ xem mô tả trên GitHub, không dùng code. |
