# X.69 — Sửa mất đường bóng theo audit 24 pha

Trạng thái: `DONE`, 2026-12-09.

## Phân tích và phạm vi

Người dùng đã yêu cầu sửa sau báo cáo X.68; giới hạn “chỉ báo cáo” của lượt trước không còn áp dụng. Xử lý BUG-0081 (mất quan sát/vệt khi đang chơi) và BUG-0082 (ballcut sớm, rõ nhất pha5). Baseline videopick7 có24pha/12.326overlayentries; mọi pha đều có vệt nhưng có lỗ dữ liệu và cutoff chặn điểm thật. Giữ các review trước, danh tính P1–P4, raw ball/world/pose, contact IDs, các clip khác và working tree hiện có.

Đã đọc AGENTS, X.68, active_play/trajectory_display, overlayDraw, BallVisualRecovery/MotionSearch/TrackNet ROI và tests. Đây là sửa lõi PickleIQ, không nhập mã/model/dữ liệu repo ngoài; dùng trọng số đã có/cấu hình phần cứng hiện hành. Không có đường dẫn pickleball-unified cần ánh xạ. Có GPU RTX3050 theo lần xác minh X.66; sẽ kiểm lại khi chạy.

## Kế hoạch trước triển khai

1. Snapshot/fingerprint mới và lưu API/renderer baseline24pha. Audit kỹ cú cuối pha5/18/21 và mẫu visible/occluded/out-of-frame của các gaps; không dùng raw point chưa xác minh làm GT.
2. Sửa ball-end theo bằng chứng ảnh: tách lần cuối world ở trong sân khỏi thời điểm bóng hết chơi. Chỉ mở rộng khi có chuỗi điểm ảnh đo thật bay tiếp và/hoặc terminal xác nhận sau đó; bounce chết trước cutoff phải chặn pickup/nảy tiếp. Không đổi playback ranges/IDs chỉ để giữ vệt. Thêm tests mấtworld/flight,outair,dead bounce/pickup,falseproposal.
3. Phục hồi các khoảng mất dấu trên bản sao từ video gốc: motion search + TrackNet full/farROI trên GPU làm gợi ý tìm kiếm, vị trí xuất phải được ảnh xác nhận. Ưu tiên1/6/7/8/17/20/23 và phần sau cutoff; xem thêm mọi gap đáng kể của24pha. Giữ điểm observed cũ, raw/pose/IDs/contacts/report; không nối ước lượng dài hoặc bịa quan sát khi bóng bị che/ra ngoài ảnh.
4. Đánh giá trước/sau bằng renderer thật của đủ24pha và tập tâm bóng nguồn đọc độc lập, kèm ca sai/âm tính người/lưới/chờ/nhặt. Nếu cần thay bộ phục hồi, cập nhật runtime cùng tests; không chỉ chữa cache mà để lần phân tích sau dùng thuật toán cũ. Ghi rõ khoảng thực sự không nhìn thấy.
5. Stage sửa display-only `ball_visual`/gợi ý và ball-end, kiểm24ranges/IDs/contacts/profiles/refine/source và7clip khác. Heatmap/API/readiness phải nhất quán, không rebuild contacts khi dữ liệu đo/ranh giới phân tích không đổi. Chỉ regenerate derived nếu thực sự đổi phạm vi tương ứng.
6. Pytest CV/bounds/terminal/readiness/publication liên quan, Node fixtures; browser seek/play/4tốc độ/fullscreen/toggle, đúng đầu/cuối và các corrections cũ. Review stage trước publish atomic guarded, có rollback riêng clip. Chỉ đóng bugs/task khi có bằng chứng; không gọi LLM, commit hoặc push.

## Tiêu chí nghiệm thu

