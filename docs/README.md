# Tài liệu PickleIQ

## Huấn luyện từ video trận đấu

**[Tải video lên CVAT](http://localhost:8080/tasks/create?projectId=1)** để gắn nhãn trong dự án PickleIQ. Đặt tên trận, chọn video ở **My computer** rồi bấm **Submit & Open**. Xem [hướng dẫn CVAT](TRAINING_CVAT.md) để đăng nhập, chấm tâm bóng và xuất dữ liệu cho TrackNet.

[Hướng dẫn Linux và GPU NVIDIA](TRAINING_LINUX.md) trình bày cách cài môi trường, huấn luyện, đánh giá và thử model trong Pass 2.

Nếu mới có video gốc từ camera cố định, hãy thử trước với **5 trận độc lập**. Dùng 3 trận để học và 2 trận để chọn cấu hình. Giữ riêng các trận kiểm thử cuối cùng. Model đầu tiên dự đoán vị trí bóng. Muốn tính điểm cả trận, cần kiểm chứng thêm người đánh, diễn biến và kết quả từng pha.

| Bạn cần làm gì? | Tài liệu |
| --- | --- |
| Tải video lên CVAT, chấm tâm bóng và xuất nhãn cho TrackNet | [Gắn nhãn bằng CVAT](TRAINING_CVAT.md) |
| Chia hơn 30 video, dự trù công gắn nhãn, chọn các pha cần duyệt | [Lộ trình theo từng đợt](TRAINING_ROADMAP_30.md) |
| Cài PyTorch hỗ trợ CUDA, chạy thử và tìm `model.pt` | [Quy trình TrackNetV2 trên Linux](TRAINING_LINUX.md) |
| Chọn phần cần train tiếp và so sánh với thuật toán sẵn có | [Kế hoạch kỹ thuật cho toàn hệ thống](TRAINING_PLAN.md) |
| Xem cách PickleIQ theo dõi bóng hoặc nhận kết quả từ bộ theo dõi khác | [Nhận diện bóng](BALL_DETECTION.md) · [Tích hợp bộ theo dõi](BALL_TRACKER_INTEGRATION.md) |

## Kiến trúc và kiểm chứng

- [Tổng quan mã nguồn](CONTEXT.md) · [Hồ sơ phần cứng](HW_PROFILES.md)
- [Pass 1 và Pass 2](PASS1_PASS2_SPEC.md) · [Cách xác định ranh giới pha](PASS1_PASS2_RALLY_BOUNDARIES.md)
- [Độ tin cậy của thống kê](METRIC_QUALITY.md) · [Bản đồ vị trí người chơi](PLAYER_HEATMAP.md)
- [Trạng thái công việc](tracking/TASK_STATUS.md) · [Lịch sử thay đổi](tracking/CHANGELOG.md) · [Sổ lỗi](tracking/BUGS.md)
