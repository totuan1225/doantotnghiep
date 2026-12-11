# X.73 — Khôi phục thống kê có dữ liệu bằng hiệu chỉnh ảnh và nhận diện cú chạm

Trạng thái: `IN_PROGRESS`, 2026-12-10. Đã đọc lại kế hoạch trước code. Người dùng báo bảng trống sau X.72. Guard chỉ chặn công bố sai đã không hoàn thành mục tiêu thống kê hữu ích; phải xử lý nguồn đo.

## Phân tích và kế hoạch trước code

- Repo PickleIQ; đã đọc AGENTS/quality/X.70–72 và mã public summary/court/contact. Không nhập repo/model ngoài, không spawn agents. Giữ dirty tree và24ranges hiện tại.
- Snapshot/fingerprint9clip/refine và source media, không sửa raw hoặc global calibration. Dùng ảnh gốc/pose/bóng đã đo để fit hiệu chỉnh riêng cho phép đo thống kê. Generic local line search/refit từ homography gần đúng, xác nhận baseline/kitchen/sidelines trên ảnh khác trước dùng, không hardcode video/corners vào runtime.
- Nhận diện cú chạm bằng quỹ đạo ảnh đo được trước/sau và quan sát wrist/paddle vicinity; loại predicted, nhặt/cầm bóng/bounce/posepeak đơn lẻ, debounce và attribution/team continuity. Lưu frame/provenance/confidence để source audit. Khi chưa đủ bao phủ, hiển thị số nhận diện/ước tính đúng nhãn thay vì biến thành tổng chính xác hoặc trảrỗngtoànbảng.
- Xác minh đủ pha trước khi tính điểm: đối chiếu 24 span đang chọn với toàn bộ Pass 1 overlay, các raw window bị refine loại, và khoảng trống giữa hai span. Pha bị lỗi vẫn là pha thật nếu có diễn biến rally; chỉ loại đoạn không diễn ra rally. Hoạt động bóng đáng ngờ ngoài span chỉ tạo cờ cần rà soát, không tự cộng pha hoặc điểm.
- Mở rộng outcome từ terminal quan sát có calibration phù hợp và kiểm tiếp diễn, không gán thắng từ vị trí cuối. Dùng bounce/net/ball-out event chỉ khi quan sát được và có thể chiếu lại bằng calibration kiểm vạch; giữ unknown khi không phân biệt được phía đánh lỗi. Cho phép AI đề xuất trước và người dùng duyệt các pha còn mơ hồ; không bắt nhập lại pha đã có bằng chứng.
- Chỉ công bố tỷ số trận khi phase coverage đã được rà đủ, mọi pha thật có winner, và trạng thái đầu ván/thể thức tính điểm đã biết. Nếu clip mở giữa ván, cần điểm/lượt giao bóng lúc đầu. Tỷ lệ pha thắng có bằng chứng tiếp tục là thống kê riêng, không gọi là điểm trận.
- Tích hợp public summary/adapter/UI/export cùng nguồn; giữ quality/unknown cho phần thật sự không thể đo, không lấy lại131/190/56bằngfallback. Dựng cache ảnh/measurements theoinputsignature, stale cache không dùng; staging/rollback trước publish nếu lưu artifact.
- Tests meaningful: linefit sai/camera khác, handflight vsbounce/body/predicted, source continuity/occlusion/held reset, team switch, quality partial/estimated, API/export一致. Source review các event và ảnh hiệu chỉnh clip8;9fingerprints/bounds giữ nguyên. Node/build/browser thực; cập nhật hợp đồng/docs/bugs.

## Tiêu chí

1. Có thống kê từ nguồn đo thực (đặc biệt cú đánh/quãng đường) để thay các ô trống không cần thiết; không tuyên bố100% khi chỉước tính.
2. Hiệu chỉnh có kiểm ảnh độc lập; số cú có event frames xem được và đối chiếu nguồn, không xem crossing=hit.
3. UI/export hiển thị cùng dữ liệu và độ tin cậy; không tính điểm từ danh sách pha nếu timeline còn khoảng có dấu hiệu rally chưa được gán; 24rally/9clipraw không bị sửa ngoàiýmuốn.
4. Không đóng task chỉ vì ẩn số hoặc tests số họcxanh; ghi rõ giới hạn còn lại và kết quả source validation.

