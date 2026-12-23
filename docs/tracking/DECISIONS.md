# Quyết định kỹ thuật

## DEC-0035 — Dùng CVAT độc lập cho nhãn bóng TrackNet

2026-12-23 · [X.90](../tasks/X.90.md). Người dùng chọn tự tải video lên CVAT. Chạy [CVAT Community v2.87.0](https://github.com/cvat-ai/cvat/releases/tag/v2.87.0) trên loopback với tài khoản và dữ liệu riêng để giữ nguyên PickleIQ. Docker daemon không khả dụng trên máy này nên dùng các thành phần từ bản phát hành, quản lý bằng Supervisor. Xuất nhãn theo từng task, đối chiếu với video gốc và dùng lại cách tạo bộ ba frame của TrackNet. Chỉ dùng mốc bóng đặt thủ công, thấy rõ, sau khi người gắn nhãn rà soát. Các thẻ sự kiện được giữ tại CVAT.

## DEC-0034 — Giữ cú đánh mất dấu ngắn để rà

2026-12-18 · [X.76](../tasks/X.76.md). Năm ứng viên bị loại khi chặn ngoại suy quá 0,2 giây lại có chuyển động đánh trên ảnh. V2 trả lý do cần rà, chỉ cho phép tách volley nhanh khi hai cú đổi hướng có mẫu bóng chung giữa hai người ở hai nửa sân. Phiên bản detector cũng định danh snapshot review. Nhãn cũ được giữ riêng, không tự xác nhận trên kết quả mới.

<a id="dec-0033"></a>

## DEC-0033 — Tách xử lý xong khỏi thống kê đủ bằng chứng

- 2026-12-10, [X.72](../tasks/X.72.md), BUG-0091–0095. Public summary chuyển sang canonical/evidence path; last-position fallback không tạo winner. Frame impact/floor đo + image terminal + roster vote cho tally có bằng chứng, cóunknown/coverage, không phải điểm trận thật.
- Crossing và wrist peaks không xác nhận tổng racket hits; tổng cú/TB/longest-shots trảnull khi chưa có complete validated contact source. Quãng đường qua paint/observed-pose coverage gate; không sửa calibration hoặc raw âm thầm. Gauge skill từ proxy bị bỏ.
- Qualityversion1 và needs_review truyền qua adapter/UI/export2.1; legacy cache thiếu quality không tự thành verified. Raw pose candidates xuất riêng, khôngfallback55/50/confidence.8. Giữ cả selected ranges thiếuoverlay trong tổng phát hiện, kèm processedcount. Không có thay đổi schema/DB.
- [Hợp đồng chi tiết và giới hạn](../METRIC_QUALITY.md): guard công bố đã sửa, chưa có ground truth để tuyên bố tổng cú/quãng đường/mọi winner chuẩn. Calibration BUG-0089 còn mở; không hứa100% hoặc lấy tests số học làm CV accuracy.

<a id="dec-0032"></a>

## DEC-0032 — Ranh giới pha từ ngữ cảnh giao bóng và bằng chứng nghỉ dương tính

- 2026-12-10, [X.70](../tasks/X.70.md), BUG-0085/0086/0087/0088. Formation compensation phải thuộc1s trước đúng contact, không mượn setup từ phần khác của coarsewindow. Pose và ảnh nguồn có thể tạo `phase_hint` cầm bóng; barrier không bị hysteresis/ratio/merge nối lại và loại cả ballistic contact lúc đang giữ bóng.
- Net tape/mesh đo từ ít nhất2ảnh có thể xác nhận cú near-side không qua lưới rồi rơi lại sàn. Chỉ centre đo, không fit/missing; opponent-racket hoặc observed return phủ quyết. Terminal+.35s dùng cho playback, overlay dừng ở terminal. Đây là cue hẹp có provenance, không suy mọi net-touch là fault.
- Version2 diagnostics/shared bounds giữ serve bị projection trimmer bỏ và đồng bộ API/readiness/heatmap. Legacy artifact, manual và source review giữ hợp đồng cũ. Loại fragment prep cùng anchor chỉ khi thiếu crossing độc lập; không merge hai serve khác nhau.
- Cache clip sửa trên snapshot, rebuild contacts/local report, bảo toàn raw/pose/identity và8clip khác. Publish JSON+DB khi dev backend tạm dừng; guarded fingerprint/refineSHA và rollback snapshot. Xem [boundary contract](../PASS1_PASS2_RALLY_BOUNDARIES.md).

<a id="dec-0031"></a>

## DEC-0031 — Phục hồi bóng bay theo ảnh và tách mất world khỏi hết pha

- 2026-12-09, [X.69](../tasks/X.69.md), BUG-0081/0082/0083/0084. Homography chỉ mô tả mặt sân; bóng bay cao có thể nằm trên baseline trong ảnh. Mở cold search/ROI tới đỉnh ảnh trong hành lang sân xa, cho bóng trắng/chậm sau bốn component đo được. Kiểm contrast hai khung lân cận, foreground lớn trước khi tách màu, body/wrist và ambiguity để chặn lá cây, người ngoài roster và giày.
- Hai peak full/far >=.65 cách nhau <=12px ở chuẩn1920 chỉ được mở search ROI cho recovery có xác nhận ảnh theo thời gian. Không thêm tọa độ model/fit vào observed. Rejected pose boxes chỉ che vùng tìm bóng, không thêm danh tính hoặc thay pose.
- Khi last-in-world kết thúc sớm, chuỗi observed-flight có thể mở ball-end trong accepted playback; terminal xác nhận gần flight được giữ. Out bounce ngay trước cutoff phủ quyết phần nảy/nhặt sau đó. Không đổi24pha/IDs, player-end hoặc raw analytics; không tăng maxgap/đuôi của renderer để che thiếu quan sát.
- Sửa cache trên snapshot, review source từng điểm mới, so renderer đủ24pha, so fingerprint/tables/clip khác rồi publish atomic có rollback. Các khoảng bị che/ra ngoài ảnh không được nội suy thành quan sát.

<a id="dec-0030"></a>

## DEC-0030 — Kiểm tra coverage thực trước review ngoài cửa sổ thô

- 2026-12-09, [X.66](../tasks/X.66.md), BUG-0077/0078/0079. Coarse Pass1 có thể hết trước điểm thật; sửa metadata không đủ nếu Pass2 chưa xử lý phần đuôi. Cho phép audited context ngoài label khi caller cung cấp coverage từ Pass2 thật, đủ từng frame của toàn context. Không tin range metadata hoặc chỉ hai đầu coverage.
- apply_reviews vẫn atomic theo label, giữ exact source matching, manual precedence, sibling IDs và chặn overlap. API/readiness dùng OverlayReader; heatmap dùng chính snapshot entries read-only. Thiếu frame giữ kết quả cũ; sau recovery đủ frame mới áp dụng review. Các review cũ bên trong window giữ hợp đồng.
- Timestamp/video ID không nằm trong thuật toán. X.66 chỉ thêm44frame đo bằngGPU và correction của pha20, không nới thresholds hoặc nội suy bóng thành observed; mọientry cũ giữ nguyên.

<a id="dec-0029"></a>

## DEC-0029 — Bằng chứng yếu phủ quyết việc tắt đường bóng sớm

- 2026-12-08, [X.61](../tasks/X.61.md), BUG-0071/0072. Trong pha7 videopick7, lọc chỉ observed/strong làm mất các lượt qua lưới tiếp theo và biến hai evt bounce3968/3974 thành điểm đã kết thúc; thực tế vẫn đánh đến4158. Việc thiếu metadata tin cậy không thể chứng minh điểm đã chết.
- `trajectory_end_frame` vẫn chỉ tạo cutoff từ quan sát mạnh, yêu cầu terminal từ toàn track cùng xác nhận. Hit/returns yếu hoặc fitted có thể veto một kết luận chết, không thể tạo phép đo/cutoff. Rolling cũng xem full-track crossings để không bỏ qua bằng chứng tiếp tục. Đây là display policy, không thay event/contacts, player hoặc playback interval tự động.
- Khoảng đã audit dùng analysis_review nguồn ảnh như cũ. Không đặt timestamp/video ID trong code hoặc nới gap renderer để nối thiếu dấu. Hồi quy phải có true terminal/rolling và weak hit/two future returns; shared runtime có thể giữ vệt lâu hơn trong giới hạn ball_end sẵn có khi terminal chưa đủ bằng chứng. Không coi coverage vẽ là accuracy detector.

<a id="dec-0028"></a>

## DEC-0028 — Gom điều hướng pha và nhận xét vào selector

- 2026-12-08, [X.59](../tasks/X.59.md). Theo mẫu người dùng duyệt, workspace thường bỏ timeline phân đoạn riêng và chuyển timestamp feedback vào selector dưới video. Mỗi thẻ có hai nút riêng: chọn pha và mở số nhận xét thật. Cột phải giữ AI settings/ghi chú, không lặp feed.
- Dùng annotatedTips đã lọc excluded và ghép timestamp nguồn theo hợp đồng cũ; không đổi backend hoặc frame boundaries. Nhận xét ngoài pha vẫn truy cập được. Nhãn ưu tiên playerId, chỉ dùng nhãn nhóm khi nguồn ghi rõ, không suy từ vị trí sân. Tua dùng helper hiện hành có một giây dẫn vào nhận xét.
- RallyPicker nhận feedback props tùy chọn để fullscreen giữ nút pha cũ và thanh seek riêng. Lựa chọn nhận xét được reset khi đổi clip; initialTipId rõ ràng từ điều hướng vẫn mở đúng danh sách. `/testing` không thay đổi.

<a id="dec-0027"></a>

## DEC-0027 — Phân biệt cá nhân bằng trang phục, tách khỏi xác nhận đổi sân

- 2026-12-07, [X.57](../tasks/X.57.md), BUG-0065/0066. Hai đồng đội có áo/quần gần giống nhau cần thêm phần bên hông áo và vùng giày; không sửa ID theo trái/phải hoặc đảo cứng sau một timestamp.
- Individual distance dùng55% descriptor torso/quần cũ,15% histogram HS toàn bề ngang áo,30% histogram giày tối/xám/sáng. Chuẩn hóa lại các trọng số có dữ liệu; chân bị cắt, thiếu ankle quan sát, vùng quá nhỏ hoặc thiếu pixel có ích không tạo bằng chứng. Fullshirt không bin V để tránh đổi ID chỉ vì ánh sáng; legacy vẫn giữ luminance. Reference bất biến, phép ghép một-một, chuyển động/occlusion và abstain giữ nguyên.
- Orientation dùng descriptor legacy đã nghiệm thu X.56, quan sát roster hình học đầy đủ trước is_candidate/resolve_team phụ thuộc nhãn. Cache theo sourceframe tránh đếm đôi ở observe rồi assign; primary thiếu người để final ROI-enriched assign xác nhận. Đây không phải cấp membership/ID cho người ngoài roster. Probe giữ pose đã được admission ở trạng thái không ID để còn bằng chứng cho replay sau.
- Offline observation_snapshot_path phục hồi measured poses từ snapshot sớm hơn khi bản cũ đã bỏ body mơ hồ. Bắt buộc khớp toàn video row, calibration clip/global, frame keys và dữ liệu bóng; tách biệt pose recovery/inference. Chỉ đọc pose, không lấy IDs cũ làm authority và không phục hồi labels/report từ snapshot. Digest pose vào revision/provenance; snapshot hiện tại vẫn làm gốc publish/rollback. Không thêm API công khai hoặc tạo xác nhận chủ clip.
- Nghiệm thu phải đối chiếu từng người bằng ảnh áo/giày trước và sau, không chỉ invariant đội. Frame chưa chắc thì thiếu nhãn, không ép đủ4; không coi các kiểm tra ca này là benchmark GT mọi video.

<a id="dec-0026"></a>

## DEC-0026 — Giữ danh tính qua đổi sân bằng profile gốc và bằng chứng theo thời gian

- 2026-12-07, [X.56](../tasks/X.56.md), BUG-0063/0064. Giữ P1–P4 và nhóm đội từ reference ban đầu; chỉ thay đội nào đang ở sân gần. Không đánh số lại theo vị trí trái/phải hoặc sân gần/xa.
- Khi áo tương tự làm loãng chi phí trung bình, cho phép margin >0,02 với đủ hai đội, chi phí đối diện <=0,60, witness reference độc nhất cùng bỏ phiếu đổi sân và ít nhất ceil(0,25×fps) frame liên tiếp. Đường margin mạnh vẫn cần đủ hai đội và ba frame. Cả hai đường phải có witness reference đồng thuận; witness mâu thuẫn reset probe, kể cả khi chi phí trung bình cho margin mạnh.
- Không dùng riêng ByteTrack ID hoặc nhãn vừa suy ra theo nhóm hiện tại để xác nhận/veto đổi sân: nhãn tạm sau window gap có thể còn theo orientation cũ và trở thành bằng chứng vòng tròn. Giữ các kiểm tra chuyển động/occlusion sẵn có trong attribution từng người; orientation được quyết định bằng profile bất biến của toàn roster.
- Witness reference của sân hiện tại có hiệu lực0,5s theo frame/fps; khi vừa có bằng chứng này, proposal đối diện phải abstain và chưa đổi orientation. Khoảng nhớ ngắn reset ởwindowgap, không cấm đổi sân thật kéo dài. Điều này ngăn ba áo tương tự lật cả đội khi người áo khác tạm đổi pose giữa các ảnh reference rõ.
- Offline repair v14 dựng lại identity từ pose/reference có sẵn, giữ authority automatic, không tạo xác nhận người dùng. Giữ contact_id cho cùng rally/frame/người; dựng lại contact/coaching local và revision cho heatmap/cache, publish một clip trong transaction với snapshot/fingerprint. Giữ ranh giới pha đã duyệt và dữ liệu bóng gốc.
- Chất lượng CV ở ca mơ hồ vẫn cần abstain; việc xử lý ca đổi sân videopick7 không đóng các vấn đề identity lịch sử chưa có nghiệm thu.

## DEC-0025 — Thu gọn cột video thường, gom4KPI vào kết quả

- Cập nhật2026-12-04 theo [X.48](../tasks/X.48.md): hai stack độc lập áp dụng cho toàn workspace, không chỉ vùng analytics. Đưa heatmap/cự ly vào cột video và vùng+AI vào cột kết quả/nhận xét; không còn grid kế tiếp chờ chiều cao cột phải. Selector→heatmap luôn gap16px kể cả card nhận xét cao hơn hoặc selector mở rộng.

- Cập nhật2026-12-04 theo [X.47](../tasks/X.47.md): vùng analytics giữ trục cột/gutter, nhưng xếp độc lập theo chiều cao tự nhiên thay stretch các hàng. Tổng kết AI được đưa vào card vùng đánh bóng, cự ly nằm dưới heatmap, tránh để trống card vùng rồi đẩy feedback sang hàng khác. Giữ video/nguồn số liệu và feedback nguyên vẹn.

- Cập nhật2026-12-04 theo [X.46](../tasks/X.46.md): các hàng phân tích dùng chung grid, cân bằng hai cột thay62% và giữ cap960px bên trái. Feedback2×2 giúp cột phải không dồn dài ở laptop; HUD xuống hàng khi video<=600px. Thay đổi này giải quyết trục cột lệch giữa8/4 và5/7 sau X.45; không đổi nguồn số liệu/trạng thái.

- 2026-12-04, [X.45](../tasks/X.45.md). Theo yêu cầu mới, cập nhật phần cột video của DEC-0023: vẫn dùng vùng nội dung fluid và không thêm viền nền ngoài shell, nhưng video thường giới hạn960px và khoảng62%; vùng kết quả nhận chiều rộng còn lại. Dưới1280 vẫn xếp dọc, không crop video hoặc cố nhét ảnh rộng vào khung thấp.
- Chuyển nguyên JSX/số liệu4KPI vào card kết quả, styling2×2 scoped riêng, không thay nguồn summary. Container query trên stage chỉ đổi transport trực tiếp ở<=700px; fullscreen root/controls không chịu giới hạn960px. Giữ một videoRef và mọi state/callback X.40.
- Chrome5viewport xác nhận canvas16:9 khi thường và khớp vùng hình contain/letterbox ởfullscreen. Ảnh nhỏ hơn là thay đổi cột bố cục, không sửa calibration hoặc renderer.

## DEC-0024 — Heatmap là thời gian vị trí đo, tách khỏi khung hiển thị và vùng cú đánh

- 2026-12-04, [X.43](../tasks/X.43.md). Aggregate server từ players.cxy của Pass2, không tải cả pose xuống client. Giữ nguồn observed rõ, không dùng visual/MIL/uncertain hoặc nội suy qua gap; mỗi frame1/fps, lưới0,5m, buffer2m. Dùng trim/support/review primitives giống refined và ball_end được duyệt, không trajectory_end/player_end; các khoảng vẫn là ước lượng chứ không GT bóng sống.
- Đọc snapshotSQLite/refine file; hash nội dung làm revision và cache hữu hạn8responses, không sửa stored metadata hoặc tự chạy lại CV. Route /api/videos/{id}/player-heatmap thừa hưởng authz ownership, query chỉ được cắt phạm vi video và giao với pha được chấp nhận, không cho tùy biến resolution.
- Coverage tính trên frame kỳ vọng, phần trăm vùng trên thời gian có vị trí; thứ tự sân theo camera, vùng depth dùng helper hiện hành, ngoài biên tách riêng. Frontend làm mượt để đọc hình với cùng thang giữa người chơi, tooltip/metrics vẫn từ histogram gốc. Chỉ chọn một người để tránh chồng màu; async abort/generation, không fetch theo từng frame.
- Giữ3chỉ số cũ và card phân bổ vùng cú đánh, không gộp hai đại lượng khác nhau. Kiểm tra62pytest/5fixtures/23nhómChrome và3frame projection xác minh implementation, không thay benchmark GT độ chính xác CV của X.39.

## DEC-0023 — Root fluid theo consumer đang hiển thị, video linh hoạt và thống kê giới hạn

- 2026-12-03, [X.42](../tasks/X.42.md). Dùng marker consumer shell data-active và #root:has để loại max-width/padding nội bộ chỉ khi consumer hiện. Hai view vẫn mount theo lifecycle hiện tại; khi chuyển testing/admin, rule root cũ tiếp tục áp dụng, không đổi state hoặc routing.
- Riêng main phân tích bỏ cap1600 và dùng lề20px; grid đầu minmax(0,1fr) + clamp300–360px, dưới1280 xếp dọc. Giữ menu bên trái và toàn bộ chức năng thay vì xóa navigation để tăng diện tích. Các grid số liệu phía dưới và overview giữ cấu trúc hiện có. Giữ video16:9/object-fit/canvas, không crop để lấp trang.
- Chrome5viewport xác minh không tràn, overlay khớp và số controls không đổi; root testing guard phục hồi giới hạn1400. Selector CSS scoped main-analysis tránh cascade grid12cột ghi đè.

## DEC-0022 — Fullscreen dùng cùng video và trạng thái điều khiển

- 2026-12-03, [X.40](../tasks/X.40.md), BUG-0047–0050. Fullscreen tiếp tục đặt trên figure để video/canvas giữ khớp. Shared VideoPreview nhận render slot optional; workspace sở hữu state/ref/callbacks và truyền controls/rally picker dùng chung vào figure. Không chuyển sang native video fullscreen, không portal ra ngoài root hoặc tạo video thứ hai.
- Scrub là transaction: pause, preview source seconds qua RAF, commit theo rule rally-only, resume trạng thái trước kéo. Dùng range native và document pointerup/cancel, không giả định lostpointercapture là hoàn tất. Exit/cancel/source change dọn listener/RAF, kiểm tra src trước khôi phục. Callback thoát explicit không toggle trở lại khi fullscreen đã đóng.
- Controls tự ẩn bằng opacity/pointer-events để không làm blur nút chuột rồi wake trở lại; keyboard focus có thể làm hiện controls. Panel mở giữ hiện, selector cuộn ngang và không đổi kích thước video. Slot mặc định null giữ các luồng VideoPreview khác.
- Không backend/DB migration. Rollback riêng component/slot/CSS X.40, bảo toàn diff overlay và tracking có sẵn. Chrome core 14 nhóm + bổ sung 7 nhóm, fixtures/build đạt.

## DEC-0021 — Bắt lại bóng từ chuyển động ảnh, giữ độc lập dữ liệu phân tích

- 2026-12-03, [X.39](../tasks/X.39.md), BUG-0046. Thêm search theo homography giới hạn vùng khởi tạo trong sân, ba component ảnh có thời gian/tốc độ/hướng nhất quán, cho phép thiếu ngắn; dự kiến chỉ chọn vùng tìm, không được xuất thành vị trí. History seeded/search độc lập, không làm mất điểm đã có. Loại khởi tạo chậm/ngoài sân/ambiguous; so chuyển động với cổ tay và loại glint trắng sát tay/vợt. Giữ nguồn v3 và segment, manual có ưu tiên.
- `ball_search` là peak proposal đầy đủ/ROI, riêng với ball/world. ROI dùng cùng checkpoint TrackNetV2, crop theo hiệu chỉnh sân xa; chỉ chạy thêm khi detection chính yếu/bị loại và không thay last_peak chính. Đây là pilot khác với ROI bị loại ở DEC-0019: lần này dùng image-component verification và negative wrist/court gates; đã có phục hồi ảnh sân xa, không dùng confidence mô hình làm phép đo.
- Renderer cho bước nhanh hơn riêng khi hai đầu đều là v3 có cùng segment, giữ giới hạn thời gian và không nối reacquisition xa. Một điểm mới thật có thể thay vệt stale bằng đầu bóng hiện tại (3964/13450), không kéo vệt cũ để giữ coverage giả.
- Áp dụng visual/search metadata scoped qua snapshot/staging/fingerprint, không rebuild contact/report vì không đọc hai trường này. Giữ 25 ranh giới và tám clip khác. 199 điểm ảnh mới (100 frame trước thiếu raw/fit); visibility không phải accuracy. Chưa có benchmark GT độc lập toàn clip, khoảng không có bằng chứng còn trống. Chi phí thêm ROI thuộc xử lý offline, chưa tuyên bố realtime/FPS end-to-end.

## DEC-0020 — Giới hạn vệt bay độc lập với ranh giới phân tích

- 2026-12-03, [X.39](../tasks/X.39.md), BUG-0045. Thêm `trajectory_end_frame` khi đọc refined API, không thay ball_end/rally/player/contact đã review. Đuôi có observed terminal hoặc landing + chuyển động chậm/thẳng đủ dài mà không có hit/net return mới được rút phần hiển thị; thiếu bằng chứng giữ nguyên giới hạn cũ. Đây là heuristic hiển thị bảo thủ, không khẳng định đo được độ cao thật.
- Yêu cầu mới của người dùng thay thế lựa chọn nét đứt DEC-0018: dùng nét liền vàng hổ phách viền tối, uncertainty giảm opacity. Giữ provenance, không bịa điểm đo, không nối khác segment hoặc gap dài để làm đường liền. Tail và marker đều biến mất ngay sau cutoff, không đợi fade.
- Không migration DB, không chạy lại model, không thay danh tính người hoặc thời lượng pha; rollback mã API/adapter/ribbon thuộc follow-up. Bản API cũ fallback về ball_end.

## DEC-0019 — Chống terminal giả và phục hồi bóng từ ảnh có giới hạn

- 2026-12-03, [X.25](../tasks/X.25.md)/[X.39](../tasks/X.39.md), BUG-0043/0044. Overlay mới thêm evt.terminal_evidence version 1 phủ định double bounce nếu dùng world dự đoán hoặc có flight trở lại qua lưới được quan sát ngay sau đó. Không đổi event kind hay raw ball/world. Legacy/unknown version giữ hành vi trước; chỉ overlay có evidence phủ định mới dùng tìm explicit terminal tiếp theo, tránh heuristic sớm che một out event thật.
- Review có context_span rõ được phép phục hồi đuôi nằm trong cửa sổ Pass 1 đã xử lý, vẫn yêu cầu source span khớp và không chồng candidate khác. Không cho extension tùy ý hoặc sửa nhãn human. Dùng ảnh nguồn để chốt phần đánh cuối ở pha 5/10; evidence thuật toán và correction được publish với contacts/report trong transaction fingerprint.
- BallVisualRecovery dùng ba ảnh liên tiếp, lấy component sáng mới so với cả ảnh trước/sau. Vị trí dự kiến chỉ khoanh vùng tìm, không được xuất làm điểm. Cold acquisition cần hai ảnh, body/foot gates và innovation gate chặt cho frame thiếu detector. Bộ nhớ giữ tối đa ba ảnh; manual point ưu tiên. GPU ROI TrackNet đã thử nhưng không được chọn vì không cải thiện coverage tổng trong pilot.
- ball_visual.source=motion_component_v2, status observed có thể tồn tại khi raw ball thiếu hoặc fitted; đó là điểm từ ảnh, không thay dữ liệu analytics. segment có neo frame để tách reacquisition. Renderer không nối khác segment; cùng image track được nối theo giới hạn tốc độ/thời gian thay vì cap 130 px cố định. Điểm verified mới được ưu tiên trước chain cũ. Vệt lịch sử mờ hết 0,45 s, không biến mất cả vệt ở 0,20 s; đầu bóng vẫn chỉ ở frame có quan sát, không dự đoán marker khi mất dấu.
- Các con số coverage/visibility không phải accuracy. Benchmark gán nhãn độc lập toàn clip vẫn chưa có; đoạn không đủ chứng cứ tiếp tục đứt, không vẽ cho liền bằng nội suy không kiểm chứng.

## DEC-0018 — Đường bóng tách tọa độ vẽ, provenance và frame trình chiếu

- 2026-12-03, [X.39](../tasks/X.39.md), BUG-0042. Renderer không dùng interp=True/confidence=0 làm anchor và không dùng world/obs như bằng chứng bóng đang nhìn thấy. Giữ các đầu quan sát, nối gap ngắn hiện có bằng nét đứt; không marker stale hoặc marker ở điểm fit dự đoán. Không dùng điểm tương lai; debug /testing giữ cách vẽ cũ.
- Metadata additive `ball_visual` phục vụ canvas, độc lập ball/world/evt/contact. ROI màu vàng/lime gần peak chỉ cho tọa độ khi component nhỏ, không chạm biên, không mơ hồ; lệch tối đa 10 px quy về rộng 1920, speck nhỏ không được kéo xa. Không đủ chứng cứ trả uncertain; không tạo detection/confidence. Manual correction giữ nguyên tọa độ/source manual. Điểm coarse chưa được ảnh xác nhận chỉ được tham gia vệt đứt nếu có ba detection mạnh >=0,7 trong 0,12 s trước đó, đang di chuyển và residual vận tốc đủ nhỏ; không lấy frame trước đầu pha. Các blob người/giày đứng yên không được xác nhận theo nhánh này.
- VideoPreview ưu tiên mediaTime của requestVideoFrameCallback, fallback currentTime khi không hỗ trợ; paused seek/overlay remount có ảnh đã decode thì khởi tạo lại. Đã kiểm tra CFR clip tham chiếu, chưa tuyên bố VFR được giải quyết bằng nhân fps.
- Vệt 0,45 s, cam sáng có viền tối, một đầu nhỏ ở frame có quan sát, toggle bóng độc lập khung người. Snapshot/staging/publish đúng clip; ball_visual không đổi đầu vào analytics nên không rebuild contacts/coaching/refine. Raw overlay, roster/review và các clip khác phải bất biến.

## DEC-0017 — Sửa kết quả rally bằng review video có nguồn và ranh giới đối chiếu

- Cập nhật2026-12-07, [X.51](../tasks/X.51.md), BUG-0061: các phần prefix/suffix/split bị bỏ sau review cũng được trả trong excluded_rallies, inclusive theo frame, để lọc feedback cache. Không loại khoảng gap chưa thuộc source candidate hoặc frame mở rộng được review giữ lại; invalid/stale vẫn không phát sinh exclusion. Correction pha2 của videopick7 được áp dụng scoped theo cùng cơ chế, không thay heuristic tự động cho mọi clip.

- 2026-12-02, [X.25](../tasks/X.25.md), BUG-0041. Padding không giải quyết được split/merge sai bên trong record, còn các tín hiệu bóng/serve hiện tại có false positive. Lưu correction được agent đối chiếu video trong `rally_labels.meta.analysis_review`, nguồn `agent_video_review`, evidence và source span cụ thể. Không ghi nhãn human/owner giả, không thêm bước khoanh tay cho người dùng, không hardcode clip vào thuật toán.
- `apply_reviews` được API/readiness dùng chung sau active-play trimming. Cho split/merge/drop trong đúng vùng nguồn được đối chiếu; kiểm tra frame nguyên, cutoff nằm trong span, không chồng hoặc nuốt candidate chưa review. Áp dụng nguyên nhóm hoặc bỏ qua khi stale/invalid. User-drawn và human authority giữ ưu tiên cũ. ID sibling không đổi; phần split bổ sung có suffix review, merge giữ ID đầu.
- Publish opt-in `reviewed_labels=True` chỉ cho thay khóa analysis_review của nhãn Pass 1, cùng contacts/report trong transaction fingerprint; không đổi ID/source/range hoặc meta khác. Snapshot hỗ trợ rollback cả review và derived data. Không mặc định loại mọi serve fault: đoạn lỗi cụ thể bị loại theo yêu cầu và raw video; tự động hóa cho các video khác chưa được tuyên bố hoàn tất.

## DEC-0016 — Không nối hai lượt giao riêng qua padding refine

- 2026-12-02, [X.25](../tasks/X.25.md), BUG-0040. Giữ việc nối playback span chồng nhau ở frontend; sửa nguồn ranh giới thay vì chỉ chia lại tile trên UI.
- API/refined và readiness dùng chung record_frame_limits. Chỉ chặn post-roll của record trước khi hai record cùng cửa sổ tự động chồng tối đa 2 s, record sau có serve_contact trong 1 s đầu, formation≥0,55, contact≥0,30 và flight direction xác nhận hoặc landing. Raw live của record trước phải đã kết thúc trước preroll của record sau. Đuôi cũ dừng ở một frame trước refined start kế tiếp; active-play trimmer tiếp tục hoạt động trong giới hạn mới.
- Manual/user_drawn, thiếu bằng chứng, contact nằm trong rally đang diễn ra, overlap lớn hoặc anchor muộn đều giữ ranh giới cũ. Không giảm ngưỡng mất dấu bóng, không chạy lại tracking hay đổi neo P1–P4.
- Vùng chồng từng tạo contact trùng; dựng lại dữ liệu phụ thuộc của clip trên snapshot, giữ contact_id khi (rally_id,frame_idx,player_id) không đổi và giữ ordinal rally ID. Publish scoped/fingerprint/rollback; media, overlay, profile và nhãn gốc không đổi.

## DEC-0015 — Ghép cả đội và admission theo roster đã quan sát

- 2026-12-02, [X.38](../tasks/X.38.md), BUG-0036/0037/0038. Không thu hẹp mọi vùng tracking về trong vạch sân: VĐV thật vẫn cần chạy ra biên.
- Với hồ sơ cố định, so sánh các phương án ghép một-một cho từng đội và cả detection thừa; chỉ chấp nhận khi phương án thay thế đủ cách biệt. Quan sát P3 rõ có thể giải thích tie cục bộ của P4. Cạnh quá ngưỡng không tự chứng minh tính duy nhất: không có phương án thay thế vẫn cần margin trực tiếp hoặc đồng đội rõ; tie thật/che khuất tiếp tục unknown.
- Khi cả đội vừa được quan sát, người mới ở xa mọi thành viên không được admission; chuyển động/ngoại hình vẫn phải phù hợp, kể cả track ID bị tái sử dụng. Participant là cờ nội bộ để loại pose người ngoài roster khỏi overlay/metrics, không ép unknown thành P-ID; neutral pose ngoài sân phải có liên hệ với VĐV gần đây. Source `team_appearance` phân biệt nhãn được giải bằng ghép đội.
- Bảo toàn neo manual/automatic, số P1–P4, tọa độ đo và ranh giới/bóng đã lưu. `stage_existing` tái tạo từ đúng neo lưu sẵn, không biến auto profile thành owner-confirmed. Sửa attribution phải rebuild contact/coaching/export trên snapshot và publish scoped/fingerprint/rollback. MIL vẫn là display-only có tuổi/gate riêng, không tạo pose giả.
- Với clip offline, reconciliation tối đa 0,25 giây dùng hai frame ổn định ở mỗi đầu để nhận lại detection thật duy nhất ở giữa; phải cùng đội, đủ confidence, tương hợp box/ngoại hình và không chồng người khác. Nguồn temporal_bracket; giữ geometry/keypoints/confidence, không lấp chỗ không có detection hoặc gap dài. Buffer reset theo window/gap nguồn; ghi lại tốc độ và dữ liệu phụ thuộc sau reconciliation.
- Descriptor torso từ keypoints quá mỏng/suy biến dùng band thân trên của box đo được. Continuity có thể dùng ghép đội và box chồng gần đây để qua ID tạm âm; gap đến 0,75 giây đòi ngoại hình mạnh (distance≤0,50), ghép duy nhất và travel theo kích thước người, còn màu yếu giữ giới hạn ngắn hiện có. Chân nhiễu trong 0,5 m quanh lưới không đổi đội một body đã theo dõi liên tục; chỉ sửa phân loại team, giữ nguyên tọa độ đo.

## DEC-0014 — Luồng bốn bước và neo người chơi tự động

- 2026-12-02, [X.37](../tasks/X.37.md). Theo yêu cầu mới của người dùng, thay việc bắt buộc khoanh tay ở Studio của DEC-0008/0013. Giữ API/component thủ công cho tương thích và hồ sơ confirmed cũ.
- Studio gửi `automatic_players=true`, queue Pass 1 ngay. Bảng additive `player_identity_profiles` lưu nguồn máy, collecting/ready/uncertain, phiên bản, frame, roster chuẩn hóa và chất lượng; không giả trạng thái owner-confirmed. Trước Pass 2 chọn tối đa 16 candidate trong pha Pass 1 và kiểm tra ba frame, confidence/ngoại hình/chuyển động/che khuất. Ready được giữ nguyên; chưa rõ dùng nhánh tự động hiện có, không mở lại trang vẽ.
- Ưu tiên manual confirmed → automatic ready → tracker tự động. `GET /videos/{id}` trả profile riêng; export/import/repair mang theo profile, đọc payload/DB cũ. Chặn import tự động xung đột manual confirmed; kiểm tra profile trước mọi thao tác ghi.
- `POST /videos/{id}/start-automatic` chỉ đặt job đầu tiên một lần bằng transaction SQLite, bảo vệ ownership và kết quả cũ. Pending được giữ làm lịch sử, profile collecting đánh dấu đã chuyển luồng; chuyển từng clip khi bấm tiếp tục, không queue hàng loạt lúc startup. Job đã tồn tại trả ID cũ; kết quả không có job trả 409 để mở dữ liệu sẵn có.
- Giữ continuation/MIL và giới hạn theo pha của X.35. Khóa tạm của bộ lọc bóng tách namespace người xác định/local track, không dùng track ID thành P-ID. Không thêm model hoặc dependency.

## DEC-0013 — Auto upload chờ xác nhận, nhận diện thể thức trước Pass 1

- 2026-12-02, [X.36](../tasks/X.36.md), BUG-0032/0033. Không bỏ anchor X.23 để tránh vòng phụ thuộc với Auto của X.05.
- Cho upload Auto + confirm_players lưu pending, không queue. Gợi ý riêng chỉ đọc từ tối đa 12 spot-check bằng model/court hiện có; thiếu/bận thì unknown và chọn tay. Người dùng kiểm tra đủ 2/4 người trước khi pin thể thức cùng anchor; gợi ý không ghi DB hoặc thay dữ liệu cũ.
- Format/ID đã confirmed thắng các suy luận về sau, kể cả Pass 1; giữ hành vi auto của legacy chưa xác nhận. API thêm match-type-suggestion và match_type trong upload response; UI giữ chọn tay, không áp phản hồi Auto muộn lên thao tác người dùng. Không thêm schema/model/dependency hoặc đổi luồng cloud legacy.

## DEC-0012 — Theo dõi ảnh khi pose detector mất người, tách khỏi phép đo

- Ngày: 2026-12-02. Task [X.35](../tasks/X.35.md), BUG-0031 mở lại ở P4 frame 7370. Full/crop/flip và model thử không khôi phục pose; giữ box cũ vô hạn hoặc tạo keypoints sẽ che lỗi.
- Dùng MIL OpenCV đang có, chỉ khởi tạo từ detection có ID chắc khi mất người. Theo ảnh liên tiếp, kiểm tra ngoại hình neo/gần nhất, chuyển động, kích thước, va chạm, tuổi 2 giây; nguồn gap hoặc reacquire hủy/thay track. Không chuyển nhãn sang detection unknown.
- Lưu `visual_players` optional riêng, source visual_track và frame neo/hiện tại/hết hạn. Không có cxy/keypoints, không nhập vào players/contacts/metrics/coaching. Consumer chỉ vẽ ở frame hiện tại trong pha, nét đứt; không dùng lookback để phát lại box này. Warmup detector trước serve được phép làm neo vì MIL cập nhật bằng ảnh hiện tại; không dùng quy tắc ngoại suy từ frame cũ để vẽ qua gap pha.
- Repair display chỉ đổi overlay, giữ toàn bộ kết quả đo/ID/bóng/báo cáo, snapshot và publish/rollback bằng fingerprint. Không tích hợp model hoặc dependency mới; thử nghiệm trọng số nằm trong data đã ignore.

## DEC-0011 — Tiếp tục theo VĐV ra ngoài biên và tách khoảng hiển thị người

- Ngày: 2026-12-02. Task: [X.35](../tasks/X.35.md), BUG-0031. Bổ sung DEC-0009/0010.
- Lề sân/polygon tiếp tục bảo vệ khởi tạo người mới. VĐV đã xác nhận được đi ngoài vùng đó khi detection thật khớp chuyển động, ngoại hình, thời gian và ghép một-một; overlap/cạnh tranh/gap quá hạn không được gia hạn. ROI động chỉ tìm lại detection thật, không tạo bộ xương hoặc P-ID dự đoán. Reset membership giữa sequence; FPS là FPS nguồn.
- API refined thêm `player_end_frame` optional. Khung người dừng ở terminal event đã xác nhận, còn thiếu bằng chứng thì theo accepted end_frame; mốc cuối thấy bóng không chứng minh pha kết thúc. Adapter giữ `playerSpans` độc lập ballSpans và skip/padding playback. Renderer dừng cả box/pose/prediction ngoài span ở hai chế độ. Legacy field thiếu dùng end_frame; debug/testing vẫn đọc các quan sát lưu.
- Repair chỉ bổ sung geometry thiếu, giữ nguồn và cxy thực cả ngoài đường sân; publish scoped atomically với contact/coaching/identity và revision mới, có snapshot/fingerprint/rollback. Không nhập code/model từ repo khác, không phát sinh schema migration hoặc gọi LLM ngoài.

## DEC-0010 — Tách khoảng bóng sống khỏi playback và chỉ nối gap ở lớp vẽ

- Ngày: 2026-12-01. Task: [X.34](../tasks/X.34.md), BUG-0030.
- `skipSegments` điều khiển tự bỏ khoảng nghỉ; `overlaySegments` giới hạn đường bóng trên timeline nguồn trong mọi chế độ phát. Adapter giữ `ballSpans` theo frame inclusive, không làm mất gap khi merge/padding playback. Thiếu metadata không cho vẽ bóng vô hạn. Video đã cắt không nhận overlay theo frame nguồn.
- Chỉ nối giữa hai điểm hợp lệ tối đa 0,20 giây với giới hạn khoảng cách/tốc độ; nét đứt thể hiện ước lượng. Vệt 0,55 giây mờ dần và chỉ giữ một marker, không ngoại suy sau phép đo cuối hoặc vượt mốc kết thúc pha. Các tham số thời gian tính theo fps; hình thức tính theo CSS pixel.
- Không ghi điểm nối vào overlay/cache/DB, không dùng để tính contact/metrics/report. Giữ bộ vẽ debug mặc định và dữ liệu đã lưu; backend không đổi trong X.34. Lý do: tránh biến cải thiện hình thức thành phép đo giả hoặc làm cắt sớm pha bóng khi mất dấu.

## DEC-0009 — Giữ raw pose trước ByteTrack, recovery có giới hạn và dự đoán chỉ để hiển thị

- Ngày: 2026-12-01. Task: [X.32](../tasks/X.32.md), BUG-0028.
- Detector trả raw observations; ByteTrack chỉ gắn local track ID, không được xóa raw box chưa được xác nhận. Mỗi sequence có associator riêng. Dùng nguồn pose đầy đủ với NMS đã có của model; chỉ gộp trùng giữa full-frame và crop.
- Crop sân xa theo homography có phần đệm cho thân người, chỉ chạy khi thiếu quan sát; loại crop chạm mép, người nửa sân gần và duplicate. Không mở lề sân để nhận thêm người. Recovery dữ liệu cũ chỉ bổ sung số quan sát còn thiếu, không ép gán P-ID hay tạo người cho đủ số.
- Neo người dùng là bất biến; mẫu góc nhìn chỉ thêm sau nhiều quan sát rõ và không được thắng một reference gốc đang phân biệt tốt. Continuity có thời hạn và bằng chứng độc lập từ box khi tọa độ chân nhiễu.
- `observation_source`, `detection_confidence`, `identity_source` là metadata bổ sung tương thích payload cũ. Chỉ quan sát được quy thuộc mới vào `players`. UI người dùng có thể ẩn badge uncertainty; debug giữ lại. Box dự đoán chỉ tồn tại ở hàm vẽ, nét đứt tối đa 0,2 giây source time theo FPS, không pose giả, không sửa cache và không tính vào metrics/contact/coaching.
- Repair trên snapshot có thể tái dùng cache raw GPU khi source/cache fingerprint khớp; không tin nhãn ID trong cache. Publish overlay/contact/coaching/confirmation cùng transaction sau review. Source video/ball/world/events và nhãn pha được bảo toàn.

## DEC-0008 — Neo danh tính người thật, tách quan sát chưa xác định và sửa clip theo snapshot

- Ngày: 2026-12-01. Task: [X.23](../tasks/X.23.md), BUG-0015.
- Hồ sơ xác nhận frame/box là nguồn gốc P1–P4. Track ID chỉ hỗ trợ continuity ngắn; số không đánh lại ở serve hoặc đầu window. Nhánh legacy cũng giữ descriptor ban đầu và không cập nhật profile khi ghép mơ hồ. Histogram vùng quần hỗ trợ hai người mặc cùng áo.
- Tracker confirmed giới hạn theo đội đã xác minh, dùng đủ hai đội qua nhiều frame để xác nhận đổi sân; continuity ngắn vẫn giữ người khi phía sân nhiễu sát lưới. Việc một người quay mặt áo tối không đủ để chuyển họ sang đội kia. Không đặt P3 cố định bên trái hay khóa near/far suốt trận.
- Chỉ `players` chứa danh tính có thể quy thuộc. `unidentified_players` giữ box/keypoint/court/track để có thể audit/reidentify lại, không mượn track ID thành player ID. Canvas vẽ trung tính `P?`; contacts/metrics không quy thuộc các quan sát này cho người cụ thể.
- Sửa clip cũ qua CLI offline `repair_player_identity.py`: validate neo, SQLite backup, stage lại identity/contact/coaching/export trên bản sao, kiểm tra fingerprint trước publish và thay bốn bảng kết quả theo video trong một transaction. API PUT xác nhận ban đầu vẫn bất biến, không mở đường đổi mapping khi đã có kết quả. Có `--rollback` và kiểm thử rollback khi transaction lỗi.
- Coaching của lần repair dùng template cục bộ trên số liệu mới, không tái sử dụng prose gán sai người; manifest ghi `coaching_source=local_templates`. Video/ball/world/event và nhãn pha không bị viết lại. Snapshot/crop/export kiểm chứng nằm ở `data/debug/` đã ignore, không đưa vào Git.

## DEC-0007 — Xác minh live yếu bằng quan sát thật, giữ định danh pha đã lưu

- Ngày: 2026-11-30. Task: [X.25](../tasks/X.25.md), BUG-0026.
- Dùng bộ kiểm tra chung trong `rallyanalysis/active_play.py` cho API refined và readiness. Chỉ loại candidate tự động có điểm live dưới 0.60 và đủ quan sát bóng một phía không chứng minh được rally/serve hỏng; thiếu tracking hoặc điểm live không rõ thì bảo toàn kết quả. Không dùng điểm nội suy làm bằng chứng crossing.
- `GET /api/videos/{id}/refined` thêm `excluded_rallies` theo frame nguồn, gồm reason `no_live_play_evidence`. Frontend giữ fps của clip, bỏ riêng feedback trong vùng này khỏi danh sách và thao tác seek. Báo cáo lưu, overlay, Pass 1 và media không đổi; không tự sinh lại nhận xét LLM.
- Readiness phân biệt không có refine hợp lệ (`None`, cho phép fallback cũ) với refine đã xác định toàn bộ là non-play (`[]`, không fallback vào window chờ). Giữ ordinal ID `_sN` trước khi lọc để contact/report không trỏ nhầm pha. Nhãn human và lựa chọn user_drawn vẫn được ưu tiên theo hợp đồng hiện hành.

## DEC-0006 — Quản trị theo module và thu hồi phiên khi đổi quyền

- Bổ sung theo phản hồi BUG-0023: ADMIN xác thực tại trang gốc được chuyển mặc định đến `/admin` (cả đăng nhập mới và khôi phục phiên). Deep link `/testing` giữ nguyên; admin có thể chủ động quay về Studio qua nút Về ứng dụng trong phiên đang mở.

- Ngày: 2026-11-30. Task: [X.29](../tasks/X.29.md).
- Route `/admin` và API `/api/admin` dùng chung session/backend PickleIQ; mọi API quản trị kiểm tra role ADMIN. Frontend giữ Studio/testing đã mở khi điều hướng bằng history, direct link được phục vụ cả dev và bản build.
- Triển khai Mốc A bằng dữ liệu thực: tài khoản, video, jobs, nhật ký và trạng thái hệ thống. Module LMS/webcam/classifier/chiến thuật-highlight hiển thị chưa tích hợp cho tới khi task phụ thuộc hoàn tất; không tạo CRUD giả.
- Thêm `users.auth_version` và claim JWT `ver`; tăng version khi đổi role/trạng thái, kiểm tra ở cả middleware/dependency. Token cũ không có claim được xem như version 0 để giữ phiên hợp lệ trong lần nâng cấp đầu. Khóa rồi mở tài khoản không khôi phục token trước đó.
- Migration chỉ cộng thêm schema, tạo bản sao SQLite `.pre-admin-*` trước khi nâng cấp DB có users cũ; không đổi ID/owner/media. Account update và audit commit cùng transaction; không cung cấp thao tác xóa dữ liệu trên admin ở mốc này.
- Retry chỉ áp dụng Pass 1/Pass 2 đã lỗi/hủy và video không có job active, dùng pipeline hiện có; cancel là yêu cầu hợp tác tới JobRunner hiện tại. RUN_PROCESSING=0 trả lỗi rõ ràng vì chưa có hợp đồng điều khiển worker cloud từ xa. Giữ cơ chế tự upload/phân tích hiện có; chưa thêm approval/quota vào pipeline.

## DEC-0001 — Lưu quy trình và hồ sơ thực hiện trong PickleIQ

- Ngày 2026-11-19. Người dùng chọn PickleIQ làm codebase chính.
- Đặt hướng dẫn chính và sổ theo dõi trong Git root của PickleIQ để dùng được khi làm việc từ workspace hoặc mở riêng repo. Hướng dẫn ở workspace dẫn vào PickleIQ và tới tài liệu tích hợp chung.
- Giữ mã task tích hợp khi triển khai. Cập nhật trạng thái trong `TASK_STATUS.md` để hồ sơ PickleIQ đi cùng lịch sử của repo.
- [Hồ sơ X.01](../tasks/X.01.md)

## DEC-0002 — Gọt pha bóng theo vùng bóng sống trong sân & gate `partner_depth_stagger_m` sau cú thứ 5

- Ngày 2026-11-25. Liên quan task [X.09](../tasks/X.09.md) và bug [BUG-0006](BUGS.md#bug-0006).
- **Quyết định**:
  1. Giữ nguyên ngưỡng `refine/features.py` và `refine/serve_gate.py`, không xóa dữ liệu raw Pass 1/Pass 2 trong bảng `overlays` để giao diện gỡ lỗi nội bộ `/testing` (`VideoPlayer.jsx`) vẫn xem được toàn bộ ngữ cảnh thô.
  2. Thực hiện gọt sát pha bóng sau bước `verdict == "rally"` bằng module dùng chung `rallyanalysis/active_play.py` (`trim_active_play_spans`), giữ lại các khoảng mà bóng `world` thực sự nằm trong sân (`[-0.5, COURT_W+0.5] x [0, COURT_L]`) kèm lead-in `0.6s` và tail `0.5s`, đồng thời tách đoạn nếu có khoảng chết $\ge 3.5$s (fallback giữ nguyên khoảng gốc nếu có $< 5$ điểm `world`).
  3. Trong `readiness._get_rallies`, ưu tiên `human > pass2 > refined > pass1` (vẫn bảo toàn fallback `pass1` khi `zeroKept` cho X.06 và bảo toàn các khoảng `user_drawn`).
  4. Trong `frame_metrics.positioning_frame_values`, gate `partner_depth_stagger_m` theo `established` (chỉ chấm sau cú đánh thứ 5) giống `kitchen_distance_m` và `transition_zone_occupancy`, tránh báo lỗi sai đội hình nhận giao bóng đứng trước-sau.
  5. Ở giao diện người dùng (`VideoPreview.jsx`, `processingAdapter.js`, `overlayDraw.js`), sử dụng trực tiếp `refinedSegments` không cộng thêm đệm `±0.75s` và ẩn hoàn toàn overlay ngoài active rally (`staleLookback: 4`, `minFrame`).
- **Lý do & ảnh hưởng**:
  - Sửa đổi ngưỡng trực tiếp trong `refine/features.py` qua thử nghiệm trước đó làm từ chối nhầm các pha rally thật dài (`W6` trên `vid pcik2.mp4` và `6399..7146` trên `original.mp4`). Tách gọt thành lớp post-verdict đảm bảo an toàn và có hiệu lực ngay lập tức trên các clip đã chạy Pass 2 trước đó mà không phải xử lý lại CV nặng.

## DEC-0003 — Tính toán bảng Kết quả trận đấu từ dữ liệu Pass 2 hiện có không chạy lại CV/LLM

- Ngày 2026-11-25. Liên quan task [X.13](../tasks/X.13.md).
- **Quyết định**:
  1. Thay vì nhồi số liệu cứng hay chạy thêm job AI nặng, bảng `KẾT QUẢ TRẬN ĐẤU` tổng hợp trực tiếp khi có yêu cầu đọc (`GET /api/rally-analysis/{video_id}/match-summary`) từ các pha đang hoạt động (`readiness.get_analyzable_rallies`), quỹ đạo bóng `world`/`evt` và tọa độ sân `cxy` trong `overlays`, cùng `contact_events`.
  2. Quy ước đội trùng với màu khung người chơi trên video: `Đội A` (`far`, nhấn cam `#f0883e`) và `Đội B` (`near`, nhấn xanh lá `#3fa34d`), chấm điểm theo số pha thắng (`1` điểm/pha thắng; để `null` / `—` nếu không xác định được kết quả pha nào thay vì bịa tỉ số).
  3. Đếm cú đánh ưu tiên `_confirmed_net_crossings` đã chống rung `0.35s` (+1 nếu có `hit` sau lần qua lưới cuối) và chỉ gom cụm `contact_events` (`0.45s`) khi pha bóng hoàn toàn thiếu `world` track (tránh đếm trùng nhiều đỉnh cổ tay của cả 4 VĐV trên 1 cú đánh).
  4. Quãng đường VĐV chính lấy mẫu mỗi `0.20s` (lọc bước `< 0.08m` và bước nhảy tracking `> 7.5 m/s`); `Forward Pressure` đo tỷ lệ thời gian VĐV chiếm gần bếp (`<= 1.2m`) hoặc di chuyển tiến lên lưới (`>= 0.35 m/s`); `Finishing Ability` kết hợp tỷ lệ pha dứt điểm thắng (`winner_*`) và tỷ lệ chuyển hóa thành công khi đội thắng đã áp sát vùng bếp cuối pha (`<= 1.5m` trong `2.0s` cuối).
- **Lý do & ảnh hưởng**:
  - Giúp toàn bộ các clip cũ trong `Past Clips` hiển thị ngay bảng kết quả thật khi người dùng mở lại mà không cần reprocess, đồng thời giữ nguyên tắc thoái lui trung thực của PickleIQ trên các clip thiếu hiệu chỉnh sân hoặc thiếu dữ liệu bóng.

## DEC-0004 — Cách ly giao diện Studio mới (Stitch) khỏi công cụ nội bộ `/testing` và lưu khóa MCP ngoài Git

- Ngày 2026-11-25. Liên quan task [X.14](../tasks/X.14.md).
- **Quyết định**:
  1. Lưu khóa API Google Stitch (`X-Goog-Api-Key`) duy nhất trong cấu hình toàn cục `C:\Users\Tuan\.gemini\config\mcp_config.json` qua `agy.exe mcp add`, tuyệt đối không tạo `.agents/mcp_config.json` chứa secret trong repo Git.
  2. Triển khai giao diện mới từ Stitch dưới `frontend/src/studio/` với CSS thuần tự đóng gói theo lớp `.studio-root` (tải font Google + Material Symbols ở `index.html`, không thêm gói Tailwind CDN phụ thuộc mạng lúc build), thay thế `PickleIQApp` ở [AppRoot.jsx](../../frontend/src/AppRoot.jsx) nhưng tái sử dụng trực tiếp [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js) và [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx).
  3. Bảo toàn 100% route và kiểu dáng của công cụ nội bộ `/testing`.
- **Lý do & ảnh hưởng**:
  - Đảm bảo không rò rỉ khóa API khi commit, không trùng/vỡ CSS ở `/testing`, mọi sửa lỗi tracking (`X.09`–`X.12`) và bảng kết quả (`X.13`) tự động có hiệu lực trên giao diện Studio mới, đồng thời dễ dàng chỉnh sửa từng thẻ/màn hình theo phản hồi tiếp theo của người dùng.

## DEC-0005 — Lớp gọi AI chuẩn OpenAI (`llm_client.py`) và lưu cấu hình runtime trong SQLite `llm_settings`

- Ngày 2026-11-26. Liên quan task [X.15](../tasks/X.15.md) và bug [BUG-0011](BUGS.md#bug-0011).
- **Quyết định**:
  1. Chuẩn hóa mọi cuộc gọi AI qua [llm_client.py](../../backend/app/llm_client.py) dùng SDK chính thức `openai>=1.50.0` (`/v1/chat/completions`, `tools`/`tool_calls`) làm chuẩn mặc định khi `OPENAI_API_KEY` hiện diện (`provider="auto"`), hỗ trợ đầy đủ `https://api.pgsgrove.com/v1` và các model `deepseek-v4.1-flash`, `deepseek-v4.1-flash-1017`, `mimo-v2.6-flash`, `deepseek-v4-flash-0731`, `glm-5.3-flash`, đồng thời giữ nguyên nhánh `anthropic` cho tương thích ngược.
  2. Lưu cấu hình từ Trang Cài đặt AI vào bảng đơn dòng SQLite `llm_settings` (`id=1`) trong [db.py](../../backend/app/db.py) theo thứ tự ưu tiên: `DB llm_settings` → `.env` (`config.py`) → mặc định (`https://api.pgsgrove.com/v1`, `deepseek-v4.1-flash`, `vi`). Endpoint HTTP chỉ trả khóa đã che (`pgsk_••••xxxx`), không bao giờ trả khóa gốc về trình duyệt và giữ nguyên khóa đang lưu nếu người dùng cập nhật form với ô API Key để trống.
  3. Mặc định `OPENAI_VISION_ENABLED=false` cho các model text `-flash`, tự động thử lại bỏ ảnh (`text-only`) hoặc bỏ `response_format={"type": "json_object"}` khi gateway trả HTTP 400/422, và tách thẻ `<think>...</think>` / markdown fence trước khi parse JSON.
  4. Tách `allow_fallback=False` ở `coaching.build_report()` khỏi luồng API nút **"Tạo lại AI"** (`strict=true` trên `POST /api/rally-analysis/{video_id}/coaching-report`) để lỗi thiếu/sai key báo thẳng về UI thay vì âm thầm ghi đè report cũ bằng nhận xét mẫu tĩnh.
- **Lý do & ảnh hưởng**:
  - Người dùng đổi Base URL, API Key và Model trực tiếp trên web mà không phải sửa `.env` hay khởi động lại server; toàn bộ 3 điểm AI (`coaching.py`, `reporter.py`, `chat.py`) chuyển dùng cùng cấu hình; vẫn bảo toàn toàn bộ unit test `SYSTEM` và mock Anthropic cũ.

## DEC-0008 — Gemini video review là opt-in, bounded và candidate-only

- Ngày 2026-12-15. Liên quan task [X.75](../tasks/X.75.md).
- **Quyết định**:
  1. Dùng Google Gemini Developer API (`gemini-3.8-flash`) qua SDK server-side. Khóa chỉ lấy từ `.env`/environment; tính năng tắt mặc định. GET chỉ đọc cache; chỉ POST sau khi người dùng đồng ý gửi video.
  2. Thử 30 giây đầu trước. Chỉ mở phân tích cả video sau khi pilot sẵn sàng; video full bị giới hạn thời lượng/kích thước cấu hình được. Cache theo video và scope; kết quả token lưu lại; giới hạn mặc định 3 yêu cầu/tài khoản và 30/project trong cửa sổ 24 giờ.
  3. Xóa file tải lên Google sau request khi API cho phép. Không log key hoặc lỗi provider thô. Người thắng do Gemini gợi ý không được tính vào tỉ số đến khi người dùng xác nhận/chỉnh sửa; luật, đội giao và điểm đầu lưu riêng trên backend.
  4. Không dùng số RPM/TPM/RPD của Gemini Transcribe để dự toán model video. Hạn mức quota thật xem trong AI Studio; free-tier có điều khoản dữ liệu riêng và không nên dùng cho video riêng tư nếu chủ video chưa đồng ý.
- **Lý do & ảnh hưởng**:
  - Hạn chế gọi API ngoài ý muốn và chi phí tăng do tải lại trang; tránh biến một dự đoán hình ảnh chưa được kiểm chứng thành điểm chính thức. Chi tiết token/giới hạn phụ thuộc model/project; live pilot bắt buộc trước khi mở toàn video.
