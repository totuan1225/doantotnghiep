# X.40 — Thanh tua và bảng chọn pha thu gọn trong toàn màn hình

Trạng thái: `DONE`, 2026-12-03. Nguồn: người dùng yêu cầu lập kế hoạch có thanh tua dưới video như YouTube khi phóng to, và thanh chọn đoạn có thể mở/đóng. Bug liên quan: [BUG-0047](../tracking/BUGS.md#bug-0047), BUG-0048/0049/0050 đã sửa và đóng.

## Phân tích

- Phạm vi: Phòng phân tích video của PickleIQ, frontend React/Vite. Hiểu thanh chọn đoạn là danh sách pha bóng đã phân tích đang có (Pha 1, 2…), không phải thao tác chỉnh ranh giới/cắt file. Các đường dẫn triển khai tính từ Git root PickleIQ; không dùng cây pickleball-unified.
- Đã đọc AGENTS, mẫu task, frontend guidelines và mã VideoPreview/VideoAnalysisWorkspace/CSS. Không thêm thư viện, model, API hoặc dữ liệu ngoài. Dùng original video và nguồn thời gian/phân đoạn hiện có.
- Nguyên nhân xác nhận: `VideoPreview` fullscreen chính figure để video/canvas đi cùng nhau, trong khi transport/timeline/rally tiles ở các phần tử anh em do `VideoAnalysisWorkspace` render. Workspace truyền showControls=false nên native video controls cũng không thay thế được chúng. Ảnh người dùng thể hiện đúng giới hạn DOM này.
- Yêu cầu: điều khiển bên trong fullscreen, đồng bộ cùng video; lựa chọn pha mở/đóng mà không thoát fullscreen. Giữ chính xác overlay/canvas sau tua, không remount video hoặc tải lại source chỉ vì mở bảng chọn.

## Thiết kế dự kiến

- Thanh đáy phủ gradient tối: seek bar toàn chiều ngang phía trên, hàng điều khiển ngay dưới có phát/dừng, âm thanh, giờ hiện tại/tổng thời lượng, lùi/tiến, tốc độ, nút `Pha bóng` và thoát fullscreen. Vùng nhận thao tác seek đủ lớn dù đường tiến trình mảnh.
- Mặc định danh sách pha đóng. Nút `Pha bóng (N)` mở dải thẻ ngay trên thanh đáy: số pha, thời gian bắt đầu/kết thúc, thời lượng; pha đang xem được tô rõ và cuộn tới khi cần. Có nút đóng riêng; chọn pha giữ trạng thái mở để dễ đổi pha liên tiếp. Không tạo popup ngoài fullscreen root.
- Thanh điều khiển tự ẩn khoảng 3 giây khi video đang phát và không tương tác. Luôn hiện khi dừng, tua, hover/focus controls hoặc bảng pha đang mở. Chuột di chuyển, chạm hoặc bàn phím làm hiện lại; hỗ trợ touch không phụ thuộc hover. Gradient vừa đủ đọc, tránh che phần sân bằng panel cao.
- Bảng pha tối đa khoảng 140–180 CSS px trên màn hình lớn, cuộn ngang; màn hình nhỏ thu gọn chiều cao và nút, không tràn viewport. Không đổi kích thước video khi mở bảng, giữ object-fit:contain và canvas trùng nội dung video. Định vị độc lập với letterbox.
- Dùng cùng trạng thái thời gian, playbackRate, mute và callbacks chọn pha của workspace cho cả hai chế độ. ESC giữ hành vi fullscreen của trình duyệt; đóng bảng bằng nút riêng. Đổi clip reset bảng, giữ lifecycle hiện hành khi thoát/vào fullscreen.

## Kế hoạch — 5 bước

1. **Tách và dùng chung điều khiển.** Dự kiến thêm `frontend/src/studio/components/VideoTransportControls.jsx` và `RallyPicker.jsx` (xác nhận tên/thư mục trước code). Chuyển phần transport/rally tiles đang có thành component dùng chung, giữ một videoRef và một nguồn state/callback. Ghi lại baseline play/seek/speed/mute/skip để đối chiếu.
2. **Đưa giao diện điều khiển vào fullscreen root.** Bổ sung slot/render prop optional cho `frontend/src/pickleiq/components/VideoPreview.jsx`; workspace truyền thanh điều khiển và bảng pha, không để component dùng chung phụ thuộc Studio. Khi fullscreen hiển thị thanh ở đáy figure; layout thường tiếp tục dùng điều khiển bên ngoài. Không bật chồng native controls, không mount video thứ hai. File chính `VideoAnalysisWorkspace.jsx`, `VideoPreview.jsx`, CSS PickleIQ/Studio tương ứng.
3. **Thêm seek bar liên tục và thao tác.** Tua theo source seconds, giờ hiện tại/tổng thời lượng và timestamp khi hover/kéo. Khi bắt đầu kéo ghi nhận đang phát và tạm dừng; preview vị trí có throttle theo animation frame, kết thúc kéo mới khôi phục trạng thái phát. Không để auto-skip giành điều khiển khi đang scrub. Trong chế độ chỉ pha, resolve vị trí khoảng nghỉ theo quy tắc skip hiện tại lúc commit/resume; toàn video tua được mọi vị trí. Bàn phím khi player có focus: Space phát/dừng, trái/phải tua, F fullscreen; không chiếm phím của ô nhập/range/nút đang thao tác. Slider có tên và aria-valuetext theo thời gian.
4. **Hoàn thiện bảng pha và tự ẩn.** Nút mở/đóng, danh sách dùng cùng segments/seekToRally, active tile và cuộn ngang. Chọn pha giữ fullscreen, phát/dừng/tốc độ/âm thanh; giữ controls hiện khi panel mở hoặc keyboard focus bên trong. Timer được dọn khi unmount/đổi clip/thoát fullscreen, không gây cập nhật muộn. Responsive và lớp phủ phải không chặn nút overlay/thoát fullscreen ở trên.
5. **Kiểm tra và nghiệm thu.** Build, fixtures integration/overlay/frame-clock hiện có; chỉ thêm fixture cần cho quy tắc scrub/skip hoặc controller được tách. Chrome video thật: fullscreen seek đang phát/đang dừng, mở/đóng/chọn pha, tốc độ/mute, tự ẩn/focus/touch, ESC và vào lại, đổi clip, buffering/cold seek; viewport 800/1440/fullscreen. Kiểm tra hai chế độ xem, P1–P4/đường bóng và mốc bóng chết sau tua. Smoke luồng dùng VideoPreview ở màn hình khác và guard `/testing`; không đổi giao diện nội bộ. Lưu ảnh/log ignored trước đánh dấu đạt.

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| Fullscreen có seek bar và các nút ngay ở đáy | Ảnh fullscreen và click/keyboard thực tế, không native-controls chồng |
| Bảng pha mở/đóng và chuyển pha không thoát fullscreen | Chọn ít nhất ba pha xa nhau, active tile/time đồng bộ |
| Một nguồn trạng thái phát, không restart khi mở bảng | Theo dõi currentTime, paused, rate, muted và source URL trước/sau |
| Tua không bị auto-skip kéo ngược hoặc bật phát ngoài ý muốn | Kéo qua khoảng nghỉ ở cả hai mode, kiểm tra commit và resume |
| Controls tự ẩn nhưng luôn thao tác được | Playing/paused, pointer, focus bàn phím, panel mở, touch |
| Overlay vẫn bám video sau tua/fullscreen | Frame clock/canvas/letterbox, đủ P1–P4, không vệt sau cutoff |
| Không làm hỏng màn hình thường và luồng khác | Build + regression và smoke các nơi dùng VideoPreview |

- Không migration backend/DB, không phân tích lại clip hoặc sửa ranh giới pha. Rollback riêng diff X.40, bảo toàn mọi thay đổi có sẵn X.39 và các task trước. Không commit/push nếu chưa được yêu cầu.
- Cần đọc lại kế hoạch và mã trước bước `IN_PROGRESS`; nếu thay cấu trúc component/props, cập nhật hồ sơ trước triển khai.

## Nhật ký và tự review

- 2026-12-03: Người dùng yêu cầu thực hiện. Đã đọc lại kế hoạch/mã/AGENTS và frontend guidelines, chuyển IN_PROGRESS trước code. Chốt component tại studio/components (transport, rally picker, fullscreen controls), slot renderFullscreenControls optional trong VideoPreview, một ref scrub chung và helper resolve target theo rule hiện có. Không đổi backend/DB hoặc pipeline; giữ mọi diff X.39 có sẵn.

- 2026-12-03: `ANALYZING` → `PLAN_READY` sau audit DOM/fullscreen và lưu kế hoạch. Chỉ thay tài liệu, chưa triển khai runtime, chưa chạy build/browser để nghiệm thu tính năng. Không gọi các tiêu chí dự kiến là kết quả đã đạt.
- Dòng PLAN_READY ở trên là lịch sử trước triển khai. Đã thực hiện năm bước: dùng chung VideoTransportControls/RallyPicker, thêm FullscreenPlaybackControls và helper playbackSeek.js; VideoPreview nhận renderFullscreenControls/seekInteractionRef/onMutedChange optional. Một videoRef và state của workspace, không mount thêm video hoặc sửa source khi mở bảng. Tooltip tracking sửa về bật/tắt đường bóng để phù hợp nét liền đang dùng.
- Slider source-time preview qua animation frame, lưu play state và tạm dừng trong transaction; commit resolve khoảng nghỉ theo rule hiện có. Native range quản lý kéo, document nhận pointerup/cancel, cleanup khi unmount/source đổi. Cancel hoặc thoát fullscreen giữa drag khôi phục mốc/trạng thái trước kéo; không phát nhầm clip mới.
- Tự ẩn 3 s bằng opacity/pointer-events, giữ tab/focus để không tự hiện lại do blur. Giữ hiện khi pause/keyboard focus/hover/drag/panel; con trỏ video cũng ẩn khi controls ẩn. Space/trái/phải/F khi figure focus, Escape explicit exit an toàn (không toggle trở lại), giữ hành vi riêng của input/button.
- Đã review diff trong shared Preview/workspace/CSS và đọc các file mới. BUG-0048 scope props được phát hiện sau build và sửa trước nghiệm thu; BUG-0049 native capture và BUG-0050 blur/wake được tìm bằng chuột thật và sửa. Không đưa lỗi thử nghiệm vào kết luận đạt.
- Node fixtures playback-seek (gap/full/end/clamp/no data), integration, overlay-draw, video-frame-clock PASS. Build cuối PASS 72 modules; diff check PASS. Không thêm dependency, không thay backend/DB/model/ranh giới hoặc giao diện nội bộ.
- Chrome trên localhost chính: 14 nhóm kiểm tra core + 7 bổ sung đạt, errors=[] trong cả hai log. Normal/fullscreen chung video node, chọn pha 10/2/12/5 giữ pause/rate/mute/fullscreen; chọn pha đang phát tiếp tục phát. Slider thật 160 s full mode giữ 160, rally-only commit 187,15 s ở cả paused/playing. Step một frame, tốc độ/âm thanh, tự ẩn/panel giữ hiện, Space/arrow/F/Escape, fullscreen vào lại đạt. 800/1440 đã chụp/xem ảnh, canvas rect không đổi khi mở panel.
- Bổ sung: click Play thật rồi rời chuột ẩn sau 3,6 s; touch drag tới 240 s rồi touchCancel về 99,2 s vẫn paused; exit giữa drag khôi phục và tiếp tục phát; seek cuối rally về 514,11 s không restart; đổi clip reset panel; mount VideoPreview mặc định vẫn controls=true và không có custom UI. Probe component chỉ trong Chrome riêng, được unmount sau smoke.
- Harness cũng được sửa riêng: không serialize DOM qua CDP, bảo đảm focus khi fullscreen và chờ window resize, gửi đúng button/buttons khi drag; dùng 160 s là khoảng nghỉ thật (150 s nằm trong pha 8), chờ React commit trước click tile. Đây là sửa công cụ nghiệm thu, không nới tiêu chí sản phẩm.
- Evidence ignored tại data/debug/x40/: browser.py/browser.json, extras.py/extras.json, fullscreen-closed.png/fullscreen-panel.png/fullscreen-800.png/normal-after.png. Profile headless riêng đã đóng và cookie/token thử đã xóa. Server dev chính giữ chạy. `IN_PROGRESS` → `IN_REVIEW` → `DONE` sau review, build và Chrome cuối, 2026-12-03. Không commit/push.

## Kết thúc

- 2026-12-03: Hoàn tất X.40, BUG-0047–0050 CLOSED. [Changelog](../tracking/CHANGELOG.md) · [DEC-0022](../tracking/DECISIONS.md#dec-0022).
