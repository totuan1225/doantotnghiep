# X.44 — Màu heatmap xanh–vàng–đỏ và vùng loang mềm

Trạng thái: `DONE`, 2026-12-04.

Người dùng cung cấp ảnh mẫu heatmap: viền xanh lam/cyan, vùng xanh lá/vàng và tâm đỏ, loang mềm. Chỉ đổi renderer/palette/legend frontend; giữ tọa độ, histogram, coverage, thời gian, thang chung giữa VĐV và mọi controls X.43. Không dùng imagegen vì đây là renderer code-native.

## Kế hoạch

1. Dùng thang5mốc xanh lam/cyan/xanh lá/vàng/đỏ, zero trong suốt. Nội suy mật độ trên canvas trước khi áp màu để giữ tâm đỏ và viền mềm; không blur các màu đã tô gây xỉn màu. Memoize ảnh khi dữ liệu/người đổi.
2. SVG đặt ảnh heatmap dưới vạch sân và vùng chọn ô; tooltip tiếp tục lấy raw seconds, legend cùng palette và nhãn rõ đỏ=hiện diện lâu hơn. Không đổi scope/API/backend.
3. Chạy fixture heatmap/build, Chrome ảnh thật P1/P4/toàn trận/pha, ẩn/hiện/chọn ô và kiểm tra resize. Review diff và ghi kết quả trước DONE.

Nghiệm thu: màu giống hướng ảnh mẫu, không lộ ô vuông, vùng trống trong suốt; có chú giải thống nhất; dữ liệu/playback không đổi. Rollback riêng renderer/color diff; không migration/reprocess. Không tham khảo mã từ repo ngoài.

## Nhật ký

- 2026-12-04: Đọc lại kế hoạch trước sửa; PLAN_READY → IN_PROGRESS. Giữ smooth/raw hiện tại, chỉ nội suy ảnh hiển thị từ smooth và áp palette sau nội suy.

- 2026-12-04: ANALYZING → PLAN_READY. Đã đọc renderer/CSS/fixture và đối chiếu X.43; kế hoạch lưu trước code.

- Renderer nội suy bilinear mật độ smooth trên canvas12px/ô rồi mới áp palette5mốc xanh lam/cyan/xanh lá/vàng/đỏ; zero trong suốt, alpha tăng theo mật độ. SVG dùng ảnh bên dưới vạch sân/vùng chọn ô. useMemo theo model/player nên di chuột/timeupdate không tạo lại ảnh; không thay histogram hay API. Legend dùng chính heatColor để tránh lệch màu CSS.
- IN_PROGRESS → IN_REVIEW: review toàn bộ diff3file frontend và giữ raw/maximum/coverage/bins như X.43. Không phát hiện bug mới. Fixture heatmap/build/diff PASS; build75modules index-BW2ttkYg.css/index-xZ8UF8VP.js.
- Chrome7nhóm PASS/errors=[]: ảnhPNG mật độ, legend xanh→đỏ, chuyển P1/P4 giữ video/time/pause, quay lạiP1 giữ nguyên textcoverage; pha5, chọn ô bằng phím, ẩn/hiện,800px không overflow. Đã xem ảnh thật heatmap-match-p1.png, tâm đỏ/viền xanh loang mềm theo ảnh mẫu. Evidence ignored data/debug/x44/browser.json và PNG.
- IN_REVIEW → DONE sau kiểm tra. Cookie/token thử đã dọn; serverfrontend/backend giữ chạy. Không đổi backend/dữ liệu/phân tích hoặc commit/push.
