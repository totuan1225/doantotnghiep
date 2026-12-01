# TÀI LIỆU PHÂN TÍCH KIẾN TRÚC & KỸ THUẬT HỆ THỐNG PICKLEIQ / PICKLECV

> **Tên gói nội bộ:** `pickleball-rally-system`  
> **Repository:** [PickleIQ (aadhibalaji/PickleIQ)](../README.md)  
> **Ngôn ngữ & Công nghệ chính:** Python 3.12, FastAPI, React 18, Vite, YOLO11-Pose, ByteTrack, TrackNetV2, OpenCV, SQLite WAL, AWS (S3, Lambda, EC2 GPU), Anthropic Claude Vision API.

---

## 1. TỔNG QUAN DỰ ÁN & TRIẾT LÝ THIẾT KẾ CỐT LÕI

**PickleIQ** (hay **PickleCV**) là hệ thống phân tích video Pickleball tự động từ một camera cố định đặt phía sau đường biên dọc (axial / down-the-line view). Hệ thống tự động xác định các pha bóng (rally), theo dõi 17 điểm khung xương (pose) của từng người chơi, theo dõi quỹ đạo bóng, phát hiện thời điểm và kỹ thuật vung vợt (contact/swing), đo lường các chỉ số sinh cơ học (biomechanics) và sinh báo cáo huấn luyện cá nhân hóa thông qua mô hình ngôn ngữ thị giác (Multimodal LLM).

Hệ thống được xây dựng dựa trên **6 triết lý thiết kế sống còn**:

1. **Một camera cố định (Single Fixed Camera):** Tối ưu hóa tuyệt đối cho góc quay dọc từ sau sân của camera cố định. Không hỗ trợ đa góc quay hay chuyển góc lia máy kiểu truyền hình (broadcast).
2. **Xử lý thô trước, xử lý sâu có chọn lọc (Cheap pass first, expensive pass where it matters):** 
   - **Pass 1** quét 100% video ở độ phân giải thấp và tốc độ khung hình thưa để tìm cửa sổ nghi ngờ có rally.
   - **Pass 2** chỉ kích hoạt xử lý full-rate, deep vision (YOLO pose, TrackNet) trong các cửa sổ của Pass 1 (~20% tổng số khung hình), giúp tiết kiệm 80% tài nguyên tính toán.
3. **Quản lý siêu dữ liệu, không cắt ghép video (Metadata, not media):** Video gốc không bao giờ bị cắt, ghép hay re-encode. Mọi kết quả phân tích (khung xương, bóng, đường vẽ sân, sự kiện) được lưu dưới dạng siêu dữ liệu JSON và vẽ phủ (canvas overlay) trực tiếp lên video gốc ở frontend.
4. **Vòng lặp tự học tích lũy toàn cục (Lessons compound globally):** Khi người dùng sửa nhãn (sửa rally boundary, sửa vị trí bóng), hệ thống cập nhật vào bảng tham số toàn cục (`LearnedParams` versioned). Các clip upload trong tương lai sẽ tự động thừa hưởng bộ tham số tối ưu này.
5. **Thuật toán tất định trước, LLM sau (Deterministic first, LLM second):** Các chỉ số sinh cơ học, xác suất rally, lọc quỹ đạo hoàn toàn dùng toán học và vật lý giới hạn biên (clamped, bounded math). LLM chỉ được dùng để diễn giải ngôn ngữ tự nhiên và đề xuất, tuyệt đối không can thiệp vào vòng lặp xử lý từng khung hình (per-frame loop).
6. **Tuyệt đối không bịa dữ liệu (Zero fabrication data integrity):** Khi khớp xương bị che khuất hoặc độ tin cậy YOLO $< 0.5$, hệ thống gán nhãn `None`/missing. Nghiêm cấm việc lấy trung bình hoặc bịa số liệu sinh cơ học để "làm đẹp" báo cáo.

---

## 2. KIẾN TRÚC TỔNG THỂ & QUY TRÌNH DỮ LIỆU (PIPELINE)

### 2.1. Sơ đồ xử lý Pipeline xuyên suốt

