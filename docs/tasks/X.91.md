# X.91 — Mở thẳng trang tải video lên CVAT

## Phân tích

2026-12-23 · ANALYZING · Người dùng chọn gắn nhãn bằng CVAT và tự tải video. Dự án đã tạo tại [X.90](X.90.md). Trang tạo task nhận `projectId=1` để dùng bộ nhãn có sẵn. Trang [tổng quan](../README.md) vẫn hướng người mới vào `/testing` trước. Giữ nguyên video và quyền truy cập.

## Kế hoạch

2026-12-23 · PLAN_READY

1. Kiểm tra dịch vụ, ID dự án, nhãn và số task qua API. Mở trang tạo task qua helper IDE. Đối chiếu mã thoát và HTTP.
2. Đưa đường dẫn tải lên đầu `docs/README.md`. Rà liên kết và diff. Không đổi API, dữ liệu hoặc cấu hình.

## Nhật ký triển khai

2026-12-23 · IN_PROGRESS · Đã đọc lại kế hoạch và đối chiếu đường dẫn với [hướng dẫn CVAT](../TRAINING_CVAT.md).

## Tự review và bằng chứng

2026-12-23 · IN_REVIEW · API xác nhận dự án 1 có sáu nhãn gồm điểm ball và chưa có task. Helper IDE mở URL với mã thoát 0, không quan sát trực tiếp màn hình người dùng. Đã đưa liên kết tạo task lên đầu tài liệu.

## Kết thúc

2026-12-23 · DONE · `curl` trả 200 cho health và trang tạo task. Rà diff, liên kết và `git diff --check` đạt. Không phát hiện bug. [Changelog](../tracking/CHANGELOG.md).
