# X.59 — Chọn pha và nhận xét theo người trong một khung

Trạng thái: `DONE`, 2026-12-08.

## Phân tích

Người dùng chốt mẫu: bỏ thanh tua/phân đoạn riêng ở workspace thường, đưa thời gian và pha đang phát vào khung chọn pha; mỗi thẻ có số nhận xét, mở danh sách ngay bên dưới và mỗi nhận xét ghi P1–P4. Các nút mốc giờ/nhận xét tua tới đúng nội dung theo helper hiện hành. Không dùng dữ liệu minh họa của ảnh làm dữ liệu thật.

Hiện VideoAnalysisWorkspace có scrubber và feed nhận xét riêng bên phải. RallySelector dùng RallyPicker, cũng được dùng trong fullscreen. Adapter đã cung cấp playerId/playerLabel và sourceTimestampSeconds; annotatedTips lọc các khoảng bị review loại và gán rallyNumber. Phải giữ các mốc nguồn, phạm vi pha đã sửa, player ID và dữ liệu backend.

Task lõi frontend, không có đường dẫn pickleball-unified hoặc phụ thuộc repo bên cạnh. Đã đọc AGENTS và FRONTEND_GUIDELINES. Không dùng thêm thư viện hoặc asset raster trong sản phẩm.

## Kế hoạch trước code

1. Thêm helper thuần để nhóm nhận xét đã lọc vào pha và hiển thị nhãn người theo ID thật. ID rõ ràng được ưu tiên; nhãn đội chỉ hiện nhóm P1–P2/P3–P4 nếu nguồn ghi rõ, không suy từ near/far. Thiếu attribution thì ghi chưa xác định, không đoán.
2. RallySelector chứa thời gian/pha đang phát, thẻ có nút chọn pha và nút số nhận xét riêng, không lồng button. Mở một danh sách nhận xét theo pha, hiển thị timestamp/người/nội dung và chọn để gọi selectFeedback hiện có. Nhận xét không ghép được pha vẫn có mục riêng, không làm mất dữ liệu. Cuộn trái/phải và Tất cả pha giữ nguyên, ẩn scrollbar ngang ở selector thường.
3. Xóa scrubber thường và xử lý/CSS không còn dùng. Chuyển feed timestamp khỏi cột phải vào selector, giữ cài đặt/tạo lại AI/ghi chú và tổng kết khác. CurrentTime/player/frame HUD/transport/auto-skip/overlay và fullscreen native seek giữ nguyên; RallyPicker fullscreen không có props nhận xét thì giữ hành vi cũ. /testing không thay đổi.
4. Kiểm tra build và fixtures hiện có; thêm fixture có ý nghĩa cho grouping/identity label/unknown và bảo toàn tip. Chrome dữ liệu thật: số pha/nhận xét, mở/đóng, seek, chọn pha, keyboard, đổi clip/initial tip, empty/unmatched, 1280/1440/1920, fullscreen, /testing. Chụp ảnh kết quả thật, review diff và đóng task sau khi xác minh.

## Tiêu chí nghiệm thu

- Không còn scrubber riêng ở workspace thường; thời gian và pha hiện tại nằm trong một selector.
- Các thẻ ghi đúng số nhận xét thật; nhãn P1–P4/nhóm đội có nguồn, không nhầm danh tính hoặc mất tip.
- Mở danh sách, click và keyboard seek hoạt động; không có nested buttons, overflow hoặc danh sách cũ trùng.
- 26 pha/corrections/identity v15 và mọi dữ liệu phân tích không thay đổi; fullscreen và /testing vẫn hoạt động.

## Nhật ký và review

