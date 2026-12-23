# Lộ trình huấn luyện PickleIQ từ video trận đấu

Ngày khảo sát 2026-12-23 · [Hồ sơ X.81](tasks/X.81.md)

**Để chạy trên Linux NVIDIA**, dùng [hướng dẫn thực hành](TRAINING_LINUX.md) và [kế hoạch chia 30 video](TRAINING_ROADMAP_30.md). Bảng kiểm kê bên dưới ghi nhận môi trường trước khi [X.83](tasks/X.83.md) cài môi trường GPU riêng. Mục 4 mô tả cách gọi các script Python trực tiếp. Nếu dùng lệnh Bash trong hướng dẫn thực hành, hãy theo đường dẫn đầu ra của hướng dẫn đó.

**Mục tiêu đề xuất cho bản đầu** là nhận một video camera cố định nhìn dọc sân, có hiệu chỉnh sân, rồi trả về các pha bóng, người chơi và đường bóng kèm bằng chứng từng frame. Giữ cả hai luồng tự động và chọn pha. Đo riêng chất lượng trên trận mới trước khi mở rộng sang nhận dạng cú đánh và tính điểm.

**Model đầu tiên nên làm là TrackNetV2 cho bóng pickleball.** Repo có sẵn đường đi từ nhãn đến suy luận. Bóng ở sân xa dễ mất dấu, làm giảm thông tin cho các bước phát hiện nảy bóng, chạm vợt và kết thúc pha. Đo trước để biết lỗi đến từ detector hay bộ lọc. Nếu detector đã tìm đúng bóng nhưng bước sau loại bỏ, ưu tiên sửa bước lọc. Nếu chỉ có nhãn bắt đầu và kết thúc pha, có thể thử bộ phân loại refine trước.

## 1. Kiểm kê trên bản làm việc

| Thành phần | Kết quả và việc cần chuẩn bị |
| --- | --- |
| SQLite mặc định và tệp cục bộ | `data/app.db` có 0 video, 0 nhãn pha, 0 điểm bóng, 0 overlay, 0 bản ghi model. `data/videos/` trống. Không tìm thấy checkpoint YOLO hay TrackNet trong repo. Cần tìm bản sao video, DB và trọng số ở máy lưu dữ liệu hoặc thu thập mới. |
| [Nhãn tham chiếu](../reference_data/ball_gt.json) | 445 cặp video–frame duy nhất trên 3 ID, phân bố 299, 144 và 2. Có 328 vị trí, 62 lần chạm bóng, 53 lần nảy và 2 nhãn cũ thiếu loại. Trong 53 lần nảy có 48 trong sân, 5 ngoài sân. Đây là nhãn rời rạc, chưa chứng minh đã đánh dấu mọi sự kiện trong pha. |
| Thiết bị của phiên khảo sát | `nvidia-smi` thấy RTX 3090 24 GiB. Môi trường `../.env-run` có Python 3.12.3, torch 2.16.0+cpu, `torch.cuda.is_available()` trả về `False`. Kết quả chỉ mô tả workspace này. |
| Lịch sử | [Đặc tả](PASS1_PASS2_SPEC.md) từng ghi nhận checkpoint fine-tune trên môi trường khác. Hãy tìm lại trọng số và danh sách video đã dùng để so sánh nếu còn. Không dùng số lịch sử để báo cáo độ chính xác hiện tại. |

Chỉ dùng nhãn cũ nếu ghép được đúng video, đúng thứ tự frame, độ phân giải và góc xoay. Kiểm tra bằng mắt vài điểm đầu, giữa và cuối từng video. [ball_gt_io.py](../backend/scripts/ball_gt_io.py) nhập nhãn theo ID sẵn có, không khôi phục video hay tự ánh xạ ID sau khi tải lại. Nếu thiếu bản gốc, gắn nhãn mới. Tránh tự động chọn tập validation trên ba ID cũ vì [bộ xuất](../backend/scripts/export_tracknet_dataset.py) mặc định chọn video ít nhãn nhất, ở đây chỉ có 2 điểm nếu khôi phục đủ.

## 2. Các phần có thể huấn luyện

