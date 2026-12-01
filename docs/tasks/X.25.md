# X.25 — Ngăn cắt sai pha bóng khi mất dấu bóng hoặc đang chờ giao

Nguồn yêu cầu: Người dùng báo một số đoạn video phân tích đang đánh dở thì đoạn phát kết thúc; ảnh tại Phòng Phân tích Video AI cho thấy `original1.mp4`, pha 21, frame khoảng 13065.

## Phân tích

- Mục tiêu: Không kết thúc đoạn phát chỉ vì detector tạm thời mất dấu bóng; chỉ cắt tại điểm chết khi có bằng chứng dead-ball, còn lại giữ tới ranh giới Pass 1/refined.
- Phạm vi: `backend/app/rallyanalysis/active_play.py` và luồng `/refined` trong `backend/app/api/annotate.py`; không thay đổi dữ liệu lưu hoặc chạy lại Pass 2.
- Bằng chứng: Video `0409fe48648542ffb6b98e0b11cfd34f` có pha 21 Pass 1 `12783–13407`, refined `12845–13425`; active-play trước sửa trả span `13044–13337`, ball end `13322`, trong khi không tìm thấy dead-ball event. Ảnh đầu vào cho thấy user xem pha 21 khi rally vẫn đang diễn ra. Với pha 3, Pass 1 end `2058` nhưng refined end `2086`; frame gốc tới 2086 cho thấy rally còn tiếp diễn, trong khi API giới hạn ở 2058.
- Hợp đồng: `start_frame`/`end_frame` điều khiển vùng phát; `ball_end_frame` chặn vẽ quỹ đạo khi bóng chết hoặc hết quan sát. Không để mất tracking tự suy thành kết thúc rally.
- Phụ thuộc/rủi ro: Kéo tới refined end khi tracking rơi có thể giữ thêm đoạn sau điểm nếu detector bỏ sót event chết bóng; ranh giới được giới hạn bởi cửa sổ Pass 1/refined.

## Kế hoạch

1. Sửa helper active-play để giữ span cuối tới `end_frame` nếu không tìm được dead-ball; giữ `ball_end_frame` tại quan sát cuối. File: `backend/app/rallyanalysis/active_play.py`.
2. Bảo toàn `refined_end_frame` khi API `/refined` chuẩn hóa span; chỉ start vẫn bị chặn dưới bởi Pass 1. File: `backend/app/api/annotate.py`.
3. Kiểm tra helper trên dữ liệu cũ và các ca active-play hiện có; rà soát đường API refined và frontend playback.

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| Khi không có dead-ball event, span cuối đạt ranh giới refined dù vệt bóng mất trước đó. | Chạy ca hồi quy helper và đối chiếu overlay clip `0409fe48`. |
| Khi có dead-ball event xác nhận, span vẫn kết thúc theo dead-ball + tail và ball trail dừng tại dead frame. | Chạy ca hồi quy helper; kiểm tra giữ nguyên quy tắc `ball_end_frame`. |
| Không thay đổi dữ liệu video đã lưu hoặc các ranh giới Pass 1. | Rà soát diff; gọi lại `/refined` trên dữ liệu hiện có. |
| Không giữ đoạn chờ 73.23–78.57 giây trong clip 515 giây; pha thật kế tiếp giữ nguyên. | Đối chiếu video gốc, snapshot trước/sau, API, readiness và playback. |
| Dữ liệu thiếu, serve hỏng có bằng chứng và nhãn người dùng vẫn được giữ; contact của pha sau không đổi ID. | Test waiting/live/interpolated/short-serve/pose-only, human/user_drawn, ordinal và fallback. |
| Nhận xét cũ trong vùng chờ không còn xuất hiện hoặc điều khiển seek. | Test adapter và kiểm tra các nút mốc AI trên giao diện. |

Không cần migration; helper đọc lại overlay đã lưu.

## Nhật ký triển khai

