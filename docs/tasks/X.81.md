# X.81 — Khảo sát điều kiện huấn luyện PickleIQ

2026-12-23 · ANALYZING · Người dùng muốn biết cần chuẩn bị gì để huấn luyện hệ thống phân tích video thành một sản phẩm có model riêng.

## Phân tích

- Mục tiêu là đối chiếu đường xử lý video với các bộ huấn luyện có sẵn, kiểm kê dữ liệu và đề xuất lộ trình có thể kiểm chứng. Phạm vi tư vấn, không sửa ứng dụng, tải trọng số hoặc chạy huấn luyện trên video người dùng.
- Xem [kiến trúc](../CONTEXT.md), [đặc tả](../PASS1_PASS2_SPEC.md), [kế hoạch tích hợp](../KE_HOACH_TICH_HOP_DAY_DU_5_REPO.md), pipeline, router gắn nhãn, mã train và test trên cây làm việc hiện tại. Đầu vào gồm cấu hình, số đếm SQLite và nhãn tham chiếu. Đầu ra là đánh giá mức sẵn sàng và kế hoạch thử nghiệm.
- Rủi ro gồm nhầm dữ liệu lịch sử với dữ liệu có trên máy, dùng dự đoán làm nhãn chuẩn, lẫn trận giữa các tập và nhầm model đã train với model đang chạy.

## Kế hoạch

2026-12-23 · PLAN_READY

1. Đọc các nhánh Pass 1, Pass 2, refine, cú đánh, tính điểm, giao diện nhãn, cấu hình và CLI. So sánh dữ liệu được đọc lúc train và lúc suy luận.
2. Kiểm kê SQLite chỉ đọc, file tham chiếu, video, trọng số, GPU và PyTorch. Thử các CLI qua `--help`, kiểm tra quy trình xuất và đọc dữ liệu bằng mẫu giả trong thư mục tạm, chạy test liên quan.
3. Ghi hướng dẫn [chuẩn bị huấn luyện](../TRAINING_PLAN.md), rà soát hướng dẫn và cập nhật hồ sơ, changelog, bảng trạng thái. Không thay đổi API, schema hoặc tham số, không cần migration.

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| Mô tả đúng khả năng và giới hạn hiện có | Đối chiếu router, pipeline, từng bộ huấn luyện với nơi dùng kết quả |
| Nêu rõ khoảng trống dữ liệu và môi trường | Đếm theo nguồn, đối chiếu tệp và thiết bị với môi trường Python |
| Hướng dẫn thử nghiệm, tránh lẫn nhãn và chọn được tiêu chí đo | Kiểm tra tùy chọn CLI, dữ liệu giả, test, đường dẫn và diff |

## Nhật ký triển khai

- 2026-12-23 · IN_PROGRESS · Đã đọc lại kế hoạch, đối chiếu với backend ở `669713b` kèm thay đổi cục bộ, gồm `hw_profiles.json`. Đối chiếu `src/AppRoot.jsx` và `src/api.js` của frontend cùng workspace ở `1c83da6`. Thư mục submodule tại repo chính chưa khởi tạo. Không đưa thành phần bên ngoài vào dự án.

- Đã xác nhận phím đánh dấu trong `src/Workspace.jsx`. Đã kiểm kê dữ liệu, thử tách tập, huấn luyện một bước và đánh giá trên dữ liệu giả độc lập, rồi viết hướng dẫn cả phương án ghép các model và phương án mạng nhiều đầu ra.

## Bug

- Không phát hiện lỗi mới thuộc tài liệu. Giới hạn nạp BounceGRU đã được mô tả trong [kiểm toán nhãn](../LABELING_FEEDBACK_AUDIT.md). Ghi lại theo mã hiện tại, không thay đổi đường chạy.

## Tự review và bằng chứng

2026-12-23 · IN_REVIEW

- Đã đọc toàn bộ [hướng dẫn](../TRAINING_PLAN.md), hồ sơ mới và các dòng theo dõi riêng của X.81. Khớp thứ tự nguồn bóng trong Pass 2, nguồn nhãn/overlay của từng bộ train, các cờ bật model và giới hạn của registry.
- Chạy Python với SQLite `mode=ro`, đếm 5 bảng dữ liệu đều trống. Kiểm tra JSON xác nhận 445 cặp video–frame trên 3 ID, phân bố 299/144/2. `nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv` thấy RTX 3090 24576 MiB. Python 3.12 trong `../.env-run` có torch CPU, CUDA chưa khả dụng.
- Đối chiếu `--help` của 7 script trong `backend/scripts/` và 2 module `backend.app.refine.train`, `backend.app.refine.evaluate`. Từ `backend/` chạy `python -m pytest -q -p no:cacheprovider app/refine/tests/test_train_eval.py app/refine/tests/test_serve_labels.py app/cv/tests/test_tracknet_roi.py app/rallyanalysis/tests/test_shot_review.py app/rallyanalysis/tests/test_contact_detect.py` đạt 25/25.
- Với `DATA_DIR` tạm, tạo ba video giả mỗi video 6 frame và checkpoint khởi tạo ngẫu nhiên. `export_tracknet_dataset.py` xuất 2 mẫu train và 2 validation, loại hẳn clip test. Đã xác nhận thứ tự frame, tọa độ, kích thước và mặt nạ nhãn. Chạy `finetune_tracknet.py --epochs 1 --batch-size 1 --limit-train 1 --limit-val 1` với tệp giả, trọng số thay đổi. Nạp lại bằng `TrackNetBall`, suy luận được trên clip thứ ba. `eval_ball_filter.py` xuất JSON cho cả `classical` và `tracknet` với hiệu chỉnh và overlay giả.
- `git diff --check`, kiểm tra đường dẫn, hàng rào mã Markdown và cờ của 7 lệnh minh họa đạt. Đây là bằng chứng về đường chạy. Chưa tải checkpoint bên ngoài, huấn luyện trên GPU hoặc đo độ chính xác video thật. Các bước đó cần dữ liệu có quyền sử dụng và nằm ngoài phạm vi khảo sát.

## Kết thúc

2026-12-23 · DONE · [Changelog](../tracking/CHANGELOG.md) · Hoàn tất đánh giá điều kiện huấn luyện.
