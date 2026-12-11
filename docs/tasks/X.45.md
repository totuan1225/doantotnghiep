# X.45 — Gom thống kê vào kết quả trận đấu và thu nhỏ video

Trạng thái: `DONE`, 2026-12-04.

Người dùng yêu cầu chuyển4ô Tổng pha/Tổng cú/Quãng đường/Pha dài nhất vào Kết quả trận đấu và thu gọn khung video. Giữ đầy đủ số liệu, callback, tỷ lệ video/canvas và fullscreen; không thay backend hoặc nguồn số liệu.

## Kế hoạch

1. Di chuyển nguyên nội dung4KPI vào card Kết quả trận đấu, dùng lưới2×2 gọn; bỏ hàng KPI riêng dưới selector pha. Đặt class/aria-label riêng để không đổi KPI các màn hình khác.
2. Grid video thường dùng tối đa960px và khoảng62% vùng nội dung, cột kết quả nhận phần còn lại. Dưới1280 giữ xếp dọc. Không thu video bằng crop hoặc letterbox mới. Controls tự xuống hàng khi cột hẹp bằng container query scoped direct child, không tác động fullscreen.
3. Build/seek và frame-clock fixtures, Chrome1280/1440/1920/2560/800: đo video nhỏ đi, không overflow/control chồng;4KPI nằm trong kết quả và giữ nội dung; chọn pha/rate/mute/play/fullscreen/canvas; heatmap còn nguyên. Review diff rồi ghi bằng chứng.

Nghiệm thu: thông tin gọn và tập trung, video thường thấp hơn trên màn hình rộng; fullscreen vẫn phủ màn hình/overlay khớp, chức năng không mất. Rollback riêng diff X.45. Không migration/data/model/repo tham chiếu.

## Nhật ký

- 2026-12-04: Đã đọc lại kế hoạch trước code; chuyển IN_PROGRESS. Chuyển nguyên block JSX KPI, không tính lại số liệu hoặc đổi callback.

- 2026-12-04: ANALYZING → PLAN_READY sau đọc workspace/grid/KPI/VideoPreview và controls; kế hoạch lưu trước code.

- Triển khai di chuyển nguyên4KPI dưới tiêu đề card Kết quả trận đấu, lưới2×2 và typography gọn. Xóa block KPI khỏi cột video, không đổi biểu thức/nội dung số liệu. Grid đầu max960px/khoảng62% chiều rộng, cột phải nhận phần còn lại; màn hình hẹp vẫn xếp dọc. Container query<=700px chỉ tác động transport thường là con trực tiếp của stage; fullscreen không chịu cap/down-row này.
- IN_PROGRESS → IN_REVIEW: đã đọc toàn bộ diff thuộc task, bảo toàn diff X.23–44 có sẵn. BUG-0055 nhãn UTF8 được ghi và sửa bằng apply_patch trước nghiệm thu; nội dung4ô kiểm tra Chrome giữ nguyên sau resize. Không sửa backend/dữ liệu/model hoặc component VideoPreview.
- Build cuối PASS75modules (index-CV4lo-Lj.css/index-BWxnuTiD.js); seek/frame-clock/heatmap fixtures PASS; diff check PASS. Không thêm dependency/test implementation-mirroring.
- Chrome11nhóm PASS/errors=[]:4KPI chỉ nằm trong kết quả, đúng aria-label; viewport1280/1440/1920/2560/800 không overflow/control chồng, video16:9 và canvas khớp. Chiều rộng hình lần lượt588,86/688,05/958/958/751px; ở1920 giảm từ1217×684,56 xuống958×538,875px. Đã xem ảnh1920/1280.
- Chọn pha2 giữ video/paused/.5x/mute; fullscreen thoát/vào không cap960, canvas khớp vùng hình contain và giữa letterbox; exit về nhỏ; Play hoạt động. Heatmap, selector và section đánh giá sân còn nguyên. Lần harness đầu so canvas với outer video sai khi letterbox và headless native viewport reset, đã sửa đo vùng hình contain sau chờ resize/đặt metrics, không sửa sản phẩm để khớp test.
- IN_REVIEW → DONE sau review, BUG-0055 VERIFIED → CLOSED. Evidence ignored data/debug/x45/browser.json và layout-{800,1280,1440,1920,2560}.png. Các server trước đó không còn lắng nghe; đã khởi động riêng frontend5173/backend8420 để phục vụ bản mới. Cookie/token thử đã dọn; không commit/push.
