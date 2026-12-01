# X.07 — Bảo toàn khung cử động và overlay khi phóng to video toàn màn hình

Người dùng phản ánh: "sau khi toi phong to video da phan tich xong roi thi nó khong hien khung cử động".

## Phân tích

- **Mục tiêu**: Đảm bảo khi người dùng phóng to toàn màn hình (fullscreen) video đã phân tích, toàn bộ khung cử động (bounding box người chơi, khung xương dáng người skeleton, vị trí bóng) vẫn hiển thị sắc nét và căn khớp chính xác theo video.
- **Nguyên nhân gốc rễ**:
  - Trong `VideoPreview.jsx`, thẻ `<video>` sử dụng thuộc tính `controls` mặc định của trình duyệt mà không ẩn nút fullscreen (`controlsList="nofullscreen"`).
  - Khi người dùng bấm nút phóng to mặc định của trình duyệt trên thanh điều khiển video, trình duyệt chỉ đưa duy nhất phần tử `<video>` lên lớp hiển thị toàn màn hình (*fullscreen top-layer*).
  - Thẻ `<canvas className="pickleiq-video-overlay">` (nơi vẽ khung cử động người chơi và bóng) là phần tử cùng cấp (sibling) nằm trong `<figure>`, nên bị trình duyệt bỏ lại ở DOM thường bên dưới và biến mất hoàn toàn.
  - Mã trong `VideoPlayer.jsx` (công cụ `/testing`) đã từng xử lý vấn đề này bằng cách đưa phần tử cha wrapper lên fullscreen thay vì đưa thẻ `<video>` trực tiếp, nhưng `VideoPreview.jsx` của giao diện người dùng chính chưa được áp dụng cơ chế này.
- **Đầu vào & đầu ra**:
  - Đầu vào: Màn hình kết quả phân tích (`ResultsScreen.jsx`) hoặc màn hình xem trước (`Pass2Screen.jsx`).
  - Đầu ra: Nút phóng to toàn màn hình chuyên dụng điều khiển đưa toàn bộ container `<figure>` (gồm cả video và canvas) lên fullscreen; ẩn nút fullscreen đơn lẻ của thẻ video; hỗ trợ lắng nghe sự kiện `fullscreenchange` tự động chuyển đổi sang wrapper nếu người dùng kích hoạt fullscreen bằng phím tắt.

## Kế hoạch

1. Cập nhật [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx):
   - Thêm `figureRef`, state `isFs`.
   - Thêm `controlsList="nofullscreen"` trên thẻ `<video>`.
   - Bổ sung nút bấm phóng to `⛶` / thu nhỏ `✕` đồng bộ wrapper lên toàn màn hình.
   - Lắng nghe sự kiện `fullscreenchange` để tự động khôi phục / nâng cấp toàn bộ wrapper lên fullscreen nếu trình duyệt kích hoạt trên thẻ `<video>`.
2. Cập nhật [pickleiq.css](../../frontend/src/pickleiq/pickleiq.css):
   - CSS cho `.pickleiq-video-preview:fullscreen` và `.pickleiq-video-controls-overlay`.
   - Đảm bảo video hiển thị `object-fit: contain` trên nền đen và canvas giữ `z-index` hiển thị trên video.
3. Kiểm thử với script tích hợp [verify-pickleiq-integration.mjs](../../frontend/verify-pickleiq-integration.mjs) và build Vite `npm run build`.

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| Thẻ video có `controlsList="nofullscreen"` ngăn trình duyệt fullscreen riêng lẻ | Code review |
| Nút phóng to toàn màn hình đưa cả wrapper (video + canvas) lên fullscreen | Code review + CSS fullscreen rule |
| Layout canvas duy trì khớp tỷ lệ khi phóng to | `node frontend/verify-overlay-draw.mjs` |
| Frontend build sạch lỗi | `npm --prefix frontend run build` |

- Ngày đọc lại kế hoạch: 2026-11-20

## Nhật ký triển khai

- Ghi nhận lỗi `BUG-0004` trong `docs/tracking/BUGS.md`.
- Cập nhật `VideoPreview.jsx`: thêm `figureRef`, `controlsList="nofullscreen"`, nút phóng to `⛶`, xử lý `fullscreenchange` và double-click.
- Cập nhật `pickleiq.css`: thêm CSS fullscreen cho `.pickleiq-video-preview` giữ nguyên overlay canvas hiển thị sắc nét trên nền tối.
- Chạy kiểm tra tích hợp và build Vite thành công.

## Bug

- [BUG-0004](../tracking/BUGS.md#bug-0004): Khung cử động bị mất khi phóng to video do chỉ phần tử video được đưa lên fullscreen. Trạng thái: `CLOSED`.

## Tự review và bằng chứng

- Diff đã review:
  - `frontend/src/pickleiq/components/VideoPreview.jsx`: Chuyển đổi fullscreen từ phần tử video sang phần tử cha `<figure>`, bảo toàn cả video và canvas overlay khi phóng to/thu nhỏ.
  - `frontend/src/pickleiq/pickleiq.css`: Bổ sung CSS cho `.pickleiq-video-preview:fullscreen` và khối điều khiển `.pickleiq-video-controls-overlay`.
- Lệnh kiểm tra đã chạy:
  - `node frontend/verify-pickleiq-integration.mjs` -> Pass.
  - `node frontend/verify-overlay-draw.mjs` -> Pass.
  - `npm --prefix frontend run build` -> Pass (built in 984ms).
- Kết quả tiêu chí nghiệm thu: Đạt 100%.

## Kết thúc

- Ngày hoàn thành: 2026-11-20. Trạng thái: `DONE`.