- Đã đối chiếu code/components/adapter và server5173/8420 đang chạy. Chưa sửa code hoặc dữ liệu.
- Đã đọc lại plan/code trước sửa, lưu4baseline vào ignored data/debug/x59/. PLAN_READY→IN_PROGRESS. Không đổi grouping/seek adapter gốc hoặc backend; dùng các tip đã được lọc/annotate.
- Đã thêm rallyFeedback.js và RallyFeedbackList, mở rộng RallyPicker bằng props tùy chọn; RallySelector chứa thời gian, trạng thái, count thực, danh sách theo pha và nhóm ngoài pha. VideoAnalysisWorkspace bỏ scrubber/feed cũ; giữ AI settings, regenerate, notes và tổng kết. CSS ẩn scrollbar ngang trong selector thường, giữ control fullscreen.
- IN_PROGRESS→IN_REVIEW: production build và 6 fixture scripts PASS. Fixture mới dùng hợp đồng excludedSegments snake_case của adapter; đã sửa dữ liệu fixture trước khi chạy đạt. Không sửa adapter để khớp fixture.
- Chrome đã kiểm tra 26 thẻ, tổng 8 nhận xét trong 7 pha (2,4,7,8,16,18,20), nhãn trùng playerId báo cáo, tất cả 8 seek theo resolveFeedbackSeekSeconds; mở count không tua, đóng trả focus, không nested buttons/feed trùng. Keyboard Enter/Space và chọn các pha đã sửa 2/3/4/24/25/26 đạt. Script CDP cần text cho phím Enter/Space; viewport có scrollbar hệ điều hành nên assertion overflow dùng scrollWidth <= innerWidth. Đây là điều chỉnh công cụ review, không sửa runtime. Tiếp tục kiểm tra layout/fullscreen/clip change/empty/unmatched.
- Review layout 1280/1440/1920 ở cả compact/expanded và fullscreen picker/seek đạt. Phát hiện BUG-0069 ở bước quay lại clip gốc; đã ghi bug trước sửa, IN_REVIEW→IN_PROGRESS. Điều chỉnh plan: reset lựa chọn theo videoId và đóng panel khi ID được xóa, giữ effect initial targets chạy sau reset để liên kết nhận xét từ dashboard vẫn hoạt động.
- Đã sửa BUG-0069 và review lại Chrome 16 nhóm PASS: count/player/8 feedback seeks, keyboard, corrected phases, 6 layouts, arrows, fullscreen native seek/tray, clip change hai chiều, initial selection/unknown/team/unmatched/empty của component. Dọn CSS feed cũ không còn tham chiếu; ảnh thực selector đã xem ở 1280 expanded và 1440 compact. `/testing` với tài khoản admin tải danh sách clip/controls Pass1 bình thường, có ảnh và text evidence. Fingerprint của cả 8 video khớp baseline trước task. IN_PROGRESS→IN_REVIEW; đang kiểm tra initialTipId của workspace đầy đủ và build cuối.
- Workspace đầy đủ với initialTipId PASS: nhận xét P3 trong Pha2 tự mở và video seek36,866666s, callback clear target chạy. Đã xóa harness JSX tạm khỏi frontend. Build cuối PASS (77 modules, CSS85,11kB/JS411,99kB); chạy lại feedback/integration/playback-seek fixtures đều PASS sau fix. Video-frame-clock/player-heatmap/overlay-draw fixtures đã PASS trước đó, renderer và clock không đổi. Repo không có linter/formatter script; git diff --check trên file thuộc task đạt.
- Đã review toàn bộ diff thuộc task so với4baseline, hai runtime file mới và fixture mới; kiểm tra dữ liệu cũ/rỗng/ngoài pha/nhóm/không rõ người, luồng thật và khả năng đọc báo cáo cũ. Không đổi API/schema/adapter/raw analysis/video/overlay; fingerprint8/8 khớp. Đã cập nhật FRONTEND_GUIDELINES, DEC-0028 và changelog; BUG-0069 CLOSED, không còn bug mở thuộc task. IN_REVIEW→DONE. Không commit/push.

## Bằng chứng nghiệm thu

| Tiêu chí | Kết quả |
| --- | --- |
| Một selector, không scrubber/feed trùng | Chrome kiểm DOM và ảnh thực PASS |
| Số nhận xét và danh tính đúng nguồn | 26 thẻ,8tips/7pha; từng nhãn khớp physical ID; fixture unknown/team/unmatched PASS |
| Điều hướng, bàn phím và đổi clip | 8 feedback seeks,6 pha đã sửa,Enter/Space/focus,arrows,clip reset,initialTipId PASS |
| Bố cục desktop | 1280/1440/1920 × compact/expanded,không overflow trang/panel; đã xem ảnh thực |
| Hồi quy | Build/6fixtures PASS,fullscreen seek/tray PASS,/testing smoke PASS,8fingerprints không đổi |

Evidence cục bộ không đưa vào Git: `data/debug/x59/feedback-seeks.json`, `browser.json`, `initial-target.json`, `data-integrity.json`, `selector-*.png`, `testing.png/txt`. Giới hạn: không gọi LLM/tạo lại AI hoặc lưu ghi chú trong review; các controls này được giữ và kiểm tra hiện diện, không thay backend.

File triển khai: `frontend/src/studio/VideoAnalysisWorkspace.jsx`, `components/RallySelector.jsx`, `components/RallyPicker.jsx`, `components/RallyFeedbackList.jsx`, `rallyFeedback.js`, `studio.css`, `frontend/verify-rally-feedback.mjs`.