| Khối | Hành vi hiện tại | Hướng triển khai |
| --- | --- | --- |
| Người chơi | [YOLO11 pose và ByteTrack](../backend/app/cv/players.py), mặc định `yolo11n-pose.pt`, kèm logic duy trì danh tính | Giữ model có sẵn. Đo thiếu người, đổi nhầm P1–P4 và độ tin cậy khớp. Chỉ gắn thêm box và keypoint để train pose nếu có lỗi lặp lại. Lỗi đổi ID cần kiểm tra bộ liên kết người qua frame. |
| Bóng | Khi bật xử lý bóng, [Pass 2](../backend/app/cv/pass2.py) ưu tiên điểm sửa tay, tiếp theo là track ngoài, rồi TrackNet nếu khả dụng, cuối cùng là nhánh chuyển động cổ điển khi không dùng TrackNet. | [Fine-tune](../backend/scripts/finetune_tracknet.py) trên chuỗi 3 frame liên tiếp, kích thước 512 × 288. Model dự đoán bản đồ xác suất vị trí bóng. Chỉ tọa độ được dùng làm đích học, nhãn `hit` hay `bounce` không tự dạy model phân loại sự kiện. |
| Pha bóng | [Pass 1](../backend/app/cv/pass1.py) tìm khoảng ứng viên. [train_gate.py](../backend/scripts/train_gate.py) cần ít nhất 500 mẫu, tùy chọn `--apply` ghi ngưỡng chuyển động chung. [Refine](../backend/app/refine/train.py) học đang chơi/nghỉ từ cửa sổ Pass 1, overlay `pass2` và nhãn `human`. | Giữ cấu hình luật để so sánh. Refine chia theo clip, cần ít nhất 2 clip đủ nhãn ngoài tập giữ riêng và dữ liệu theo dõi đủ ở cả hai tập. XGBoost có thể thay bằng hồi quy logistic NumPy khi thiếu thư viện. Mặc định `classifier` vẫn là `rules`. |
| Giao bóng và kết thúc pha | [build_serve_dataset.py](../backend/scripts/build_serve_dataset.py) tạo dữ liệu giao bóng. [train_bounce.py](../backend/scripts/train_bounce.py) train BounceGRU bằng [nhãn gián tiếp](../backend/app/learning/dataset.py), cần 8 cửa sổ sau tăng cường, 3 clip để vào bước kiểm tra của CLI. | Chưa có bộ train `serve_start` hoàn chỉnh. Pass 2 hiện không nạp BounceGRU, nhánh cũ gọi `detect_events(..., model=None)`. Cần nối suy luận và đánh giá trên trận tách riêng trước khi dùng. Không coi mọi kết thúc pha là nảy bóng. |
| Cú đánh | [contact_detect](../backend/app/rallyanalysis/contact_detect.py) tìm đỉnh vận tốc cổ tay. [stroke_evidence](../backend/app/rallyanalysis/stroke_evidence.py) ước lượng từ quỹ đạo và pose. [shot_review](../backend/app/rallyanalysis/shot_review.py) lưu xác nhận, loại bỏ và bổ sung. | Viết bộ xuất nhãn theo người và thời điểm, rồi train bộ phát hiện chạm vợt từ chuỗi pose và bóng. Sau đó mới phân loại thuận/trái tay hoặc kỹ thuật cụ thể. [shot_context](../backend/app/rallyanalysis/shot_context.py) đang phân nhóm theo vùng sân và nhịp độ. |
| Tỉ số và lời khuyên | [Bộ tính điểm](../backend/app/rallyanalysis/pickleball_scoring.py) áp luật từ thứ tự pha thắng và trạng thái giao. [Coaching](../backend/app/rallyanalysis/coaching.py) dùng dữ liệu đo và dịch vụ ngôn ngữ. | Đối chiếu từng pha thắng với người duyệt, giữ trạng thái chưa rõ khi thiếu dữ liệu. Giữ luật tính điểm và đánh giá lời khuyên với HLV. Chưa cần train LLM. |

## 3. Kế hoạch gắn nhãn thử nghiệm

Đây là quy mô đề xuất để dự trù công, chưa phải mức đảm bảo độ chính xác.