- Pha5 không còn tắt bóng1:30,567 khi còn đánh;18/21 có quyết định dựa nguồn, không kéo qua bóng chết.
- Các khoảng bóng nhìn thấy bị bỏ được phục hồi và vệt ổn định hơn; có thống kê từng pha và kiểm sai vị trí, không lấy coverage tăng làm accuracy.
- Các trường hợp không nhìn thấy giữ trạng thái thiếu/ước lượng đúng; không vẽ đường giả xuyên khoảng1–2giây.
- Giữ24pha/IDs, P1–P4/raw measurements/contacts/clip khác; có snapshot/fingerprint/rollback và kiểm tra live.

## Nhật ký

- Trace pha23 xác định thêm duplicate/blur: component thật12476 và12479 cách3frame, pending cũ chỉgiữ2 nên mất cả hai;12505 có hai mảnh cùng bóng cách6px bị hiểu là hai đối tượng. Cho pending tối đa0,1s và gom mảnh tâm trong8px chuẩn1920 trước ambiguity, vẫn chỉ ghi frame có component thật. Thêm fixture frame lặp; không nội suy frame trống.
- Đo riêng pha23: model full và farROI cùng chỉ đúng bóng mờ ở12476/12477 và12505/12506, nhưng raw cache không có ball nên seeded recovery không mở ROI; cold4ảnh bị mất chuỗi khi qua gần đầu VĐV. Điều chỉnh: chỉ dùng hai peak full/far đồng thuận mạnh (>=.65, cách<=12px chuẩn1920) mở search seed; điểm xuất vẫn phải có component hiện tại và temporal confirmation, ngoài body. Không biến peak thành observed hoặc sửa raw.
- Review v3: gate độ sáng loại toàn bộ chuỗi giả trên lá cây, nhưng còn glint chân/người bị YOLO bỏ sót (2525–2528/2591–2597). Kiểm ảnh nguồn và connected motion chứng minh glint thuộc foreground cao 82–101px, diện tích 1361–2503px; bóng thật 4051/11155 chỉ 14–27px, 146–226px. Điều chỉnh trước sửa: loại component chuyển động lớn khỏi cold search, không tăng số lần YOLO hoặc dùng blacklist timestamp. Thêm negative fixture chuyển động người có glint nhỏ; review lại mọi proposal trước publish.
- 2026-12-09: đọc lại X.68 và mã liên quan; kế hoạch được lưu trước khi sửa runtime/data. BUG-0081/0082 chuyển sang thực hiện trong X.69 theo yêu cầu mới.
- Đã đọc lại kế hoạch trước sửa, PLAN_READY→IN_PROGRESS. Snapshotfingerprint dca0c0a3…;runGPU đầu trên42khoảng/1910frame mất338,7s nhưngthêm0point, khôngpublish. Kiểm cropnguồn4051/11155thấybóngbaycao rõ ởtrên baseline; coldsearch cũchỉchấpnhậnworld chiếuxuốngtrongsân vàfarROI bắtđầuy118 nênbỏvùngtrênảnh. Bóngtrắng cũngkhôngkhởitạonếu modelhintkhôngtrúng.
- Điều chỉnh kếhoạch trước sửa phục hồi: bổsung vùng ảnh phía trên baseline trong hànhlang sân xa, cho phép bóng trắng tại vùng xa sau4ảnh chuyểnđộngnhấtquán;body/wrist/ambiguity và tốcđộ/motion vẫnchặnfalsepoints. Không coi homography làtọađộbay. Thêmcaseairball/white4frames/slowfar,giữcác âm tính ngoài sân/empty/playerglint. Ghi BUG-0083 trước sửa.
- Đã thêmproof observed-flight cho ball_end màkhôngđổi playbackranges;73testbounds/waiting/reviewed/trajectoryPASS. SnapshotAPI cho thấy pha5mởđến2800,18đến10352,21đến11636,13giữ7474;cácđầu/cuối24range/IDs khôngđổi. Sẽđốichiếuảnhvàhồiquytrướcpublish.
- Phiênmotionv2 có249newimagepoints;GPUfocus1074framevớifarROI mới khôngthêmngoài249pointsđó. Reviewcrops phát hiệnwhiteglintngườingoàiroster (BUG-0084),chưapublish. Chốt thêmsearch-onlyexclusionboxes từpose rejected vàcachedYOLOboxfilter,giữidentity/pose gốc;thêmnegativefixturetrướcsửa.