## Source probe trước runtime

Probe local Chamfer fit từ H gần đúng trên3ảnh, validateảnhthứ4khôngdùngfit: corners gần y810→881, far218→231–234;8line template gồmcentre/kitchen/sideline. Paint support mới tấtcả≥.86, ảnhholdout≥.91; đã xem ảnh overlay xanh khớpvạch, đỏcũlệch. Không dùng quad/timestamp này trongruntime; sẽ dùng fractional sourceframesvàalgorithmchung. ChỉreprojectmeasurementcxyquaH mới, không sửa raw/global calibration.

Điều chỉnh kế hoạch trước code: coverageđoquãngđườngđược cộngtrênphầnthậtđãtheodõi và hiểnthị coverage/partial thayvì một đoạn thiếu làm mấttoànbộsum; khôngnối gap hoặc gọi partiallàtổngđầyđủ. Cú chạm cần sourceaudit từngevent, khôngđổi lại131bằngfallback.

Điều chỉnh phạm vi theo yêu cầu người dùng 2026-12-11: không tính tỷ số chỉ từ danh sách pha đã lọc nếu có thể đã bỏ sót rally. So sánh toàn bộ Pass 1 crossing timeline với selected spans, đưa các cụm tín hiệu ngoài span vào danh sách rà soát; không tự biến chúng thành rally. Từ các observed hit/bounce event, cho phép đề xuất winner khi ảnh được chiếu qua measurement homography đã kiểm tra và không có dấu hiệu rally tiếp diễn. Studio có luồng review từng pha/khoảng nghi vấn, trạng thái điểm đầu và luật tính điểm; lưu lựa chọn trong localStorage theo video. Tỷ số chỉ hiện là đã xác nhận khi người dùng rà toàn clip, chốt đủ winner và trạng thái đầu ván. Đây là UI review local, chưa đồng bộ quyết định sang export/API.

## Nhật ký triển khai 2026-12-11

- Đọc lại 24 selected spans của `videopick8.mp4`, 24 refine records/20 record verdict `rally` và Pass 1 overlay toàn video. Có nhiều cụm crossing ngoài selected spans; chúng có thể là tracking nhiễu hoặc đoạn bị bỏ sót, nên không đủ căn cứ tự cộng điểm. Đây là lý do bắt buộc rà timeline trước khi chốt.
- Thêm `rally_coverage.audit_rally_coverage`: nhóm từ 3 Pass 1 crossings trở lên ngoài span + padding thành review candidate; output chỉ là cảnh báo, không tự thêm rally.
- Winner inference bổ sung measured bounce events chiếu bằng homography hiệu chỉnh vạch; yêu cầu event và bóng quan sát, phạt rõ ngoài biên hoặc double bounce cùng nửa sân, và veto nếu có tiếp diễn. Giữ unknown khi không đủ bằng chứng.
- Adapter truyền `rally_metrics`, evidence, match type, coverage và scorer sang Studio. Thêm `ScoreReviewPanel`: chốt winner, rà các khoảng tín hiệu ngoài span, thêm pha thật bị bỏ sót, nhập trạng thái điểm/lượt giao ban đầu, chọn side-out/rally scoring. Lựa chọn được lưu theo video trong trình duyệt hiện tại.
- Source query sau đổi coverage: 24 selected spans; 4/24 winner proposals (2 terminal ảnh cũ + 2 measured observed-bounce), 20 unknown. 8 gap candidates sau chiếu lại bóng Pass1 bằng homography fit/holdout; raw `cross` cũ cho14 candidate và bị giảm còn8 khi loại các điểm ngoài sân/sai phía. Toàn video có dấu hiệu chưa được rà hết nên scorer không trả tỷ số final.
- Build `npm.cmd run build` PASS (78 modules); `python -m py_compile` 3 backend modules PASS; `git diff --check` không lỗi whitespace (chỉ cảnh báo đổi CRLF bình thường). Không chạy pytest. Chưa kiểm tương tác browser của panel.
- Chưa đóng BUG-0096/task: cần review interaction browser, source review các 8 gap candidates và xác nhận endpoint/export có nên nhận score review. Local review hiện không đồng bộ API/export và chưa chứng minh mọi outcome detector đúng.
