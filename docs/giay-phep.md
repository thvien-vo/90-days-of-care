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

Chỉ cài khi muốn nghe và nói ngay trên máy (`backend/requirements-local.txt`), kiểm tra ngày 25/12/2026:

| Gói | Phiên bản | Giấy phép | Bản phát hành gần nhất | Dùng để |
|---|---|---|---|---|
| faster-whisper | 1.2.1 | MIT | 31/10/2025, repo còn cập nhật tháng 12/2026 | Nghe tiếng Việt |
| ctranslate2 (đi kèm) | 4.9.4 | MIT | 18/12/2026 | Chạy mô hình nghe |
| onnxruntime (đi kèm) | 1.32.0 | MIT | 13/11/2026 | Chạy giọng đọc |
| piper-tts | 1.9.2 | **GPL-3.0** | 15/12/2026 | Đọc tiếng Việt |

GPL-3.0 đòi mở mã nguồn khi phân phối phần mềm gộp chung. Ở đây Piper là một chương trình riêng, người dùng tự cài, hệ thống chỉ gọi qua HTTP và không chép code của nó vào repo. Nếu sau này đóng gói bán kèm thì phải hỏi người rành luật trước.

Với các gói npm, cột ngày là lần cập nhật gần nhất trên npm.

## Mô hình và giọng đọc, không nằm trong repo

| Mô hình | Điều khoản | Dùng để |
|---|---|---|
| whisper large-v3-turbo của OpenAI, bản chuyển đổi `deepdml/faster-whisper-large-v3-turbo-ct2` | MIT | Nghe tiếng Việt. 1,6 GB, tải bằng `python -m app.tai_giong`. |
| Giọng Piper `vi_VN-vais1000-medium` | Kho giọng ghi MIT. Dữ liệu thu âm VAIS-1000 ghi CC BY 4.0, phải ghi nguồn: VAIS-1000 Vietnamese Speech Synthesis Corpus, IEEE DataPort. | Đọc tiếng Việt. 63 MB, tải bằng lệnh trên. |
| gemma3:4b, chạy bằng Ollama trên máy | Gemma Terms of Use của Google, không phải giấy phép mã nguồn mở. Có danh sách mục đích bị cấm. | Thử phần hiểu lời kể mà không gửi dữ liệu ra ngoài. Cần đọc kỹ điều khoản nếu dùng ngoài phạm vi thử. |

## Đã xem nhưng không đưa vào bản MVP

| Gói | Giấy phép | Kết quả |
|---|---|---|
| Giọng Piper `vi_VN-25hours_single` | Không rõ | Không dùng vì không rõ giấy phép dữ liệu. |
| Giọng Piper `vi_VN-vivos` | CC BY-NC-SA 4.0 | Không dùng vì cấm mục đích thương mại. |
| pipecat-ai 1.19.0 | BSD-2-Clause | Đã thử ở môi trường riêng: pipeline chạy được kịch bản cuộc gọi bằng chữ trên Windows. Chưa thử với âm thanh vì cần dịch vụ nhận giọng nói tiếng Việt theo luồng, đội chưa có khóa. Bản MVP dùng cách ghi âm từng lượt nói. |
| hassanabbas16/gauntlet | MIT | Chỉ xem mô tả trên GitHub, không dùng code. |
