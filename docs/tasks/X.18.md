# X.18 — Bỏ bước duyệt pha thủ công, tự động đưa toàn bộ pha Pass 1 sang Pass 2 Tracking

Nguồn yêu cầu: Người dùng phản hồi trực tiếp: *"bo phan duyet pha di, phan tich duoc pha nao phan tich luon"*.

## Phân tích

- Ở luồng cũ ([PipelineWorkflow.jsx](../../frontend/src/studio/PipelineWorkflow.jsx)), sau khi Pass 1 tách xong các pha bóng ứng viên (`retainedRallies`), hệ thống dừng ở bước `3. Duyệt Pha` (`ReviewStep`) chờ người dùng duyệt thủ công rồi mới gọi `submitRallySelections`.
- Người dùng muốn quy trình chạy liền mạch **4 bước tự động**: cứ Pass 1 phát hiện được pha bóng nào thì tự động đưa toàn bộ các pha đó vào Pass 2 Tracking và chuyển thẳng tới Bước 4 Tổng hợp AI.

## Kế hoạch & Triển khai

1. Rút gọn stepper trong [PipelineWorkflow.jsx](../../frontend/src/studio/PipelineWorkflow.jsx) & [studio.css](../../frontend/src/studio/studio.css#L1239-L1242) thành 4 bước: `1. Tải Video` → `2. Tìm Pha Bóng` → `3. Tracking Chi Tiết` → `4. Tổng Hợp AI`.
2. Loại bỏ `ReviewStep` thủ công khỏi [PipelineWorkflow.jsx](../../frontend/src/studio/PipelineWorkflow.jsx); thêm `proceedToPass2(videoId, p1Out)` tự động gọi `submitRallySelections(videoId, { keptRallyIds: allIds, drawnRanges: [] })` ngay khi `Pass1Step` tìm xong các pha (`completedRef` chặn gọi trùng, giữ fallback thử lại nếu mất kết nối tạm thời).
3. Trong `Pass2Step` ([PipelineWorkflow.jsx](../../frontend/src/studio/PipelineWorkflow.jsx#L128-L204)), hiển thị trực tiếp danh sách chip toàn bộ các pha vừa phát hiện (`Pha 1: M:SS–M:SS · Đang xử lý / Hợp lệ / Loại`) để theo dõi ngay trong lúc chạy Tracking.
4. Trong [StudioApp.jsx](../../frontend/src/studio/StudioApp.jsx#L158-L169), [OverviewDashboard.jsx](../../frontend/src/studio/OverviewDashboard.jsx#L20) và [ClipsLibrary.jsx](../../frontend/src/studio/ClipsLibrary.jsx#L12), cập nhật nhãn `needs-review` thành `CHỜ TRACKING` và khi mở lại các clip đã chạy xong Pass 1 trước đó (như clip `9 pha`), tự động gửi toàn bộ pha qua `submitRallySelections` vào thẳng Pass 2 Tracking mà không dừng duyệt pha nữa.

- Ngày đọc lại kế hoạch và điều chỉnh trước khi code: 2026-11-26.

## Tự review và bằng chứng

- `node frontend/verify-overlay-draw.mjs`: **Overlay draw fixtures passed** (exit code 0).
- `node frontend/verify-pickleiq-integration.mjs`: **PickleIQ integration fixtures passed** (exit code 0).
- `npm run build` (`frontend`): **60 modules transformed, built in 3.90s** (exit code 0).
- Kiểm tra HTTP 200 trên Vite (`PipelineWorkflow.jsx`, `StudioApp.jsx`, `ClipsLibrary.jsx`, `OverviewDashboard.jsx`).

## Kết thúc

- Ngày hoàn thành: 2026-11-26
- Liên kết changelog: [Changelog X.18](../tracking/CHANGELOG.md#x18)
