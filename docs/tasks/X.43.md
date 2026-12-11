# X.43 — Thay biểu đồ thời lượng pha bằng heatmap vị trí VĐV

Trạng thái: `DONE`, 2026-12-04.

## Phân tích

- Thay đúng card “Diễn Biến Thời Lượng & Nhịp Độ Từng Pha Bóng” trong frontend/src/studio/VideoAnalysisWorkspace.jsx. Giữ selector pha, timeline, video, AI, xuất JSON, phân bổ vùng đánh bóng và các thống kê khác. Ba chỉ số dưới biểu đồ hiện tại (bóng sống/tốc độ/cường độ) được giữ thành hàng tóm tắt dưới heatmap; không xóa chức năng đang dùng.
- Mã hiện tại: workspace dùng buildRallyChartSeries trong studioStats.js; biểu đồ có callback tua nhưng selector/timeline đã có chức năng này. Card sơ đồ sân phía dưới hiện là SVG vị trí P1–P4 cố định, không phải heatmap; heatmap mới phải có nhãn rõ “Thời gian hiện diện”, không dùng các chấm cố định làm dữ liệu.
- Pass 2 serialize players[].cxy từ PlayerObservation.court_xy theo homography (backend/app/cv/pass2.py, players.py). Mô hình sân ở backend/app/cv/court.py: x=0..6.096m từ trái sang phải, y=0..13.4112m từ sân xa về sân gần; lưới ở giữa, kitchen theo hằng KITCHEN hiện có. Không tự đảo sân theo team hoặc đoán tọa độ từ bbox trong frontend.
- api.overlays đã có endpoint frame-range nhưng trả cả pose/bóng nặng; không tải toàn bộ keypoints chỉ để vẽ density. Đề xuất endpoint thống kê chỉ đọc, tính từ overlay lưu sẵn, trả histogram nhỏ. Đây là API dự kiến, chưa tồn tại; phải kiểm tra router/ownership/storage trước code.
- Không cần model mới, không chạy lại CV, không sửa identity/ball/rally/DB. Chưa audit số lượng cxy hợp lệ trên từng clip; phải đo ở bước1 trước khi chốt coverage thực tế. Không dùng dữ liệu/code từ repo tham chiếu.

## Thiết kế chốt cho bản đầu

- Card “Heatmap vị trí VĐV”, mô tả “Màu đậm hơn = hiện diện lâu hơn”. Sơ đồ sân nhìn trên xuống, đúng tỷ lệ; ranh giới/lưới/kitchen đọc được trên lớp màu. Dành khoảng lùi ngoài đường biên có nhãn, để vị trí hợp lệ ngoài sân khi cứu bóng vẫn xuất hiện.
- Bộ lọc P1–P4 theo format thực tế; trận đơn chỉ P1/P2. Chỉ xem một người mỗi lần để không chồng màu. Mặc định P1 (hoặc người đầu có dữ liệu hợp lệ).
- Phạm vi “Toàn trận” mặc định / “Pha đang xem”. Pha đang xem cập nhật theo activeSegment, không request mỗi frame. Khi ngoài pha hiện thông báo chọn pha, không lấy nhầm pha trước.
- Thang màu tuần tự xanh nhạt → vàng → cam trên nền sân tối, một chú giải Ít → Nhiều; màu là mật độ thời gian, không phải đánh giá kỹ thuật. Giữ cùng thang giữa người chơi trong cùng phạm vi khi so sánh, hiển thị đơn vị giây/ô hoặc % thời gian có dữ liệu. Không tự kéo giãn mỗi người tới đỏ tối đa mà giấu khác biệt.
- Bên cạnh sân có ba chỉ số “Gần lưới / Chuyển tiếp / Cuối sân” theo phần sân đang đứng, và “Ngoài biên” riêng. Tỉ lệ có mẫu số là thời gian vị trí hợp lệ; hiển thị coverage riêng trên tổng thời gian được phân tích. Khi đổi sân vẫn giữ tọa độ camera, không gắn team cố định vào nửa sân.
- Nút “Ẩn bản đồ / Hiện bản đồ” thu gọn vùng hình; các bộ lọc/nhãn còn dễ truy cập. Card cao vừa phải khoảng360–440px desktop, không tự giãn theo chiều cao card phân bổ vùng bên cạnh; responsive xếp dọc. Không đặt heatmap phủ lên video ở bản này.