1. **Bắt đầu với 3 trận độc lập** để thử thu thập, xuất dữ liệu, train, nạp model và chấm kết quả. Dùng một trận cho mỗi tập. Có thể bắt đầu với 100–200 frame nhìn thấy bóng mỗi trận. Kiểm tra chi phí gắn nhãn và bất đồng giữa hai người trước khi mở rộng.
2. **Mở rộng lên 20 trận**, ví dụ 14 train, 3 validation để chọn cấu hình và 3 test để chốt kết quả. Tách theo trận gốc trước khi cắt clip. Tránh trùng người và camera giữa các tập nếu có thể. Dành một sân hoặc buổi quay mới cho test. Nếu đã dùng trận thử để điều chỉnh, đưa nó vào tập phát triển. Ưu tiên góc cố định, đủ đường biên và lưới, lấy cả sân gần, sân xa, bóng nhanh, che khuất, giao bóng, đổi sân, nhặt bóng và thời gian nghỉ.
3. **Dự trù 250–500 điểm bóng mỗi trận**, tức 5.000–10.000 điểm cho 20 trận. Dùng các đoạn liên tục có gắn nhãn đầy đủ để đo mất dấu. Rải thêm nhãn quanh chạm vợt, nảy bóng và lỗi khó. Đo lại sau mỗi đợt để chọn dữ liệu cần bổ sung. Tách video đơn và đôi khi báo cáo, hoặc giới hạn bản đầu ở một thể thức nếu thiếu mẫu.
4. **Ghi nguồn và quyền sử dụng** của video và trọng số. Lưu danh sách phiên bản dữ liệu gồm mã trận, mã video, checksum, FPS thực, độ phân giải, camera, thể thức, phép hiệu chỉnh sân, tập dữ liệu và người duyệt bằng mã nội bộ. Giữ video, nhãn riêng tư và checkpoint ngoài Git.

### Quy ước gắn nhãn

- Dùng tài khoản quản trị vào `/testing`. Hiệu chỉnh sân theo camera. Ghi số frame và vị trí tâm bóng `x, y` theo pixel ảnh gốc qua [API gắn nhãn](../backend/app/api/annotate.py). Trong chế độ đánh dấu bóng, dùng phím mũi tên trái/phải để lùi/tiến một frame. Chọn tâm bóng rồi nhấn `N` cho vị trí, `H` cho chạm vợt hoặc `B` cho nảy bóng. Khi thấy rõ điểm nảy, dùng `X` đổi trong/ngoài và `Enter` xác nhận. Không chiếu bóng đang bay xuống mặt sân để kết luận trong/ngoài.
- Phân biệt frame chưa gắn nhãn, bóng bị che và chắc chắn không có bóng. Lưu trạng thái riêng cho các ca chưa có trong schema. Bộ train hiện bỏ qua kênh chưa gắn nhãn. Muốn huấn luyện bằng mẫu âm rõ ràng cần bổ sung cách xuất và tính loss cho chúng. Không dùng tọa độ giả hoặc nội suy làm nhãn chuẩn.
- Ghi đầy đủ `rally_labels` nguồn `human` từ lúc chạm bóng giao đến lúc bóng chết, kể cả pha ngắn và giao hỏng. Đoạn cắt để xem lại có thể dư đầu hoặc đuôi. [Pipeline](../backend/app/pipeline.py) có nhiều nguồn overlay cho các khoảng được chọn, cần xác nhận đúng `pass2` khi chạy các bộ train đọc cố định nguồn này.
- Với cú đánh, dùng [API duyệt](../backend/app/api/rally_analysis.py) để xác nhận, loại ứng viên sai và thêm cú bị thiếu. Bổ sung nhãn người đánh, tay thuận, mặt thuận/trái, loại cú và mức chắc chắn trong bảng riêng nếu cần. Tách mặt vợt khỏi loại cú vì một lần volley vẫn có thể là trái tay. Với điểm số, ghi đội thắng từng pha, lý do, tỉ số đầu clip, đội và lượt giao. Không tự gán nhãn từ dự đoán của hệ thống.

## 4. Chạy thử TrackNetV2

Chạy từ Git root, trong môi trường Python 3.12 dành cho huấn luyện. Ví dụ dùng thư mục `data/` mặc định. Thay `TRAIN_ID`, `VAL_ID` và `TEST_ID` bằng ID thật trong SQLite. Mỗi ID thuộc một trận khác nhau. Dùng thư mục đầu ra mới cho mỗi thí nghiệm.

### Kiểm tra môi trường

- Với NVIDIA, cài cặp PyTorch và torchvision hỗ trợ CUDA tương thích với driver trong môi trường riêng. Xem [danh sách phụ thuộc CUDA](../backend/requirements_cuda.txt) và [hồ sơ phần cứng](HW_PROFILES.md). Đối chiếu [phụ thuộc ứng dụng](../backend/requirements.txt) nếu dùng cùng môi trường để mở giao diện gắn nhãn. Đổi `HW_PROFILE` không biến torch bản CPU thành CUDA.
- Cần NumPy, OpenCV và các phụ thuộc backend được import. Cần `gdown` nếu dùng [script tải checkpoint](../backend/scripts/get_tracknet_weights.py), `xgboost` nếu muốn dùng cây tăng cường cho refine. Chỉ nạp checkpoint từ nguồn tin cậy đã kiểm tra quyền sử dụng. Nếu dùng lại checkpoint đã fine-tune, loại các trận đã dùng trước đó khỏi test.
- Kiểm tra thiết bị trước, sau đó xem log trong khi chạy và đo VRAM thật. Nếu chọn CPU để thử đường xử lý thì bỏ qua bước kiểm tra CUDA.

