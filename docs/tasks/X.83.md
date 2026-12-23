# X.83 — Thiết lập huấn luyện PickleIQ trên Linux NVIDIA

2026-12-23 · ANALYZING · Người dùng cần hướng dẫn setup và quy trình hoàn chỉnh từ hơn 30 video gốc chưa gắn nhãn, quay cố định toàn sân.

## Phân tích

- Dựa trên [X.81](X.81.md), [X.82](X.82.md), cấu hình CUDA, router nhãn và các script xuất, train, đánh giá. Máy có RTX 3090, môi trường chạy backend dùng torch CPU. SQLite mặc định chưa có video hay nhãn.
- Mục tiêu là môi trường Python riêng, hướng dẫn thực hành có bước kiểm tra ở từng giai đoạn, thử đường chạy mà không làm thay đổi server đang hoạt động, DB, video và kết quả thật. Thư mục nhập dữ liệu bên ngoài repo còn thay đổi, không dùng để huấn luyện.
- Phụ thuộc vào wheel phù hợp GPU và nguồn checkpoint. Không coi kết quả thử dữ liệu giả là độ chính xác của model thật.

## Kế hoạch

2026-12-23 · PLAN_READY

1. Tạo môi trường Python 3.12 tách riêng trong thư mục được Git bỏ qua. Cài torch và torchvision phù hợp theo bảng PyTorch, kiểm tra phép toán CUDA và các import của dự án.
2. Kiểm tra từ khâu lấy ID và xuất dataset đến train, nạp, đánh giá, bật và tắt checkpoint trên dữ liệu tạm. Giữ riêng checkpoint thử. Không tải video người dùng hay đưa dữ liệu lên mạng.
3. Viết `docs/TRAINING_LINUX.md` và cung cấp bản hướng dẫn kèm lệnh Bash, đối chiếu đường dẫn, cờ và kết quả thực tế. Cập nhật hồ sơ, changelog, trạng thái. Không sửa API hoặc schema. Có thể bỏ môi trường riêng để khôi phục.

| Tiêu chí nghiệm thu | Kiểm tra |
| --- | --- |
| Có lệnh setup Linux NVIDIA và xác nhận thiết bị thực | Thử môi trường tách riêng, ghi phần xác minh được và giới hạn mạng nếu có |
| Quy trình không lẫn nhãn, bảo vệ bản gốc | Kiểm tra phân tập, smoke test, đọc checkpoint và đánh giá bằng dữ liệu tạm |
| Người dùng làm theo được từng bước | Rà câu lệnh, liên kết, diff và các trường hợp thiếu dữ liệu |

## Nhật ký triển khai

- 2026-12-23 · IN_PROGRESS · Đã đọc lại hồ sơ và đối chiếu với mã xuất dataset, train, eval, cấu hình, khởi tạo quản trị. Chọn `.venv/` tại Git root, tách biệt backend đang chạy từ môi trường bên ngoài.
- Bổ sung `backend/scripts/train_linux.sh` để gom lệnh Bash của bước 3, tránh vô tình xuất cả tập test, dùng nhầm ID hoặc ghi đè checkpoint. Kiểm tra với ID sai, hai tập trùng nhau và lần chạy lặp trước khi phát hành. Giữ nguyên các script Python, API và cấu hình hệ thống.
- Đối chiếu [cặp wheel PyTorch](https://pytorch.org/get-started/previous-versions/) và [Model Zoo WASB](https://github.com/nttcom/WASB-SBDT/blob/main/MODEL_ZOO.md) với script tải có sẵn. [Giấy phép MIT của repo](https://github.com/nttcom/WASB-SBDT/blob/main/LICENSE.md) mô tả phần mềm. Chỉ thử tương thích cục bộ với checkpoint tennis công bố cho benchmark, không đưa trọng số vào Git hay phân phối kèm tài liệu. Kiểm tra điều kiện riêng trước mục đích khác.

## Bug

- [BUG-0114](../tracking/BUGS.md#bug-0114) · Bổ sung sửa thông báo thiết bị trong `finetune_tracknet.py` vì gây nhầm khi xác minh setup NVIDIA. Giữ nguyên thuật toán, kiểm tra hai thiết bị.

## Tự review và bằng chứng

2026-12-23 · IN_REVIEW

- Đọc toàn bộ script Bash, [hướng dẫn](../TRAINING_LINUX.md), diff của CLI Python và các dòng theo dõi X.83. Không đổi thuật toán, API, schema hay cấu hình mặc định. BUG-0114 đã đóng.
- `python3.12 -m venv .venv`, cài ban đầu qua uv, chạy lại `bash backend/scripts/train_linux.sh setup` trong môi trường đó với `DATA_DIR` tạm để kiểm tra pip, tải tệp từ nguồn chính thức và kiểm tra SHA-256. `pip check` đạt. `check` ở repo chính trả TrackNet OK trên torch 2.10.0+cu128, RTX 3090, cuda:0. Giữ tệp gốc riêng dưới `data/training/`, ngoài Git. Uvicorn thử với DB tạm trả health OK. Không thay đổi server đang chạy.
- `list` trên SQLite mặc định có 0 video lúc kiểm tra. Với 3 video giả, 6 frame mỗi video, nhãn, overlay và hiệu chỉnh tạm, chạy `export demo train01 --val val01` được 2 mẫu mỗi tập, `smoke demo`, `train demo 1 1`, `eval demo val01`, `test demo test01` thành công. Kiểm tra 6 JSON có đúng ID và số nhãn. Đã thử 10 ca từ chối gồm trùng/thiếu ID, thiếu video/nhãn, sai tập và ngăn ghi đè. Kiểm tra thêm khi chưa có DB.
- Chạy lại CLI 1 epoch sau sửa BUG-0114 với CUDA và CPU, xác nhận log thiết bị và giá trị tham số hữu hạn, có cập nhật. Nạp checkpoint trên GPU qua `TrackNetBall`, kiểm tra suy luận và trả cấu hình về không dùng TrackNet trong tiến trình tạm.
- Từ `backend/` chạy `python -m pytest -q -p no:cacheprovider app/refine/tests/test_train_eval.py app/refine/tests/test_serve_labels.py app/cv/tests/test_tracknet_roi.py app/rallyanalysis/tests/test_shot_review.py app/rallyanalysis/tests/test_contact_detect.py` đạt 25/25. `bash -n` cho script và 7 khối Bash trong hướng dẫn, liên kết, `git diff --check` và kiểm tra ZIP đều đạt.
- Đã thử trên môi trường Linux này, chưa kiểm chứng cài từ đầu chỉ bằng pip trên máy khác hoặc chạy trọn UI với video người dùng. Không dùng số đo giả để kết luận chất lượng. Không đưa checkpoint thử vào hệ thống.

## Kết thúc

2026-12-23 · DONE · [Changelog](../tracking/CHANGELOG.md) · Hoàn tất setup và kiểm tra kỹ thuật.
