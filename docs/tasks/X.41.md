# X.41 — Thu gọn danh sách pha bóng ở màn hình thường

Trạng thái: `DONE`, 2026-12-03.

## Phạm vi và kế hoạch

Người dùng yêu cầu thu gọn lưới 25 pha đang kéo dài trang. Chỉ sửa bộ chọn pha ở workspace; giữ callback tua, dữ liệu, fullscreen và /testing. Không cần mã/model từ repo tham chiếu.

1. Dùng lại RallyPicker trong một panel có hàng tiêu đề, nút Tất cả pha/Thu gọn và nút cuộn trước/sau.
2. Mặc định một hàng ngang; mở tất cả dùng lưới giới hạn chiều cao, cuộn riêng. Pha đang xem được đưa vào vùng nhìn mà không cuộn cả trang. Đổi clip reset trạng thái.
3. Build và Chrome thật: mở/đóng, chọn pha xa, giữ video/time/rate/mute, bàn phím, 800/1440, fullscreen hồi quy. Review diff và cập nhật sổ theo dõi.

Nghiệm thu: danh sách mặc định chỉ cao một hàng, vẫn truy cập đủ pha; mở tất cả không dài vô hạn; chọn pha vẫn tua đúng; không tràn ngang trang. Không API/DB/migration; rollback riêng diff X.41.

## Nhật ký

- 2026-12-03: Đọc lại kế hoạch và mã trước sửa, chuyển IN_PROGRESS. Panel riêng cho màn hình thường; RallyPicker chỉ bổ sung cuộn nội bộ để tránh làm nhảy trang.

- 2026-12-03: ANALYZING → PLAN_READY. Đã đọc AGENTS/frontend guidelines và mã workspace/RallyPicker/CSS; BUG-0051 ghi nhận trước sửa. Kế hoạch lưu trước code.

- Triển khai RallySelector tại studio/components: một hàng ngang, nút cuộn trước/sau, Tất cả pha/Thu gọn với aria-expanded/controls. Lưới mở rộng max-height 252px, cuộn riêng; key videoId reset khi đổi clip. RallyPicker cuộn chính container thay vì scrollIntoView để không kéo trang ngoài ý muốn. Callback tua giữ nguyên; fullscreen tiếp tục dùng component cũ.
- IN_PROGRESS → IN_REVIEW: đọc lại các file mới và diff liên quan, không sửa backend/dữ liệu/routing/testing. `npm.cmd run build` PASS (73 modules); `node frontend/verify-playback-seek.mjs` PASS; `git diff --check` PASS (chỉ cảnh báo LF/CRLF có sẵn).
- Chrome thật: 8 nhóm core PASS, errors=[]: một hàng 25 tile, cuộn sau, mở lưới có giới hạn, chọn pha 25 giữ video/paused và currentTime=498,953333; thu gọn đưa active vào vùng nhìn; 800px không tràn; Space mở bảng; fullscreen mở/chọn pha giữ video/paused. Hai nhóm bổ sung PASS: chọn pha giữ rate=.5/mute/paused và đổi clip reset compact. Đã xem ảnh 1440 compact/expanded và 800. Evidence ignored data/debug/x41/browser.json, extras.json và ảnh PNG.
- Harness được hiệu chỉnh: mốc thật pha cuối 498,933333 chứ không phải giá trị làm tròn 499; đưa tab lên trước khi gửi phím; fullscreen regression dùng requestFullscreen với userGesture vì click tự động bị header che sau cuộn. Không sửa runtime để phù hợp harness.
- IN_REVIEW → DONE sau nghiệm thu, BUG-0051 VERIFIED → CLOSED. Cookie/local token trong profile nghiệm thu đã dọn. Server dev chính tiếp tục chạy; không commit/push.
