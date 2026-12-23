# X.82 — Lộ trình phân tích trận đấu với hơn 30 video

2026-12-23 · ANALYZING · Người dùng đã có hơn 30 video và cần thứ tự công việc để huấn luyện AI phân tích cả trận.

## Phân tích

- Dựa trên [khảo sát X.81](X.81.md), [hướng dẫn kỹ thuật](../TRAINING_PLAN.md) và mã nguồn hiện tại. Mục tiêu là chuyển từ kiểm tra điều kiện sang kế hoạch thu thập nhãn, huấn luyện và đánh giá theo đợt.
- Chưa có video trong `data/videos/`. Số tệp do người dùng cung cấp chưa xác định số trận độc lập, góc máy hoặc mức hoàn thiện nhãn. Cần tránh rò rỉ nhãn, nhầm clip đã cắt với trận đủ diễn biến và dùng kết quả từ một camera để kết luận cho mọi sân.
- Phạm vi gồm tài liệu và bảng theo dõi trống. Không nhập hoặc chuyển video, sửa ứng dụng hay train trên dữ liệu người dùng.

## Kế hoạch

2026-12-23 · PLAN_READY

1. Đối chiếu lại chỗ chia tập, ghi nhãn và cách chấm với mã. Viết `docs/TRAINING_ROADMAP_30.md` có cách phân bổ theo trận, đợt thử và điều kiện nghiệm thu. Liên kết hướng dẫn X.81.
2. Tạo bảng Excel giao riêng ngoài Git để ghi danh sách video, kiểm tra phân tập, theo dõi nhãn và kết quả đối chứng. Không lưu dữ liệu cá nhân hoặc tạo số đo giả.
3. Kiểm tra bảng bằng ví dụ tạm, rà liên kết và diff tài liệu, ghi kết quả. Không thay đổi schema hay cần migration.

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| Kế hoạch có việc bắt đầu ngay, số lượng và điều kiện chuyển bước | Đối chiếu nguồn nhãn và tính lại ví dụ chia tập, quy mô gắn nhãn |
| Bảng sử dụng được khi một trận có nhiều tệp | Mở lại tệp, kiểm tra quy tắc, công thức và dữ liệu mẫu tạm |
| Tài liệu khớp khả năng hiện tại | Đọc diff, kiểm tra đường dẫn và trạng thái |

## Nhật ký triển khai

- 2026-12-23 · IN_PROGRESS · Đã đọc lại kế hoạch và kiểm tra `export_tracknet_dataset.py`, `cv/pass2.py`, `refine/train.py`, `api/rally_analysis.py`, `pickleball_scoring.py`. Chia tập theo trận trước khi phân nhóm ID video vì trình train refine chia theo clip.
- Người dùng xác nhận chỉ có video gốc, chủ yếu camera cố định thấy toàn sân và quay liên tục. Tập trung đợt thử vào hiệu chỉnh sân, gắn nhãn từ đầu và kiểm tra chuỗi giao bóng. Bảng ghi trạng thái ban đầu và sau mỗi pha.

## Bug

- Không phát hiện bug mới thuộc phạm vi lộ trình.

## Tự review và bằng chứng

2026-12-23 · IN_REVIEW

- Đã đọc toàn bộ hướng dẫn, hồ sơ, các dòng theo dõi và kiểm tra lại đường dẫn. Tổng minh họa 20 + 5 + 5 = 30 trận. Đợt thử 5 × 10 = 50 pha, 5 × 200–300 = 1.000–1.500 điểm. Chỉ dùng các đoạn đã duyệt đủ để học đang chơi/nghỉ.
- Dùng Python và openpyxl mở lại `PickleIQ-30-video.xlsx`, kiểm tra 5 trang, vùng nhập liệu, công thức và danh sách chọn. Bản giao trống. Dùng pycel trên bản sao có dữ liệu giả đạt 13 kiểm tra, gồm phát hiện trùng mã, trận test lẫn đợt thử, hai tệp cùng trận, mã lạ, thứ tự frame, ước lượng giờ, tổng nhãn và chênh lệch số đo. Khi thử bằng pycel, điền các dòng video còn trống trong bản sao để thư viện không tính COUNTIF với điều kiện None.
- Đã kiểm tra `git diff --check`. Chưa chạy trên video thật, không tuyên bố độ chính xác hay số trận độc lập. Không thay đổi mã ứng dụng.

## Kết thúc

2026-12-23 · DONE · [Lộ trình](../TRAINING_ROADMAP_30.md) · [Changelog](../tracking/CHANGELOG.md).
