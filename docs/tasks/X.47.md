# X.47 — Đưa tổng kết AI vào khoảng trống dưới vùng đánh bóng

Trạng thái: `DONE`, 2026-12-04.

Người dùng yêu cầu chuyển phần Tổng kết huấn luyện AI lên khoảng trống ngay phía trên, bên dưới Phân bổ vùng đánh bóng. Giữ đầy đủ4VĐV/nội dung và lưới2×2, không tạo lại báo cáo.

## Kế hoạch

1. Gom Tổng kết AI vào card vùng đánh bóng, có đường phân cách nhẹ dưới tổng điểm chạm; bỏ card AI riêng phía dưới.
2. Hàng phân tích dùng hai cột xếp độc lập: trái heatmap + sơ đồ cự ly, phải vùng đánh bóng + tổng kết AI. Giữ cùng trục/gutter X.46 và video cap960; bỏ ép chiều cao các thẻ để không tạo khoảng trống thay thế. Dưới1280 xếp dọc, giữ toàn bộ nội dung/controls.
3. Build/heatmap fixture, Chrome800/1280/1440/1920: AI chỉ xuất hiện một lần, nằm ngay dưới vùng đánh bóng không có khoảng trống lớn; số người/nội dung giữ nguyên, hai cột cùng trục, heatmap/KPI/seek còn hoạt động. Review diff và ghi evidence.

Chỉ di chuyển JSX/layout, không sửa data/API/backend/model hoặc phát sinh job AI. Rollback riêng X.47. BUG-0058 ghi trước sửa. Bản mới ưu tiên chiều cao tự nhiên cho mỗi cột thay ép các hàng cao bằng nhau của X.46.

## Nhật ký

- 2026-12-04: Đọc lại kế hoạch trước sửa; chuyển IN_PROGRESS. Di chuyển nguyên JSX feedback, giữ toàn bộ expression/callback. Hai cột cùng trục, không còn ép chiều cao zone bằng heatmap.

- 2026-12-04: ANALYZING → PLAN_READY, đã đọc workspace và đối chiếu ảnh khoảng trống trong card vùng đánh bóng.

- Triển khai gom nguyên feedback JSX vào studio-shot-zones qua vùng studio-coaching-summary, ngăn bằng border-top/padding16px; bỏ card/hàng tổng kết riêng. Trái là stack heatmap+cự ly gap16px, phải vùng+AI, grid align-items:start nên thẻ không bị stretch thành khoảng trống. Nội dung/expressions giữ nguyên, không phát sinh job AI.
- IN_PROGRESS → IN_REVIEW: đọc lại diff JSX/CSS, giữ trục/gutter và responsive X.46; không sửa backend/dữ liệu/điều khiển. Build75modules PASS (index-BE2_-Vw3.css/index-CD7-FgOK.js), fixture heatmap/diff check PASS.
- Chrome8nhóm PASS/errors=[]: AI xuất hiện đúng1lần bên trong vùng đánh bóng, đủ4người;1280/1440/1920/800 cùng trục với main/video và không overflow, gap từ tổng điểm chạm tới phầnAI16px, cự ly bám dưới heatmap16px; nội dung feedback giữ nguyên qua resize. Hàng/card riêng cũ đã bỏ; seek giữvideo/paused/KPI, đổi P4heatmap hoạt động. Đã xem ảnh compact-1920.png, đúng vị trí khoảng trống người dùng yêu cầu.
- IN_REVIEW → DONE; BUG-0058 VERIFIED → CLOSED. Evidence ignored data/debug/x47/browser.json, compact-{800,1280,1440,1920}.png. Cookie/token thử đã dọn; serverdev tiếp tục chạy, không commit/push.