## Kế hoạch — 5 bước

1. **Audit và khóa hợp đồng dữ liệu.** Đọc storage/router overlay, nguồn player cxy/identity/provenance và các khoảng live-play thật. Đo theo P1–P4/toàn trận/ít nhất3pha trên vdpick6 và một clip đơn/clip cũ nếu có. Chốt live-play mask từ nguồn phân tích hiện có: không dùng trajectory_end_frame (chỉ giới hạn vệt vẽ) hoặc player_end_frame (cho phép tracking sau bóng chết) như bằng chứng bóng sống. Nếu không có mask đủ tin cậy, bổ sung hợp đồng rõ và ghi giới hạn thay vì quảng cáo đã loại chính xác mọi đoạn nhặt bóng. Đối chiếu ảnh vài frame để xác nhận chiều trục.
2. **Tổng hợp heatmap chỉ đọc.** Dự kiến module backend/app/rallyanalysis/player_heatmap.py, router media/annotate phù hợp với cấu trúc thật. Endpoint dự kiến GET /api/videos/{id}/player-heatmap, nhận phạm vi đã kiểm tra; trả tất cả player histogram để chuyển P1–P4 tức thì. Phải dùng cùng ownership/auth của video. Giới hạn bin/resolution/range đầu vào, không cho request kích thước tùy ý quá lớn. Output dự kiến: schemaVersion, fps, coordinateSystem, courtBounds/displayBounds, binSizeMeters, selected frame intervals, playerId, durationSeconds theo ô, expectedSeconds, observedSeconds, coverage, zoneSeconds, excludedCounts/reasons. Cache theo video + fingerprint overlay/identity + live-play bounds + schema; không cache nhầm dữ liệu sau repair. Không migration DB.
3. **Lọc và tính mật độ có ý nghĩa.** Chỉ players có P hợp lệ, cxy hữu hạn, identity rõ; loại unidentified_players và visual_players dùng để giữ khung hiển thị, không chuyển dự đoán/giữ box thành phép đo. Lọc tọa độ lỗi/nhảy bất khả thi bằng ngưỡng cấu hình có kiểm chứng; không loại chỉ vì vượt vạch sân. Mỗi frame quan sát hợp lệ đóng góp1/fps giây, dedupe theo player/frame, không nối qua frame thiếu hoặc giữa hai pha. Khoảng ngoài sân hợp lý có buffer hữu hạn; điểm xa bất thường bị loại có reason, không clamp vào biên tạo hotspot giả. Histogram gốc dùng cho coverage/tỉ lệ; làm mượt nhẹ chỉ để render và không thêm thời gian quan sát. Thiếu calibration/cxy trả trạng thái không đủ dữ liệu, không tạo heatmap giả. Quy tắc vùng dùng hằng sân/chia vùng đã kiểm tra, ghi rõ mẫu số.
4. **Thay card giao diện.** Dự kiến thêm PlayerHeatmap.jsx và playerHeatmapAdapter.js/hook; api.js bổ sung method thật sau bước2; workspace bỏ JSX cột thời lượng và chỉ bỏ helper nào hết sử dụng. SVG/canvas code-native có nhãn/legend, tooltip giây và hỗ trợ focus; tải theo clip/phạm vi với AbortController hoặc generation guard, tránh response muộn của clip cũ. Loading/error/retry/no data/coverage thấp rõ ràng; chuyển bộ lọc không seek/reset video. Memoize density, không tổng hợp lại theo mỗi timeupdate. Giữ ba chỉ số tóm tắt và card phân bổ vùng đánh bóng cạnh bên. Không đổi /testing hoặc layout X.42.
5. **Kiểm tra và nghiệm thu.** Pytest tổng hợp: frame thưa/gap, dedupe, fps, ranh giới pha, out-of-court hợp lệ, identity mơ hồ, thiếu H/cxy, đơn/đôi, đổi sân, cache invalidation, ownership và payload/range limits. Fixture adapter chỉ khi có logic mapping thực sự cần bảo vệ. Build + fixtures integration/overlay/frame-clock/seek hiện có. Chrome dữ liệu thật: toàn trận/pha hiện tại/P1–P4, paused/playing/ngoài pha, loading/error/no-data/đổi clip phản hồi muộn; các viewport800/1280/1440/1920. Đối chiếu hotspot từ ảnh/điểm thực, kiểm tra video/seek/rate/mute/fullscreen không đổi; đo latency và payload trước chốt cache. Lưu ảnh/log ignored và review diff trước DONE.

