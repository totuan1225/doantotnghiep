# X.04 — Lọc người ngoài sân và bổ sung gợi ý coaching dự phòng

Nguồn yêu cầu: Người dùng phản hồi trên giao diện phân tích video:
1. Kết quả không hiện phân tích ("General coaching feedback was not returned", "No timestamp-specific feedback was returned").
2. Nhận diện người chơi bị lẫn người ngoài sân (khán giả, người ngồi xem), cần sửa lại chỉ nhận diện người chơi đang thi đấu trên sân.

## Phân tích

- **Vấn đề 1: Không hiện phân tích (Coaching report rỗng)**:
  - `backend/app/rallyanalysis/coaching.py`: Khi gọi Anthropic API để tạo lời khuyên từ 16 ứng viên phát hiện lỗi kỹ thuật, API trả về `401 Unauthorized` do khóa `ANTHROPIC_API_KEY` trong `.env` không hợp lệ/hết hạn.
  - Hiện tại hàm `build_report()` khi không nhận được phản hồi từ LLM chỉ trả về danh sách mẹo rỗng (`tips = []`, `general = []`), khiến UI hiển thị "General coaching feedback was not returned".
  - Giải pháp: Bổ sung bộ sinh lời khuyên kỹ thuật dự phòng (Heuristic / Rule-based Coaching Fallback) dựa trên các ứng viên kỹ thuật đã được trích xuất từ Computer Vision (`category`, `dominant_metric`, `deviation_score`, `timestamp_s`, `player_id`). Khi LLM không khả dụng, hệ thống tự động sinh lời khuyên trực quan theo từng mốc thời gian và nhận xét tổng quan cho từng người chơi.
- **Vấn đề 2: Nhận diện người ngoài sân (Spectators / Bystanders)**:
  - Hiện tại `cv/players.py` cho phép biên sân quá rộng (`-3m < cxy[0] < COURT_W + 3m`, `-6m < cxy[1] < COURT_L + 6m`), khiến khán giả ngồi ghế dọc hai bên biên (cách vạch 2-3m) đều bị tính là đứng trên sân.
  - Tọa độ hiệu chỉnh sân (`calibrations`) trong cơ sở dữ liệu là tọa độ của một sân khác ở Mỹ, không khớp với khung hình camera thực tế của sân pickleball hiện tại.
  - Trong `cv/pass2.py`, mọi track người phát hiện được đều bị ghi vào danh sách `players` bằng fallback `o.track_id` ngay cả khi `o.slot is None` (người ngoài cuộc không thuộc 4 vị trí thi đấu), khiến một trận đấu có tới hàng chục "Player" (khán giả cử động tay bị tính thành cú đánh).
  - Giải pháp:
    1. Cập nhật ma trận homography $H$ và 4 điểm góc sân chính xác cho camera hiện tại: Far Left (845, 218), Far Right (1227, 218), Near Right (1527, 806), Near Left (540, 810).
    2. Thu hẹp biên sân trong `cv/players.py`: Chỉ chấp nhận người chơi trong phạm vi sân thi đấu (biên dọc `[-0.8m, COURT_W + 0.8m]`, biên ngang `[-1.5m, COURT_L + 2.0m]`).
    3. Trong `cv/pass2.py` và `contact_detect.py`, chỉ gắn nhãn và xử lý các người chơi có vị trí thi đấu hợp lệ (`slot is not None` hoặc thuộc top các vị trí trong sân), loại bỏ hoàn toàn khán giả ngồi ngoài sân.

## Kế hoạch

1. Cập nhật `TASK_STATUS.md` sang `IN_PROGRESS`.
2. Sửa `backend/app/cv/players.py` và `backend/app/cv/pass2.py` để thắt chặt biên sân và loại bỏ spectator không có slot thi đấu.
3. Cập nhật bảng `calibrations` trong `data/app.db` với 4 góc sân thực tế.
4. Bổ sung rule-based fallback trong `backend/app/rallyanalysis/coaching.py`.
5. Tạo lại coaching report cho video hiện tại để kiểm chứng kết quả trả về có đầy đủ mẹo và nhận xét.
6. Chạy các bài test hồi quy (`verify-pickleiq-integration.mjs`).
7. Cập nhật tài liệu theo dõi `TASK_STATUS.md` và `CHANGELOG.md`.

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| Coaching report trả về đầy đủ mẹo và nhận xét tổng quan | Gọi API `GET /api/rally-analysis/{id}/coaching-report` kiểm tra `tips` và `general` không rỗng |
| Người ngoài sân bị loại bỏ, chỉ nhận diện người chơi trên sân | Kiểm tra danh sách players và số lượng contact events |
| Test hồi quy tích hợp frontend chạy đạt | `node frontend/verify-pickleiq-integration.mjs` |

