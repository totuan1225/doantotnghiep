# X.20 — Chuyển trang Tổng quan thành Trang Cá Nhân và dồn toàn bộ phân tích trận đấu vào Phòng Video AI

Nguồn yêu cầu: Người dùng gửi ảnh màn hình Tổng quan và đề xuất: *"phần tổng quan nay nên sửa thành trang cá nhân của người dùng chứ không nên để up video vì trông nó rất rối mắt, và mấy phần phân tích bên dưới nên để vào trong phần phân tích video"*.

## Phân tích

- Trước đây tab **Tổng quan** ([OverviewDashboard.jsx](../../frontend/src/studio/OverviewDashboard.jsx)) vừa đặt nút tải video (`Thêm Video`, `Tải Video Mới`, `Phân tích mới`) vừa nhồi biểu đồ diễn biến từng pha, phân bổ vùng đánh bóng, bản đồ sân cự ly từng VĐV và khuyến nghị AI, gây rối mắt và trùng chức năng với phòng phân tích video.
- Tách rạch ròi vai trò hai màn hình:
  1. **Trang cá nhân** (`overview`): hồ sơ cá nhân VĐV có thể chỉnh sửa & lưu bền vững xuống SQLite, thống kê tổng hợp từ toàn bộ video thật đã phân tích và danh sách lịch sử trận đấu (loại bỏ hoàn toàn các nút up video gây rối mắt ở màn hình này).
  2. **Động học & Video AI** ([VideoAnalysisWorkspace.jsx](../../frontend/src/studio/VideoAnalysisWorkspace.jsx)): tập trung toàn bộ phân tích của trận đang xem gồm Video + Overlay `P1–P4`, bảng kết quả & mốc nhận xét, biểu đồ diễn biến thời lượng từng pha (bấm cột là tua ngay video phía trên), phân bổ vùng đánh bóng (`Kitchen / Midcourt / Backcourt`), bản đồ sân & cự ly từng VĐV và thẻ tổng kết AI cho từng VĐV (`generalFeedback`).

## Kế hoạch & Triển khai

1. **Backend hồ sơ người dùng**: thêm bảng đơn dòng `user_profile` vào [db.py](../../backend/app/db.py#L269-L279), bổ sung `GET /api/profile` & `PUT /api/profile` vào [settings.py](../../backend/app/api/settings.py#L31-L82), viết test HTTP vào [test_llm_client.py](../../backend/app/rallyanalysis/tests/test_llm_client.py#L204-L219).
2. **Adapter & API client**: bổ sung `getUserProfile` / `updateUserProfile` vào [api.js](../../frontend/src/api.js#L161-L166) và trường `durationSeconds` trên từng phần tử của `listPastClips` ở [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js#L413-L421).
3. **Trang cá nhân ([OverviewDashboard.jsx](../../frontend/src/studio/OverviewDashboard.jsx)) & [StudioApp.jsx](../../frontend/src/studio/StudioApp.jsx)**: đổi mục sidebar sang **Trang cá nhân**, ẩn nút `+ Phân tích mới` khỏi topbar khi đang ở Trang cá nhân, dựng thẻ hồ sơ VĐV (tên, CLB, tay thuận, trình độ, tiểu sử, form sửa inline, lối tắt trạng thái AI), 4 KPI tổng hợp (số trận, thể thức, tổng thời lượng, trận đang chọn) và bảng lịch sử trận đấu gọn sạch.
4. **Phòng Phân Tích Video ([VideoAnalysisWorkspace.jsx](../../frontend/src/studio/VideoAnalysisWorkspace.jsx#L848-L1095))**: truyền `reportStats` từ `StudioApp.jsx`, chuyển **Diễn Biến Thời Lượng & Nhịp Độ Từng Pha Bóng** (bấm cột tua thẳng video phía trên), **Phân Bổ Vùng Đánh Bóng**, **Bản Đồ Sân & Cự Ly Di Chuyển** và thêm thẻ **Tổng Kết Huấn Luyện AI Theo Từng VĐV (`generalFeedback`)** xuống bên dưới sân khấu video.

- Ngày đọc lại kế hoạch và điều chỉnh trước khi code: 2026-11-26.

## Tự review và bằng chứng

- Backend tests: `compileall` (exit 0), `test_llm_client.py` **7/7 OK** (gồm `GET/PUT /api/profile`), `test_match_summary.py` **8/8 ok**.
- Frontend checks: `verify-overlay-draw.mjs` & `verify-pickleiq-integration.mjs` Pass, `npm run build` (**60 modules transformed, built in 1.12s**).
- Live check sau khởi động lại server (`8420` & `5173`): `GET /api/profile` & `http://localhost:5173/api/profile` -> `200`, các module `OverviewDashboard.jsx`, `VideoAnalysisWorkspace.jsx`, `StudioApp.jsx` -> `200`.

## Kết thúc

- Ngày hoàn thành: 2026-11-26
- Liên kết changelog: [Changelog X.20](../tracking/CHANGELOG.md#x20)
