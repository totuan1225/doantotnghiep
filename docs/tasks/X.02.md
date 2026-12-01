# X.02 — Đồng bộ test tua video với hợp đồng của adapter

Nguồn yêu cầu: Phát hiện qua BUG-0001 khi chạy kiểm tra hồi quy tích hợp frontend trong task X.01.

## Phân tích

- **Mục tiêu**: Đồng bộ assertion trong script xác minh `frontend/verify-pickleiq-integration.mjs` với hành vi hợp đồng thực tế của `resolveFeedbackSeekSeconds` trong `frontend/src/pickleiq/processingAdapter.js`.
- **Hợp đồng hiện tại của adapter**:
  - `resolveFeedbackSeekSeconds` có chủ đích lùi lại `SEEK_BUFFER_S = 1.0` giây so với mốc xảy ra sự kiện (`sourceTimestampSeconds` hoặc `displayTimestampSeconds`), kèm chặn dưới `Math.max(0, ...)`. Mục đích là để người xem có 1 giây quan sát diễn biến chuyển động trước khi khoảnh khắc chạm bóng diễn ra.
  - Nhãn hiển thị (`sourceTimestampSeconds` / `displayTimestampSeconds`) vẫn giữ nguyên giá trị thực của sự kiện (ví dụ `12.4`s).
- **Lỗi hiện tại (BUG-0001)**:
  - Dòng 57 của `verify-pickleiq-integration.mjs` assert sai: kỳ vọng `resolveFeedbackSeekSeconds(..., 'source')` trả về `12.4`, trong khi giá trị đúng theo hợp đồng là `11.4` (`12.4 - 1.0`).
- **Phạm vi thay đổi**:
  - `frontend/verify-pickleiq-integration.mjs`: Cập nhật assertion mốc tua từ `12.4` thành `11.4`, đồng thời bổ sung kiểm tra mốc thời gian sát đầu clip (`< 1.0s`) để xác nhận cơ chế chặn dưới tại `0s`.
  - Không thay đổi mã nguồn xử lý của adapter vì logic lùi 1 giây là thiết kế chuẩn của sản phẩm.

## Kế hoạch

1. Cập nhật `docs/tracking/TASK_STATUS.md` sang `IN_PROGRESS` và `docs/tracking/BUGS.md` sang `IN_PROGRESS`.
2. Sửa `frontend/verify-pickleiq-integration.mjs`:
   - Xác nhận `report.timestampFeedback[0].sourceTimestampSeconds === 12.4` (mốc hiển thị chính xác).
   - Sửa assertion `resolveFeedbackSeekSeconds` thành `11.4` (mốc tua có đệm -1s).
   - Bổ sung ca kiểm thử cho sự kiện sát đầu clip (ví dụ `timestamp_s: 0.5` -> kết quả tua là `0`).
3. Chạy kiểm tra xác minh:
   - `node frontend/verify-pickleiq-integration.mjs`
   - `node frontend/verify-overlay-draw.mjs`
   - `npm run build`
4. Cập nhật hồ sơ task, sổ bug `BUG-0001`, `CHANGELOG.md` và đóng task trên `TASK_STATUS.md`.

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| `verify-pickleiq-integration.mjs` chạy thành công (exit code 0) | `node frontend/verify-pickleiq-integration.mjs` |
| Cơ chế chặn dưới tại 0s được kiểm chứng | Assertion bổ sung trong `verify-pickleiq-integration.mjs` |
| Toàn bộ frontend build đạt | `npm run build` |
| Không làm ảnh hưởng các luồng khác | `node frontend/verify-overlay-draw.mjs` |

- Ngày đọc lại kế hoạch: 2026-11-19.

## Nhật ký triển khai

- Sửa assertion tại dòng 57 của `frontend/verify-pickleiq-integration.mjs`: xác nhận `sourceTimestampSeconds === 12.4` và `resolveFeedbackSeekSeconds === 11.4`.
- Bổ sung test case biên cho sự kiện đầu clip (`timestamp_s: 0.5` -> kết quả tua `0`s) để kiểm tra chặn dưới `Math.max(0, ...)`.

## Bug

- [BUG-0001](../tracking/BUGS.md#bug-0001): Script xác minh tích hợp frontend kỳ vọng mốc tua cũ (đã đóng).

## Tự review và bằng chứng

1. **Kiểm tra hồi quy tích hợp frontend**:
   - Lệnh: `node frontend/verify-pickleiq-integration.mjs`
   - Kết quả: `PickleIQ integration fixtures passed` (exit code 0).
2. **Kiểm tra vẽ overlay không bị ảnh hưởng**:
   - Lệnh: `node frontend/verify-overlay-draw.mjs`
   - Kết quả: `Overlay draw fixtures passed` (exit code 0).
3. **Kiểm tra build frontend**:
   - Lệnh: `npm --prefix frontend run build`
   - Kết quả: Build thành công trong 957ms, 71 modules transformed, 0 errors, sinh bundle trong `dist/` (exit code 0).
4. **Đối chiếu tiêu chí nghiệm thu**:
   - [x] `verify-pickleiq-integration.mjs` chạy thành công (exit code 0).
   - [x] Cơ chế chặn dưới tại 0s được kiểm chứng (`timestamp_s: 0.5` -> 0s).
   - [x] Toàn bộ frontend build đạt (`npm run build`).
   - [x] Không làm ảnh hưởng các luồng khác (`verify-overlay-draw.mjs` passed).

## Kết thúc

- Ngày kết thúc: 2026-11-19.
- Trạng thái: Hoàn tất (DONE). Đã đóng BUG-0001.