## Tiêu chí nghiệm thu

| Tiêu chí | Bằng chứng cần có |
| --- | --- |
| Biểu đồ cột được thay đúng vị trí, trang vẫn gọn | Chrome/ảnh desktop và hẹp; giữ ba chỉ số và mọi khu vực khác |
| Heatmap xuất phát từ vị trí đo thật, đúng người/chiều sân | Fixture + đối chiếu ít nhất3pha/điểm ảnh thực tế |
| Toàn trận và pha hiện tại lọc đúng dữ liệu | So sánh frame intervals, không nối gap/nghỉ; ngoài pha có empty state |
| Tracking thiếu được thể hiện trung thực | observed/expected duration và coverage có mẫu số rõ; không fill missing |
| Ngoài biên hợp lệ không biến thành người ngoài trận | P xác định, provenance/lọc outlier, vùng lùi tách biệt |
| Màu thể hiện mật độ thời gian, đọc được khi đổi người | Cùng thang trong phạm vi, legend/đơn vị/tooltip |
| Không làm gián đoạn playback hoặc lộ dữ liệu | Chrome/video node/state; API ownership và giới hạn request |
| Clip cũ/không calibration vẫn mở được | No-data có lý do, không lỗi workspace hoặc tự phân tích lại |

## Rủi ro, khôi phục và phạm vi ngoài bản đầu

- Chất lượng phụ thuộc calibration và độ ổn định identity/cxy; làm mượt ảnh không sửa tracking sai. Báo coverage không tương đương chứng minh độ chính xác.
- Nếu sửa sai vị trí, ghi bug và xử lý trong task trước publish. Giữ nguyên dữ liệu nguồn; rollback riêng endpoint/helper/component/diff workspace, không cần migration/reprocess.
- Không thêm heatmap bóng, cú đánh, AI suy luận, overlay phủ video, tải ảnh hoặc so sánh nhiều người chồng lớp trong bản đầu. Không thay card phân bổ vùng cú đánh bằng heatmap vị trí người vì hai đại lượng khác nhau.

## Nhật ký và tình trạng

- 2026-12-04: Review cuối đạt; API live200/ready4người/25khoảng, frontend200, source fingerprint giữ nguyên so với audit. BUG-0054 VERIFIED → CLOSED; IN_REVIEW → DONE. Ảnh cuối heatmap-final.png, profile Chrome riêng đã đóng sau dọn token/cookie và restore mocks. Server frontend/backend tiếp tục chạy. Không commit/push hoặc đăng báo cáo bên ngoài trong task này.

