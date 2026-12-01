# X.01 — Thiết lập quy trình agent cho PickleIQ

## Phân tích

- Áp dụng cấu trúc làm việc từ file mẫu `AGENTS.md` của dự án Taijiquan do người dùng cung cấp, với repo PickleIQ làm nơi triển khai và lưu hồ sơ.
- Mỗi task cần có kế hoạch trước khi sửa, tự review sau khi triển khai, ghi và sửa bug của task, theo dõi trạng thái và ghi changelog khi hoàn thành.
- Giữ quy định frontend hiện có. Đối chiếu luồng PickleIQ, lệnh và đường dẫn với mã nguồn, tài liệu và các script trong repo.

## Kế hoạch

1. Đặt hướng dẫn chính tại gốc repo PickleIQ. Giữ file ở gốc workspace làm điểm dẫn vào repo và tới tài liệu tích hợp.
2. Tạo mẫu hồ sơ task và các sổ theo dõi theo cấu trúc của file mẫu. Ghi lý do chọn nơi lưu hồ sơ trong repo.
3. Review toàn bộ diff, đối chiếu các đường dẫn và lệnh, xác nhận hướng dẫn frontend được giữ nguyên nội dung, rồi cập nhật changelog và trạng thái.

Đọc lại kế hoạch ngày 2026-11-19 sau khi kiểm tra cây thư mục, lệnh trong `package.json` và các script xác minh frontend.

## Nhật ký triển khai

- Tạo hướng dẫn ở gốc repo và cập nhật file ở gốc workspace để dẫn vào PickleIQ. Di chuyển nguyên văn hướng dẫn frontend sang `docs/FRONTEND_GUIDELINES.md`. [Hướng dẫn agent](../../AGENTS.md) · [Hướng dẫn frontend](../FRONTEND_GUIDELINES.md)
- Tạo mẫu và các sổ theo dõi. [Mẫu hồ sơ](./_TEMPLATE.md) · [Quyết định DEC-0001](../tracking/DECISIONS.md)

## Tự review và bằng chứng

- Review các file hướng dẫn và sổ theo dõi, kiểm tra các liên kết Markdown, tên npm script, đường dẫn test và script. Git xác nhận hướng dẫn frontend được di chuyển với nội dung trùng 100%.
- `node frontend/verify-overlay-draw.mjs` chạy đạt. `node frontend/verify-pickleiq-integration.mjs` dừng ở assertion mốc tua video. Đối chiếu với `HEAD` xác nhận đây là lỗi có trước task tài liệu. [BUG-0001](../tracking/BUGS.md#bug-0001)
- Hướng dẫn đã bao quát lập và đọc lại kế hoạch, tự review, ghi và sửa bug trong phạm vi task, cập nhật trạng thái và ghi changelog. Đường dẫn và lệnh phù hợp cây repo hiện tại.

## Kết thúc

- Ngày hoàn thành 2026-11-19. [Changelog X.01](../tracking/CHANGELOG.md#x01)