```bash
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv
python -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available())"
```

### Xuất dữ liệu và huấn luyện

Ví dụ dùng checkpoint ban đầu `data/models/tracknet_v2.pt`. Nếu chưa có và đã xác minh nguồn, có thể dùng `python backend/scripts/get_tracknet_weights.py --sport tennis`. Lệnh này ghi vào đường dẫn trên. Truyền `--pretrained` tường minh vì hàm [weights_path](../backend/app/cv/ball_tracknet.py) có thể bỏ qua file mặc định khi TrackNet đang tắt.

```bash
python backend/scripts/export_tracknet_dataset.py --video-ids TRAIN_ID VAL_ID --val-videos VAL_ID --out data/tracknet_v1
python backend/scripts/finetune_tracknet.py --dataset data/tracknet_v1 --pretrained data/models/tracknet_v2.pt --epochs 1 --batch-size 1 --limit-train 1 --limit-val 1 --out data/models/pilot_smoke.pt
```

Sau bước xuất, kiểm tra `manifest.json` có cả hai tập và không có trận test. Xem lại vài ảnh với tọa độ đã quy đổi. Mỗi mẫu kết thúc tại frame có nhãn `f`, gồm `f-2, f-1, f`. Đầu clip có thể lặp frame 0. Với nhiều video, liệt kê tất cả ID train và validation sau `--video-ids` rồi liệt kê riêng tất cả ID validation sau `--val-videos`.

Khi đường chạy đã ổn, thử cấu hình sau từ checkpoint ban đầu. Đây là điểm xuất phát, có thể giảm batch nếu thiếu bộ nhớ. Script lưu trọng số cuối lần chạy. So sánh các cấu hình trên validation và chọn phiên bản trước khi mở test.

```bash
python backend/scripts/finetune_tracknet.py --dataset data/tracknet_v1 --pretrained data/models/tracknet_v2.pt --epochs 6 --lr 1e-5 --batch-size 4 --out data/models/pickleball_v1.pt
```

### Đo và đưa vào chạy thử

[eval_ball_filter.py](../backend/scripts/eval_ball_filter.py) cần file video trên máy, hiệu chỉnh sân hợp lệ, overlay `pass2`, nhãn bóng để chấm vị trí và khoảng pha `human` hoặc `pass1`. Kiểm tra số clip thực sự được chấm và số điểm thuộc các khoảng đó. Chạy trước với `VAL_ID`, sau khi khóa cấu hình mới chạy với `TEST_ID`. Lặp `--video ID` nếu cần nhiều clip.

```bash
python backend/scripts/eval_ball_filter.py --video TEST_ID --detector classical --json data/classical_test.json
python backend/scripts/eval_ball_filter.py --video TEST_ID --detector tracknet --tracknet-weights data/models/tracknet_v2.pt --json data/pretrained_test.json
python backend/scripts/eval_ball_filter.py --video TEST_ID --detector tracknet --tracknet-weights data/models/pickleball_v1.pt --json data/pickleball_v1_test.json
```

So sánh trường `filt` giữa các lượt vì `base` luôn là detector cổ điển trước lọc. Xem cả số lần mất bóng và sai số khi phát hiện được. Chỉ tính báo nhầm trên những đoạn đã duyệt đủ. Đánh giá thêm trên video toàn trận vì chấm trong khoảng đã biết sẽ bỏ qua các pha bị Pass 1 bỏ sót.

**Tránh lộ nhãn khi kiểm tra toàn hệ thống.** Pass 2 ưu tiên điểm sửa tay và track ngoài. Nếu dùng lại các điểm đó để chấm overlay, model có thể được tính đúng mà chưa dự đoán. Giữ nhãn chấm riêng, chạy bản sao sạch của video không có điểm sửa tay hoặc track ngoài. Cố định phiên bản tham số vì lưu nhãn pha có thể kích hoạt [autolearn](../backend/app/learning/autolearn.py). Đánh giá riêng luồng tự động và luồng người dùng chọn pha.