```mermaid
flowchart TD
    VideoUpload["Video Upload (FastAPI / S3)"] --> SetupCalib["Court Calibration (4 góc sân -> Homography H)"]
    SetupCalib --> Pass1["Pass 1: The Coarse Gate (cv/pass1.py)\n- Tỉ lệ: p1_scale = 0.4, step = 3\n- Phát hiện: Net crossings + Motion energy\n- Ghi vào: rally_labels (source=pass1)"]
    
    Pass1 --> UserSelection{"Chế độ phân tích"}
    UserSelection -- Tự động / Hàng loạt --> Pass2["Pass 2: Precise Detection (cv/pass2.py)\n- Chỉ chạy trong cửa sổ Pass 1\n- YOLO11-Pose + ByteTrack (17 keypoints)\n- TrackNetV2 / Classical 3-frame differencing\n- Kalman filter + 3D Height Reconstruction\n- Ghi vào: overlays (source=pass2)"]
    UserSelection -- Thủ công / Curated --> Pass2Custom["Pass 2 Selection (User-drawn/accepted ranges)\n- Ghi vào: overlays (source=pass2_range_...)"]
    
    Pass2 --> RefineAdv["Refine Advisory Engine (refine/)\n- Ballistic 3D + Serve Gate + P(live)\n- Đánh giá Keep / Drop / Split\n- Ghi JSON khuyến nghị (advisory only)"]
    
    Pass2 --> ContactDetect["Contact Detection (rallyanalysis/contact_detect.py)\n- Dựa hoàn toàn trên gia tốc cổ tay (Pose-only)\n- Adaptive k-MAD threshold per player\n- Ghi vào: contact_events"]
    
    ContactDetect --> BiomechanicsCalc["Biomechanical Feature Extraction (rallyanalysis/coaching.py)\n- Gập gối, xoay vai, duỗi khuỷu, chuyển trọng tâm\n- Confidence Gating: kp_conf >= 0.5\n- Tính độ lệch cá nhân hóa (Tukey 1.5*IQR)"]
    
    BiomechanicsCalc --> MultimodalLLM["Multimodal Coaching Report (Anthropic Claude)\n- Crop hình ảnh keyframes cú đánh tiêu biểu\n- Gửi ảnh Base64 + số liệu cơ học\n- Ghi vào: coaching_reports"]
```

### 2.2. Kiến trúc Hybrid Cloud / Local (AWS Deployment)

Hệ thống hỗ trợ cả chế độ chạy hoàn toàn Local và tách đôi Cloud theo mô hình tối ưu chi phí:

```mermaid
flowchart LR
    subgraph Client_or_Local["Local Machine (Máy người dùng)"]
        UI["Local Web Container (RUN_PROCESSING=0)\n- Phục vụ UI Vite/React\n- Quản lý Calibration & Xem Video\n- Polling tiến độ từ S3"]
    end

    subgraph AWS_Cloud["Hạ tầng AWS Cloud (Pay-as-you-go)"]
        S3["AWS S3 Bucket\n- Chứa video, calibration\n- Chứa progress.json & result.json"]
        Lambda["AWS Lambda (picklecv-start-ec2)\n- Kích hoạt khi S3 có video mới"]
        EC2["EC2 GPU Worker (g4dn.xlarge - T4 GPU)\n- Polling S3 mỗi 20s\n- Chạy Pass 1 -> Pass 2 -> Contacts\n- Tự tắt máy (self_stop.py) khi hết việc"]
        Secrets["AWS Secrets Manager\n- Chứa Anthropic API Key"]
    end

    UI -- "1. Upload video / calib" --> S3
    S3 -- "2. S3:ObjectCreated trigger" --> Lambda
    Lambda -- "3. ec2:StartInstances" --> EC2
    EC2 -- "4. Lấy API key" --> Secrets
    EC2 -- "5. Kéo video & xử lý" --> S3
    EC2 -- "6. Đẩy progress & kết quả" --> S3
    EC2 -- "7. Hết việc -> Tự Stop" --> EC2
    UI -- "8. Poll tiến độ & kết quả" --> S3
```

- **Mục tiêu tách riêng:** Nếu chạy UI chung với worker trên EC2, khi EC2 tự tắt để tiết kiệm tiền thì web biến mất, người dùng không thể vào chỉnh góc sân hay xem video. Tách UI riêng giúp web luôn chạy nhẹ nhàng trên máy cục bộ, còn GPU EC2 chỉ bật khi có lệnh xử lý nặng.

---

## 3. PHÂN TÍCH KỸ THUẬT CHI TIẾT CÁC PHÂN HỆ CV & AI

### 3.1. Hình học sân đấu & Hiệu chỉnh camera (`backend/app/cv/court.py`)

