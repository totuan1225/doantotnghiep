# X.90 — Thiết lập CVAT Community cho PickleIQ

2026-12-23 · ANALYZING · Người dùng chọn dùng CVAT sau [đánh giá X.88](X.88.md).

## Phân tích

- Mục tiêu là mở được trang CVAT, có dự án gắn nhãn bóng và đường đưa điểm đã duyệt vào quy trình TrackNet. Giữ nguyên server, video, các phiên và SQLite của [X.86](X.86.md). Chỉ đưa video đã được xác nhận vào dự án.
- Docker CLI có mặt nhưng không kết nối được daemon và không tạo được user namespace. Máy có Python 3.12, Ubuntu 24.04. Chọn chạy các thành phần CVAT độc lập từ bản phát hành, tài khoản hệ điều hành riêng và cổng loopback. Không đổi quyền container.
- Đã xem [mã và giấy phép MIT](https://github.com/cvat-ai/cvat/tree/v2.87.0), cấu hình Compose, Django, [định dạng nhãn](https://docs.cvat.ai/docs/dataset_management/formats/format-cvat/) và [bộ xuất hiện có](../../backend/scripts/export_tracknet_dataset.py). Rủi ro gồm nhầm video, nhãn nội suy, lệch frame, trùng điểm, lộ thông tin đăng nhập và nhập dữ liệu sai nguồn.

## Kế hoạch

2026-12-23 · PLAN_READY

1. Chuẩn bị chương trình và cấu hình riêng ngoài Git. Xác minh bản tải về. Khởi tạo PostgreSQL, hàng đợi và cache, OPA, API, worker và giao diện của CVAT. Giới hạn truy cập qua IDE.
2. Tạo tài khoản và dự án riêng, bộ nhãn điểm và sự kiện. Thử vòng tải video giả, tạo, lưu, đọc, xuất nhãn và xóa dữ liệu thử. Kiểm tra cổng và quyền truy cập.
3. Chuẩn bị đường xuất điểm bóng từ CVAT sang tập train riêng, kiểm tra frame gốc và loại dự đoán chưa duyệt. Viết hướng dẫn trong `docs/`, kiểm tra với dữ liệu thử. Xác minh PickleIQ, diff và cập nhật hồ sơ.

| Tiêu chí nghiệm thu | Kiểm tra |
| --- | --- |
| CVAT dùng được qua IDE, dự án và tài khoản sẵn sàng | HTTP, đăng nhập, trình duyệt và API |
| Có thể gắn nhãn video và dùng điểm với TrackNet | Thử với video giả và nhãn có tọa độ biết trước |
| Không thay đổi DB và dịch vụ PickleIQ | Dùng DB riêng, kiểm tra lại API, cổng, quyền và file ngoài Git |

Không cần migration PickleIQ. Để quay lui, dừng các tiến trình riêng của CVAT, bảo toàn DB, video, khóa và nhãn trên ổ đĩa.

## Nhật ký triển khai

- 2026-12-23 · IN_PROGRESS · Đã đọc lại kế hoạch và kiểm tra cấu hình của bản v2.87.0. Sử dụng `/srv/pickleiq-cvat` riêng. Không dùng quyền Docker hoặc đổi cấu hình dịch vụ đã chạy.
- Người dùng chọn tự tải video. Dự án số 1 chỉ có nhãn và hướng dẫn. Đã kiểm tra hai MP4 tổng hợp trong một dự án tạm riêng, từ tải video, giải mã và xem job tới lưu nhãn và xuất ZIP. Bản xuất XML video 1.1 ghi cả điểm rời và điểm theo dõi trong `track`.
- Đối chiếu lại bước 3 trước khi sửa mã. Tách phần tạo bộ ba frame trong `backend/scripts/export_tracknet_dataset.py` để dùng chung. Thêm `backend/scripts/export_cvat_tracknet.py` nhận từng cặp video gốc và XML hoặc ZIP theo train/val. Kiểm tra bộ lọc và lỗi đầu vào trong `backend/app/tests/test_cvat_tracknet.py`, chạy smoke với dữ liệu tạm và viết `docs/TRAINING_CVAT.md`.
- Bổ sung xử lý [BUG-0116](../tracking/BUGS.md#bug-0116) trong hàm tạo bộ ba dùng chung. Khi ghi JPEG thất bại cần dừng, tránh báo xuất thành công với đường dẫn ảnh không có trên ổ đĩa.
- Kiểm tra bước 3 phát hiện [BUG-0117](../tracking/BUGS.md#bug-0117). Cổng 8420 và phiên tmux X.86 không còn hoạt động. Bổ sung sao lưu trạng thái hiện tại và khởi động lại bằng script GPU X.86 khi hàng đợi trống. Không hoàn nguyên bản DB nào.
- Đã mở dự án qua helper của IDE. Xóa ba task tổng hợp và dự án thử sau khi kiểm tra. Dự án chính không có task tại thời điểm bàn giao. Đã thêm [hướng dẫn](../TRAINING_CVAT.md) và [DEC-0035](../tracking/DECISIONS.md). Cấu hình, tài khoản, video, ZIP và checkpoint thử ở ngoài Git.

## Tự review và bằng chứng

2026-12-23 · IN_REVIEW

- Đối chiếu SHA-256 manifest máy amd64 và từng lớp của `cvat/server` và `cvat/ui` v2.87.0. `bin/svc manage check`, `bin/svc supervisor status` và health của CVAT đạt, 12 tiến trình RUNNING. API liệt kê dự án thiếu phiên trả 401 và đăng ký mới bị chặn 403. Thông tin đăng nhập nằm trong tệp riêng 0600 được Git bỏ qua.
- Playwright Chromium đăng nhập, thấy sáu nhãn, mở form đã chọn dự án. Tải MP4 giả qua My computer trong dự án tạm, Submit & Open tạo job 0–59. Mở job và nhận chunk, annotations qua HTTP 200. Thử bằng API với hai MP4 giả 640×360, 30 fps, mỗi clip 60 frame. Lưu và đọc lại điểm, track, tag và xuất cả hai ZIP. Kiểm tra số task bằng API sau dọn dẹp. Helper IDE trả 0, có kết nối mới tới 8080. Chưa quan sát màn hình người dùng. Không cài Nuclio, API model tự gắn nhãn không có dịch vụ.
- Đặt `DATA_DIR` tạm, chạy `.venv/bin/python backend/scripts/export_cvat_tracknet.py cvat_v1` với hai cặp MP4 và ZIP chia train/val. Mỗi clip giữ đúng frame 5, 10, 14 tại (307,140), (312,140), (316,140). Không lấy điểm nội suy, khuất, outside, nguồn auto hay tag. Hai lần xuất giống nhau, 18 JPEG. `bash backend/scripts/train_linux.sh smoke cvat_v1` chạy thành công một epoch trên RTX 3090, một mẫu mỗi tập. Đọc lại được checkpoint riêng. Không đo độ chính xác trên trận thật.
- Từ `backend/`, `../.venv/bin/python -m pytest -q app/tests/test_cvat_tracknet.py app/cv/tests/test_tracknet_roi.py` đạt 21 test, gồm cả ca ghi JPEG lỗi và luồng lấy nhãn PickleIQ cũ.
- `curl` trả 200 ở 5173 cho `/`, `/testing`, `/api/health`, ở 8420 cho `/api/health` và ở 8080 cho dự án và health. SQLite `quick_check` đạt. So với snapshot ngay trước khi chạy lại backend, không mất hoặc đổi bản ghi cũ trong users, videos, jobs, rally_labels, ball_corrections và overlays. Không tìm thấy nguyên nhân ban đầu khiến phiên tmux kết thúc.
- Đã rà diff, file mới, liên kết nội bộ và lệnh trong hướng dẫn. `git diff --check` và `bash -n` cho hai script vận hành đạt. Dọn clip, ZIP, checkpoint và trình duyệt thử. Kiểm tra lại HTTP sau khi dọn. Hai bug đã đóng.

## Kết thúc

2026-12-23 · DONE · [Changelog](../tracking/CHANGELOG.md). CVAT sẵn sàng nhận video qua IDE. Cần khởi động lại dịch vụ thủ công sau reboot.
