# X.17 — Hiển thị danh sách đầy đủ các pha & thanh timeline trực quan ở Bước 3 Duyệt pha

Nguồn yêu cầu: Người dùng gửi ảnh màn hình `Bước 3: Duyệt pha bóng (1/9)` và phản hồi *"giai doan duyet pha nay khong hien nhung pha nao thi sao biet ma duyet"*.

## Phân tích

- Trong `ReviewStep` ở [PipelineWorkflow.jsx](../../frontend/src/studio/PipelineWorkflow.jsx), giao diện cũ chỉ hiện văn bản đơn giản `Bước 3: Duyệt Pha Bóng (1/9)` và hai nút `Bỏ qua pha này` / `Giữ pha này` đi tuần tự 1 chiều.
- Người dùng không nhìn thấy danh sách toàn bộ `N` pha (`Pha 1`..`Pha 9`), không biết vị trí các pha nằm ở giây nào trên video, không quay lại xem pha trước hay bấm chọn xem bất kỳ pha nào, và cũng không có nút phát thử đúng khoảng `[start, end]` của pha đang duyệt.

## Kế hoạch & Triển khai

1. Thiết kế lại `ReviewStep` trong [PipelineWorkflow.jsx](../../frontend/src/studio/PipelineWorkflow.jsx) với bố cục 2 cột (`.studio-review-grid`) và style trong [studio.css](../../frontend/src/studio/studio.css):
   - **Timeline toàn trận ngay dưới `<VideoPreview>`**: vẽ toàn bộ các pha ứng viên `P1..PN` đúng tỷ lệ thời gian `[startS, endS]` trên tổng thời lượng video kèm trạng thái màu rõ ràng (`ĐÃ GIỮ` xanh volt, `CHỜ DUYỆT` cyan, `BỎ QUA` đỏ mờ, pha đánh dấu tay cam) và kim playhead thời gian thực; bấm vào bất kỳ pha nào trên timeline là tua thẳng video tới pha đó.
   - **Cột phải — Danh sách đầy đủ toàn bộ các pha (`Pha 1`..`Pha N`)**: hiển thị rõ mã pha, mốc giờ `M:SS – M:SS`, thời lượng `(Xs)`, dải frame `start_frame → end_frame`, chip trạng thái (`ĐÃ GIỮ` / `BỎ QUA` / `CHỜ DUYỆT`), nút chọn hàng loạt `Giữ hết` / `Đặt lại`, nút bật/tắt trực tiếp `✓ Giữ` / `✕ Bỏ` trên từng thẻ và nút `Bắt đầu Pass 2 Tracking (K pha)`.
   - **Điều khiển xem thử đoạn pha đang duyệt**: HUD nổi góc trái video (`ĐANG XEM PHA X/N · M:SS – M:SS`), nút `← Pha trước`, nút `Phát Pha X (start–end)` (tự phát từ đầu pha và tự dừng đúng cuối pha), nút `Bỏ qua` / `Giữ` (tự chuyển sang pha chờ duyệt tiếp theo), cùng mục thu gọn `Bổ sung pha bị sót bằng tay` luôn mở song song không che mất danh sách pha.
2. Giữ nguyên hợp đồng gửi lên backend `submitRallySelections(videoId, { keptRallyIds, drawnRanges })`.

- Ngày đọc lại kế hoạch và điều chỉnh trước khi code: 2026-11-26.

## Tự review và bằng chứng

- `node frontend/verify-overlay-draw.mjs`: **Overlay draw fixtures passed** (exit code 0).
- `node frontend/verify-pickleiq-integration.mjs`: **PickleIQ integration fixtures passed** (exit code 0).
- `npm run build` (`frontend`): **60 modules transformed, built in 1.19s** (exit code 0).
- `http://localhost:5173/src/studio/PipelineWorkflow.jsx` & `studio.css`: HTTP **200**.
- Lưu ý: kiểm tra trực quan qua Chrome DevTools chưa chạy được do `DevToolsActivePort` không mở trên máy.

## Kết thúc

- Ngày hoàn thành: 2026-11-26
- Liên kết changelog: [Changelog X.17](../tracking/CHANGELOG.md#x17)
