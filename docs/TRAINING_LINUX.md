# Huấn luyện TrackNetV2 trên Linux với GPU NVIDIA

Mục tiêu của lần chạy đầu là tạo `data/training/v1/model.pt` để tìm tâm bóng trong video pickleball. [Script Linux](../backend/scripts/train_linux.sh) đọc video và nhãn đã lưu qua `/testing`. Mỗi mẫu gồm ba frame liên tiếp. Model học tọa độ tâm bóng ngay cả khi điểm được đánh dấu là chạm vợt hoặc nảy bóng. Phân loại sự kiện và tính điểm cần được huấn luyện hoặc kiểm chứng riêng.

| Bước | Kết quả cần có |
| --- | --- |
| [1. Chuẩn bị GPU](#1-chuẩn-bị-gpu) | TrackNet chạy được trên CUDA |
| [2. Mở giao diện](#2-mở-giao-diện-gắn-nhãn) | Đăng nhập được `/testing` bằng tài khoản ADMIN |
| [3. Gắn nhãn](#3-từ-video-gốc-đến-nhãn) | Mỗi video có ID và nhãn tâm bóng |
| [4. Xuất và train](#4-xuất-và-train) | Có danh sách chia tập, log và checkpoint |
| [5. Đánh giá](#5-đánh-giá-độc-lập) | Có kết quả so sánh ba phương pháp trên cùng video |
| [6. Chạy thử](#6-chạy-thử-trong-ứng-dụng) | Pass 2 nạp đúng checkpoint và có thể quay lại cấu hình cũ |

## 1. Chuẩn bị GPU

Chạy Bash ở Git root có `backend/` và `package.json`. Nếu dùng bản tải xuống, đặt script tại `backend/scripts/train_linux.sh`. Chuẩn bị Python 3.12 có venv, driver NVIDIA, curl, sha256sum, kết nối mạng cho lượt setup và Node.js kèm npm cho giao diện. Cài trong bản checkout riêng nếu `.venv/` ở Git root đang phục vụ dự án khác.

```bash
nvidia-smi
python3.12 --version
bash backend/scripts/train_linux.sh setup
bash backend/scripts/train_linux.sh check
```

`setup` tạo hoặc dùng lại `.venv/`, cài phụ thuộc và [PyTorch 2.10.0 với torchvision 0.25.0 cho CUDA 12.8](https://pytorch.org/get-started/previous-versions/). Script tải trọng số tennis từ [WASB-SBDT Model Zoo của NTT](https://github.com/nttcom/WASB-SBDT/blob/main/MODEL_ZOO.md) về `data/training/wasb_tracknetv2_tennis.pth.tar`, kiểm tra SHA-256 theo bản đã thử và chạy suy luận trên GPU. Nếu tải lỗi, tải thủ công **TrackNetV2 → Tennis** từ nguồn trên vào đúng vị trí, sau đó chạy lại `check`. Kiểm tra quyền dùng khi cần phân phối lại.

Kết quả mong đợi là `TrackNet OK ... cuda:0` kèm tên GPU. Nếu chỉ thấy CPU, kiểm tra trình điều khiển, Python trong `.venv` và bản torch. Tránh cài thêm `backend/requirements.txt` có chỉ mục Intel XPU vào môi trường này. Khi đã cài xong, những lần sau có thể bắt đầu từ `check`. Lệnh này kiểm tra suy luận với đầu vào giả. Muốn biết độ chính xác cần chấm trên video có nhãn ở bước 5.

## 2. Mở giao diện gắn nhãn

Nếu đã có ứng dụng đang chạy và tài khoản ADMIN, vào `/testing` rồi làm bước 3. Dùng cùng `DATA_DIR` giữa backend và script. Nếu đặt biến này, dùng đường dẫn tuyệt đối trong mọi terminal và thay `data/` ở các ví dụ. Không chạy hai backend cùng lúc trên một SQLite.

**Máy mới, terminal 1**. Cần email chưa đăng ký và mật khẩu riêng ít nhất 10 ký tự để tạo ADMIN lần đầu. Bỏ hai dòng `read` và dòng `export BOOTSTRAP...` nếu đã có ADMIN.

```bash
export HW_PROFILE=cuda PASS2_BALL=1 TRACKNET_ENABLED=0 TRACKNET_WEIGHTS=""
export STORAGE_BACKEND=local RUN_PROCESSING=1
read -rp "Email quản trị > " BOOTSTRAP_ADMIN_EMAIL
read -rsp "Mật khẩu quản trị > " BOOTSTRAP_ADMIN_PASSWORD && echo
export BOOTSTRAP_ADMIN_EMAIL BOOTSTRAP_ADMIN_PASSWORD
.venv/bin/python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8420
```

Sau khi tạo tài khoản, bỏ hai biến bằng `unset BOOTSTRAP_ADMIN_EMAIL BOOTSTRAP_ADMIN_PASSWORD` trước lần khởi động tiếp theo. Nếu email đã đăng ký, cơ chế này giữ nguyên quyền và mật khẩu. Không cần khóa API LLM để train bóng.

**Mở terminal 2 tại Git root.** Nếu dùng repo frontend riêng, bỏ lệnh submodule và thay `frontend` bằng đường dẫn repo đó, ví dụ `../doadoantotngh2`.

```bash
git submodule update --init -- frontend
npm --prefix frontend ci
npm --prefix frontend run dev -- --host 127.0.0.1
```

Mở `http://127.0.0.1:5173/testing`. Nếu dùng máy chủ Linux từ xa, chạy `ssh -L 5173:127.0.0.1:5173 USER@HOST` trên máy có trình duyệt, thay USER và HOST bằng thông tin kết nối.

## 3. Từ video gốc đến nhãn

1. Nếu có 30 trận độc lập, có thể chia 20 train, 5 validation và 5 test. Thử trước 3 trận train và 2 validation. Các clip cùng trận phải ở cùng tập. Giữ riêng 5 trận test.
2. Dùng ADMIN chọn đơn hoặc đôi và tải video qua giao diện. Chép MP4 vào thư mục không tạo bản ghi SQLite. Chờ Pass 1. Lần đầu có thể cần tải trọng số YOLO.
3. Trong **Setup**, lưu hiệu chỉnh sân, kiểm tra đầu, giữa và cuối clip. Kiểm tra Pass 2 có kết quả. Lưu bản phân tích gốc trước khi sửa nhãn.
4. Duyệt 10 pha liên tiếp có cả khoảng nghỉ. Đánh **Start** lúc giao, **End** lúc bóng chết và **Save**. Nếu chỉ duyệt một phần trận, giới hạn học trạng thái chơi/nghỉ ở phần đã duyệt đầy đủ. Lưu nhãn pha có thể kích hoạt tự điều chỉnh tham số chung.
5. Bật **Mark ground truth**. Tua bằng mũi tên, nhấp tâm bóng rồi chọn **N** cho vị trí, **H** cho chạm vợt, **B** cho nảy bóng. Với điểm nảy, dùng **X** đổi trong/ngoài và **Enter** xác nhận. Chọn chuỗi liên tiếp ở sân gần và xa, khoảng 200–300 điểm rõ mỗi trận. Không đoán vị trí bị che.
6. Ghi thêm người đánh, kỹ thuật, đội thắng và trạng thái giao cho giai đoạn sau. File Excel quản lý tiến độ không tự nhập nhãn vào DB.

```bash
bash backend/scripts/train_linux.sh list
```

Dùng ID thật ở cột đầu. Nếu thấy 0 video, kiểm tra lại đường dẫn SQLite. Xuất TrackNet cần file video đọc được và nhãn bóng trong `ball_corrections`. Đánh giá cần thêm hiệu chỉnh, khoảng pha và overlay `pass2`.

## 4. Xuất và train

Trong terminal mới tại Git root, thay `T1 T2 T3 V1 V2` bằng ID từ `list`. Trước `--val` là tập học, sau đó là tập điều chỉnh. Dùng tối thiểu một ID mỗi bên để chạy thử. Không đưa trận test vào lệnh `export`. Chạy lần lượt từng lệnh, kiểm tra kết quả rồi mới sang bước tiếp theo.

```bash
bash backend/scripts/train_linux.sh export v1 T1 T2 T3 --val V1 V2
bash backend/scripts/train_linux.sh smoke v1
bash backend/scripts/train_linux.sh train v1 6 4
```

- `export` tạo `data/training/v1/split.json` và `dataset/manifest.json`. Kiểm tra số mẫu và ID hai tập. Script chặn trùng ID, không tự biết hai tệp thuộc cùng trận.
- `smoke` chạy một mẫu train và một mẫu validation với batch 1, lưu `smoke.pt`. Dùng để kiểm tra kỹ thuật.
- `train` bắt đầu lại từ trọng số tennis, 6 epoch, batch 4, learning rate 0,00001. Xem `train.log` và `watch -n 2 nvidia-smi` ở terminal khác. Model lưu cuối lượt tại `data/training/v1/model.pt`. Script chưa tự chọn epoch tốt nhất hoặc tiếp tục từ lần bị ngắt.
- Nếu hết VRAM trước khi có checkpoint, chạy lại `train v1 6 2` hoặc giảm batch còn 1. Nếu đã có checkpoint hoặc muốn đổi dữ liệu, dùng tên mới như `v2` từ bước export. Tránh chạy đồng thời hai job cùng tên.

### Theo dõi lần chạy

Trong terminal khác tại Git root, xem thiết bị thực, thời gian từng epoch, `train_loss` và `val_loss`. Nhấn Ctrl+C trong terminal theo dõi để thoát khỏi `tail`. Tiến trình train ở terminal ban đầu vẫn chạy.

```bash
tail -f data/training/v1/train.log
```

Với cấu hình mặc định, sau khi hoàn thành bước 4, các tệp sẽ nằm ở đây.

```text
data/training/
├── wasb_tracknetv2_tennis.pth.tar
└── v1/
    ├── split.json
    ├── dataset/
    │   ├── manifest.json
    │   └── frames/<video_id>/
    ├── smoke.log
    ├── smoke.pt
    ├── train.log
    └── model.pt
```

Nếu vừa sửa hoặc bổ sung nhãn trong SQLite, xuất lại dưới tên mới. Ảnh và tọa độ trong dataset đã xuất không tự cập nhật. Giữ video, ảnh, nhãn, trọng số và log ngoài Git.

## 5. Đánh giá độc lập

```bash
bash backend/scripts/train_linux.sh eval v1 V1
bash backend/scripts/train_linux.sh eval v1 V2
```

Mỗi lần [chấm một video](../backend/scripts/eval_ball_filter.py), script in đường dẫn đến thư mục kết quả mới trong `data/training/v1/`. Mở `classical.json` (xử lý ảnh), `pretrained.json` (trọng số tennis) và `model.json` (bản vừa train). Mỗi tệp chứa danh sách kết quả. Đối chiếu bản ghi của cùng một video theo thứ tự sau.

1. Kiểm tra `gt.in_windows` bằng nhau và lớn hơn 0. Đây là số điểm có nhãn nằm trong phạm vi được chấm.
2. Chia `filt.pos_miss` cho `gt.in_windows` để tính tỷ lệ mất dấu trên các điểm đã đánh dấu. Mặc định, một điểm bị tính là mất nếu không có dự đoán trong khoảng ±1 frame.
3. So sánh trung vị của danh sách `filt.pos_err` tính theo pixel trên các điểm có dự đoán. Nếu danh sách trống, ghi chưa đo được. Sai số nhỏ hơn nhưng bỏ sót nhiều bóng hơn có thể làm kết quả trông tốt giả tạo.
4. Kiểm tra riêng sân xa, báo nhầm và tốc độ. Chỉ tính báo nhầm trên các đoạn có nhãn đầy đủ.

Sau khi khóa cấu hình, thay `TEST_ID` bằng ID của từng trận test. ID phải nằm ngoài train và validation của lần chạy. Script không kiểm tra chéo các lần thử cũ. Không chỉnh tiếp theo kết quả test.

```bash
bash backend/scripts/train_linux.sh test v1 TEST_ID
```

**Khi đánh giá toàn hệ thống**, chạy trên bản sạch và giữ nhãn chấm riêng. Pass 2 ưu tiên điểm sửa tay và track ngoài. Lưu dự đoán trước khi nhập nhãn, tách DB đánh giá hoặc dùng bản sao chưa có điểm sửa. Kiểm tra cả pha bị bỏ sót và tỉ số sau mỗi lượt.

## 6. Chạy thử trong ứng dụng

Sau khi đánh giá đạt, dừng đúng tiến trình backend của bạn khi không còn job, đặt đường dẫn tuyệt đối rồi khởi động lại. Kiểm tra log nạp model và chạy lại Pass 2 trên bản thử.

```bash
export HW_PROFILE=cuda PASS2_BALL=1 TRACKNET_ENABLED=1
export TRACKNET_WEIGHTS="$PWD/data/training/v1/model.pt"
test -s "$TRACKNET_WEIGHTS" && .venv/bin/python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8420
```

Để quay về nhánh cổ điển, đặt `TRACKNET_WEIGHTS=""` và `TRACKNET_ENABLED=0` rồi khởi động lại. Đường dẫn chỉ định có thể được ưu tiên kể cả khi cờ đã tắt. Thay trọng số không tự tính lại dữ liệu cũ.

## Khi gặp lỗi

| Dấu hiệu | Cách kiểm tra |
| --- | --- |
| `list` trả 0 video | Đối chiếu đường dẫn DB ở dòng cuối với `DATA_DIR` của backend. Kiểm tra video đã được tải qua giao diện. |
| Có nhãn pha nhưng không xuất được | Kiểm tra cột số frame có nhãn bóng. Thêm điểm bằng **Mark ground truth**. Nhãn Start/End chỉ xác định khoảng pha. |
| Tên lần chạy đã tồn tại | Kiểm tra `split.json` và `dataset/manifest.json`. Nếu đã xuất đúng, tiếp tục bước tiếp theo. Nếu lần xuất dở hoặc cần đổi dữ liệu, chọn tên mới. |
| `eval` báo chưa chấm được | Kiểm tra ID thuộc tập validation, video gốc còn đọc được, sân đã hiệu chỉnh, có overlay Pass 2 và có điểm bóng trong các pha. |
| Chạy lại vẫn thấy kết quả cũ | Kiểm tra đường dẫn tuyệt đối của `TRACKNET_WEIGHTS` trong tiến trình backend, log nạp model và việc chạy lại Pass 2. |

Tiếp theo, đo tách pha, giữ ID người chơi, học chạm vợt từ pose và bóng, phân loại kỹ thuật, xác nhận đội thắng rồi áp luật tính điểm. Xem [lộ trình 30 video](TRAINING_ROADMAP_30.md) và [kế hoạch kỹ thuật](TRAINING_PLAN.md).
