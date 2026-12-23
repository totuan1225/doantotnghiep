# X.87 — Truy cập trang gắn nhãn qua IDE từ xa

2026-12-23 · ANALYZING · Người dùng muốn vào `/testing` từ máy cá nhân khi server ở máy khác.

## Phân tích

- [X.86](X.86.md) giữ giao diện và backend trên loopback. Vite tại cổng 5173 chuyển tiếp `/api` tới 8420. IDE đã kết nối qua SSH và có công cụ mở URL trên máy người dùng. Đường dẫn loopback trên trình duyệt cần trỏ tới cổng được chuyển tiếp.
- Ưu tiên đường hầm của phiên IDE để đăng nhập và tải video trực tiếp. Không thay đổi quyền, dữ liệu hay công khai server phát triển.

## Kế hoạch

2026-12-23 · PLAN_READY

1. Đối chiếu `vite.config.js` của frontend và helper `browser.sh` của IDE. Gửi yêu cầu mở trang gắn nhãn qua phiên IDE đang kết nối.
2. Kiểm tra yêu cầu từ IDE tới Vite, trang và API. Chỉ dẫn cách tìm địa chỉ cục bộ nếu máy người dùng chọn cổng khác. Không cần migration hoặc khởi động lại dịch vụ.

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| Truy cập được Vite qua IDE | Ghi nhận kết nối tới cổng 5173, kiểm tra lệnh mở và trạng thái HTTP |
| Chỉ cần chuyển tiếp một cổng | Kiểm tra health qua proxy và đường dẫn cần đăng nhập |

## Nhật ký triển khai

- 2026-12-23 · IN_PROGRESS · Đã đọc lại kế hoạch và xác nhận `$BROWSER` gọi `--openExternal` trong Antigravity IDE. Trước khi mở có một kết nối từ tiến trình IDE tới Vite.
- Đã gọi `"$BROWSER" http://localhost:5173/testing` qua phiên hiện tại, giữ nguyên các port lắng nghe của X.86.

## Bug

- Không phát hiện lỗi mới của ứng dụng.

## Tự review và bằng chứng

2026-12-23 · IN_REVIEW

- Helper trả mã 0. Đối chiếu socket TCP trên máy chủ cho thấy số kết nối từ Antigravity IDE tới Vite tăng từ 1 lên 7 sau lệnh mở. Chưa quan sát trực tiếp màn hình người dùng.
- `curl` qua cổng 5173 trả 200 với `/testing` và `/api/health`, 401 với `/api/videos` khi thiếu phiên. Nếu cổng 5173 trên máy người dùng bận, dùng địa chỉ được cấp trong Ports và thêm `/testing`.
- Đã rà hồ sơ, phần theo dõi và liên kết nội bộ. `git diff --check` đạt.

## Kết thúc

2026-12-23 · DONE · [Changelog](../tracking/CHANGELOG.md). Giữ kết nối IDE trong khi dùng đường hầm.
