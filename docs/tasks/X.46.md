# X.46 — Căn cùng trục các khối phân tích

Trạng thái: `DONE`, 2026-12-04.

Ảnh người dùng cho thấy các hàng dùng tỉ lệ cột khác nhau: video62%/cap960px, heatmap8/4, sơ đồ sân5/7. Đường chia cột bị nhảy, một số nội dung bị đẩy xuống do justify-content:space-between trong card stretch.

## Kế hoạch

1. Dùng cùng class/grid cho ba hàng video–kết quả, heatmap–vùng cú đánh và sân–đánh giá. Mở override span cho col5/7 để cùng trục với col8/4. Hai cột cân bằng, trái vẫn cap960px; đánh giá VĐV2×2 để không dồn thành cột dài. Giữ toàn bộ controls/nội dung.
2. Thống nhất gutter16px, giữ các card trong từng hàng thẳng mép trên/dưới; căn nội dung đầu thẻ, bỏ space-between gây khoảng trống giữa heading và nội dung. Responsive cùng chuyển1cột dưới1280, không sửa các màn hình khác.
3. Build và Chrome800/1280/1440/1920/2560: đo x/width/gap mép thẻ giữa các hàng, không overflow; giữ heatmap/selector/KPI và playback/fullscreen. Review diff và ghi evidence.

Nghiệm thu: cột trái/phải ở các hàng cùng trục, gutter đồng nhất, không có header/nội dung bị đẩy rời nhau; số liệu/chức năng không đổi. Chỉ frontend layout, không API/data/model/migration. Rollback riêng diff X.46.

## Nhật ký

- 2026-12-04: Đọc lại kế hoạch trước code, chuyển IN_PROGRESS. Dùng class grid đã có trên hai hàng phía dưới; giữ stretch mép thẻ trong hàng, chỉ căn lại nội dung đầu thẻ.

- Sau ảnh Chrome đầu: trục đã khớp nhưng giữ62% làm cột AI chỉ346–407px ở1280/1440, bốn thẻ dồn một cột khiến sân bị kéo cao/trống. Cập nhật kế hoạch trước chỉnh tiếp: chia đều hai cột (trái vẫn max960), feedback2×2, dưới650 một cột. Không giảm cỡ chữ hoặc ẩn nội dung để ép vừa.

- 2026-12-04: ANALYZING → PLAN_READY, đã đọc workspace/CSS và đối chiếu ảnh. BUG-0056 ghi trước sửa.

- Triển khai cùng studio-analysis-layout cho cả3hàng, override span5/7 như8/4; grid chia đều phần khả dụng (trái vẫn cap960px), gap16px. Các card trong hai hàng phân tích stretch thẳng mép trên/dưới; bỏ space-between để nội dung bám đầu. Feedback grid2×2, dưới650px một cột. Không đổi số liệu hoặc callback.
- IN_PROGRESS → IN_REVIEW: review toàn bộ diff thuộc task và quan hệ media/container queries; giữ mọi diff trước. BUG-0057 đo được HUD chồng nút khi cột hẹp, đã ghi/sửa query<=600px chuyển HUD xuống48px; không ẩn nội dung và không ảnh hưởng fullscreen.
- Build cuối PASS75modules (index-BIQxDYwy.css/index-B7lZStwD.js); heatmap/seek fixtures PASS, diff check PASS. Chrome14nhóm/errors=[]:5viewport800/1280/1440/1920/2560 cùng trục x/width giữa3hàng, gap16px khi2cột, mép trên/dưới2hàng dưới khớp<1px, không overflow; HUD/nút không giao ở cả5viewport. KPI/heatmap còn nguyên, seek/.5x/paused và fullscreen controls đạt.
- Đã xem ảnh1920 và1280 để chỉnh layout, sau đó chạy lại Chrome với bố cục cân bằng/2×2 và HUD cuối. Evidence ignored data/debug/x46/browser.json, aligned-{800,1280,1440,1920,2560}.png. Không thêm test sao chép CSS; hình học/interactions xác minh trên trình duyệt thật.
- IN_REVIEW → DONE; BUG-0056/0057 VERIFIED → CLOSED. Cookie/token thử đã dọn, serverdev giữ chạy; không sửa backend/data/model, không commit/push.
