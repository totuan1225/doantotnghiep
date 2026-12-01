# X.26 — Đồng bộ tracking với frame video khi tua tới pha mới

Nguồn yêu cầu: Người dùng báo rằng khi chuyển sang đoạn cắt mới, banner “Đang đệm khung hình video...” phủ lên hình; ảnh cho thấy pha 2, `FRAME 736`, video đã có hình và overlay.

## Phân tích

- Mục tiêu: Không hiển thị tracking lấy từ frame đích chồng lên frame video cũ trong lúc seek/đệm; xóa banner buffering khi frame mới sẵn sàng.
- Phạm vi: `frontend/src/pickleiq/components/VideoPreview.jsx`, luồng seek từ thẻ rally và tua tự động giữa các đoạn.
- Mã hiện có: `onWaiting`/`onStalled` bật `isBuffering`; `onPlaying`, `onTimeUpdate`, `onLoadedData`, `onCanPlay`, và `onSeeked` khi frame sẵn sàng sẽ tắt. Canvas tracking dùng timestamp nguồn để chọn detection.
- Bằng chứng/giả thuyết: Ảnh cho thấy nội dung video đã giải mã tại frame 736 nhưng banner còn hiện. Có khả năng event `waiting` khi seek bật cờ, sau đó `seeked` không xóa cờ trong trường hợp không phát tiếp hoặc thiếu `timeupdate`.
- Bằng chứng bổ sung: Đã đối chiếu video gốc và overlay tại frame 736; box/keypoint khớp khi cùng frame được render. Lệch xuất hiện khi chuyển frame trong lúc banner buffering đang hiện.
- Rủi ro: Giữ overlay trong lúc browser còn hiển thị frame cũ khiến tracking trông lệch khỏi người chơi. Chỉ vẽ khi `!video.seeking`, `readyState >= HAVE_CURRENT_DATA` và không buffering.

## Kế hoạch

1. Cập nhật `onSeeked` để xóa buffering khi `video.readyState >= 2`.
2. Xóa canvas tracking trong lúc video đang seek, chưa có frame hiện tại, hoặc đang buffering; vẽ lại sau khi frame sẵn sàng.
3. Rà soát các event phát video hiện có và kiểm tra tương tác tua pha trong trình duyệt.

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| Sau khi seek tới pha mới có frame hiện tại, banner buffering biến mất. | Tua giữa các pha trong workspace và quan sát sau `seeked`. |
| Khi seek chưa có dữ liệu frame, banner vẫn chờ `loadeddata`/`canplay`/`playing`. | Quan sát lần seek tới pha ở xa trên clip lớn. |
| Tracking không chồng lên frame cũ trong lúc seek/buffering. | Tua tới pha xa và xác nhận canvas hiện lại khi video tới frame đích. |
| Không thay đổi chính sách rally-only skip hoặc video `/testing`. | Rà soát diff và luồng dùng chung `VideoPreview`. |

Không cần migration hoặc thay đổi API.

## Nhật ký triển khai

- 2026-11-27: Đọc lại event `waiting`, `stalled`, `seeked`, `loadeddata`, `canplay`, `playing`, `timeupdate`; kiểm tra box/keypoint frame 736 trên video gốc. Overlay khớp khi video và detections cùng frame; lỗi là canvas vẽ dữ liệu mới lên frame cũ trong lúc seek.
- 2026-11-27: Giữ cập nhật `onSeeked` và chặn vẽ canvas khi `seeking`, `readyState < 2` hoặc buffering.

## Bug

- [BUG-0018](../tracking/BUGS.md#bug-0018) — `OPEN`.

## Tự review và bằng chứng

- Cập nhật `onSeeked` để xóa buffering khi `readyState >= 2`; canvas được xóa và chờ frame mới trong lúc seek/buffering. Chưa kiểm tra tương tác trên trình duyệt.

## Kết thúc

- Chưa hoàn thành.