Kích thước sân Pickleball chuẩn theo hệ mét:
- **Chiều rộng ($W$):** $6.096\text{ m}$ ($20\text{ ft}$).
- **Chiều dài ($L$):** $13.4112\text{ m}$ ($44\text{ ft}$).
- **Vị trí lưới ($NET\_Y$):** $6.7056\text{ m}$ ($L/2$).
- **Vùng cấm Non-Volley Zone (Kitchen):** $2.1336\text{ m}$ ($7\text{ ft}$) mỗi bên tính từ lưới.
- **Đường kính bóng chuẩn:** $0.074\text{ m}$ ($\approx 2.9\text{ inches}$).

**Cơ chế Homography ($H$):**
- Sử dụng ít nhất 4 điểm mốc chuẩn không thẳng hàng (ví dụ: 4 góc sân `far_left_corner`, `far_right_corner`, `near_left_corner`, `near_right_corner`) để tính ma trận biến đổi phối cảnh 2D $H$ ($3 \times 3$) bằng thuật toán RANSAC.
- Tự động ước tính tiêu cự camera (`focal_px`) thông qua tính chất trực giao của các cột ma trận quay trong camera pinhole model. Nhờ đó, hệ thống khôi phục được độ sâu và chiều cao bóng ($z$) mà không cần camera 3D đắt tiền.

---

### 3.2. Pass 1: Cổng lọc thô pha bóng (`backend/app/cv/pass1.py`)

Nhiệm vụ của Pass 1 là trả lời câu hỏi: *"Khoảng thời gian nào trong video đang diễn ra một pha bóng?"*
- **Tối ưu tốc độ:** Video được downscale xuống `p1_scale = 0.4` và chỉ lấy mẫu mỗi `p1_frame_step = 3` khung hình (tức giảm tải $\approx 93\%$ dữ liệu pixel).
- **Court ROI Masking:** Áp dụng mặt nạ chỉ lấy trong phạm vi sân cộng thêm lề an toàn $1.5\text{ m}$, loại bỏ hoàn toàn người đi lại hoặc trận đấu ở các sân bên cạnh.
- **Tín hiệu nhận diện chính (Net Crossings):**
  - Trong một pha bóng Pickleball thực thụ, bóng bắt buộc phải bay qua lưới liên tục giữa hai bên sân.
  - Sử dụng bộ phát hiện blob chuyển động nhanh (`MotionBallDetector`). Nếu bóng di chuyển từ vùng sân `near` sang `far` (hoặc ngược lại) cắt qua đường $y = NET\_Y$ với thời gian giãn cách hợp lý ($< 1.0\text{ s}$), một sự kiện net-crossing được ghi nhận.
- **Tín hiệu dự phòng (Motion Energy):** Nếu chưa có hiệu chỉnh sân (chưa có tọa độ lưới), hệ thống tính chênh lệch năng lượng chuyển động pixel thích ứng (adaptive motion energy) so với nền tĩnh.
- **Tạo cửa sổ bằng trễ (Hysteresis):**
  - Cần duy trì hoạt động trong `p1_on_s = 0.7\text{ s}` để mở trạng thái Live.
  - Cần tĩnh lặng trong `p1_off_s = 2.0\text{ s}` để chuyển sang Dead.
  - Mở rộng biên (padding) mỗi đầu `p1_pad_s = 1.5\text{ s}` và gộp các cửa sổ gần nhau (`p1_merge_gap_s = 0.5\text{ s}`).
  - **Pass 1 ưu tiên Recall:** Thà chấp nhận cửa sổ hơi dài hoặc gộp 2 pha bóng gần nhau còn hơn bỏ sót một pha bóng thật.

---

### 3.3. Pass 2: Nhận diện chi tiết người & bóng (`backend/app/cv/pass2.py`)

Chỉ quét bên trong các khung giờ mà Pass 1 đã chỉ định, nhưng quét ở độ phân giải gốc $100\%$ và đầy đủ $60\text{ fps}$.

#### A. Theo dõi người chơi (Player Tracking - `players.py`)
- **Mô hình Pose:** Sử dụng `yolo11n-pose.pt` (Ultralytics) trích xuất 17 điểm khớp xương chuẩn COCO (mũi, mắt, tai, vai, khuỷu, cổ tay, hông, đầu gối, mắt cá chân).
- **Bộ theo dõi ByteTrack:** Gán ID ổn định cho từng người chơi qua các khung hình.
- **Tối ưu phần cứng:**
  - Hỗ trợ xuất và chạy **OpenVINO FP16** trên GPU tích hợp Intel Arc.
  - Hỗ trợ **TensorRT / PyTorch CUDA** trên card rời NVIDIA.
  - **Sửa lỗi hiệu năng cực hạn:** Thay vì truyền file cấu hình dạng chuỗi `"bytetrack.yaml"` khiến thư viện Ultralytics quét đệ quy toàn bộ thư mục tìm kiếm (mất $29\%$ thời gian xử lý), code đã resolve đường dẫn tuyệt đối tĩnh `_BYTETRACK_YAML`.
