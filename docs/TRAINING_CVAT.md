# Gắn nhãn bóng bằng CVAT

## Tải video đầu tiên

1. Giữ kết nối IDE với server. Mở [PickleIQ - TrackNetV2](http://localhost:8080/projects/1). Nếu trình duyệt không vào được, mở **Ports → Forward a Port**, nhập `8080` và dùng địa chỉ local mà IDE cấp, thêm `/projects/1`. Giữ cổng ở chế độ riêng tư.
2. Trên server, mở `data/private/cvat-login.txt` trong IDE. Nhập giá trị `username` và `password` ở **Sign in**. Tài khoản CVAT độc lập với tài khoản PickleIQ.
3. Trong dự án, bấm **+ → Create a new task** hoặc mở [trang tạo task](http://localhost:8080/tasks/create?projectId=1). Đặt tên có mã trận, ví dụ `M01_set1`. Kiểm tra dòng **Project labels will be used**.
4. Trong **My computer**, kéo một video gốc vào ô chọn tệp. Giữ mặc định để lấy đủ các frame từ đầu đến cuối. Bấm **Submit & Open**, chờ xử lý xong rồi mở **Job #…**. Mỗi task dùng một video. Nên thử một clip ngắn trước khi làm cả trận.

CVAT chạy riêng. Tải lên đây không kích hoạt Pass 1, Pass 2 hay train. Để phân tích trận bằng PickleIQ, dùng [trang phân tích](http://localhost:5173/testing) với tài khoản PickleIQ. Trên server hiện tại chưa cài dịch vụ tự gắn nhãn bằng AI cho CVAT.

## Chấm tâm bóng

- Chọn **Points → ball**, đặt **Number of points** bằng `1`. Dùng **Shape** để chấm một frame. Với đoạn nhìn thấy bóng liên tục, dùng **Track** và đặt mốc tại tâm bóng khi đổi hướng. Xem [cách CVAT nội suy một điểm](https://docs.cvat.ai/docs/annotation/manual-annotation/shapes/annotation-with-points/liner-interpolation-with-one-point/).
- Mỗi frame chỉ có một tâm bóng. Rà kỹ các frame trước, trong và sau khi chạm vợt hoặc nảy. Dùng **Outside** khi bóng biến mất. Không ước đoán vị trí bị che. Nhấn **Ctrl+S** thường xuyên.
- Dùng **Tag** nếu muốn đánh dấu sự kiện. `hit` là chạm vợt, `bounce_in` và `bounce_out` là nảy trong hoặc ngoài sân, `rally_start` và `rally_end` là đầu và cuối pha. Các thẻ này không tạo mẫu huấn luyện vị trí bóng.

## Đưa nhãn đã rà soát vào TrackNet

Sau khi rà soát và lưu tất cả job của **từng task**, chọn **Actions → Export task dataset** và định dạng **CVAT for video 1.1**. Tắt **Save images**. Tải ZIP ở **Requests** và lưu vào thư mục riêng trên server. [XML của CVAT](https://docs.cvat.ai/docs/dataset_management/formats/format-cvat/) chứa thông tin mốc. Bộ xuất chỉ lấy điểm `ball` có `source=manual`, `keyframe=1`, `outside=0`, `occluded=0`. Việc rà soát do người gắn nhãn thực hiện. Script không kiểm tra trạng thái phê duyệt job.

Ghép mỗi ZIP hoặc `annotations.xml` với đúng video gốc, giữ tên tệp. Có thể dùng trực tiếp bản MP4 CVAT lưu trên server. Tìm theo tên tệp đã tải, ví dụ `find /srv/pickleiq-cvat/state/data/data -type f -path '*/raw/M01.mp4'`. Thư mục dữ liệu có thể khác số task. Đối chiếu file gốc nếu có tên trùng. Script kiểm tra tên, kích thước ảnh, dải frame và tổng số frame. Các kiểm tra này không xác nhận được nội dung của hai video khác nhau có cùng thông số.

Chia theo trận trước khi xuất. Mọi clip cùng trận cần ở cùng tập, kể cả khi cắt hoặc đổi định dạng. Giữ riêng các trận kiểm thử cuối. Ví dụ dưới đây dùng hai video khác trận và các ZIP đã đặt trong `data/private/cvat/`. Chạy từ Git root, thay đường dẫn bằng tệp thật. Lặp lại `--train` hoặc `--val` nếu có thêm video.

```bash
.venv/bin/python backend/scripts/export_cvat_tracknet.py cvat_v1 \
  --train data/private/cvat/M01.mp4 data/private/cvat/M01.zip \
  --val data/private/cvat/M02.mp4 data/private/cvat/M02.zip
bash backend/scripts/train_linux.sh smoke cvat_v1
```

Kiểm tra số mẫu và `data/training/cvat_v1/dataset/manifest.json`. Khi đã đủ nhãn, chạy `bash backend/scripts/train_linux.sh train cvat_v1` để tạo `model.pt`. Mỗi lần xuất cần tên mới. Bộ xuất bỏ qua nội suy, ngăn trùng task hoặc tệp giống hệt và từ chối nhiều điểm hợp lệ trên một frame. Nó không ghi vào SQLite. Các lệnh `list`, `export`, `eval` và `test` trong [quy trình Linux](TRAINING_LINUX.md) dùng ID video PickleIQ nên không nhận ID của CVAT. Model đang chạy không tự thay đổi.

## Vận hành trên server hiện tại

[CVAT Community v2.87.0](https://github.com/cvat-ai/cvat/releases/tag/v2.87.0) do Supervisor quản lý bằng tài khoản hệ điều hành riêng. Dịch vụ nghe trên `127.0.0.1:8080`. Không cần giữ terminal chạy. Kiểm tra từ server bằng các lệnh sau.

```bash
cd /srv/pickleiq-cvat
bin/svc supervisor status
curl -fsS 'http://127.0.0.1:8080/api/server/health/?format=json'
```

Chưa cấu hình tự khởi động khi reboot. Nếu Supervisor riêng của CVAT đã dừng, từ `/srv/pickleiq-cvat` chạy `bin/svc /usr/bin/supervisord -c "$PWD/supervisor.conf"` rồi kiểm tra lại. Để dừng chủ động khi không có người đang làm việc và hàng đợi trống, dùng `bin/svc supervisor shutdown`. Giữ nguyên thư mục `state/` chứa cơ sở dữ liệu, khóa và video. Sao lưu riêng trước khi thay máy hoặc xóa môi trường.
