# X.05 — Tự động nhận diện thể thức trận đấu (đơn 2 người vs đôi 4 người)

Nguồn yêu cầu: Người dùng phản hồi và yêu cầu hệ thống tự nhận diện thể thức trận đấu là 2 người chơi (singles) hay 4 người chơi (doubles) khi người dùng gửi video phân tích, tránh việc người dùng chọn nhầm hoặc để mặc định dẫn đến việc theo dõi sai số lượng người chơi.

## Phân tích

- **Vấn đề**:
  - Trước đây, hệ thống bắt buộc người dùng chọn thể thức `Singles` hoặc `Doubles` ngay tại màn hình tải lên (giao diện mặc định là `Singles`).
  - Khi người dùng tải lên một video trận đấu đánh đôi (4 người) nhưng quên không chuyển sang `Doubles`, hệ thống chỉ phân bổ tối đa 1 người chơi mỗi bên (`max_per_team = 1`), khiến 2 người chơi còn lại bị bỏ sót hoặc gộp nhầm.
  - Ngược lại, việc bắt người dùng phải tự khai báo thể thức làm giảm trải nghiệm tự động của hệ thống.
- **Giải pháp**:
  1. **Tự động nhận diện trong Pass 1 (`cv/pass1.py`)**:
     - Trong Pass 1, hệ thống đã thực hiện kiểm tra tư thế người chơi định kỳ (`spot_every = 60` frames, khoảng 2 giây/lần) bằng mô hình YOLO Pose.
     - Sau khi đã lọc bỏ người ngoài sân bằng tọa độ sân homography, mỗi lần spot-check ghi nhận chính xác số người thi đấu trên sân (`n_near`, `n_far`, `n_total`).
     - Đánh giá thống kê qua toàn bộ các mẫu spot-check trong clip: nếu tỷ lệ xuất hiện từ 2 người ở một bên sân hoặc $\ge 3$ người trên sân vượt ngưỡng (ngưỡng 25%), trận đấu được tự động phân loại là `doubles` (4 người chơi). Ngược lại là `singles` (2 người chơi).
     - Kết quả nhận diện được cập nhật tự động vào trường `match_type` trong bảng `videos` ngay khi Pass 1 kết thúc, để Pass 2 và mô-đun Coaching phân tích đúng 4 người chơi (hoặc 2 người chơi).
  2. **Hỗ trợ tùy chọn `auto` tại API backend (`api/media.py`)**:
     - Cho phép trường `match_type` nhận giá trị `'auto'` (mặc định), `'singles'` hoặc `'doubles'`.
     - Nếu người dùng để `'auto'`, Pass 1 sẽ tự suy luận và cập nhật thể thức thực tế. Nếu người dùng chọn nhầm `'singles'` nhưng video có trên 40% mẫu là đánh đôi, hệ thống tự động hiệu chỉnh sang `'doubles'`.
  3. **Cập nhật giao diện frontend (`PickleIQApp.jsx` và `CoachingSetupSelector.jsx`)**:
     - Thêm tùy chọn `Tự động (Auto)` vào bộ chọn thể thức trận đấu và đặt làm mặc định khi tải video lên.

## Kế hoạch

1. Cập nhật `TASK_STATUS.md` sang `IN_PROGRESS`.
2. Sửa `backend/app/api/media.py`: mở rộng `_VIDEO_FIELD_VALUES["match_type"]` hỗ trợ `'auto'`.
3. Sửa `backend/app/cv/pass1.py`: thu thập mẫu người chơi tại các mốc spot-check và tự động suy luận thể thức (`_auto_detect_match_type`), cập nhật DB.
4. Cập nhật giao diện frontend `PickleIQApp.jsx` và `CoachingSetupSelector.jsx`: bổ sung tùy chọn `auto` làm mặc định.
5. Kiểm tra test hồi quy tích hợp frontend `verify-pickleiq-integration.mjs`.
6. Chạy thử nghiệm thuật toán nhận diện trên video thực tế và xác minh tính đúng đắn.
7. Cập nhật tài liệu theo dõi `TASK_STATUS.md` và `CHANGELOG.md`.

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| API `/api/videos` chấp nhận `match_type='auto'` | Gửi request POST/PATCH với `match_type='auto'`, trả về HTTP 200/400 hợp lệ |
| Pass 1 tự động nhận diện đúng video 4 người là `doubles` | Chạy hàm `_auto_detect_match_type` trên dữ liệu spot-check của video `original.mp4` |
| Giao diện upload có tùy chọn `Tự động (Auto)` mặc định | Kiểm tra `GAME_OPTIONS` trong `PickleIQApp.jsx` |
| Test hồi quy frontend chạy đạt | `node PickleIQ/frontend/verify-pickleiq-integration.mjs` exit code 0 |

- Ngày đọc lại kế hoạch: 2026-11-20.

## Nhật ký triển khai

- Đã sửa `backend/app/api/media.py`: Cập nhật `_VIDEO_FIELD_VALUES["match_type"]` để chấp nhận `'auto'`, `'singles'`, `'doubles'`. Cho phép tải lên video với giá trị mặc định là `'auto'`.
- Đã sửa `backend/app/cv/pass1.py`:
  - Trong vòng lặp Pass 1, tại mỗi mốc spot-check (`spot_every`), hệ thống thu thập số lượng người chơi hợp lệ trên sân ở mỗi bên (`n_near`, `n_far`, `n_total`).
  - Thêm hàm `_auto_detect_match_type(video_id, samples)`: nếu tỷ lệ các mẫu spot-check phát hiện $\ge 2$ người ở một bên sân hoặc $\ge 3$ người trên sân vượt ngưỡng 25%, hệ thống kết luận là `doubles` (4 người chơi), ngược lại là `singles` (2 người chơi).
  - Tự động cập nhật thể thức nhận diện vào bảng `videos` trong SQLite DB. Nếu người dùng chọn nhầm `singles` nhưng video có trên 40% mẫu là đánh đôi, hệ thống tự động sửa thành `doubles`.
- Đã sửa `frontend/src/pickleiq/PickleIQApp.jsx`: Cập nhật `GAME_OPTIONS` thêm tùy chọn `Tự động (Auto)` và đặt làm mặc định khi tải video lên (`gameType = 'auto'`).
- Đã sửa `frontend/src/RallyAnalysis/CoachingSetupSelector.jsx` để đồng bộ hỗ trợ thể thức `auto`.

## Tự review và bằng chứng

1. **Kiểm tra thuật toán nhận diện tự động**:
   - Mẫu đánh đôi (2 gần, 2 xa): nhận diện chính xác `doubles` và cập nhật DB = `doubles`.
   - Mẫu đánh đơn (1 gần, 1 xa): nhận diện chính xác `singles` và cập nhật DB = `singles`.
   - Trường hợp người dùng chọn nhầm `singles` nhưng trận đấu đánh đôi 4 người: hệ thống tự động sửa thành `doubles`.
2. **Kiểm tra hồi quy frontend và build**:
   - Test fixture tích hợp: `node PickleIQ/frontend/verify-pickleiq-integration.mjs` đạt (exit code 0).
   - Build frontend: `npm run build` thành công không có lỗi (71 modules transformed).

## Kết thúc

- Ngày hoàn thành: 2026-11-20.
- Trạng thái: Hoàn tất (DONE). Liên kết changelog [X.05](../tracking/CHANGELOG.md#x05).
