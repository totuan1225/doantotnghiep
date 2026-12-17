# X.74 — Viết lại luồng hoạt động trong tài liệu workspace

## Phân tích

- Yêu cầu: làm lại luồng hoạt động trong ảnh tài liệu đang mở.
- Phạm vi: `../../docs/LUONG_HOAT_DONG_VA_DU_LIEU_PHAN_TICH_PICKLEIQ.md`; không thay đổi ứng dụng.
- Đối chiếu PipelineWorkflow.jsx, processingAdapter.js và docs/METRIC_QUALITY.md. Không dùng mã/model từ repo ngoài.
- Đầu ra: sơ đồ đọc được khi trình xem không hỗ trợ Mermaid, bảng bốn bước, nhánh lỗi và điều kiện công bố chỉ số.

## Kế hoạch

1. Viết lại mục 1.1 theo thao tác, xử lý và đầu ra; bổ sung nhánh thử lại/xem lại.
2. Đồng bộ mục 1.7 và lời trình bày một phút với quality contract hiện tại.
3. Kiểm tra Markdown, liên kết và diff; cập nhật sổ theo dõi.

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| Bốn bước đúng với Studio, phân biệt frontend/backend | Đối chiếu PipelineWorkflow và adapter |
| Luồng dễ đọc trong preview thông thường | Sơ đồ text và bảng Markdown |
| Không khẳng định chỉ số thiếu là phép đo xác nhận | Đối chiếu METRIC_QUALITY |

- Không cần migration. Khôi phục bằng cách hoàn nguyên phần tài liệu thuộc task.
- 2026-12-14: ANALYZING → PLAN_READY; đã đọc lại kế hoạch và mã trước khi sửa.

## Nhật ký triển khai

- 2026-12-14: Bổ sung vai trò OpenCV (metadata/frame/resize/homography) và FFmpeg CLI (thumbnail tại 2 giây) theo câu hỏi tiếp theo; đối chiếu video_io.py, court.py và api/media.py.

- 2026-12-14: IN_PROGRESS; viết lại phần tổng quan và đồng bộ mô tả thống kê hiện hành.

## Bug

- Không sửa runtime; cập nhật mô tả chỉ số theo hợp đồng đã có của X.72.

## Tự review và bằng chứng

- 2026-12-14: IN_REVIEW → DONE. Đã đối chiếu bốn bước, automaticPlayers, submitRallySelections và job contacts với frontend hiện hành; đối chiếu chỉ số với METRIC_QUALITY.
- Python kiểm tra code fence cân bằng và toàn bộ 27 liên kết nội bộ: PASS. `git diff --check`: PASS (có cảnh báo LF/CRLF ở file frontend đã thay đổi từ trước).
- Review phần tài liệu thêm/sửa và hồ sơ task: đạt tiêu chí. Không cần build/test runtime cho thay đổi tài liệu.

## Kết thúc

- Hoàn thành 2026-12-14; xem [changelog](../tracking/CHANGELOG.md#x74--viết-lại-luồng-hoạt-động).