## Kết quả triển khai và tự review

- Runtime: `ball_motion_search.py` cho phép hành lang bóng bay phía trên baseline và bóng trắng/chậm sau4ảnh; thêm contrast hai phía, parent foreground lớn, rejected-person masks. `ball_tracknet.py` mở farROI lên y0. `ball_recovery.py` dùng full/far đồng thuận chỉ để mở search, giữ lịch sử seeded độc lập, chịu gap0,1s và mảnh blur cùng bóng; chặn cold foreground/body và wrist glint cả trong lịch sử. `pass2.py` truyền search-only exclusions. `flight_bounds.py` và active_play sửa cutoff theo observed-flight/terminal, giữ dead-out veto.
- Đã đọc lại toàn bộ mã mới/phần diff của task, tests và các hợp đồng cũ. Không sửa frontend, màu/nét, maxgap6frame hay đuôi14frame; không đưa model/timestamp riêng của clip vào thuật toán. Các thay đổi trước trong working tree được giữ.
- GPU run đầu42khoảng/1910frame:0điểm; GPU focus1074frame với ROI mới dùng RTX3050. Các lượt cuối dùng gợi ý GPU đã cache cùng ảnh gốc, không gọi LLM hoặc dịch vụ ngoài. 189proposal cuối được lọc bởi guards cùng source review, giữ175điểm;14proposal bị loại (body/paddle/foreground), không publish bản thử.
- Đã xem crop mọi điểm giữ lại (v3/v5/delta), xác nhận riêng9422/9908 trên crop nguồn lớn: đó là bóng độc lập cạnh lưới/VĐV. Ba tâm nguồn đọc độc lập ở4051/11155/12480 có sai lệch0,77/0,81/2,27px, trong tolerance2/3/4px. Đây là kiểm chính xác vị trí trên3mẫu, không suy thành accuracy toàn clip.
- Stage175points trong `data/debug/x69/repair-verified/staged.db`; giữ nguyên24start/end/player_end, excluded/manual review/readiness, toàn bộ12.326framekeys, mọi observed cũ, raw/world/evt/poses,354contacts/IDs,8tips, profiles/confirmations và mọi bảng ngoài overlays. RefineSHA92f5436d… và nguồn562.692.939bytes/mtime giữ nguyên;7clip khác fingerprint không đổi.
- Ball-end thay đổi: pha1 675→679;5 2717→2800 (1:30,567→1:33,333);8 5006→5011;10 5780→5785;18 10337→10352;21 11629→11636. Pha13 giữ7474 để không vẽ rebound sau out; pha20 giữ11050–11177 và các sửa cũ.
- Replay thật `node data/debug/x69/replay.mjs` trên7093frame/24pha: head2795→2996, line4443→4777, visible4656→5035, blank trong ballbounds1365→1105. Ballbounds tăng119frame do bỏ cutoff sai; blank tăng ở5/18 vì nay kiểm cả phần trước đây bị cắt, không có nghĩa accuracy giảm. Không lấy coverage làm độ đúng.
- Pha20 có14điểm mới, visible101→125/128frame, blank27→3. Pha6 visible289→371,7 257→284,8 250→285,17 140→161,23 169→185. Các pha9/12/13/14/15/19/22/24 không cần thêm điểm. Chi tiết24pha trong `data/debug/x69/comparison.json` và bảng bên dưới.
- Kiểm cuối:182pytestPASS (CV recovery/motion/visual/ROI/terminal/Pass2keys; flight/waiting/reviewed/refined/trajectory/heatmap; publication/identity). Sáu Node fixturesPASS: integration,overlay-draw,playback-seek,player-heatmap,rally-feedback,video-frame-clock. `git diff --check` sạch (chỉ cảnh báo LF/CRLF có sẵn); pyflakes chưa có trong môi trường, không ghi là đã chạy.
- Publish atomic guarded dca0c0a3…→6d3edbb1…; đối chiếu live DB/API/cache,7fingerprintsPASS. Lần đối chiếu helper đầu đọc JSON thiếu encoding UTF8 làm lệch dấu em dash trong diagnostics; đã sửa helper, xác minh đầy đủ API bằng UTF8 và chạy lại idempotent, không có thay đổi dữ liệu do lỗi harness này.

