# X.36 — Cho phép upload Auto trong luồng xác nhận P1–P4

Trạng thái: `DONE`, 2026-12-02. Bug [BUG-0032](../tracking/BUGS.md#bug-0032), [BUG-0033](../tracking/BUGS.md#bug-0033) đã VERIFIED/CLOSED sau test và browser.

## Phân tích

- Người dùng chọn Auto mặc định, chọn video nhưng không bấm Bắt đầu được. PipelineWorkflow chặn ở disabled và startUpload; media.upload_video trả 422 cho confirm_players+auto. X.05 chỉ nhận diện sau Pass 1, nhưng X.23 yêu cầu xác nhận người trước Pass 1, tạo vòng phụ thuộc.
- Phạm vi lõi PickleIQ, không nhập repo/model mới, không thay dữ liệu clip cũ. Giữ xác nhận danh tính trước mọi job; không bỏ xác nhận để làm Auto chạy.

## Kế hoạch

1. Cho upload auto+confirm_players lưu pending như Đơn/Đôi; không khởi chạy Pass 1. Trả match_type trong upload response.
2. Thêm endpoint gợi ý thể thức trước xác nhận, lấy vài frame rải đều, chỉ đếm người trong sân hiệu chỉnh bằng PoseTracker hiện có; thiếu dữ liệu/calibration hoặc GPU đang có job thì trả chưa xác định, không đoán Singles từ 0 người. Không ghi DB hoặc tạo anchor/job.
3. Confirmation hiển thị trạng thái nhận diện, áp dụng gợi ý nếu người dùng chưa chọn tay; cho sửa gợi ý, không ghi đè lựa chọn/box người dùng. Nếu chưa rõ vẫn chọn tay tại bước này. Upload button không khóa Auto.
4. Regression API upload thực bằng clip tổng hợp, pending guard, ownership/immutable; test bộ đếm và frontend adapter/build. Kiểm tra browser Auto upload chuyển được sang xác nhận, có gợi ý Đơn/Đôi, chọn tay khi không đủ bằng chứng.

Tiêu chí: Auto upload thành công; trước xác nhận không có job; gợi ý không thay immutable ID; đơn/đôi và legacy vẫn hoạt động; giữ loading/error/resume. Không migration, rollback bằng revert mã, không xử lý lại clip cũ.

## Nhật ký và bằng chứng

- 2026-12-02: Đọc AGENTS, X.05, media/identity API và UI confirmation, frontend guidelines, test hiện có. Kế hoạch lưu trước code; triển khai chỉ trong PickleIQ.
- Đọc lại trước code 2026-12-02: giữ chuẩn xác nhận singles/doubles; Auto chỉ là yêu cầu nhận diện ban đầu, không được trở thành payload anchor không biết số người.
- Đã bỏ hai chốt chặn Auto, upload trả match_type và lưu pending/no job. Endpoint đọc `match-type-suggestion` lấy tối đa 12 frame trong 60 giây đầu, dùng pose/court hiện có; cần nhiều quan sát hai phía, không suy Singles từ không thấy người. Đang có job/CV bận, thiếu calibration hoặc model lỗi thì trả unknown, UI cho chọn tay. Explicit/confirmed dùng thể thức đã chọn, không inference/ghi DB.
- UI dùng gợi ý sau upload nhưng cho người dùng đổi, phản hồi muộn không ghi đè lựa chọn tay/box; key theo video để không mang trạng thái clip trước. Confirmation vẫn bắt buộc 2/4 box và chỉ queue sau khi lưu anchor.
- Phát hiện và ghi BUG-0033: Pass 1 có thể sửa singles đã xác nhận. Đã chặn khi có confirmed anchor, giữ thuật toán auto/correction của legacy chưa confirmed; test cả hai nhánh.

## Kiểm tra

- 53 pytest PASS: API upload thật bằng clip tổng hợp ở Auto/Đơn/Đôi, pending/no job, xác nhận sau upload, quyền sở hữu, immutable, pinned format trong Pass 1 và hồi quy identity; classifier bỏ qua mẫu yếu và trả unknown khi ít bằng chứng. Busy/missing calibration có fallback, không tạo job/anchor.
- `node frontend/verify-pickleiq-integration.mjs`, `npm.cmd run build`, diff check PASS. Không cài model hoặc dependency mới, không migration.
- GPU read-only trên original1.1.mp4 và original.mp4 (ID 1119421…): 12 mẫu/clip gợi ý doubles; xem ảnh nguồn original.mp4 thấy bốn VĐV dù metadata cũ là singles. Không sửa clip/metadata cũ và không lấy metadata đó làm nhãn chuẩn đo accuracy. Các ca singles/thiếu mẫu được kiểm tra bằng fixture, không tuyên bố kiểm chứng trên clip singles có nhãn thật.
- Browser thật: mặc định Auto + file → nút enabled → upload thành công → gợi ý Đánh đôi với bốn picker → chủ động đổi Đơn còn hai picker. DB pending và không có job trước khi xác nhận. Clip kiểm thử tên auto-upload-test.mp4 được tạo từ bản sao ngắn, không gửi video ra ngoài; xóa riêng upload kiểm thử sau kiểm tra. Evidence trong `data/debug/x36/browser-review/` (đã ignore).
- Chưa chạy Pass 1/2 thực trên upload kiểm thử vì đây là kiểm tra pre-confirmation; không thay dữ liệu kết quả hoặc công việc của người dùng. Mọi thay đổi X.35 và file untracked có từ trước giữ nguyên.
- Browser kiểm tra phản hồi Auto đến muộn: hoãn fetch gợi ý, người dùng chọn Đơn, sau đó trả gợi ý Đôi; UI vẫn giữ Đơn/hai picker. Evidence tại `data/debug/x36/race-review/`. Upload kiểm thử của cả hai ca và một lần thử harness không hoàn tất đã được xóa riêng qua API; xác minh pending/no job và nguồn clip kiểm thử trước dọn, không xóa video người dùng.
- Đã review diff API/Pass 1/UI, AST sáu file Python và diff check đạt; backend local khởi động lại bằng mã mới, frontend dev/build đạt. Không commit/push, không migration, không thêm model/dependency. [DEC-0013](../tracking/DECISIONS.md#dec-0013), [changelog](../tracking/CHANGELOG.md#x36).
- Giới hạn: gợi ý cần camera/calibration phù hợp và đủ người nhìn thấy; khi bận hoặc thiếu bằng chứng UI cho chọn tay sau upload. Không coi lựa chọn Auto là bỏ qua bước xác nhận danh tính, không cam kết nhận diện mọi clip chính xác tuyệt đối.
