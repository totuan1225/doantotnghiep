# X.48 — Bỏ khoảng trống dưới bộ chọn pha

Trạng thái: `DONE`, 2026-12-04.

Ảnh người dùng cho thấy khoảng trống dưới selector, trước heatmap. Hàng grid chính cao theo cột kết quả+nhận xét, còn analytics ở section kế tiếp. X.47 chỉ xếp độc lập bên trong analytics nên chưa giải quyết khoảng trống giữa hai section.

## Kế hoạch

1. Gom toàn bộ workspace vào hai stack chung: trái video/selector/heatmap/cự ly; phải kết quả/mốc nhận xét/vùng cú đánh+tổng kếtAI. Di chuyển nguyên JSX, không tạo lại video/state hay sửa dữ liệu.
2. Xóa grid analytics riêng, giữ trục/cap960/gutter16 và một cột responsive hiện có. Heatmap trực tiếp sau selector, cự ly sau heatmap, vùng+AI tiếp tục trong cùng card X.47.
3. Build/seek/heatmap fixtures và Chrome800/1280/1440/1920: gap selector→heatmap16px dù cột phải cao hơn, nội dung đúng1lần/không tràn, seek/rate/mute/fullscreen và heatmap còn hoạt động. Review diff/tracking.

Nghiệm thu: không chờ chiều cao cột nhận xét để hiển thị heatmap; các chức năng/thông tin và hai trục không đổi. Chỉ layout frontend, rollback riêng X.48, không API/data/model/job/migration. BUG-0059 ghi trước sửa.

## Nhật ký

- 2026-12-04: Đã đọc lại kế hoạch và đối chiếu các closing wrapper trước code; chuyển IN_PROGRESS. Chỉ chuyển nguyên các block card vào stack chính, không sửa state/props/số liệu.

- 2026-12-04: ANALYZING → PLAN_READY sau đọc lại cấu trúc hai grid trong workspace và ảnh người dùng. Yêu cầu tiếp tục thu gọn bố cục đã được ủy quyền trong các lượt trước.

- Triển khai di chuyển nguyên heatmap/cự ly vào stack trái chính và vùng+AI vào stack phải chính; xóa analytics grid riêng và selector CSS không còn dùng. Hai stack dùng gap16px, giữ grid axes/cap960/controls và state/callback hiện hành. Không đổi API/backend/dữ liệu.
- IN_PROGRESS → IN_REVIEW sau đọc diff JSX/CSS. Build PASS75modules (index-ClNX9Ri7.css/index-BYySG4f8.js), seek/heatmap fixtures PASS, diff check PASS. Không thêm dependency hoặc test lặp implementation.
- Chrome9nhóm PASS/errors=[]:800/1280/1440/1920 gap selector→heatmap16px, không overflow; chỉ1grid chứa đầy đủ nội dung đúng cột, thử tăng min-height card nhận xét lên1000px không đẩy heatmap; mở selector đầy đủ vẫn gap16px. Seek/.5x/paused/videoRef/KPI và fullscreen controls đạt. Min-height test đã restore. Đã xem no-blank-1920.png, đúng vùng lỗi người dùng chỉ ra.
- IN_REVIEW → DONE; BUG-0059 VERIFIED → CLOSED. Evidence ignored data/debug/x48/browser.json và no-blank-{800,1280,1440,1920}.png. Cookie/token thử đã dọn, serverdev giữ chạy, không commit/push.