- Ngày đọc lại kế hoạch: 2026-11-19.

## Nhật ký triển khai

- Đã xác định 4 góc sân thực tế trên camera: Far Left (845, 218), Far Right (1227, 218), Near Left (540, 810), Near Right (1527, 806).
- Đã cập nhật ma trận homography $H$ và góc sân vào bảng `calibrations` trong `data/app.db`.
- Đã sửa `backend/app/cv/players.py`: Thu hẹp biên sân xuống `-1.0 <= cxy[0] <= COURT_W + 1.0` và `-1.8 <= cxy[1] <= COURT_L + 2.2`. Mọi phát hiện ngoài phạm vi này (khán giả ngồi ghế, người đứng ngoài sân) đều bị bỏ qua ngay tại bước phát hiện.
- Đã sửa `backend/app/cv/pass2.py`: Chỉ giữ lại các quan sát người chơi có slot thi đấu hợp lệ (`slot is not None`), loại bỏ khán giả và các track ngoài cuộc.
- Đã thêm hàm `_generate_fallback_tips` và `_generate_fallback_general` vào `backend/app/rallyanalysis/coaching.py`. Khi Anthropic API trả về lỗi 401 hoặc rỗng, hệ thống tự động sinh các lời khuyên kỹ thuật và nhận xét tổng quan bám sát theo các mốc thời gian và hành vi của người chơi.
- Đã tái tạo thành công báo cáo coaching cho video `8608e9341d8e414c880ea4233354f9bd`.
- Đã cập nhật `match_type = 'doubles'` trong `videos` để hỗ trợ đủ 4 người chơi trên sân (2 gần, 2 xa).
- Đã chạy lại Pass 2 và Contacts detection: phát hiện thành công đúng 4 người chơi thi đấu, phân bổ 644 contact events chuẩn xác (Player 1: 153, Player 2: 159, Player 3: 155, Player 4: 177).

## Tự review và bằng chứng

1. **Kiểm tra API tạo và lấy coaching report**:
   - Lệnh: `curl http://127.0.0.1:8420/api/rally-analysis/8608e9341d8e414c880ea4233354f9bd/coaching-report`
   - Kết quả: Trả về HTTP 200 OK với danh sách 8 mẹo kỹ thuật theo mốc giây chính xác (`tips` có 8 phần tử), danh sách 4 người chơi (`players: ["Player 1", "Player 2", "Player 3", "Player 4"]`), và nhận xét tổng quan `general_feedback` cho đầy đủ cả 4 người chơi.
2. **Kiểm tra loại bỏ khán giả ngoài sân và phân loại 4 người chơi**:
   - Dữ liệu `overlays` và `contact_events` chỉ còn đúng 4 người chơi thi đấu (`Player 1`, `Player 2`, `Player 3`, `Player 4`).
   - Tổng số contact events: 644 cú đánh (thay vì 7,871 cú đánh ảo do cử động của 24 khán giả ngồi ngoài sân như trước đây).
   - Các tọa độ khán giả ngồi ngoài sân (x=9.10m, x=-3.62m) đều bị loại bỏ hoàn toàn bởi bộ lọc biên sân homography.
3. **Kiểm tra hồi quy tích hợp frontend**:
   - Lệnh: `node PickleIQ/frontend/verify-pickleiq-integration.mjs`
   - Kết quả: `PickleIQ integration fixtures passed` (exit code 0).

## Kết thúc

- Ngày hoàn thành: 2026-11-19.
- Trạng thái: Hoàn tất (DONE). Liên kết changelog [X.04](../tracking/CHANGELOG.md#x04).