- **Gán số áo / vị trí thi đấu:** Người chơi được gán số cố định dựa trên đội hình phát bóng (Serve formation): Đội gần lưới bên trái/phải = 1, 2; Đội xa lưới = 3, 4.

#### B. Theo dõi bóng (Ball Tracking Pipeline - `ball_*.py`)
Hệ thống thiết lập chuỗi ưu tiên nguồn bóng theo thứ tự giảm dần:
1. `ball_corrections`: Dữ liệu sửa tay của người dùng (độ tin cậy tuyệt đối 1.0).
2. `ball_tracks`: Quỹ đạo từ tracker bên ngoài upload qua API (`POST /api/annotate/videos/{id}/ball_track`).
3. `TrackNetV2`: Mô hình mạng nơ-ron tích chập U-Net nhận đầu vào 3 khung hình liên tiếp và sinh bản đồ nhiệt (heatmap argmax) vị trí quả bóng.
4. `Classical Motion Detector`: Thuật toán trừ 3 khung hình liên tiếp (`cv2.absdiff(F_{t}, F_{t-1}) & cv2.absdiff(F_{t-1}, F_{t-2})`), lọc diện tích và độ tròn $\ge 0.35$.

#### C. Lớp lọc ngữ cảnh vật lý (`ball_filter.py`)
- **Velocity Gate:** Tận dụng ma trận Homography để tính vận tốc thực tế tức thời của bóng theo hệ mét. Nếu khoảng cách giữa 2 khung hình vượt quá $65\text{ mph} \times 1.6$, blob đó lập tức bị loại bỏ.
- **Player-box & Foot Suppression:** Loại trừ các đốm nhiễu tạo ra từ giày, bóng đổ của chân người chơi (mắt cá chân COCO 15, 16) trừ khi đốm đó đang di chuyển với vận tốc vung vợt thật sự.
- **Limb-lock Guard:** Loại trừ các đốm di chuyển đồng pha với cổ tay (chính là cánh tay người chơi chứ không phải quả bóng bay trong không trung).
- **Kalman Filter & 3D Height:** Làm mịn quỹ đạo, bù đắp các khung hình mất bóng (gap fill), kết hợp diện tích điểm ảnh của bóng để dựng lại độ cao $z$ và đánh dấu thời điểm nảy bóng (bounce) hay chạm vợt (hit).

---

### 3.4. Tầng tinh chỉnh cố vấn (`backend/app/refine/`)

Nằm ngay sau Pass 2, tầng này làm nhiệm vụ cố vấn (Advisory) để đánh giá chất lượng từng cửa sổ rally mà Pass 1 đã cắt:
- **Phân loại $P(\text{live})$:** Sử dụng Logistic Regression hoặc Random Forest trên các đặc trưng rút ra từ Pass 1 và Pass 2 (mật độ chuyển động của người, số lần bóng qua lưới, tư thế người chơi).
- **Serve Gate (`serve_gate.py`):** Kiểm tra xem đầu cửa sổ có hành vi phát bóng hợp lệ không (người đứng sau vạch cuối sân, vung vợt đưa bóng về phía sân đối diện). Nếu không có cú giao bóng và năng lượng thấp, cửa sổ sẽ bị gán nhãn `drop` với lý do `no_serve`.
- **Tách gộp (Split/Merge):** Chuẩn bị cơ chế tách các pha bóng bị gộp nhầm khi người chơi chuẩn bị bóng nhanh giữa 2 điểm.
- **Ghi chú quan trọng:** Tầng này chỉ xuất file JSON khuyến nghị (`data/refine/<video_id>.json`), **chưa bao giờ tự ý ghi đè** vào bảng `rally_labels` để đảm bảo tính an toàn dữ liệu.

---

## 4. HỆ THỐNG PHÂN TÍCH KỸ THUẬT & AI COACHING

Toàn bộ module nằm độc lập trong thư mục `backend/app/rallyanalysis/` và tuân thủ nguyên tắc: **Chỉ đọc dữ liệu từ DB, không bao giờ chỉnh sửa code của tầng CV.**