- 2026-12-04: Đã triển khai backend player_heatmap.py/route annotate; api client, component PlayerHeatmap, adapter smoothing và CSS. Thay đúng JSX chart, giữ3chỉ số, card vùng cú đánh, video/fullscreen/timeline/AI và sơ đồ cũ. Không thêm dependency/model/migration. Hồ sơ hành vi tại ../PLAYER_HEATMAP.md.
- IN_PROGRESS → IN_REVIEW sau đọc diff thuộc task và toàn bộ file mới. BUG-0054 metadata end thiếu được phát hiện review, ghi trước sửa; guard/test đã sửa. Read-only live intervals khớp chính xác25khoảng a..ball_end của API primitive; tổng207,366667s khác KPI257s do KPI cũ tính phạm vi khác, không đổi số liệu cũ để khớp ép.
- Audit frame580/1370/2960 (pha1/2/5), đã xem ảnh chân/P1–P4 và chiều sân. Sai số giữa cxy lưu và phép chiếu lại cùng calibration/ground_contact tối đa0,006m, chỉ chứng minh mapping nhất quán, không phải accuracy GT. Clip singles cũ có2người, ready14,566667s.
- 62pytest PASS gồm20heatmap (fps/gap/dedupe, ID/provenance/confidence, missing/invalid cxy, ngoài biên, jump, đơn/đôi, cutoffs, metadata thiếu, cache/range/auth) và42refined/reviewed/waiting. 5Nodefixtures (heatmap mới +4hiện có) PASS; build cuối PASS75modules, index-DdqWl3jL.css/index-BA6wbhzL.js. Diff check PASS (chỉ cảnh báo LF/CRLF các file cũ).
- Chrome core17nhóm PASS/errors=[]: P1–P4 từ dữ liệu thật giữ time/video/pause; ẩn/hiện; ngoài pha empty; pha1/2/5; bàn phím chọn ô; 800/1280/1440/1920 không overflow; fullscreen và3KPI/vùng đánh bóng còn nguyên. Ảnh cuối đã xem1280/1920, làm mượt nhẹ và đường sân rõ. Component không tạo video mới.
- Chrome extras6nhóm PASS/errors=[]: lỗi503 giả lập và retry; no-coordinate; response pha cũ đến muộn; playback không fetch mỗi frame và giữ .5x/mute; đổi clip khi request muộn, singles chỉ2nút. Mocks chỉ trong profile nghiệm thu, đã restore fetch, xóa cookie/token sau test, không ghi dữ liệu sản phẩm. Harness được sửa top-level await, reset pha đầu để tạo race thực sự và dùng nút tốc độ UI thay vì set DOM rate trái state hiện hành.
- Payload toàn trận9155bytes; lần đầu~1,9–2,3s, cache nóng~0,12–0,55s theo lần đo; query pha~0,9–1,4s. Không gọi lại theo mỗi timeupdate. Fingerprint nguồn không đổi sau audit. Evidence ignored data/debug/x43/: browser.json/extras.json/audit.json, ảnh heatmap và positions580/1370/2960. Backend đã restart nạp bản cuối, dev frontend giữ chạy.

- 2026-12-04: Backend19tests và5Nodefixtures/build PASS. Lần Chrome đầu thấy API404 vì Uvicorn dev đang chạy chưa reload file mới (cùng nhóm môi trường Windows đã có X.33/BUG-0029). Kiểm tra không có job chạy trước khi restart riêng backend8420; không sửa dev.ps1 hoặc kéo X.33 vào phạm vi. Chưa tính lần Chrome404 là nghiệm thu đạt.

- 2026-12-04: Người dùng yêu cầu triển khai; đã đọc lại kế hoạch/AGENTS và mã. Audit vdpick6 có25pha, vị trí rõ P1/P2/P3/P4 lần lượt8107/8067/7873/7274 frame theo các khoảng hiện tại; nguồn đo full_frame/far_roi/player_roi. Đã xác nhận foot ground_contact → homography → cxy. Có clip singles cũ để kiểm tra không có dữ liệu/format.
- Chốt endpoint chỉ đọc từ snapshot SQLite + refine JSON, không gọi _refine_records vì có self-heal ghi file. Dùng chung record_frame_limits/trim_active_play_spans_with_ball_end/is_supported_rally_span/apply_reviews để khớp25pha; tính từ start tới ball_end trong khoảng được duyệt, không dùng player_end hay trajectory_end. Đây là các khoảng phân tích ước lượng, không phải ground truth mọi bóng chết; UI phải ghi rõ giới hạn. Grid0.5m, buffer2m, mỗi frame1/fps; kitchen/midcourt/backcourt dùng zone_for_court_y hiện có. Không có migration/reprocess.
- Fingerprint nội dung overlay + labels + metadata video + refine JSON cho cache hữu hạn8kết quả; snapshot cùng transaction đọc, không sửa data. API query start_frame/end_frame optional giới hạn theo frame_count, không cho đổi grid tùy ý. Chuyển IN_PROGRESS trước code.

- 2026-12-03: ANALYZING → PLAN_READY sau đọc workspace/studioStats/api/VideoPreview/pass2/players/court và mẫu task. Đã lưu kế hoạch trước triển khai. Chưa có endpoint mới, chưa có heatmap runtime, chưa chạy build/test cho X.43; các kiểm tra ở trên là dự kiến. Chưa phát hiện bug mới thuộc việc chỉ lập kế hoạch.
