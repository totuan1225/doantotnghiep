# X.14 — Chuyển giao diện chính sang PickleIQ Studio theo mẫu Google Stitch

Nguồn yêu cầu: Người dùng cung cấp khóa Stitch MCP (`AQ.Ab8R...awVA`), yêu cầu thiết lập MCP và chuyển hẳn giao diện chính tại `http://localhost:5173/` sang giao diện mới trong project Stitch (`projects/1309400391315724966` — *"Nền Tảng Phân Tích Thể Thao"*), ngừng dùng giao diện `PickleIQApp` cũ nhưng giữ nguyên dữ liệu thật PickleIQ, thương hiệu `PICKLEIQ` và công cụ debug `/testing`.

## Phân tích

- **Thiết lập Google Stitch MCP**:
  - Đăng ký server MCP `stitch` (`https://stitch.googleapis.com/mcp`, header `X-Goog-Api-Key`) qua `agy.exe mcp add` vào cấu hình toàn cục ngoài Git (`C:\Users\Tuan\.gemini\config\mcp_config.json`), xác minh `tools/list` (18 tools) và tải trực tiếp HTML/screenshot 2 màn hình từ project `1309400391315724966` (`6848906f72f14eec8652d0c9442ada40`: *Dashboard Tổng Quan Hiệu Suất Vận Động Viên*; `80a39aa851b54c959d79361c0c31d532`: *Phân Tích Video & Động Học Thể Thao AI*).
- **Chuyển đổi giao diện chính ở `AppRoot.jsx`**:
  - Thay `PickleIQApp` trên route chính `/` bằng `StudioApp` ([StudioApp.jsx](../../frontend/src/studio/StudioApp.jsx)), giữ nguyên hoàn toàn `/testing` (`App.jsx`, `Workspace.jsx`, `VideoPlayer.jsx`, `RallyAnalysis/*`) cùng các adapter/overlay dùng chung (`processingAdapter.js`, `VideoPreview.jsx`, `overlayDraw.js`).
  - Áp dụng đầy đủ hệ thiết kế Stitch (`#0f131c` surface, `#0a0e16` sidebar, `#181c24` / `#1c2028` cards, `#ccff80` / `#a3e635` primary volt, `#4cd7f6` secondary cyan, `#f97316` Team A orange, `Plus Jakarta Sans`, `Inter`, `JetBrains Mono`, `Material Symbols Outlined`) vào CSS cô lập dưới `.studio-root` ([studio.css](../../frontend/src/studio/studio.css)), không đụng chạm CSS của `/testing`.

## Kế hoạch

1. Cập nhật [index.html](../../frontend/index.html) thêm font `Plus Jakarta Sans`, `Inter` và bộ icon `Material Symbols Outlined`.
2. Mở rộng nhẹ [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx) (`playbackRate`, `onPlayingChange`, `hideCaption`) và `normalizeMatchSummary`/`listPastClips` ở [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js) (`playerDistancesMeters`, `matchType`) mà không làm thay đổi hành vi mặc định ở các màn hình khác.
3. Tạo bộ module giao diện mới tại `frontend/src/studio/`:
   - [studio.css](../../frontend/src/studio/studio.css): hệ màu, sidebar, topbar, bento 12 cột, thanh timeline đa pha và form upload/pipeline.
   - [studioStats.js](../../frontend/src/studio/studioStats.js): hàm thuần tổng hợp `computeCompositeScore` (chặn bẫy `Number(null) === 0`), `summarizeShotZones`, `buildRallyChartSeries`, `buildPlayerCourtRows`, `translateCategoryVi`, `formatPreciseTime`.
   - [OverviewDashboard.jsx](../../frontend/src/studio/OverviewDashboard.jsx): màn hình **Tổng quan** (Hero trận đấu + Điểm AI, dải 5 KPI cốt lõi, biểu đồ diễn biến thời lượng pha bấm-tới-video, bảng Tỉ số `Đội A`/`Đội B` + phân bổ vùng `Kitchen/Midcourt/Backcourt`, Bản đồ sân Pickleball kèm cự ly từng VĐV `P1–P4`, các khuyến nghị coaching, và Bảng danh sách video).
   - [VideoAnalysisWorkspace.jsx](../../frontend/src/studio/VideoAnalysisWorkspace.jsx): màn hình **Động học & Video AI** (video `<VideoPreview>` + lớp overlay TrackNetV2 & YOLO Pose, HUD điều khiển khung hình `-1f/+1f`, tốc độ `0.25x..1.5x`, scrubber đa pha + đánh dấu mốc nhận xét, lưới thẻ `Pha 1..N`, 4 thẻ KPI, cột phải `Kết Quả Trận Đấu & AI` + gauge tròn + thanh tỉ trọng thắng pha + danh sách mốc nhận xét kỹ thuật + form lưu/xóa ghi chú HLV thật vào `user_notes`).
   - [ClipsLibrary.jsx](../../frontend/src/studio/ClipsLibrary.jsx) và [PipelineWorkflow.jsx](../../frontend/src/studio/PipelineWorkflow.jsx): quản lý kho video và quy trình 5 bước (Tải video → Pass 1 → Duyệt pha → Pass 2 → Tổng hợp AI) đồng bộ hoàn toàn trên nền giao diện Stitch.
   - [StudioApp.jsx](../../frontend/src/studio/StudioApp.jsx), gắn vào [AppRoot.jsx](../../frontend/src/AppRoot.jsx) và [main.jsx](../../frontend/src/main.jsx).