### 4.1. Phát hiện cú đánh độc lập hoàn toàn với bóng (`contact_detect.py`)

Vì bóng ở góc quay xa thường chỉ có kích thước $2-3$ pixel và dễ mất dấu, PickleIQ đưa ra một quyết định kiến trúc đột phá: **Phát hiện cú đánh (contact detection) hoàn toàn bằng động học tư thế (Pose Kinematics), không phụ thuộc vào việc tìm thấy bóng!**

- Lấy chuỗi tọa độ 2 cổ tay trái và phải (`L_WRIST = 9, R_WRIST = 10`) của từng người chơi qua từng khung hình.
- Tính vận tốc di chuyển cổ tay tức thời (lấy giá trị $\max$ của 2 cổ tay để tự thích ứng người thuận tay trái hay tay phải).
- Áp dụng **ngưỡng động học tương đối theo từng người (Adaptive Threshold)**:
  $$\text{Threshold}_{\text{player}} = \text{Median}(v) + k \cdot \text{MAD}(v)$$
  *(trong đó $\text{MAD}$ là Median Absolute Deviation, $k = 3.5$, sàn tối thiểu $40\text{ px/s}$)*.
- Nhờ công thức này, hệ thống không bị đánh lừa bởi người chơi năng động (nhiều cử chỉ tay) hoặc bỏ sót người chơi điềm tĩnh có biên độ vung vợt ngắn.
- Các đỉnh vận tốc cách nhau $< 0.35\text{ s}$ sẽ được gộp lại thành 1 cú đánh duy nhất để tránh việc tính cả lúc tăng tốc và giảm tốc thành 2 cú đánh khác nhau.

---

### 4.2. Khai thác 7 chỉ số sinh cơ học (Biomechanical Metrics)

Tại mỗi thời điểm xảy ra cú đánh (`ContactEvent`), hệ thống tính toán vector đặc trưng `ShotFeatureVector`:

| STT | Chỉ số | Điểm khớp xương (COCO) | Ý nghĩa kỹ thuật | Phân nhóm (Category) |
|---|---|---|---|---|
| 1 | **`knee_bend_deg`** | Hông (11/12) - Đầu gối (13/14) - Cổ chân (15/16) | Độ khuỵu gối để hạ thấp trọng tâm khi đánh bóng | `footwork` |
| 2 | **`shoulder_rotation_deg`** | 2 Vai (5, 6) so với đường thẳng nối 2 Hông (11, 12) | Góc mở xoay thân người chuẩn bị vung vợt | `paddle_prep` |
| 3 | **`elbow_extension_deg`** | Vai (5/6) - Khuỷu tay (7/8) - Cổ tay (9/10) | Độ duỗi tay tại điểm chạm (tránh bị bó hẹp sát người) | `contact_point` |
| 4 | **`weight_transfer_score`** | Chuyển dịch hông trên mặt phẳng sân trước $\rightarrow$ sau | Độ dồn trọng tâm về phía trước vào cú đánh | `contact_point` |
| 5 | **`contact_height_m`** | Tọa độ mặt sân của cú đánh so với lưới | Độ cao tương đối tại điểm tiếp xúc bóng | `contact_point` |
| 6 | **`follow_through_completion_score`** | Quãng đường cổ tay di chuyển sau tiếp xúc | Mức độ hoàn tất đường vung vợt qua vai | `follow_through` |
| 7 | **`split_step_delay_s`** | Thời gian rơi của 2 cổ chân trước khi đối thủ đánh | Độ trễ thực hiện bước đệm split-step để đón bóng | `footwork` |

#### Cơ chế bảo toàn dữ liệu (Data Integrity & Confidence Gating)
- Mỗi khớp xương đi kèm với giá trị độ tin cậy $KP\_CONF$ từ YOLO.
- Nếu bất kỳ khớp xương thành phần nào có $KP\_CONF < 0.5$, trường chỉ số tương ứng sẽ được đặt là `None`.
- Prompt gửi cho LLM có quy tắc bất di bất dịch: **Cấm nói về bất kỳ chỉ số nào bị `null`**. Không suy đoán, không giả định.

