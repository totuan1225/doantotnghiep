# X.86 — Chạy server phân tích và gắn nhãn trên GPU

2026-12-23 · ANALYZING · Người dùng muốn mở server để tự tải video lên phân tích và gắn nhãn.

## Phân tích

- [Hướng dẫn Linux](../TRAINING_LINUX.md) và [X.85](X.85.md) cung cấp môi trường CUDA. Backend cổng 8420 đang dùng môi trường CPU. Vite từ repo frontend riêng ở `1c83da6` phục vụ cổng 5173 và chuyển tiếp `/api`. SQLite chưa có video, job hoặc ADMIN. Giữ tài khoản hiện có và dữ liệu mặc định.
- Đối chiếu `AppRoot.jsx`, `App.jsx`, `Workspace.jsx` với [startup](../../backend/app/main.py), [upload](../../backend/app/api/media.py), [nhãn](../../backend/app/api/annotate.py) và [pipeline](../../backend/app/pipeline.py). Trang `/testing` cần ADMIN, upload chạy Pass 1, lưu hiệu chỉnh sân ở Setup gọi Pass 2. Khởi động lại có thể làm gián đoạn job.

## Kế hoạch

2026-12-23 · PLAN_READY

1. Kiểm tra YOLO11n Pose mặc định và CUDA trong `.venv`. Giữ xử lý bóng cổ điển theo hướng dẫn. Thử upload, hiệu chỉnh, Pass 1/2 và lưu nhãn trên clip giả với DB riêng.
2. Kiểm tra lại hàng đợi, sao lưu SQLite, chuyển đúng backend 8420 sang CUDA khi rảnh. Dùng bootstrap tạo ADMIN riêng cho người vận hành, lưu thông tin đăng nhập riêng tư ngoài Git. Giữ Vite cổng 5173 trên loopback.
3. Xác minh truy cập và đăng nhập qua proxy, kiểm tra quyền, dữ liệu và hồ sơ. Không đổi mã ứng dụng, API hoặc schema. Khi cần quay lui, dừng backend mới sau khi hết job và chạy lại Uvicorn từ môi trường cũ. Chỉ khôi phục bản sao DB nếu dữ liệu hỏng và đã bảo toàn thay đổi phát sinh sau đó.

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| Dịch vụ nhận video, xử lý và lưu nhãn | Clip tạm, trạng thái job, đọc lại nhãn, kiểm tra thiết bị thực |
| Người dùng mở được trang gắn nhãn trên server | HTTP qua Vite, ADMIN đăng nhập được, giữ nguyên tài khoản cũ và không có mẫu giả trên DB thật |

## Nhật ký triển khai

- 2026-12-23 · IN_PROGRESS · Đã đọc lại kế hoạch, xác nhận lệnh Uvicorn cũ, cấu hình Vite, bootstrap, `POSE_MODEL` và thứ tự kích hoạt hai pass ở giao diện.
- Nạp [YOLO11n Pose](https://github.com/ultralytics/assets/releases/tag/v8.4.0) từ release mà Ultralytics 8.4.254 dùng mặc định. SHA-256 khớp digest của release. Dùng mô hình có sẵn cho suy luận cục bộ, không phân phối lại hoặc đưa trọng số vào Git.
- Thử Vite và Uvicorn trên hai cổng tạm với `REPO_ROOT` và `DATA_DIR` tách riêng. Sau khi thử, dừng cả hai tiến trình tạm. Xác nhận các hàng đợi thật rỗng, tạo bản sao DB bằng SQLite backup và ADMIN riêng qua `_bootstrap_admin`. Thông tin đăng nhập và bản sao nằm ngoài Git trong thư mục riêng, quyền tệp 0600.
- Dừng đúng tiến trình Uvicorn cũ bằng SIGTERM. Chạy `tmux new-session -d -s pickleiq-gpu -c "$PWD" 'exec bash scripts/serve-gpu.sh'` với script cục bộ ngoài Git, `HW_PROFILE=cuda`, `PASS2_BALL=1`, `TRACKNET_ENABLED=0`, đường dẫn TrackNet trống, `STORAGE_BACKEND=local`, `RUN_PROCESSING=1`, `SELF_STOP_ENABLED_DEFAULT=0`. Giữ Vite hiện có. Cả hai dịch vụ chỉ lắng nghe trên 127.0.0.1.

## Bug

- Không ghi nhận bug mới thuộc luồng thiết lập. Trình duyệt kiểm thử dùng thư viện cục bộ trong thư mục tạm.

## Tự review và bằng chứng

2026-12-23 · IN_REVIEW

- Gọi `PoseTracker.update` với ảnh giả, thiết bị của predictor là `cuda:0` trên RTX 3090. `nvidia-smi` xác nhận tiến trình Uvicorn thử dùng GPU. Playwright với Chromium đăng nhập, chọn Singles, tải và phát được WebM 640×360, 24 fps, 120 frame. Đã chọn bốn góc và lưu hiệu chỉnh riêng cho clip. Pass 1 có một khoảng ứng viên, Pass 2 có 120 frame overlay. Gắn điểm bằng N và lưu một cặp Start/End trong UI, đọc lại đúng một điểm và một pha qua API. SQLite tạm ghi `done` cho pass1, pass2, contacts và learn. Đây là kiểm tra vận hành với dữ liệu giả. Chưa đánh giá độ chính xác trận thật.
- Trên server thật, `curl` qua 5173 trả 200 cho `/`, `/testing`, `/api/health` và 401 cho `/api/videos` khi thiếu phiên. Playwright đăng nhập ADMIN qua Vite, chọn Singles, xác minh ô tải tệp hoạt động và đăng xuất. `PRAGMA quick_check` đạt, truy vấn EXCEPT so với bản sao cho thấy tài khoản cũ nguyên vẹn. Không có clip, job hay nhãn thử trong DB thật.
- Đã rà hồ sơ, script cục bộ và phần theo dõi X.86. `bash -n scripts/serve-gpu.sh`, kiểm tra liên kết nội bộ và `git diff --check` đạt.

## Kết thúc

2026-12-23 · DONE · [Changelog](../tracking/CHANGELOG.md). Server sẵn sàng nhận video qua `/testing`.