### Giới hạn và rollback

Vẫn có khoảng không đủ quan sát để vẽ, đặc biệt phần bóng mờ/che gần người, rìa ảnh và chuẩn bị/nhặt. Ví dụ gap live pha7 còn4030–4048, pha17 9868–9907, pha23 12494–12520; không khẳng định toàn clip có tracking liên tục hoặc tất cả blank đều là mất bóng sống. Không nối giả qua các khoảng này. Pha5 còn2729–2755 không đủ chuỗi xác nhận dù cutoff đã đúng; renderer giữ phân đoạn đo thực.

Snapshot rollback: `data/debug/x69/before.db`. Gọi `app.identity_repair.publish(source, before.db, video_id, expected=current_fingerprint)` để phục hồi riêng clip, không thay cả app.db; giữ guard active job/fingerprint. Snapshotstaged/manifest/GT/ảnh/source-review/published/browser logs đều ignored, không đưa dữ liệu người dùng vào Git. Runtime có thể revert riêng các hunks của X.69 nếu cần, không reset working tree.

### So sánh đủ 24 pha

| Pha | Điểm ảnh mới | Frame hiện bóng/vệt trước → sau |
| --- | ---: | ---: |
| 1 | 8 | 225 → 261 |
| 2 | 16 | 170 → 189 |
| 3 | 12 | 167 → 195 |
| 4 | 12 | 266 → 281 |
| 5 | 16 | 165 → 212 |
| 6 | 39 | 289 → 371 |
| 7 | 16 | 257 → 284 |
| 8 | 20 | 250 → 285 |
| 9 | 0 | 145 → 145 |
| 10 | 0 | 182 → 187 |
| 11 | 2 | 194 → 205 |
| 12 | 0 | 116 → 116 |
| 13 | 0 | 194 → 194 |
| 14 | 0 | 305 → 305 |
| 15 | 0 | 194 → 194 |
| 16 | 1 | 389 → 390 |
| 17 | 13 | 140 → 161 |
| 18 | 1 | 82 → 87 |
| 19 | 0 | 129 → 129 |
| 20 | 14 | 101 → 125 |
| 21 | 0 | 169 → 176 |
| 22 | 0 | 134 → 134 |
| 23 | 5 | 169 → 185 |
| 24 | 0 | 224 → 224 |

### Browser và đóng task

- Chrome thật tại localhost:5173, clip đã publish:38nhóm kiểm traPASS. API/adapter đủ24pha; đúng head tại2797/4051/11155/12480; tua trước/mid đủ24pha; source10940/11178 ngoài pha không vẽ; out-bounce pha13 không vẽ rebound; tắt riêng bóng vẫn giữ người, tắt tracking bỏ canvas; phát0,25/0,5/1/1,5x; fullscreen giữ canvas trùng vùng ảnh video (sai lệch0px); pha20 vẫn phát sau cutoff cũ372,1s và chỉ chuyển21 sau kết thúc thật11177.
- Bằng chứng: `browser.json`, `browser-seeks.json`, `live-page.png`, `live-2797/4051/11155/12480.png`. Các lần sửa harness (chờ cache async, canvas bị unmount khi hide tracking, focus headless và letterbox fullscreen) không đòi thay mã sản phẩm. Đã xem ảnh overlay nguồn của7/20/23, xác nhận tâm và vệt theo bóng.
- Live contact/report/profile/confirmation values giữ nguyên;354contacts. BUG-0081/0082/0083/0084 chuyển VERIFIED→CLOSED sau source/negative/replay/browser review. Hoàn tất task với các giới hạn quan sát ghi rõ ở trên; không cam kết tracking100% hoặc nội suy để lấp blank. Không commit/push.