#### Cơ chế tính điểm lệch cá nhân hóa (Per-Player Relative Scoring)
Thay vì áp đặt một chuẩn mực cố định cho mọi người (ví dụ: bắt ai cũng phải gập gối $120^\circ$), hệ thống lưu phân phối của chính người chơi đó trong suốt video và dùng tiêu chuẩn ngoại lai **Tukey Fences**:
$$\text{Fence}_{\text{low}} = Q_1 - 1.5 \times \text{IQR}, \quad \text{Fence}_{\text{high}} = Q_3 + 1.5 \times \text{IQR}$$
Chỉ những cú đánh vượt ra ngoài ranh giới này mới bị tính là bất thường (`worst` hoặc `best`). Đối với những lỗi sai nghiêm trọng mang tính phổ quát (như đứng thẳng tắp đơ chân, vung tay cụt lủn trên cú đánh bóng nhanh), hệ thống bổ sung tập luật hẹp `REFERENCE_BANDS`.

---

### 4.3. Huấn luyện viên AI đa phương thức (Multimodal LLM Coaching)

Quy trình sinh báo cáo thông minh thông qua Anthropic Claude:
1. **Lọc danh sách ứng viên (Salience Ranking):** Từ hàng trăm cú đánh, thuật toán chọn ra tối đa 16 cú đánh có vấn đề rõ nhất, cộng điểm ưu tiên cho cú đánh làm hỏng pha bóng (`RALLY_ENDING_BONUS`) và cú đánh có nhiều chỉ số cùng sai lệch (`MULTI_METRIC_BONUS`).
2. **Trích xuất khung hình trực quan (Keyframe Extraction):** Với các cú đánh được chọn, hệ thống trích xuất ảnh crop cận cảnh người chơi tại thời điểm chuẩn bị, tiếp xúc và kết thúc vung vợt, mã hóa thành Base64.
3. **Gọi API Claude:** Gửi cả hình ảnh và bảng số liệu sinh cơ học vào prompt. Claude đóng vai trò HLV Pickleball chuyên nghiệp:
   - Phân tích lỗi cụ thể và giải thích nguyên nhân dựa trên hình ảnh thực tế.
   - Khen ngợi 1-2 pha xử lý mẫu mực để tạo động lực.
   - Đưa ra bài tập khắc phục cụ thể cho từng người chơi.

---

## 5. VÒNG LẶP HỌC TỰ ĐỘNG & BẢNG THAM SỐ TOÀN CỤC

Một trong những tính năng tiên tiến nhất của PickleIQ là khả năng "càng dùng càng thông minh" (The Compounding Learning System):

```mermaid
flowchart TD
    UserCorrection["Người dùng sửa nhãn trên UI\n- Sửa mốc thời gian rally (Pass 1)\n- Chấm lại vị trí quả bóng (Ball spot-fix)"]
    
    UserCorrection --> DiscrepancyCalc["Bộ tính toán sai lệch (analysis/metrics.py)\n- So sánh Human GT vs AI Prediction\n- Tính IoU thời gian, sai lệch biên Start/End"]
    
    UserCorrection --> ParamUpdateEngine["Bộ đề xuất tham số (learning/updates.py)\n- Tính gradient điều chỉnh tham số\n- Giới hạn trong DEFAULTS & BOUNDS"]
    
    ParamUpdateEngine --> RiskRouter{"Phân loại rủi ro (Risk Level)"}
    
    RiskRouter -- Thấp (Low-risk) --> AutoCommit["Tự động tăng version LearnedParams mới\n- Lưu vào bảng learned_params"]
    RiskRouter -- Trung bình (Medium-risk) --> PendingTable["Đưa vào bảng pending_changes\n- Chờ Admin phê duyệt qua API /api/models"]
    
    AutoCommit --> FutureClips["Mọi video upload sau này tự động\ntải bộ LearnedParams mới nhất!"]
```

- Toàn bộ các tham số như độ trễ, ngưỡng năng lượng, hệ số lề, diện tích bóng đều được định nghĩa giới hạn an toàn trong [learning/params.py](../backend/app/learning/params.py).
- Bảng `param_eval` lưu điểm số của từng phiên bản tham số (Mean Absolute Start/End Error, Match Rate), giúp lập biểu đồ so sánh sự tiến bộ của AI qua thời gian.

---

## 6. THIẾT KẾ CƠ SỞ DỮ LIỆU & HỆ THỐNG API

### 6.1. Cấu trúc Database SQLite (WAL Mode)

Hệ thống sử dụng SQLite với chế độ Write-Ahead Logging (WAL) tại `data/app.db` ([db.py](../backend/app/db.py)). Thiết kế lưu trữ tối giản, chỉ lưu dữ liệu cấu trúc và JSON, không lưu video:

