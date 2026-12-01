# X.27 — Loại người ngoài sân khỏi tracking và ngăn gán trùng P1–P4

Nguồn yêu cầu: Ảnh `original1.1.mp4`, frame 5653/9103, có một người ở khu vực ghế ngoài biên phải bị nhận thành P2; cùng frame hiển thị hai box P2.

## Phân tích

- Mục tiêu: Không đưa người ngồi/đứng ngoài sân vào overlay người chơi và không gán cùng một slot cho hai detection trong cùng frame.
- Phạm vi: `backend/app/cv/players.py`, `backend/app/cv/identity.py`; không thay đổi dữ liệu video đã lưu.
- Tái hiện: video `original1.1.mp4`, ID `b24a034c36b5437090a2e7f1b274df89`, frame 5653. Detection ngoài sân có court coordinate `x=6.84m` trong khi mép sân là `COURT_W`; `players.py` cho phép tới `COURT_W + 1.0m`. Hai detection track 2 và track 6 cùng được lưu dưới slot 2.
- Nguyên nhân: (1) lề sideline 1m nhận người ở khu ghế; (2) detection đã được track-ID gán slot không bị loại khỏi danh sách identity của appearance matcher, cho phép slot đó bị tái sử dụng trong frame.
- Rủi ro: Lề quá hẹp có thể bỏ sót cầu thủ chạy ra ngoài biên; cần giữ tolerance nhỏ để xử lý bóng rộng.

## Kế hoạch

1. Giảm tolerance ngang sân xuống 0.45m, giữ tolerance sau baseline như cũ để vẫn theo cầu thủ giao bóng.
2. Loại các slot đã được track-ID chiếm trong frame khỏi appearance matching cùng frame.
3. Phân tích lại video và kiểm tra frame 5653 cùng các frame lân cận; kiểm tra người chơi sát biên thật không bị mất.

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| Người ngoài biên phải không xuất hiện thành P1–P4 tại frame 5653. | Overlay mới của video ID trên, frame 5653. |
| Không có hai detection cùng slot trong một frame. | Rà overlay sau Pass 2 và test regression identity khi môi trường cho phép. |
| Cầu thủ thật chạy sát biên vẫn được giữ nếu nằm trong tolerance 0.45m. | Kiểm tra clip và các frame sát sideline. |

## Nhật ký triển khai

- 2026-11-27: Đã thêm lề ngang sân 0.45m và chặn appearance matcher sử dụng slot đã được track-ID gán trong cùng frame. Chưa chạy lại video; cú pháp module Python cần được kiểm tra.
- 2026-11-27: Đã biên dịch cú pháp `identity.py` và `players.py`; overlay đã lưu của video trên được lọc 312 box ngoài lề sân. Frame 5653 hiện còn một P1 và một P2, không còn box P2 ngoài sân. Chưa xác minh playback trên trình duyệt.

## Bug

- [BUG-0019](../tracking/BUGS.md#bug-0019) — `IN_PROGRESS`.

## Tự review và bằng chứng

- Chờ video được phân tích lại để xác minh kết quả overlay.

## Kết thúc

- Chưa hoàn thành.
