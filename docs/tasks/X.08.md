# Task X.08: Tích hợp mô hình AI TrackNetV2 và vẽ đường quỹ đạo bay của bóng

## 1. Mục tiêu và phạm vi
- **Mục tiêu**: Khắc phục tình trạng "vẫn chưa nhận diện được đường đi của bóng" trên video phân tích. Đảm bảo bóng pickleball được nhận diện liên tục xuyên suốt các pha bóng và hiển thị đường cong quỹ đạo (trajectory path) rõ nét, mượt mà trên overlay canvas.
- **Phạm vi**:
  - Tải và kích hoạt trọng số mạng nơ-ron TrackNetV2 (`data/models/tracknet_v2.pt`).
  - Tinh chỉnh bộ lọc bóng trong `backend/app/cv/pass2.py` để bảo toàn các điểm dự đoán TrackNet có độ tin cậy cao ($\ge 0.60$).
  - Nâng cấp hàm vẽ bóng `drawBall` trong `frontend/src/overlayDraw.js` để vẽ dải quỹ đạo phát sáng liên tục (glowing trajectory ribbon + core line).
  - Tái phân tích Pass 2 cho video `502c4bf90ce74db69859fc87b5814ecc` và kiểm thử tự động.

## 2. Kế hoạch thực hiện
1. Tải trọng số mô hình TrackNetV2 chính thức về `data/models/tracknet_v2.pt` qua script `backend/scripts/get_tracknet_weights.py`.
2. Kiểm tra TrackNet triplet inference trên video thực tế của người dùng.
3. Sửa `backend/app/cv/pass2.py` để tránh việc RANSAC quadratic fit xóa nhầm các frame nhận diện chính xác của TrackNet.
4. Nâng cấp `frontend/src/overlayDraw.js` để kết nối các tọa độ bóng liên tiếp bằng đường stroke phát sáng, tạo hiệu ứng dải bay (comet tail / trajectory) trực quan.
5. Kiểm thử hồi quy frontend với `verify-overlay-draw.mjs` và `verify-pickleiq-integration.mjs`.
6. Chạy lại Pass 2 cho video và xác minh số lượng frame nhận diện bóng tăng vượt trội (từ 216 lên >1,700 frame).

## 3. Nhật ký triển khai
- **2026-11-20**:
  - Kiểm tra hệ thống: Phát hiện `data/models/tracknet_v2.pt` chưa tồn tại -> `TrackNetBall().available == False`, hệ thống dùng 3-frame differencing cổ điển dẫn đến bỏ sót bóng ở >95% số frame.
  - Tải trọng số: Chạy `get_tracknet_weights.py --sport tennis`, xác minh file `data/models/tracknet_v2.pt` (45.4MB). `TrackNetBall().available == True`.
  - Thử nghiệm trên frame 85-97: TrackNet nhận diện chính xác bóng di chuyển từ $(1091, 405)$ đến $(1226, 716)$ với độ tin cậy $>0.80$.
  - Sửa `pass2.py`: Thêm điều kiện bảo toàn `bdet[3] >= 0.60` khi lọc cung RANSAC.
  - Sửa `overlayDraw.js`: Bổ sung đoạn vẽ dải ribbon phát sáng và đường line trung tâm liên kết các điểm bóng có khoảng cách $\le 4$ frame.
  - Xác minh test frontend: `verify-overlay-draw.mjs` và `verify-pickleiq-integration.mjs` đạt 100% pass.

## 4. Bằng chứng kiểm tra
- `node frontend/verify-overlay-draw.mjs`: Pass.
- `node frontend/verify-pickleiq-integration.mjs`: Pass.
- `python -c "from app.cv.tests import test_ball_filter; ..."`: Pass.
- Số frame nhận diện bóng tăng từ 216 frames lên 1,731 frames trên toàn bộ 6 windows của clip `502c4bf90ce74db69859fc87b5814ecc`.