- `videos`: Quản lý danh sách file video, kích thước, fps, liên kết hiệu chỉnh sân và phiên bản `learned_params`.
- `jobs`: Quản lý hàng đợi tác vụ bất đồng bộ (`pass1`, `pass2`, `contacts`, `learn`).
- `calibrations`: Tọa độ 4 góc sân, ma trận $H$ $3 \times 3$, tiêu cự `focal_px` (toàn cục hoặc riêng từng clip).
- `rally_labels`: Các khoảng thời gian pha bóng (`start_frame`, `end_frame`, nguồn `human` hoặc `pass1`).
- `overlays`: Lưu trữ chunk JSON per-frame chứa tọa độ 17 khớp xương của người chơi, tọa độ bóng, vector vận tốc.
- `contact_events`: Danh sách từng cú đánh (thời gian, người đánh, đội, vị trí sân, cú thuận/nghịch tay, cú giao bóng).
- `coaching_reports`: Báo cáo huấn luyện chi tiết, danh sách lời khuyên (tips) và nhận xét tổng quát từ LLM.
- `coaching_selections`: Quản lý các khoảng video do người dùng chọn lọc để chạy phân tích sâu.
- `ball_corrections`: Dữ liệu sửa vị trí bóng thủ công làm Ground Truth.
- `learned_params`: Lịch sử các phiên bản tham số tối ưu toàn cục.

---

### 6.2. Danh mục RESTful API chính (`/api`)

| Nhóm Router | Endpoint tiêu biểu | Chức năng |
|---|---|---|
| **`media`** | `POST /api/upload`<br>`GET /api/videos`<br>`GET /api/jobs/{id}` | Upload video, lấy danh sách video, theo dõi tiến độ công việc |
| **`annotate`** | `POST /api/annotate/calibration`<br>`POST /api/annotate/rally-label`<br>`POST /api/annotate/ball-correction` | Lưu hiệu chỉnh sân, sửa mốc pha bóng, đánh dấu lại vị trí bóng |
| **`analyze`** | `GET /api/analyze/overlays/{id}`<br>`POST /api/analyze/reprocess`<br>`GET /api/analyze/discrepancies` | Lấy dữ liệu vẽ khung xương, chạy lại phân tích, so sánh người vs AI |
| **`rally_analysis`** | `POST /api/rally-analysis/{id}/detect-contacts`<br>`GET /api/rally-analysis/{id}/position-metrics`<br>`POST /api/rally-analysis/{id}/coaching-report` | Tính toán cú đánh, tính thời gian đứng bếp (Kitchen arrival), gọi Claude làm báo cáo HLV |
| **`models`** | `GET /api/models`<br>`POST /api/models/{name}/promote` | Quản lý vòng đời mô hình AI (Shadow $\rightarrow$ Live $\rightarrow$ Archived) |
| **`chat`** | `POST /api/chat` | Trợ lý thông minh giải đáp thắc mắc và kiểm tra log hệ thống |

---

## 7. KIẾN TRÚC FRONTEND KÉP (DUAL FRONTEND)

Hệ thống sở hữu cơ chế định tuyến đặc biệt tại [frontend/src/AppRoot.jsx](../frontend/src/AppRoot.jsx), cho phép chạy song song 2 giao diện người dùng mà không bị mất trạng thái khi chuyển đổi:

1. **PickleIQ Consumer Flow (`frontend/src/pickleiq/`):**
   - Dành cho người dùng cuối (Vận động viên, Huấn luyện viên thể thao).
   - Thiết kế tinh gọn, hiện đại với các màn hình:
     - `PastClipsList`: Quản lý danh sách các trận đấu đã quay.
     - `Pass1Screen`: Hiển thị tiến độ tìm pha bóng và duyệt nhanh danh sách rally.
     - `Pass2Screen`: Theo dõi tiến độ trích xuất pose người và bóng.
     - `RallyReviewScreen`: Xem lại từng pha bóng cắt gọn.
     - `AnalysisScreen` & `ShotHeatmap`: Bản đồ nhiệt các cú đánh, tỉ lệ đánh bóng ngắn/dài, mức độ kiểm soát khu vực bếp (NVZ).
     - `ResultsScreen`: Xem nhận xét của HLV AI, các khuyến nghị cải thiện tư thế.

