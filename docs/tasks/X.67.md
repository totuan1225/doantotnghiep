# X.67 — Bỏ nút Phân tích mới và chọn video trùng trên thanh topbar

Trạng thái: `DONE`, 2026-12-09. Nguồn: người dùng yêu cầu bỏ nút `Phân tích mới` và dropdown chọn video ở thanh topbar bên trên vì khu vực bên dưới (Phòng Phân Tích Video AI) đã có sẵn.

## Phân tích

- Phạm vi: thanh topbar của Studio tại [StudioApp.jsx](../../frontend/src/studio/StudioApp.jsx), giữ nguyên [VideoAnalysisWorkspace.jsx](../../frontend/src/studio/VideoAnalysisWorkspace.jsx) (vẫn giữ dropdown `Chọn clip đã phân tích` và nút `Phân tích video mới` ở subheader bên dưới), giữ nguyên `/testing`, `/admin`, `.studio-clip-select` trong `studio.css`, backend và dữ liệu.
- Đã đọc `AGENTS.md`, `FRONTEND_GUIDELINES.md`, `StudioApp.jsx`, `VideoAnalysisWorkspace.jsx`, `OverviewDashboard.jsx`, `ClipsLibrary.jsx` và `Sidebar.jsx`.

## Kế hoạch

1. Xóa `<select aria-label="Chọn clip hiện tại">` và nút `Phân tích mới` khỏi `.studio-topbar-right` trong [StudioApp.jsx](../../frontend/src/studio/StudioApp.jsx), giữ nguyên `LIVE LOCAL` và cụm tài khoản người dùng.
2. Chạy các script kiểm tra frontend (`verify-*.mjs`), `npm.cmd run build` và `git diff --check`.
3. Kiểm tra module đang phục vụ trực tiếp trên `:5173` xác nhận topbar không còn hai phần tử trên và subheader bên dưới vẫn đầy đủ chức năng.

| Tiêu chí nghiệm thu | Kết quả |
| --- | --- |
| Thanh topbar không còn dropdown chọn clip và nút `Phân tích mới` | Đạt — diff `StudioApp.jsx` bỏ hoàn toàn 2 phần tử khỏi `.studio-topbar-right`; Vite `:5173` trả HTTP 200 với `studio-clip-select=False` |
| Hàng subheader bên dưới vẫn còn `Chọn clip đã phân tích` và `Phân tích video mới` | Đạt — `VideoAnalysisWorkspace.jsx` trả HTTP 200 vẫn giữ `studio-clip-select=True` và `onStartUpload=True` |
| Không vỡ build, fixtures hay `/testing` | Đạt — 6 script Node fixtures và `npm.cmd run build` (77 modules) PASS |

## Nhật ký và tự review

- 2026-12-09: Đã xóa `<select aria-label="Chọn clip hiện tại">` và nút `Phân tích mới` khỏi `.studio-topbar-right` trong [StudioApp.jsx](../../frontend/src/studio/StudioApp.jsx). `readyClips` vẫn được dùng cho thống kê sidebar, `startFreshUpload` và `hydrateReadyClip` vẫn giữ cho các màn hình con.
- Đã review diff `frontend/src/studio/StudioApp.jsx`, không phát hiện thay đổi ngoài phạm vi; không chỉnh backend, DB hay `/testing`.
- Lệnh kiểm tra đã chạy:
  - `node verify-pickleiq-integration.mjs`, `verify-overlay-draw.mjs`, `verify-playback-seek.mjs`, `verify-player-heatmap.mjs`, `verify-rally-feedback.mjs`, `verify-video-frame-clock.mjs` → **PASS** (6/6).
  - `npm.cmd run build` → **PASS** (`77 modules`, `1.20s`).
  - `git diff --check -- frontend/src/studio/StudioApp.jsx` → **PASS**.
  - Kiểm tra HTTP `:5173/src/studio/StudioApp.jsx` và `:5173/src/studio/VideoAnalysisWorkspace.jsx` → **200 OK** (đã xác nhận module served không còn `studio-clip-select` ở `StudioApp.jsx` và vẫn giữ ở `VideoAnalysisWorkspace.jsx`).
- Ghi chú: chưa mở thao tác trực tiếp trên tab trình duyệt đang bật (`localhost:5173`); người dùng chỉ cần tải lại trang (F5) để thấy topbar mới qua Vite dev server. Không commit/push.

## Kết thúc

- 2026-12-09: Hoàn tất X.67. [Changelog](../tracking/CHANGELOG.md#x67--bỏ-nút-phân-tích-mới-và-chọn-video-trùng-trên-topbar).
