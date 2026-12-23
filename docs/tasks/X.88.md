# X.88 — Đánh giá cách gắn nhãn cho video pickleball

2026-12-23 · ANALYZING · Người dùng hỏi về chất lượng công cụ hiện tại và lựa chọn thay thế.

## Phân tích

- So sánh cách gắn nhãn bóng của [PickleIQ](../TRAINING_LINUX.md) với công cụ theo dõi điểm và phân loại đoạn video. Đầu ra là tư vấn, giữ nguyên ứng dụng, server và dữ liệu.
- Đối chiếu frontend riêng ở `1c83da6` (`Workspace.jsx`, `VideoPlayer.jsx`, `LabelingPanel.jsx`) và [bộ xuất TrackNet](../../backend/scripts/export_tracknet_dataset.py). Cần phân biệt điểm người xem đã duyệt, dự đoán và nội suy.

## Kế hoạch

2026-12-23 · PLAN_READY

1. Kiểm tra cách hiển thị dấu ngắm và điểm bóng ở từng tab bằng dữ liệu giả. Đối chiếu đường đi từ điểm bóng tới tập train.
2. So sánh tài liệu chính thức của CVAT và Label Studio, nêu công việc cần thêm để dùng với PickleIQ. Không có migration, thay đổi ứng dụng hay cài dịch vụ.

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| Đề xuất thao tác khả dụng ngay | Kiểm tra mã giao diện với cùng điểm thử |
| So sánh theo loại nhãn cần cho PickleIQ | Đối chiếu cách biểu diễn điểm, nội suy và mốc thời gian với bộ xuất |

## Nhật ký triển khai

- 2026-12-23 · IN_PROGRESS · Đã đọc lại kế hoạch. Kiểm tra mã nguồn của phiên bản frontend đang dùng với dữ liệu thử tách biệt. Bộ xuất dùng `frame, x, y` từ `ball_corrections`. Chưa có bộ chuyển đổi trực tiếp từ CVAT hoặc Label Studio trong các script đã kiểm tra.
- [CVAT](https://docs.cvat.ai/docs/annotation/manual-annotation/shapes/annotation-with-points/liner-interpolation-with-one-point/) có thể nội suy một điểm giữa các khung hình mốc. [XML cho video](https://docs.cvat.ai/docs/dataset_management/formats/format-cvat/) lưu cờ keyframe, outside và occluded. [Label Studio](https://labelstud.io/tags/timelinelabels) hỗ trợ gắn loại sự kiện cho một frame hoặc một khoảng. Chỉ tham khảo tài liệu công khai, chưa thử các sản phẩm này trên trận thật.

## Bug

- [BUG-0115](../tracking/BUGS.md#bug-0115) · Lỗi hiển thị có sẵn của frontend, ghi riêng cho X.89. Phạm vi X.88 là đánh giá và tư vấn công cụ.

## Tự review và bằng chứng

2026-12-23 · IN_REVIEW

- Chạy Node.js với `node:vm` trên chính biểu thức chọn nguồn và hàm `draw()` của frontend, giả lập canvas với điểm ở frame 6. Tab Setup bỏ qua cả dấu ngắm lẫn điểm đã lưu. Pass 1 và Pass 2 đều vẽ hai trạng thái khi có bộ nhớ đệm. Đủ 6 trường hợp. [X.86](X.86.md) trước đó đã kiểm tra lưu và đọc lại nhãn qua API.
- Đề xuất ưu tiên điểm thật đã duyệt cho TrackNet. Nếu thử CVAT, so sánh trên cùng đoạn có bóng sân xa, chạm vợt và nảy, đo thời gian và đếm điểm phải sửa. Giữ riêng các điểm nội suy chưa duyệt.
- Đã rà hồ sơ, các dòng theo dõi và liên kết nội bộ. `git diff --check` đạt.

## Kết thúc

2026-12-23 · DONE · [Changelog](../tracking/CHANGELOG.md) · Hoàn tất đánh giá.