4. Bổ sung unit test ở [verify-pickleiq-integration.mjs](../../frontend/verify-pickleiq-integration.mjs), kiểm tra Vite build, các endpoint asset trực tiếp và cập nhật sổ theo dõi.

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| Google Stitch MCP kết nối thành công và đọc được 2 màn hình thiết kế của project `1309400391315724966` | `agy.exe mcp list` & `call_mcp_tool(stitch, get_screen/download_file)` |
| Trang chính `http://localhost:5173/` chuyển hẳn sang giao diện Studio mới đấu nối dữ liệu thật (`5-3`, `8` pha, `42` cú, P1–P4, notes) | `AppRoot.jsx`, `verify-pickleiq-integration.mjs`, kiểm tra HTTP `200` trên các module `src/studio/*` của Vite & `npm run build` |
| Giữ nguyên `/testing`, `overlayDraw.js` và xử lý an toàn trường hợp `null` (như clip `1119421f`) | `verify-overlay-draw.mjs`, test `computeCompositeScore` với `null`, build Vite sạch |

- Ngày đọc lại kế hoạch và điều chỉnh trước khi code: 2026-11-25.

## Nhật ký triển khai

- Cấu hình `stitch` MCP toàn cục ngoài repo Git (`C:\Users\Tuan\.gemini\config\mcp_config.json`) bằng `agy.exe mcp add`.
- Bổ sung bộ file `frontend/src/studio/` ([studio.css](../../frontend/src/studio/studio.css), [studioStats.js](../../frontend/src/studio/studioStats.js), [OverviewDashboard.jsx](../../frontend/src/studio/OverviewDashboard.jsx), [VideoAnalysisWorkspace.jsx](../../frontend/src/studio/VideoAnalysisWorkspace.jsx), [ClipsLibrary.jsx](../../frontend/src/studio/ClipsLibrary.jsx), [PipelineWorkflow.jsx](../../frontend/src/studio/PipelineWorkflow.jsx), [StudioApp.jsx](../../frontend/src/studio/StudioApp.jsx)).
- Cập nhật [index.html](../../frontend/index.html), [main.jsx](../../frontend/src/main.jsx), [AppRoot.jsx](../../frontend/src/AppRoot.jsx), [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js), [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx) và [verify-pickleiq-integration.mjs](../../frontend/verify-pickleiq-integration.mjs).
- Sửa lỗi biên phát hiện bởi unit test trong `computeCompositeScore`: tránh ép `Number(null) === 0` khi `finishingAbilityPct === null` (trả về `45` thay vì `23`).
- Sửa lỗi bố cục đè hàng & tràn phải trên màn hình **Tổng quan** khi clip có nhiều pha bóng (ví dụ 15 pha ở `vd3 oick.mp4`): bỏ `height: 165px` cố định trên `.studio-rally-bars` và `height: 100%` trên `.studio-rally-bar-col` để `Pha 9..15` đẩy `.studio-chart-sub3` xuống mượt mà; bổ sung `min-width: 0` cho cột Bento, co giãn `.studio-topbar` / ẩn hộp tìm kiếm hoặc pill phụ ở khung hẹp và dùng `.studio-court-split` tránh cắt mép phải.
- Căn đối và bỏ trùng lặp thanh điều khiển video trong **Phòng Phân Tích Video AI** ([VideoAnalysisWorkspace.jsx](../../frontend/src/studio/VideoAnalysisWorkspace.jsx)): tắt `controls` mặc định của trình duyệt (`showControls={false}` trên [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx), giữ click trực tiếp lên video để phát/dừng và double-click phóng to toàn màn hình), đưa `.studio-hud-transport` xuống làm thanh dock 3 vùng cân đối (trái: tắt/bật tiếng + `M:SS / M:SS`; giữa: `-1f/-1s/Play-Pause/+1s/+1f` bằng SVG sắc nét; phải: tốc độ `0.25x..1.5x`) nằm gọn phía trên scrubber đa pha, không che vạch sân đáy màn hình.

## Tự review và bằng chứng

- **Stitch MCP**: `agy.exe mcp list` -> `stitch · http · enabled · https://stitch.googleapis.com/mcp`; tải thành công HTML và screenshot của 2 màn hình trong project `1309400391315724966`.
- **Unit & Integration Tests**:
  - `node verify-pickleiq-integration.mjs` -> `PickleIQ integration fixtures passed` (bao gồm 6 nhóm assertion mới cho `studioStats.js`).
  - `node verify-overlay-draw.mjs` -> `Overlay draw fixtures passed`.
  - `npm run build` -> Vite build sạch `59 modules`, tạo `dist/` trong `1.00s`.
- **Kiểm tra server đang chạy (`localhost:5173` & `127.0.0.1:8420`)**:
  - HTTP `200` trên `/`, `/src/AppRoot.jsx`, `/src/studio/StudioApp.jsx`, `/src/studio/OverviewDashboard.jsx`, `/src/studio/VideoAnalysisWorkspace.jsx`, `/src/studio/studio.css`, và `/api/videos`.
- **Lưu ý kiểm tra trực quan trình duyệt**: Tác nhân `browser` báo chưa bật Chrome remote debugging (`chrome://inspect/#remote-debugging` / thiếu `DevToolsActivePort`) nên chưa tự chụp DOM trình duyệt; người dùng kiểm tra trực quan ngay khi tải lại `http://localhost:5173/`.
- **Đánh giá tiêu chí nghiệm thu**: Đạt 3/3 tiêu chí kỹ thuật.

## Kết thúc

- Ngày hoàn thành: 2026-11-25. Trạng thái: `DONE`.
- Liên kết changelog: [X.14](../tracking/CHANGELOG.md#x14) · [DEC-0004](../tracking/DECISIONS.md#dec-0004).