Để thử checkpoint trên tiến trình riêng, đặt các biến sau và khởi động lại backend. Thay đường dẫn tuyệt đối bằng tệp đã chọn.

```dotenv
PASS2_BALL=1
TRACKNET_ENABLED=1
TRACKNET_WEIGHTS=/absolute/path/to/pickleball_v1.pt
```

Chạy lại Pass 2, kiểm tra log nạp đúng tệp và thiết bị. Để quay lui, khôi phục cấu hình cũ, kể cả bỏ `TRACKNET_WEIGHTS` nếu trước đó để trống. Đường dẫn tường minh được ưu tiên kể cả khi `TRACKNET_ENABLED=0`. Giữ bản sao kết quả cũ để đối chiếu.

## 5. Điều kiện nghiệm thu đề xuất

| Đầu ra | Đo trên tập test độc lập |
| --- | --- |
| Bóng | Tỷ lệ tìm đúng, số lần báo nhầm, sai số tâm trung vị theo pixel và khoảng mất dấu dài nhất. Tách sân gần/xa, đo riêng quan sát và nội suy. Script có recall thô TrackNet trong 25 pixel và ±1 frame, cần ghi rõ độ phân giải. |
| Pha | Precision, recall, F1 ở IoU 0,5 theo [bộ đánh giá refine](../backend/app/refine/evaluate.py), sai số đầu/cuối tính bằng giây, số lần gộp hoặc tách sai. |
| Người và cú đánh | Lần đổi nhầm ID, tỷ lệ theo dõi đủ người, F1 ghép một-một theo đúng người trong dung sai thời gian chốt trước, ví dụ ±0,1 giây. Đo macro-F1 từng nhóm kỹ thuật khi đã có nhãn. |
| Tỉ số và báo cáo | Tỷ lệ pha xác định được đội thắng cùng độ chính xác trên phần đó, đối chiếu quyền giao và tỉ số sau từng pha. Đếm nhận xét thiếu bằng chứng qua duyệt của HLV. |
| Vận hành | Giây xử lý mỗi phút video, RAM, VRAM, cấu hình và phiên bản dữ liệu, mã nguồn, trọng số. |

Chốt ngưỡng chấp nhận trên tập phát triển. Ví dụ, chỉ thay detector nếu trên trận mới giảm mất dấu sân xa, không tăng báo nhầm quá mức đã chốt và vẫn đạt ngân sách thời gian. Nếu số trận test ít, công bố kết quả từng trận và giới hạn của mẫu.

## 6. Khi muốn một model duy nhất

Nếu mục tiêu là tải một video và nhận một báo cáo, dùng API hiện có để điều phối các bước. Đóng gói trọng số, cấu hình và phiên bản xử lý thành một bản phát hành có thể khôi phục. Lưu riêng kết quả trước và sau từng bước để biết lỗi ở đâu.

Nếu mục tiêu nghiên cứu là **một mạng nhận video thô và dự đoán nhiều loại kết quả**, cần xây thêm các phần sau.

1. Tập dữ liệu đồng bộ theo thời gian gồm vị trí và trạng thái nhìn thấy bóng, khung người, khớp và ID xuyên suốt pha, mốc giao, chạm vợt, nảy bóng, kết thúc pha và người đánh. Đánh dấu nhãn còn thiếu cho từng nhiệm vụ. Bộ 5.000–10.000 điểm bóng đề xuất ở trên chỉ dành cho thử nghiệm theo dõi bóng.
2. Bộ đọc chuỗi ảnh theo FPS và bộ trích xuất đặc trưng hình ảnh dùng chung. Giữ đặc trưng đủ chi tiết cho bóng nhỏ. Học chuyển động qua nhiều frame với các nhánh đầu ra riêng cho bóng, người, tư thế và sự kiện. Viết hàm tính lỗi theo từng nhánh, bỏ qua nhãn thiếu và kiểm tra xem cải thiện một nhánh có làm giảm chất lượng nhánh khác hay không.
3. Bộ chuyển kết quả về tọa độ gốc, thời điểm và cấu trúc overlay của PickleIQ, cùng phép so sánh với hệ thống hiện tại trên cùng các trận test. Vẫn cần trạng thái đầu trận, luật tính điểm, hiệu chỉnh sân và cơ chế từ chối kết luận khi thiếu bằng chứng. Các script sẵn có chưa huấn luyện được kiến trúc này.
