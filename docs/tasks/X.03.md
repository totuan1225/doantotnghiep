# X.03 — Khôi phục bảng tip_feedback và xử lý lỗi tạo báo cáo coaching

Nguồn yêu cầu: Phát hiện qua BUG-0002 khi người dùng tải video lên và hệ thống dừng ở Pass 3 với lỗi "Internal Server Error".

## Phân tích

- **Mục tiêu**: Bổ sung bảng `tip_feedback` vào schema cơ sở dữ liệu SQLite và thêm xử lý lỗi phòng thủ trong quá trình tổng hợp báo cáo coaching.
- **Hiện trạng mã & lỗi**:
  - `backend/app/rallyanalysis/coaching.py`: Hàm `_tip_feedback_history()` truy vấn bảng `tip_feedback` để lấy lịch sử đánh giá mẹo kỹ thuật.
  - `backend/app/db.py`: Bảng `tip_feedback` bị thiếu trong chuỗi `SCHEMA` do sơ suất trong các commit merge trước đây, dù commit ban đầu (`4902263`) đã thiết kế bảng này.
  - Kết quả: Khi tạo báo cáo coaching (`POST /api/rally-analysis/{video_id}/coaching-report`), SQLite ném lỗi `sqlite3.OperationalError: no such table: tip_feedback` dẫn đến HTTP 500.
- **Phạm vi thay đổi**:
  - `backend/app/db.py`: Bổ sung `CREATE TABLE IF NOT EXISTS tip_feedback` vào `SCHEMA` và thêm `tip_feedback` vào `VIDEO_SCOPED_TABLES`.
  - `backend/app/rallyanalysis/coaching.py`: Bổ sung `try...except` trong `_tip_feedback_history()` để không làm gián đoạn báo cáo nếu có lỗi đọc bảng.
  - Chạy `db.init_db()` trên `data/app.db`.
  - Khởi động lại backend server (cổng 8420).

## Kế hoạch

1. Cập nhật `docs/tracking/TASK_STATUS.md` sang `IN_PROGRESS` và `docs/tracking/BUGS.md` ghi nhận `BUG-0002`.
2. Sửa `backend/app/db.py` và `backend/app/rallyanalysis/coaching.py`.
3. Chạy lệnh cập nhật schema vào `data/app.db`.
4. Khởi động lại tiến trình backend server.
5. Gọi API tạo báo cáo coaching cho video hiện tại (`8608e9341d8e414c880ea4233354f9bd`) để kiểm tra trả về 200 OK.
6. Cập nhật hồ sơ task, sổ bug `BUG-0002`, `CHANGELOG.md` và đóng task trên `TASK_STATUS.md`.

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| Bảng `tip_feedback` tồn tại trong `data/app.db` | Kiểm tra qua sqlite3 pragma |
| API `POST /api/rally-analysis/{video_id}/coaching-report` trả về 200 | Gửi request HTTP kiểm tra mã trạng thái |
| Dịch vụ backend hoạt động bình thường trên cổng 8420 | `curl http://127.0.0.1:8420/api/health` |

- Ngày đọc lại kế hoạch: 2026-11-19.

## Nhật ký triển khai

- Đã thêm định nghĩa bảng `tip_feedback` vào `SCHEMA` và bổ sung vào `VIDEO_SCOPED_TABLES` trong `backend/app/db.py`.
- Đã bọc `try...except` trong `_tip_feedback_history()` tại `backend/app/rallyanalysis/coaching.py`.
- Đã chạy `db.init_db()` tạo bảng `tip_feedback` thành công trong `data/app.db`.
- Đã khởi động lại server backend uvicorn trên cổng 8420.
- Đã gọi `POST /api/rally-analysis/8608e9341d8e414c880ea4233354f9bd/coaching-report` và kiểm tra `GET`, cả hai đều trả về 200 OK kèm payload báo cáo đầy đủ.

## Bug

- [BUG-0002](../tracking/BUGS.md#bug-0002): Thiếu bảng tip_feedback gây lỗi 500 khi tạo coaching report (đã đóng).

## Tự review và bằng chứng

1. **Kiểm tra bảng `tip_feedback` trong database**:
   - `sqlite_master` và `PRAGMA table_info(tip_feedback)` xác nhận bảng đã tạo đủ 7 cột (`video_id`, `contact_id`, `rating`, `category`, `tone`, `tip_text`, `created_at`).
2. **Kiểm tra API tạo báo cáo coaching**:
   - Lệnh: `curl -X POST http://127.0.0.1:8420/api/rally-analysis/8608e9341d8e414c880ea4233354f9bd/coaching-report`
   - Kết quả: HTTP 200 OK, trả về JSON `{"video_id":"8608e9341d8e414c880ea4233354f9bd", ...}`.
3. **Kiểm tra API lấy báo cáo coaching**:
   - Lệnh: `curl http://127.0.0.1:8420/api/rally-analysis/8608e9341d8e414c880ea4233354f9bd/coaching-report`
   - Kết quả: HTTP 200 OK, báo cáo đã được lưu vào database và trả về thành công.
4. **Kiểm tra kiểm thử tích hợp frontend**:
   - Lệnh: `node frontend/verify-pickleiq-integration.mjs`
   - Kết quả: `PickleIQ integration fixtures passed` (exit code 0).

## Kết thúc

- Ngày kết thúc: 2026-11-19.
- Trạng thái: Hoàn tất (DONE). Đã đóng BUG-0002.
