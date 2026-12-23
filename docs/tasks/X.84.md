# X.84 — Đưa quy trình huấn luyện vào mục lục tài liệu PickleIQ

2026-12-23 · ANALYZING · Người dùng yêu cầu lưu quy trình setup và train trong `docs/`.

## Phân tích

- [X.83](X.83.md) đã có hướng dẫn Linux. Hai tài liệu trước đó dẫn đến ví dụ chạy Python riêng và mô tả môi trường CPU lúc khảo sát. Cần chỉ rõ điểm bắt đầu cho Linux NVIDIA và cách tìm kết quả mà không trộn thư mục của hai cách chạy.
- Đối chiếu [CLI Linux](../../backend/scripts/train_linux.sh), [bộ train](../../backend/scripts/finetune_tracknet.py) và [bộ đánh giá](../../backend/scripts/eval_ball_filter.py). Đầu vào là video đã tải và nhãn từ người xem. Đầu ra cần mô tả gồm bản chia tập, trọng số, log và báo cáo.

## Kế hoạch

2026-12-23 · PLAN_READY

1. Tạo `docs/README.md` để dẫn tới hướng dẫn chạy, chia dữ liệu và thiết kế huấn luyện. Liên kết từ `TRAINING_PLAN.md` và `TRAINING_ROADMAP_30.md` đến quy trình Linux.
2. Bổ sung `TRAINING_LINUX.md` với mục lục, nơi lưu đầu ra, theo dõi, đánh giá và xử lý lỗi. Giữ phạm vi trong tài liệu, không thay đổi chương trình hay dữ liệu.
3. Rà diff và liên kết, kiểm tra cú pháp lệnh và đối chiếu trợ giúp. Không cần migration.

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| Tìm được quy trình chính từ thư mục và tài liệu liên quan | Kiểm tra liên kết tương đối và mục lục |
| Làm rõ các lệnh, tệp đầu ra và giới hạn của mô hình | Đối chiếu mã hiện hành, trợ giúp CLI, kiểm tra Bash và diff |

## Nhật ký triển khai

- 2026-12-23 · IN_PROGRESS · Đã đọc lại kế hoạch và đối chiếu lệnh với trợ giúp CLI, mẫu 3 frame, cấu trúc tệp và cách tính sai số với mã nguồn. Giữ lại số liệu lịch sử của khảo sát X.81 và ghi rõ thời điểm.

## Bug

- Không phát hiện lỗi mới thuộc phạm vi tài liệu.

## Tự review và bằng chứng

2026-12-23 · IN_REVIEW

- Đã đọc các thay đổi của mục lục, ba tài liệu huấn luyện, hồ sơ và dòng theo dõi. Đối chiếu tên tệp, tập validation/test, cách tính số điểm mất trong dung sai ±1 frame và cách quay về cấu hình cũ với mã.
- Kiểm tra bằng Python các đường dẫn nội bộ và 6 liên kết mục lục. `bash -n` đạt cho script và 9 khối lệnh. `bash backend/scripts/train_linux.sh --help` khớp 8 lệnh. `git diff --check` đạt. Chỉ thay đổi tài liệu, không chạy lại huấn luyện. Bằng chứng chạy thử GPU nằm trong [X.83](X.83.md).

## Kết thúc

2026-12-23 · DONE · [Changelog](../tracking/CHANGELOG.md).
