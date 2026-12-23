# X.80 · Kiểm tra tám lỗi backend
2026-12-23 · ANALYZING → PLAN_READY
1. Kiểm tra reconcile_doubles và tổng cú đánh chưa biết bằng dữ liệu giả lập.
2. Sửa authz theo video của mark, giới hạn apply_params cho ADMIN, tăng auth_version khi logout. Kiểm tra quyền và token cũ với SQLite tạm. Phiên cũ cần đăng nhập lại, không đổi schema.
3. Kiểm tra file trước khi ghi quota Gemini, tắt TrackNet trong hai profile, chuyển upload sang thread pool. Kiểm tra API và cấu hình bằng pytest, khởi động lại và kiểm tra health.
2026-12-23 · IN_PROGRESS · Đã đọc lại kế hoạch và đối chiếu mã.

2026-12-23 · IN_REVIEW → DONE · BUG-0106 đến BUG-0113
- Đã rà diff và thêm sáu ca hồi quy cho tính điểm, thống kê, phiên, quyền, quota và upload. Không đổi schema. Đăng nhập lại để cấp token mới.
- Từ backend chạy `python -m pytest -q app/tests app/rallyanalysis/tests` đạt 482, lỗi 4. Chạy riêng bốn ca trên bản git archive 669713b đều lỗi như cũ (coaching x2, settings HTTP, metric evidence).
- Import app.config với HW_PROFILE=cuda và arc140v cho TrackNet tắt mặc định, bật khi TRACKNET_ENABLED=1. GET /api/health qua 8420 và 5173 trả 200.
- Dùng SQLite tạm, giả lập probe và SDK. Chưa chạy GPU, S3 hoặc Gemini thật.
