# X.85 — Đọc lại bộ tài liệu huấn luyện PickleIQ

2026-12-23 · ANALYZING · Người dùng yêu cầu đọc lại toàn bộ tài liệu training.

## Phân tích

- Phạm vi gồm [mục lục](../README.md), [kế hoạch kỹ thuật](../TRAINING_PLAN.md), [lộ trình 30 video](../TRAINING_ROADMAP_30.md), [hướng dẫn Linux](../TRAINING_LINUX.md) và hồ sơ X.81–X.84. Kết quả là bản tóm tắt cho người dùng.
- Cần phân biệt các quy mô thử nghiệm, dữ liệu mẫu, trọng số gốc và kết quả trên trận thật. Giữ nguyên hướng dẫn, mã nguồn và dữ liệu.

## Kế hoạch

2026-12-23 · PLAN_READY

1. Đối chiếu quy mô chia tập, nhãn và cách đánh giá với các script xuất dữ liệu, train, chấm điểm và Pass 2.
2. Xác định trạng thái dữ liệu và GPU bằng `list` và `check` của [script Linux](../../backend/scripts/train_linux.sh). Không chạy huấn luyện.
3. Kiểm tra liên kết, lệnh và phần thay đổi trong hồ sơ theo dõi. Không thay đổi API hay dữ liệu lưu trữ.

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| Nêu đúng đợt thử cho hơn 30 video và giới hạn của TrackNetV2 | Đọc ba hướng dẫn, hồ sơ liên quan và đối chiếu mã |
| Phân biệt môi trường đã chạy thử với dữ liệu thực có thể huấn luyện | Đối chiếu đầu ra CLI và tệp cục bộ |

## Nhật ký triển khai

- 2026-12-23 · IN_PROGRESS · Đã đọc lại kế hoạch. [X.81](X.81.md) nêu thử đường chạy với 3 trận. [X.82](X.82.md), [X.83](X.83.md) và [X.84](X.84.md) hướng dẫn chọn 3 trận train và 2 validation trong đợt đầu, giữ riêng test.
- [Bộ xuất](../../backend/scripts/export_tracknet_dataset.py) lấy frame và tọa độ trong `ball_corrections`. [Bộ train](../../backend/scripts/finetune_tracknet.py) chỉ tính lỗi ở frame có tọa độ. [Pass 2](../../backend/app/cv/pass2.py) ưu tiên điểm sửa và track ngoài, nên cần lưu dự đoán trên bản sạch trước khi dùng nhãn đối chứng.

## Bug

- Không phát hiện bug mới trong quy trình được đọc. Các số liệu về môi trường và thử nghiệm từ các phiên trước chỉ phản ánh thời điểm ghi nhận.

## Tự review và bằng chứng

2026-12-23 · IN_REVIEW

- Với 30 trận độc lập, ví dụ chia 20/5/5. Đợt đầu 5 trận gồm khoảng 50 pha và 1.000–1.500 điểm bóng. Đối chiếu [mã chấm](../../backend/scripts/eval_ball_filter.py) xác nhận phải xét cả tỷ lệ mất dấu trong dung sai ±1 frame và sai số tâm trên các điểm có dự đoán.
- `bash backend/scripts/train_linux.sh check` trả `TrackNet OK 2.10.0+cu128 NVIDIA GeForce RTX 3090 cuda:0` với đầu vào giả. Lệnh `list` trả 0 video. SQLite mặc định mở chỉ đọc có 0 nhãn bóng và 0 nhãn pha. Có 445 cặp video–frame trong [tệp tham chiếu](../../reference_data/ball_gt.json), chưa có `model.pt` trong `data/training/`. Chưa đo độ chính xác trên trận thật.
- Đã rà phần thay đổi của X.85. Python kiểm tra liên kết nội bộ, `bash -n` kiểm tra script và 13 khối Bash, `--help` khớp các lệnh trong hướng dẫn Linux. `git diff --check` đạt.

## Kết thúc

2026-12-23 · DONE · [Changelog](../tracking/CHANGELOG.md).
