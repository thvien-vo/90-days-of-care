# Kiến trúc

Một máy chủ FastAPI, một cơ sở dữ liệu SQLite, một trang web React. Chạy trọn trên một máy cá nhân.

## Các phần

```mermaid
flowchart LR
  subgraph Web["Trang web (React)"]
    DD["Cần gọi, Hồ sơ"]
    GD[Cuộc gọi]
    ND[Đơn thuốc]
    TN[Lịch 90 ngày]
    RD[Tín hiệu thuốc]
    KT[Kiểm thử]
  end
  subgraph May["Máy chủ (FastAPI)"]
    API[api]
    AG["agent: kịch bản, trí nhớ"]
    TR["triage: luật xếp mức"]
    SC["schedule: lịch 90 ngày"]
    RA["radar: PRR"]
    SIM["sim: bệnh nhân ảo"]
    AD["adapters: nghe, nói, hiểu, đọc đơn"]
  end
  DB[(SQLite và tệp ghi âm)]
  NCC["Giả lập, Chrome, mô hình trên máy, VNPT AI khi có khóa"]
  Web --> API
  API --> AG & TR & SC & RA
  AG --> TR
  AG --> AD
  SIM --> AG
  AD --> NCC
  API --> DB
```

Chỉ `adapters/` biết đang dùng nhà cung cấp nào. Đổi nhà cung cấp bằng biến môi trường, không sửa phần khác.

## Một câu nói đi qua đâu

```mermaid
sequenceDiagram
  participant B as Người bệnh
  participant W as Trang Cuộc gọi
  participant M as Máy chủ
  participant L as Mô hình ngôn ngữ
  participant T as Luật xếp mức
  participant D as Điều dưỡng
  B->>W: Nói hoặc gõ
  W->>M: Chữ, và tiếng nếu bà cho ghi âm
  M->>T: Tìm dấu hiệu Đỏ bằng từ khóa
  alt Có dấu hiệu Đỏ
    M->>W: Dặn gọi 115 hoặc nhờ người bên cạnh
    M->>D: Báo ngay, đổ chuông
  else Không có
    M->>L: Bóc thông tin thành JSON
    M->>M: Kiểm tra schema, câu gốc, gộp với từ khóa
    M->>T: Xếp mức
    M->>W: Hỏi câu tiếp theo
  end
  D->>M: Nhận ca, gọi lại, ghi chú
```

## Những chỗ giữ an toàn

| Rủi ro | Cách chặn | Ở đâu |
|---|---|---|
| Mô hình bỏ sót ca Đỏ | Từ khóa chạy trước mô hình. Từ khóa báo Đỏ thì là Đỏ ngay. | `agent/flow.py`, `triage/lexicon.py` |
| Chỉ mô hình báo Đỏ | AI hỏi lại một câu. Có thì Đỏ. Nói rõ là không thì Vàng, ghi lý do. Không rõ, im lặng hoặc cúp máy thì Nghi Đỏ, báo người trực gọi ngay. | `agent/flow.py`, `triage/rules.py` |
| Mô hình hỏng hoặc quá 4 giây | Cuộc gọi đi tiếp bằng từ khóa, màn hình và hồ sơ ghi rõ. | `agent/understand.py` |
| Trang web lạ gửi lệnh vào máy | Chỉ nhận yêu cầu từ trang mở trên chính máy này. | `main.py` |
| Mô hình bịa | Mục nào không có câu gốc trong lời kể thì bỏ. Riêng dấu hiệu Đỏ giữ lại để người thật kiểm tra. | `agent/understand.py` |
| Mô hình trả sai định dạng | Thử lại 1 lần, vẫn sai thì chuyển người thật. | `agent/understand.py` |
| Mô hình nói câu không an toàn | Câu viết lại phải qua bộ kiểm tra, không đạt thì dùng câu mẫu. | `agent/speech.py` |
| Máy tự cho là ổn | Nhắc tới cơ thể mà máy không hiểu thì lên Vàng, không cho Xanh. | `triage/rules.py` |
| Hạ mức nhầm | Chỉ nhân viên y tế hạ được, phải ghi lý do. | `triage/queue.py` |
| Ghi âm khi chưa được phép | Kiểm tra đồng ý trước mỗi lần lưu. Rút lại thì xóa tiếng đã ghi. | `api/calls.py` |

## Dữ liệu lưu ở đâu

- `backend/data/app.db`: người bệnh giả lập, lịch, lời thoại, cảnh báo, nhật ký chăm sóc.
- `backend/data/audio/`: tệp WAV từng lượt nói, chỉ khi người bệnh đồng ý.
- `backend/data/tua-nhanh.db`: riêng cho trang Lịch 90 ngày, không đụng dữ liệu chính.
- `backend/data/sim/`: kết quả chạy bệnh nhân ảo.

Thư mục `backend/data` không nằm trong git. Ảnh đơn thuốc không được lưu.

## Cái gì rời khỏi máy

| Cấu hình | Dữ liệu gửi đi |
|---|---|
| `mock` | Không có |
| Nghe và đọc bằng `local` | Không có. Tiếng chưa được phép ghi chỉ nằm trong bộ nhớ, đổi thành chữ rồi bỏ |
| Nghe bằng Chrome | Tiếng nói tới máy chủ của Google |
| Mô hình chạy bằng Ollama trên máy | Không có |
| Dịch vụ tương thích OpenAI ở nơi khác | Chữ của lời kể |
| VNPT AI | Chưa nối, chưa biết |