- 2026-11-30: Đọc lại AGENTS, hồ sơ, đặc tả boundary, active_play, API refined, readiness và adapter UI trước code. Bổ sung [BUG-0026](../tracking/BUGS.md#bug-0026--khoảng-chờ-giao-bóng-113119-bị-giữ-thành-pha-phân-tích): đoạn 73.23–78.57 giây của clip 515 giây là chờ giao bóng, không có crossing quan sát; video gốc đã kiểm tra. Không giảm kích thước nhận diện 1920 hoặc chạy lại CV để xử lý việc lọc này.
- Kế hoạch bổ sung theo thứ tự: (1) chụp baseline ranh giới đọc từ overlay/refine hiện có; (2) thêm xác minh đoạn live yếu theo điểm bóng quan sát thật, không lấy nội suy làm crossing, giữ fallback thiếu dữ liệu và serve hỏng có bằng chứng; (3) đưa cùng bộ lọc vào API refined/readiness, không để fallback biến đoạn bị từ chối thành raw window, bảo toàn human/user_drawn; (4) test điều kiện live/waiting/missing/serve-fault và API nguồn, so sánh toàn clip/các clip cũ, kiểm tra browser/API. File dự kiến: `rallyanalysis/active_play.py`, `rallyanalysis/readiness.py`, `api/annotate.py`, test tương ứng, adapter UI chỉ nếu cần để ngăn fallback.
- Bổ sung trước khi sửa adapter: báo cáo đã lưu có tip tại 78.03 giây trong đoạn chờ. API refined sẽ trả các vùng bị loại rõ ràng; adapter/workspace ẩn riêng feedback nằm trong vùng này và báo số nhận xét cũ đã ẩn, không tự gọi LLM hoặc xóa báo cáo. Giữ ordinal ID các segment còn lại trong readiness để contact/rally cũ không bị gán sang pha khác sau khi bỏ một segment. Khi user chủ động chọn fallback/vẽ tay thì giữ lựa chọn có chủ đích, còn tải lại tự động không phục hồi window đã bị xác định là non-play.
- Không migration/xóa nhãn hoặc media. Rollback bằng hoàn nguyên thay đổi helper/router/adapter; file refine/overlay gốc giữ nguyên. Chưa đóng BUG-0017 chỉ dựa việc sửa ca pha giả mới.

- 2026-11-27: Đọc lại `active_play.py`, `/refined`, đặc tả ranh giới và dữ liệu clip `0409fe48`. Đối chiếu thêm các pha 3/20/27/28 từ API và ảnh trích khung hình. Cập nhật nguyên nhân: trimmer cắt theo lần cuối thấy bóng, và API lại chặn refined end ở raw Pass 1 end.
- 2026-11-27: Cập nhật span cuối để giữ tới `end_frame` khi không có dead-ball; đường bóng vẫn dừng ở frame quan sát cuối. Bảo toàn refined end ở API kể cả khi nó sau Pass 1 edge.

## Bug

- [BUG-0017](../tracking/BUGS.md#bug-0017) — `IN_PROGRESS`, chờ kiểm tra hồi quy và giao diện.
- [BUG-0026](../tracking/BUGS.md#bug-0026--khoảng-chờ-giao-bóng-113119-bị-giữ-thành-pha-phân-tích) — xem bằng chứng bổ sung ngày 2026-11-30 bên dưới; không đồng nghĩa đóng BUG-0017.

## Tự review và bằng chứng

### Bổ sung 2026-11-30 — BUG-0026

- Đã đọc diff các file liên quan và file mới. Bộ lọc dùng chung: chỉ xét loại candidate tự động có `mean_p_live < 0.60`, ít nhất 12 mẫu bóng quan sát thật trải từ 1 giây; nội suy/zero-confidence không chứng minh live. Nếu bóng ở hai nửa sân, có crossing hoặc hit baseline rồi flight/bounce xác nhận serve hỏng thì giữ; thiếu dữ liệu giữ kết quả cũ. Đây là điều kiện loại hẹp, chưa phải bảo đảm mọi đoạn tự động là rally đúng chuẩn.
- API `/refined` và readiness trả cùng ranh giới. `excluded_rallies` bổ sung vùng bị loại để Studio và ResultsScreen ẩn riêng nhận xét cũ; không sửa/xóa cached report hay tự gọi LLM. Tải lại tự động không hồi sinh window có `no_live_play_evidence`; fallback do serve-gate cũ vẫn hoạt động. Mã `_sN` của các segment còn lại giữ ordinal trước lọc.
- Từ `backend/`: `.\.venv\Scripts\python.exe -m pytest app/rallyanalysis/tests/test_match_summary.py app/rallyanalysis/tests/test_waiting_segments.py app/rallyanalysis/tests/test_readiness.py -q` → **32 passed**. Có test 30/60 fps, waiting, observed/interpolated, sparse/legacy, serve hỏng, mất bóng cuối pha, API/readiness, không fallback vào đoạn chờ, human/user_drawn và giữ ID. Test bổ sung xác nhận một record có cả đoạn chờ lẫn serve hợp lệ chỉ loại/ẩn feedback của segment chờ.
- Từ Git root: `node frontend/verify-pickleiq-integration.mjs` → PASS, gồm lọc tip 78.03 giây và gọi loader thật trên API giả lập cho ca tất cả waiting/zero-kept no-serve. `npm.cmd run build` → PASS.
- Snapshot cả 9 clip: chỉ clip báo lỗi đổi **25 → 24** segment, loại đúng frame **2197–2357**; các ranh giới khác ở clip này và cả 8 clip đối chiếu giữ nguyên. Bằng chứng local không đưa vào Git: `data/debug/x25-start-review/{baseline,verification}.json`, montage nguồn `source-70-92.jpg`.
- Đã khởi động lại backend sau khi xác nhận không có job queued/running; HTTP `/api/videos/<clip>/refined` trên cổng 8420 trả 24 segment. Không chạy lại CV, đổi nhãn/media hoặc giảm độ phân giải 1920.
- Chrome CDP với backend bản cuối PASS: **24 nút pha**, không còn tile 1:13–1:19, **7 mốc AI**, thông báo ẩn 1 nhận xét cũ; chọn pha kế tiếp seek **79.753 giây**, chọn mốc AI seek **19 giây**. `/testing` mở được, gọi shared adapter/API trả 24 segment. `browser-verification.json` và `browser.png` lưu local; font ngoài bị chặn trong smoke nên ảnh có icon dạng tên chữ, không thay CSS/icon của ứng dụng.
- Review BUG-0026: API/readiness đồng thuận cả clip thực và synthetic, data gốc giữ nguyên, không chạy lại GPU/LLM. `git diff --check` trên các file thuộc lần sửa này PASS. Lệnh pyflakes theo module không chạy được vì venv chưa cài `pyflakes`; pytest đã nạp/chạy các module liên quan. Không cài thêm dependency để thực hiện phép kiểm này.
- Đã chuyển phần sửa BUG-0026 qua `IN_REVIEW`, kiểm tra lại bản cuối và đóng bug. X.25 tiếp tục `IN_PROGRESS` vì BUG-0017 còn cần xác nhận sau lượt phân tích mới trên clip liên quan. Đây không phải nghiệm thu mọi ranh giới tự động; dữ liệu sparse/điểm live cao giữ hành vi cũ và có thể còn false positive.

### Bằng chứng lịch sử 2026-11-27 — BUG-0017

- Đã kiểm tra dữ liệu thực tế từ SQLite và file refine JSON; trước sửa helper trả `[(13044, 13337, 13322)]` cho pha 21. API trả pha 3 tới frame `2058` dù refine tới `2086`; ảnh gốc xác nhận còn rally trong khoảng này.
- Đã rà soát pha 20: bounce ngoài sân ở 12634; cú đánh 12660 xuất hiện sau bounce. Pha 27 có serve/crossing ngắn, chưa thấy lượt trả bóng trong frame gốc đến 9:18; pha 28 dài 9.5 giây.
- Khởi động lại backend và gọi `GET /api/videos/0409fe48648542ffb6b98e0b11cfd34f/refined`: pha 3 trả `1973–2086` (trước sửa `1973–2058`), pha 21 trả `13044–13425` (trước sửa `13044–13407`); `ball_end_frame` tương ứng `2054` và `13322` không đổi.
- Chưa chạy bộ test hồi quy; cần xác nhận playback trên trình duyệt và kiểm tra các ca dead-ball/multi-run trước khi đóng task.

## Kết thúc

- Chưa hoàn thành.


## B? sung ph?m vi sau ph?n h?i ng?y 2026-11-27

??i chi?u tr?c ti?p `original1.mp4` cho th?y Stage D c?a refiner c? th? snap k?t th?c v? m?u b?ng nhanh cu?i c?ng d? b? ph?n lo?i v?n c?n ??nh d?u live l?u h?n; ? c?a s? b?t ??u frame 657, segment live ??n 31.567s nh?ng snap v? 27.7s (`fast_ball`). Ngo?i ra, Pass 1 ?? b? m?t crossing cu?i ? c?a s? frame 1938?2058: metadata ghi `raw_end=2259`, `end_cross=2040`, `raw_last_cross=2199`, l?m m?t kho?ng ti?p di?n sau frame 2058.

?? m? r?ng k? ho?ch tr??c khi ng??i d?ng ph?n t?ch l?i:

- Kh?ng snap l?i qu? 1.5 gi?y so v?i falling edge c?a b? ph?n lo?i live; n?u v??t ng??ng th? d?ng falling edge c?ng post-roll.
- Kh?ng d?ng ri?ng heuristic b?ng l?n/ra kh?i v?ng ?? k?t th?c clip; c?n bounce-out ho?c double-bounce event x?c nh?n.
- N?u crossing cu?i n?m trong c?a s? 2 gi?y tr??c khi Pass 1 ??ng candidate, gi? crossing cu?i thay v? quay lui qua m?t kho?ng detector m?t d?u.
- Ch?a ch?y l?i video ho?c thay ??i ranh gi?i ?? l?u. C? ph?p c?c module Python ?? bi?n d?ch th?nh c?ng; c?n ki?m tra playback sau l??t ph?n t?ch m?i tr??c khi ??ng BUG-0017.

- ?i?u tra b? sung c?c khung user b?o: pha 20 c? `bounce in=False` ? frame 12634 nh?ng m?t `hit in=True` ? frame 12660; event hit trong 1.25 gi?y sau out-bounce nay ???c xem l? rally ?? ti?p t?c, n?n kh?ng c?t ? bounce ??.

- Ch?a ch?y l?i video sau thay ??i; c? ph?p c?c module Python li?n quan ?? bi?n d?ch th?nh c?ng.
- Follow-up 2026-11-27: Pass 1/Pass 2 candidate stitching was increased to 4 seconds after frames 6654-6857 and 6903-7085 proved to be one rally with a 105-frame gap. Not yet rerun.