2. **Developer & Testing Workspace (`frontend/src/Workspace.jsx`):**
   - Dành cho kỹ sư AI và chuyên viên dán nhãn dữ liệu.
   - Bao gồm 4 tab kỹ thuật:
     - **Tab 1 - Setup:** Canvas nhấp chọn 4 góc sân để tính ma trận Homography và kiểm tra camera.
     - **Tab 2 - Pass 1 Rallies:** Timeline chi tiết các cửa sổ pha bóng, đánh giá Keep (👍) / Drop (👎) để huấn luyện bộ lọc Refine.
     - **Tab 3 - Pass 2 Detection:** Trình phát video chuyên dụng vẽ đè khung xương 17 điểm và quỹ đạo bóng. Hỗ trợ phím tắt dán nhãn bóng: **B** (Bounce - nảy), **H** (Hit - chạm vợt), **N** (None), kiểm tra In/Out.
     - **Tab 4 - Rally Analysis:** Bảng điều khiển phân tích sâu chuyển động khớp xương, kích hoạt sinh báo cáo HLV từ Claude.

---

## 8. ĐÁNH GIÁ TỔNG QUAN, HẠN CHẾ VÀ HƯỚNG MỞ RỘNG

### 8.1. Các điểm mạnh vượt trội
- **Tính khả thi thực tế cao:** Giải quyết triệt để bài toán chi phí tính toán bằng kiến trúc 2-Pass (quét 100% video chỉ với tài nguyên siêu nhẹ, chỉ dồn lực xử lý nặng cho 20% thời lượng có rally).
- **Hệ thống tự hoàn thiện dữ liệu:** Tạo ra một vòng tuần hoàn khép kín: Sử dụng $\rightarrow$ Gặp lỗi $\rightarrow$ Người dùng gắn nhãn sửa $\rightarrow$ Hệ thống tự sinh Ground Truth $\rightarrow$ Tự tinh chỉnh tham số toàn cục.
- **Tiêu chuẩn dữ liệu nghiêm ngặt:** Triết lý "Zero fabrication" giúp các nhận xét sinh cơ học mang tính khoa học chuẩn xác, tạo niềm tin cho người học thể thao thay vì các nhận xét chung chung vô căn cứ.
- **Tách biệt hạ tầng xuất sắc:** Cơ chế tự động bật/tắt EC2 GPU qua Lambda và S3 giúp tiết kiệm tối đa chi phí vận hành máy chủ đám mây.

### 8.2. Các hạn chế còn tồn tại (theo tài liệu gốc của tác giả)
- **Bóng ở phần sân xa (Far-court Ball Tracking):** Khi bóng bay về vạch cuối sân xa, kích thước quả bóng chỉ còn $1-2$ pixel trên video. Khả năng khôi phục chiều cao $z$ và phát hiện điểm nảy tại vùng này còn nhiều nhiễu.
- **Hiện tượng dính pha bóng (Merged Rallies):** Khi các đấu thủ giao bóng lại quá nhanh hoặc đứng sẵn sàng ở vạch phát bóng, bộ phân loại $P(\text{live})$ của Pass 1 có thể giữ trạng thái mở quá lâu, dẫn đến 2 pha bóng liên tiếp bị gộp thành một cửa sổ.
- **Phạm vi nhận diện lỗi (Fault Detection):** Chưa phát hiện được các lỗi kỹ thuật không có dấu hiệu bóng rõ rệt như chạm chân vào bếp khi volley (foot fault / kitchen fault) hoặc lỗi chuyển động tay khi giao bóng trái luật.

---

## 9. HƯỚNG DẪN TRIỂN KHAI VÀ CHẠY THỬ NGHIỆM

### Cài đặt môi trường Backend (Python 3.12)
Tại thư mục gốc [PickleIQ](../):
```powershell
cd D:\pick1\PickleIQ

# Tạo file cấu hình môi trường
Copy-Item .env.example .env

# Chọn bộ thư viện tương ứng với phần cứng của bạn:
# Nếu dùng GPU NVIDIA:
npm run setup:backend:cuda

# Nếu dùng Intel Arc GPU hoặc CPU:
npm run setup:backend
```

### Cài đặt Frontend & Khởi chạy song song
```powershell
# Cài đặt thư viện Node
npm install

# Khởi chạy đồng thời cả Backend (:8420) và Frontend Vite (:5173)
npm run dev
```
Mở trình duyệt tại địa chỉ: `http://localhost:5173`. Chuyển đổi linh hoạt giữa giao diện người dùng **PickleIQ** và bảng điều khiển kỹ thuật **Testing** ở góc trên bên phải màn hình.
