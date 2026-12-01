# X.33 — Tách ảnh hưởng reload backend khỏi frontend dev trên Windows

Trạng thái: `TODO`. Ghi nhận từ [BUG-0029](../tracking/BUGS.md#bug-0029) trong lúc browser review X.32 ngày 2026-12-01; chưa triển khai task này.

## Phân tích ban đầu

`npm run dev` chạy backend uvicorn --reload và frontend Vite qua concurrently/npm/cmd. Khi sửa Python đã quan sát frontend in `Terminate batch job (Y/N)?` rồi thoát, trong khi backend reload lại. Nghi ảnh hưởng console/process group, chưa xác minh nguyên nhân gốc. Chạy hai server trong phiên riêng là cách làm việc tạm thời đã dùng để hoàn tất X.32.

## Công việc cần làm

1. Tái hiện trên Windows, ghi PID/nhóm console và nguồn tín hiệu lúc WatchFiles reload.
2. Đối chiếu `package.json`, `dev.ps1` và cách tạo child process; tìm cách cô lập tín hiệu nhưng vẫn dừng được cả stack.
3. Kiểm chứng: sửa file Python nhiều lần thì frontend/backend vẫn HTTP 200, không hỏi Y/N; dừng stack dọn đúng child process/cổng và không tác động ứng dụng khác.
4. Giữ lệnh chạy riêng và hướng dẫn khởi động hiện có tương thích; lưu kế hoạch chi tiết trước sửa.
