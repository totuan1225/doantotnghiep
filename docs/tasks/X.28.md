# X.28 — Bảo đảm mốc nhận xét AI có đại diện cho mọi người chơi có ứng viên hợp lệ

Nguồn yêu cầu: Người dùng báo phần nhận xét AI của `original1.1.mp4` không có Player 4.

## Phân tích

- Mục tiêu: Khi báo cáo có tối đa 8 mốc nhận xét, không để một người chơi có ứng viên lỗi thực sự bị mất hoàn toàn khỏi danh sách chỉ vì model bỏ qua ứng viên của họ.
- Đã kiểm tra clip `b24a034c36b5437090a2e7f1b274df89` qua API local. Trận là đôi; `coaching-debug` có 15 ứng viên được chọn cho LLM: P1=5, P2=4, P3=4, P4=2. P4 có hai ứng viên lỗi `transition` tại 158.17s và 251.43s.
- Báo cáo đã lưu chứa 8 timestamp tips: P1=4, P2=2, P3=2, P4=0. `general_feedback` vẫn có đủ P1–P4. Do đó tracking và phân bổ shortlist hoạt động; model bỏ qua cả hai mốc P4, và hậu xử lý hiện tại không bù phần thiếu.
- Phạm vi dự kiến: `backend/app/rallyanalysis/coaching.py`, test coaching hiện có, sổ bug/task/changelog. Không đổi schema hay dữ liệu Pass 2.

## Kế hoạch

1. Ghi nhận bug BUG-0020 trước khi sửa.
2. Sau khi nhận kết quả LLM, kiểm tra độ phủ người chơi trong các timestamp tips; nếu người chơi có ứng viên lỗi hợp lệ nhưng bị model bỏ hết, dùng một ứng viên lỗi xếp hạng cao nhất của người đó làm mốc dự phòng theo mẫu category hiện có.
3. Giữ trần 8 tips, không trùng giây hiển thị, và ưu tiên ít nhất một mốc cho mỗi người chơi đủ điều kiện trước khi phân bổ các vị trí còn lại.
4. Xác minh logic độ phủ và báo cáo trạng thái clip live sau khi backend nạp bản sửa.

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| Khi LLM bỏ toàn bộ tip của P4 nhưng P4 có ứng viên lỗi được chọn, báo cáo có ít nhất một tip gắn P4 | Gọi API tạo lại báo cáo và kiểm tra phân bố người chơi |
| Tổng số tip không quá 8; không trùng giây hiển thị; nội dung fallback lấy từ template category có sẵn | Kiểm tra API báo cáo đã lưu |
| Không tạo tip cho người chỉ có ứng viên `below_threshold` | Kiểm tra điều kiện eligibility trong hậu xử lý |

- Migration: không cần.
- Ngày đọc lại kế hoạch trước khi code: 2026-11-27.

## Nhật ký triển khai

- 2026-11-27: Ghi nhận BUG-0020 trước khi sửa. Thêm `_ensure_player_tip_coverage()` trong `coaching.py`: chỉ tính người chơi có ứng viên thực sự vượt ngưỡng; nếu model bỏ toàn bộ mốc của người đó, chèn tip dự phòng theo category template; ưu tiên một mốc/người chơi trước khi lấp các vị trí còn lại, tối đa 8 và không lặp giây hiển thị.
- Kiểm tra cú pháp module bằng `python -m py_compile app/rallyanalysis/coaching.py` từ `backend/`: thành công.
- Tạo lại báo cáo live cho `b24a034c36b5437090a2e7f1b274df89` qua `deepseek-v4.1-flash`, `strict=true`: API trả 8 tips phân bố P1=3, P2=2, P3=2, P4=1. P4 có tip `transition` tại 251.43s. GET sau đó xác nhận báo cáo đã lưu có 8 mốc ở 8 giây khác nhau và `general_feedback` đủ P1–P4.
- Không chạy automated test theo hướng dẫn cấp phiên.

## Bug

- [BUG-0020](../tracking/BUGS.md#bug-0020), trạng thái `CLOSED`.

## Tự review và bằng chứng

- Đã đối chiếu logic mới với ca live: P4 có ứng viên lỗi thật ở 158.17s và 251.43s; báo cáo cũ có P4=0. Báo cáo sau sửa giữ một ứng viên P4 bằng template category `transition` khi model bỏ qua.
- Đã kiểm tra cú pháp Python và xác minh báo cáo sau khi lưu qua API.

## Kết thúc

- Ngày hoàn thành: 2026-11-27.
- Changelog: [X.28](../tracking/CHANGELOG.md#x28). Bug: [BUG-0020](../tracking/BUGS.md#bug-0020).
