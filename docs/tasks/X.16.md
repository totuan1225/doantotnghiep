# X.16 — Làm rõ badge đánh số player (`P1–P4`) trên lớp overlay video

Nguồn yêu cầu: Người dùng gửi ảnh chụp màn hình khung **Động học & Video AI** và phản hồi *"danh so player dang bi mo va khong nhin ro, hay lam ro"*.

## Phân tích

- Trên video gốc `1920x1080` (`vd3 oick.mp4`) hoặc `2304x1296` (`pickvid1.mp4`), hàm `drawPlayers` ở [overlayDraw.js](../../frontend/src/overlayDraw.js#L212-L299) trước đây vẽ nhãn `P1`..`P4` bằng cỡ chữ cố định `bold 14px system-ui`, màu chữ bán trong suốt (`rgba(..., 0.9)`), không có nền pill/viền tách nền và neo sát mép trái trên `x1 + 3, y1 - 5`.
- Khi canvas `<video>` hiển thị co nhỏ trong giao diện Studio (~0.4–0.5x) và chồng lên dải lưới trắng/xanh hoặc biển quảng cáo nền sáng phía sân xa, cỡ chữ `14px` bị thu về chỉ ~6–7px CSS nên nhòe và khó đọc.

## Kế hoạch & Triển khai

1. Thêm helper `drawPlayerBadge` trong [overlayDraw.js](../../frontend/src/overlayDraw.js):
   - Tự co giãn theo độ rộng canvas (`scale = Math.max(0.85, cw / 1280)`), cỡ chữ `Math.round(Math.max(18, Math.min(44, 22 * scale)))` đậm `800` (tương đương `33px` trên video `1080p`).
   - Vẽ thẻ pill bo góc (`roundRect`) nền tối độ tương phản cao (`rgba(10, 14, 22, 0.94)`), viền theo màu đội (`near`: xanh `#58a6ff`, `far`: cam `#ff9248`), chữ trắng thuần `#ffffff` căn giữa badge và căn giữa ngang phía trên hộp VĐV (`(x1 + x2) / 2`), tự kẹp mép trong `[4, cw - badgeW - 4]` và đẩy vào trong hộp nếu sát mép trên canvas (`y1 < badgeH + gap`).
   - Giữ badge rõ hơn khi frame rơi vào `stale` (`0.88` alpha so với khung/skeleton `0.45`) và luôn phục hồi `g.globalAlpha = 1.0`.
   - Áp dụng thống nhất qua `drawPlayers` cho cả giao diện chính (`VideoPreview.jsx`) và `/testing` (`VideoPlayer.jsx`).
2. Cập nhật kiểm tra thay đổi cả chiều rộng lẫn chiều cao `cv.width !== v.videoWidth || cv.height !== v.videoHeight` trong [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx#L59-L63).
3. Cập nhật fixture trong [verify-overlay-draw.mjs](../../frontend/verify-overlay-draw.mjs) kiểm tra badge `roundRect`, số điểm khớp 17 keypoints + 1 badge pill, kẹp mép trên/trái canvas.

- Ngày đọc lại kế hoạch và điều chỉnh trước khi code: 2026-11-26.

## Tự review và bằng chứng

- `node frontend/verify-overlay-draw.mjs`: **Overlay draw fixtures passed** (exit code 0).
- `node frontend/verify-pickleiq-integration.mjs`: **PickleIQ integration fixtures passed** (exit code 0).
- `npm run build`: **60 modules transformed, built in 1.39s** (exit code 0).
- Kiểm tra module live Vite `http://localhost:5173/src/overlayDraw.js`: HTTP `200`.

## Kết thúc

- Ngày hoàn thành: 2026-11-26
- Liên kết changelog: [Changelog X.16](../tracking/CHANGELOG.md#x16)
