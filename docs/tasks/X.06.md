# X.06 — Cơ chế Fallback cho Pass 2 khi Serve-Gate từ chối toàn bộ ứng viên rally

Người dùng gửi ảnh chụp màn hình lỗi ở Pass 2: "NO USABLE RALLIES REMAINED: Pass 2 reviewed every candidate, but none were suitable for player analysis." kèm hai nút "Retry Pass 2" và "Return home".

## Phân tích

- **Mục tiêu**: Loại bỏ tình trạng người dùng bị kẹt/bế tắc khi Pass 2 hoàn thành nhưng bộ lọc tự động (refine / serve-gate) từ chối toàn bộ các ứng viên rally (`zeroKept`), cho phép người dùng tiếp tục phân tích kỹ thuật/chiến thuật bằng các pha bóng đã được chọn/duyệt ở Pass 1.
- **Hiện trạng mã và luồng**:
  - `refine/serve_gate.py` và `refine/postprocess.py`: Là bộ lọc tự động phân loại rally dựa trên quy tắc khắt khe của giải đấu (phải có cú giao bóng chuẩn từ vạch baseline, quỹ đạo bóng bay qua lưới trong 0.4-1.5s và thời gian bóng sống $\ge 2.5$s).
  - Với các video tập luyện, video cắt dở giữa trận hoặc góc quay trần che khuất lưới, serve-gate loại bỏ tất cả ứng viên (`keptSections.length === 0`).
  - Trong khi đó, tài liệu thiết kế tại `pipeline.py:315` đã ghi rõ: *"Pass 1 stays the app's boundary source until the refiner is validated"*. Pass 2 đã theo dõi và trích xuất đầy đủ tọa độ người chơi, pose, và bộ phát hiện va chạm (`contact_detect.py`) đã tìm thấy hàng trăm cú đánh thực tế.
  - Tuy nhiên, `Pass2Screen.jsx` lại chặn người dùng bằng `ProcessingError` chỉ có 2 lựa chọn: `Retry Pass 2` (chạy lại sẽ vẫn ra kết quả 0 kept) và `Return home` (bỏ cuộc, mất dữ liệu).
- **Đầu vào & đầu ra**:
  - Đầu vào: Video `502c4bf90ce74db69859fc87b5814ecc` (`vid pcik2.mp4`) với 6 ứng viên từ Pass 1.
  - Đầu ra: Giao diện `Pass2Screen.jsx` và adapter `processingAdapter.js` cung cấp hành động fallback cho phép người dùng tiếp tục bước Phân tích (Analysis) với các ứng viên đã chọn, `loadClipResults` tự động khôi phục danh sách rally khi `keptSections` rỗng.

## Kế hoạch

1. Cập nhật [ProcessingError.jsx](../../frontend/src/pickleiq/components/ProcessingError.jsx) hỗ trợ thuộc tính `onAction`, `actionLabel` cho nút hành động chính.
2. Cập nhật [Pass2Screen.jsx](../../frontend/src/pickleiq/Pass2Screen.jsx) thêm hàm xử lý fallback `handleUseCandidateRallies`, hiển thị thông điệp giải thích rõ ràng và nút bấm tiếp tục phân tích.
3. Cập nhật [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js) trong `loadClipResults` để dự phòng dùng `sections` khi `keptSections` rỗng.
4. Điều chỉnh CSS tại [pickleiq.css](../../frontend/src/pickleiq/pickleiq.css) để nút bấm co giãn linh hoạt (`flex-wrap: wrap`, max-width mở rộng).
5. Thêm kiểm thử trong [verify-pickleiq-integration.mjs](../../frontend/verify-pickleiq-integration.mjs) và chạy `npm run build`.

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| Pass2Screen hiển thị nút tiếp tục khi `zeroKept` | Code review + build check |
| Fallback chuyển đầy đủ thông tin `keptSections` sang stage `analysis` | `node frontend/verify-pickleiq-integration.mjs` |
| Video `502c4bf90ce74db69859fc87b5814ecc` tạo được báo cáo coaching đầy đủ | Chạy `generate_coaching_report` và gọi API GET thành công |
| Frontend build sạch lỗi | `npm --prefix frontend run build` |

- Ngày đọc lại kế hoạch: 2026-11-20

## Nhật ký triển khai

- Đã ghi `BUG-0003` vào `docs/tracking/BUGS.md`.
- Đã kiểm tra trực tiếp trên video `502c4bf90ce74db69859fc87b5814ecc`: Backend phát hiện 394 sự kiện va chạm và sinh 8 gợi ý kỹ thuật/chiến thuật cho 4 người chơi.
- Triển khai cập nhật `ProcessingError.jsx`, `Pass2Screen.jsx`, `processingAdapter.js`, `pickleiq.css`.
- Bổ sung test kiểm thực zeroKept và fallback trong `verify-pickleiq-integration.mjs`.

## Bug

- [BUG-0003](../tracking/BUGS.md#bug-0003): Bế tắc `NO USABLE RALLIES REMAINED` ở Pass 2 khi refine loại bỏ toàn bộ ứng viên rally. Trạng thái: `CLOSED`.

## Tự review và bằng chứng

- Diff đã review:
  - `frontend/src/pickleiq/components/ProcessingError.jsx`: Thêm `onAction`, `actionLabel`, hỗ trợ `PrimaryButton` cho hành động chính và chuyển `onRetry` thành nút phụ khi có `onAction`.
  - `frontend/src/pickleiq/Pass2Screen.jsx`: Thêm `handleUseCandidateRallies` chuyển đổi toàn bộ `sections` từ Pass 1 thành `keptSections` có `refinedSegments`, truyền sang `onComplete` để tiến thẳng sang `analysis`.
  - `frontend/src/pickleiq/processingAdapter.js`: `loadClipResults` dự phòng lấy `sections` của clip khi `keptSections` rỗng để phục vụ hiển thị kết quả và playback rally.
  - `frontend/src/pickleiq/pickleiq.css`: Mở rộng `max-width: 580px` và thêm `flex-wrap: wrap` cho khối nút trong `ProcessingError`.
  - `frontend/verify-pickleiq-integration.mjs`: Bổ sung kiểm thử kịch bản `zeroKept` và kiểm chứng fallback mapping.
- Lệnh kiểm tra đã chạy:
  - `node frontend/verify-pickleiq-integration.mjs` -> Pass (exit code 0).
  - `node frontend/verify-overlay-draw.mjs` -> Pass (exit code 0).
  - `npm --prefix frontend run build` -> Pass (exit code 0, built in 883ms).
  - `GET /api/rally-analysis/502c4bf90ce74db69859fc87b5814ecc/coaching-report` -> Trả về HTTP 200 OK với 8 tips, 4 người chơi và 4 nhận xét tổng quan.
- Kết quả tiêu chí nghiệm thu: Đạt 100%.

## Kết thúc

- Ngày hoàn thành: 2026-11-20. Trạng thái: `DONE`.
