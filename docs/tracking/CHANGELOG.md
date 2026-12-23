# Changelog PickleIQ

## X.91 · Mở thẳng trang tải video lên CVAT

2026-12-23 · [Hồ sơ](../tasks/X.91.md) · Đưa đường dẫn tạo task vào đầu [tài liệu](../README.md). Helper IDE trả 0, `curl` trả 200 cho trang và health, `git diff --check` đạt.

## X.90 · Gắn nhãn bóng bằng CVAT Community

2026-12-23 · [Hồ sơ](../tasks/X.90.md) · Dự án trống có sáu nhãn và [hướng dẫn](../TRAINING_CVAT.md). Bộ xuất nhận XML hoặc ZIP theo task, dùng mốc bóng thủ công để tạo tập TrackNet. Playwright và API kiểm tra tải, xem và xuất video thử. Pytest đạt 21 test, `train_linux.sh smoke` chạy trên RTX 3090. Xử lý [BUG-0116](BUGS.md#bug-0116) khi ghi JPEG thất bại và khôi phục backend [BUG-0117](BUGS.md#bug-0117). Kiểm tra HTTP cả hai dịch vụ và `git diff --check` đạt.

## X.88 · Đánh giá công cụ gắn nhãn video

2026-12-23 · [Hồ sơ](../tasks/X.88.md) · Đối chiếu PickleIQ với tài liệu CVAT và Label Studio. Kiểm tra 6 trường hợp vẽ bằng Node.js, ghi [BUG-0115](BUGS.md#bug-0115) cho X.89. `git diff --check` đạt. Không thay đổi ứng dụng.

## X.87 · Mở trang gắn nhãn qua phiên IDE

2026-12-23 · [Hồ sơ](../tasks/X.87.md) · Gọi helper của IDE mở `/testing`, ghi nhận sáu kết nối mới tới cổng 5173. `curl` trả 200 cho giao diện và health qua proxy. `git diff --check` đạt.

## X.86 · Chạy server phân tích và gắn nhãn

2026-12-23 · [Hồ sơ](../tasks/X.86.md) · Backend CUDA và Vite hoạt động cục bộ. Playwright xác nhận đăng nhập ADMIN và chọn tệp trên `/testing`. Trên DB tạm, clip giả qua Pass 1 và Pass 2 có 120 frame overlay, lưu và đọc lại được nhãn pha và bóng. `curl` kiểm tra health qua proxy, `bash -n` và `git diff --check` đạt.

## X.85 · Đọc lại tài liệu huấn luyện

2026-12-23 · [Hồ sơ](../tasks/X.85.md) · Đối chiếu ba hướng dẫn với mã và môi trường. `bash backend/scripts/train_linux.sh check` đạt trên RTX 3090 với đầu vào giả, `list` trả 0 video ở DB mặc định. Liên kết nội bộ, `bash -n` và `git diff --check` đạt. Giữ nguyên mã, hướng dẫn và dữ liệu.

## X.84 · Quy trình huấn luyện trong tài liệu

2026-12-23 · [Hồ sơ](../tasks/X.84.md) · Thêm [mục lục](../README.md), nối kế hoạch 30 video với [quy trình Linux NVIDIA](../TRAINING_LINUX.md), bổ sung cây thư mục đầu ra, cách đọc kết quả và xử lý lỗi. Kiểm tra liên kết, `bash -n` cho 9 khối lệnh, đối chiếu 8 lệnh với `--help` và `git diff --check` đều đạt.

## X.83 · Setup TrackNet trên Linux NVIDIA

2026-12-23 · [Hồ sơ](../tasks/X.83.md) · [Hướng dẫn](../TRAINING_LINUX.md) và CLI Bash cho setup, kiểm tra GPU, liệt kê nhãn, xuất dữ liệu, train và đánh giá. Sửa [BUG-0114](BUGS.md#bug-0114) về log thiết bị. Thử trên RTX 3090 với video giả, 6 JSON, 10 ca từ chối, 25/25 pytest, `bash -n` và `git diff --check` đạt.

## X.82 · Lộ trình phân tích trận đấu với hơn 30 video

2026-12-23 · [Hồ sơ](../tasks/X.82.md) · [Lộ trình](../TRAINING_ROADMAP_30.md) cho video gốc quay liên tục từ camera cố định, đợt thử 5 trận và điều kiện đánh giá toàn trận. Giao riêng bảng Excel quản lý tiến độ. Python kiểm tra 5 trang và 13 ca công thức với dữ liệu giả đạt. `git diff --check` đạt.

## X.81 · Khảo sát điều kiện huấn luyện PickleIQ

2026-12-23 · [Hồ sơ](../tasks/X.81.md) · [Hướng dẫn](../TRAINING_PLAN.md) ghi hiện trạng dữ liệu, các bước fine-tune TrackNetV2 và cách đánh giá trên trận độc lập. `python -m pytest` đạt 25/25 ca liên quan. Xuất dữ liệu, cập nhật trọng số một bước, nạp lại và chạy `eval_ball_filter.py` thành công trên video giả bằng CPU. `git diff --check` đạt.

## X.80 · Sửa tám lỗi backend

2026-12-23 · [Hồ sơ](../tasks/X.80.md) · BUG-0106 đến BUG-0113. Sửa tính điểm, thống kê, quyền, phiên, quota, upload và cấu hình TrackNet. `python -m pytest -q app/tests app/rallyanalysis/tests` đạt 482 ca, còn 4 lỗi có sẵn.

## X.77 · Tách frontend thành repository Git riêng

2026-12-17 · [Hồ sơ X.77](../tasks/X.77.md). Tách lịch sử `frontend/` sang [doadoantotngh2](https://github.com/totuan1225/doadoantotngh2). PickleIQ dùng submodule tại cùng đường dẫn. Thay đổi giao diện Studio đã được đẩy riêng lên `main` tại `474b3ff`.

## X.75 · Rút gọn khu vực điểm số trong Studio

2026-12-16 · [Hồ sơ X.75](../tasks/X.75.md). Khu vực điểm số chỉ còn bảng số pha thắng Đội A/Đội B và tỷ lệ pha đã xác định; gỡ bộ điều khiển điểm thủ công và giao diện gửi video Gemini khỏi màn hình chính. Bảng tiếp tục thể hiện pha thắng có bằng chứng, không phải tỉ số trận đấu.

## X.75 · Sửa timeout và chẩn đoán lỗi Gemini video dài

2026-12-15 · [Hồ sơ X.75](../tasks/X.75.md), [BUG-0098](BUGS.md#bug-0098). Tăng timeout Gemini có cấu hình lên 15 phút, phân loại mã HTTP qua `APIError.code`, log status đã lọc và cập nhật tiến độ qua upload/xử lý/generation. Python compile, kiểm tra phân loại giả lập và frontend build PASS; không gửi lại video.

## X.75 · Sửa lỗi kiểm tra Gemini SDK trước khi chạy phân tích

2026-12-15 · [Hồ sơ X.75](../tasks/X.75.md), [BUG-0097](BUGS.md#bug-0097). Kiểm tra `google.genai` trong endpoint trước khi tạo job/ghi hạn mức; thêm preflight `.venv` khi chạy `npm run dev`; hiển thị hướng dẫn cho lỗi `sdk_missing`. `py_compile`, SDK import và frontend build PASS. Chưa gọi Gemini hoặc gửi video.

## X.74 — Viết lại luồng hoạt động

2026-12-14 · [Hồ sơ X.74](../tasks/X.74.md). Viết lại mục 1.1 của tài liệu luồng workspace bằng sơ đồ text và bảng bốn bước, thêm nhánh lỗi/xem lại và đường đi dữ liệu người/vị trí/bóng. Đồng bộ mục 1.7 với hợp đồng chất lượng thống kê hiện hành. Kiểm tra code fences, 27 liên kết và diff: PASS. Chỉ thay đổi tài liệu.

Mỗi mục có ngày, ID task, thay đổi, kết quả kiểm tra và liên kết hồ sơ. Thêm mục mới nhất ở đầu. Ghi ID các bug đã sửa nếu có.

## X.72 — Chặn thống kê thiếu bằng chứng và đồng nhất API/UI/export

2026-12-10 · [X.72](../tasks/X.72.md) · BUG-0091–0095 VERIFIED→CLOSED (hành vi công bố sai) · [DEC-0033](DECISIONS.md#dec-0033), [hợp đồng quality](../METRIC_QUALITY.md).

Public summary dùng canonical ball bounds/full review context và image terminal có measured centres; bỏ last-position winner. Clip8chỉ2/24pha có bằngchứng,22unknown; score là rallytally trongtậpđó. Khôngphát131/190/56nhưgiátrịđãxácminh: tổngcúnullkhi chưa có nguồn contact đầy đủ, quãngđườngqua paint/posecoveragegate, gaugeproxybỏ. Processingxongkhácmetricverified; adapterlegacy khônghồi sốcũ. Export2.1null/zero/quality, tách unverifiedcontactCandidates, bỏfallback55/50/confidence.8. Selected/processedcounttáchriêng, giữđủ31selectedkhi chỉ22ready.

206pytest liênquan+6Node+build+10nhómChrome vàHTTPcuốixácnhậnPASS;9clipfingerprints/refine/bounds/raw/pose/identitygiữnguyên. Khôngmigration/LLM/Pass2rerun/commit. **Chưahoànthànhđếm tổngcú/đoquãngđườngthực/groundtruthmọiwinner**; kếtquảvẫnneeds_review vàcalibrationBUG-0089OPEN. Taskhoànthànhguard, khôngtuyênbốthốngkêclipđãchuẩn.

## X.71 — Audit độ tin cậy bảng kết quả trận

2026-12-10 · [X.71](../tasks/X.71.md) · Audit chỉ đọc, không sửa runtime/data. Xác nhận các số screenshot videopick8 khớp công thức nhưng chưa phải ground truth:131từ crossing/hit (có predicted),190m phụ thuộc calibration,12–12 là inferred rally tally,56/100 là trung bình proxy53/59. BUG-0091/0092/0093OPEN chờ triển khai. Per-rally audit và sensitivity raw-observed, fingerprint/refineSHA trước/sau không đổi; chưa đếm tay toàn video, không công bố sai số định lượng.

## X.70 — Sửa prep giả, đuôi mắc lưới và hai lượt bị gộp

2026-12-10 · [X.70](../tasks/X.70.md) · BUG-0085/0086/0087/0088 VERIFIED→CLOSED · [DEC-0032](DECISIONS.md#dec-0032).

Serve compensation dùng context1s ngay trước contact; phase_hint từ ảnh nhận cầm bóng để chặn merge/contact và post-roll vào nghỉ. Tape/mesh đo từ ảnh xác nhận cú near-side không qua lưới rồi rơi về sàn, có veto opponent/return; version2 consumer bounds đồng bộ API/readiness/heatmap và bỏ duplicate prep mượn cùng serve. Legacy/manual/review authority giữ nguyên, không hardcode video/timestamps.

videopick8 đã publish24pha: bỏ prep đầu, pha5cũ8,9→4,4s, tách pha12 thành hai lượt, loại duplicate cuối và phục hồi một lượt serve bị bỏ.66semantic hints không đổi raw ball/visual/world/pose/identity; rebuild646contacts (giữ600ID) và8tip local, không LLM.8clip khác giữ fingerprint/API/readiness. Có snapshot/guarded publish/rollback, không commit.

199tests liên quan +6Node fixtures +29nhóm Chrome PASS; regenerate cuối bằng artifact đã publish. Bộ mở rộng538pass/3fail có sẵn ở fixture coaching/auth (BUG-0027/0090), không ghi toàn suite xanh. Calibration lệch BUG-0089 giữ OPEN ngoài phạm vi; cue chỉ quyết định khi có bằng chứng ảnh đủ, không bảo đảm mọi video tương lai100%.

## X.69 — Phục hồi đường bóng và sửa cutoff trên24pha

2026-12-09 · [X.69](../tasks/X.69.md) · BUG-0081/0082/0083/0084 VERIFIED→CLOSED.

- Sửa cold search bóng bay cao/trắng ở sân xa, full/far corroborated image seed, duplicate/blur recovery; chặn texture, người ngoài roster, foreground lớn và paddle/wrist glint. Bóng chỉ xuất từ ảnh xác nhận, không dùng điểm fit/model để lấp mất dài.
- Ball-end theo observed-flight/terminal thay last-in-world; pha5 hết tắt sớm1:30,567, giữ bóng đến1:33,333; giữ out-bounce pha13 và các sửa pha8/20 trước đó. Snapshot/atomic publish175điểm vào videopick7; giữ24pha/P1–P4/raw/354contacts/8tips và7clip khác.
- 182 pytest, 6 Node fixtures và 38 nhóm kiểm tra browser PASS: replay 7.093 frame/24 pha, tua/bật tắt/4 tốc độ/toàn màn hình/phần cuối pha20. Visible4656→5035; vẫn có khoảng không đủ quan sát, không cam kết tracking100%. SourceGT/metrics/rollback và giới hạn chi tiết trong hồ sơ.

## X.68 — Báo cáo mất đường bóng của 24 pha, chưa sửa

2026-12-09 · [X.68](../tasks/X.68.md) DONE cho audit theo yêu cầu người dùng · BUG-0081/0082 OPEN, chưa sửa.

- Replay renderer thật trên7.093frame/24pha với12.326entries nạpđủ;đốichiếu144ảnhnguồn/12overview vàcácchuỗi chi tiết. Báocáođủ24pha,táchmấtdetection/uncertainguard/cutoff/đoạnchuẩnbịvànhặtbóng;khôngđánhđồngcoveragevệtvớiaccuracy.
- Xácnhậnca6/7mỗi44framethiếurawball,20vẫn24framethiếubóngvà23điểmyếu/rờirạc;pha5ballcut2717sớmtrongkhicònđánhđếnkhoảng2790/out2800. Pha18/21cầnchốtcúcuốitrướcsửa,pha13khôngkéoquabounceoutchỉđểtăngvệt. Đềnghịsửacutoffcóchứngcứ,phụchồiảnh/GTvàđánhgiáguard.
- ToànbộtruyvấnSQLite`mode=ro/query_only`;khôngjob/LLM/model/build/publishhoặcsửaruntime/kếtquả. Kiểmtracuối8videofingerprints/232hashmãvàrefine/statnguồnkhớpbaseline. Evidenceignored`data/debug/x68/`. Chỉđổi hồsơaudit/status/bug/changelog.

## X.67 — Bỏ nút Phân tích mới và chọn video trùng trên topbar

2026-12-09 · [X.67](../tasks/X.67.md) DONE.

- Xóa `<select aria-label="Chọn clip hiện tại">` và nút `Phân tích mới` khỏi `.studio-topbar-right` trong [StudioApp.jsx](../../frontend/src/studio/StudioApp.jsx); giữ `LIVE LOCAL`, cụm tài khoản và các điều khiển ở subheader [VideoAnalysisWorkspace.jsx](../../frontend/src/studio/VideoAnalysisWorkspace.jsx), `Sidebar.jsx`, `ClipsLibrary.jsx`.
- 6 script Node (`verify-pickleiq-integration.mjs`, `verify-overlay-draw.mjs`, `verify-playback-seek.mjs`, `verify-player-heatmap.mjs`, `verify-rally-feedback.mjs`, `verify-video-frame-clock.mjs`), `npm.cmd run build` (77 modules, `1.20s`), `git diff --check` và HTTP `200` trên Vite `:5173` đều PASS. Không đổi backend/DB hoặc `/testing`; không commit/push.

## X.66 — Sửa cả đầu và cuối pha 20

2026-12-09 · [X.66](../tasks/X.66.md) DONE · BUG-0077–0080 CLOSED · [DEC-0030](DECISIONS.md#dec-0030).

- Pha20 videopick7 dùng11050–11177 (6:08,333–6:12,567): bỏ trảbóng trước giao vàgiữ đến bóngnảy ngoài biên cuối. Khôi phục44frame tracking thiếu bằngGPU;giữ mọi entrycũ/physicalIDs,24pha/23siblings và7clip khác. Helper review ngoàiPass1 chỉchấp nhận khi cócoveragePass2 đủtừngframe;API/readiness/heatmap dùng chungkiểmtra.
- Publish atomic bảnv3 cósnapshot/fingerprint/rollback;khôngpublish2stage thử lỗi. Giữ352contactsiblings,thêm2measuredcandidates khớpsource,report8tips khôngtrongprefix;summary/export20phađủcoverage theo readiness. Khôngthaybaselineglobal hoặc đoánbóngthànhobserved.
- 92pytest (8case mới),5Nodefixtures và15nhómChromePASS. Chọnpha20seek368,353333s;10sourceframes xácnhậnprefixtrống/đuôitracking/landing11177 vàtắt11178. Video cònPha20tại372,211s,trướckhiskipPha21tại381,898s. Đãreviewảnhlive vàfingerprintsaupublish. pyflakeschưa cài;khôngđổifrontend/build,gọiLLM hoặccommit/push. Evidence ignored `data/debug/x66/`.

## X.65 — Loại đoạn chờ bị nhận thành pha 8

2026-12-09 · [X.65](../tasks/X.65.md) DONE · BUG-0076 CLOSED.

- Loại4424–4519 (2:27,47–2:30,63) của videopick7 sau đối chiếu nguồn xác nhận người chơi chỉ đi về vị trí/chờ. Danh sách25→24pha;pha9 cũ thành8 mới4688–5104 (2:36–2:50). Reviewed exclusion riêng clip, giữ toàn bộ24khoảng/IDs còn lại vàcác correction trước.
- Loại13contact candidates nhận nhầm;giữ352contact rows/IDs còn lại,tạo lại8tips/stats khôngchứa đoạnloại. Heatmap đoạnloại rỗng;summary/export20→19pha đủcoverage theo readiness. Snapshot/staging/atomicpublish/fingerprint/rollback;rawball/visual/pose/physicalIDs/profile/refine/source và7clip khác bấtbiến.
- 54pytest/5Nodefixtures/8nhómChrome PASS. Chọnpha8 mới seek156,286666s;fullvideo4frame4424/4475/4503/4519 trốngtracking,auto-skip cuối7→8mới156,522261s. Đã xemảnh live;khôngCV/LLM hoặcđổiruntime/frontend,khôngbuild/restart. Evidence ignored `data/debug/x65/`.

## X.64 — Giữ đuôi pha 6 đến lần nảy cuối

2026-12-08 · [X.64](../tasks/X.64.md) DONE · BUG-0074/0075 CLOSED.

- Sửa kết quả pha 6 từ 3042–3448 thành 3042–3474 (1:41,4–1:55,8), đồng bộ cutoff bóng/người và các thống kê. Giữ lần nảy cuối trước khi chuyển sang pha 7; không kéo vào đoạn chờ. Dùng metadata review có context trong cửa sổ đã xử lý, không đổi heuristic toàn cục.
- Publish atomic có snapshot/fingerprint/rollback. Giữ 25 pha, 24 khoảng khác, toàn bộ 365 contact rows/IDs, 8 nhận xét, rawball/visual/pose/physical IDs, file nguồn/refine và 7 clip khác. Bản stage đầu có contact drift đã bị loại trước publish; bản v2 giữ nguyên sự kiện cũ, không thêm stroke trùng ở đuôi.
- 68pytest/5Nodefixtures/clipdraw-audit và 11 nhóm Chrome PASS. Playback qua mốc cắt cũ, thấy bóng tại3474, canvas trống từ3475; auto-skip sau115,8 đến pha7. Đã xem ảnh live và kiểm tra fingerprint sau cùng; evidence ignored `data/debug/x64/`. Không chạy CV/LLM, build hoặc restart.

## X.63 — Kiểm tra việc pha6 kết thúc phân tích sớm, giữ nguyên sản phẩm

2026-12-08 · [X.63](../tasks/X.63.md) DONE cho audit chỉ đọc · BUG-0074 OPEN, chưa sửa theo yêu cầu người dùng.

- Đối chiếu source3270–3780 vàcrop3469–3480 xácnhậnplaybackend3448/1:54,933 thiếuđuôibóng/landing3474/1:55,80 (~0,87s);ballcut3433/1:54,433 ngắnsớmhơn. Khôngkhẳngđịnh cóthêmcúđánhsaumốccắt.
- Purehelper trênentriesSELECT-ro táihiệnrun3042–3448/ball3433 do last_in+tail15frames,khôngcóterminalexplicit;refinedrecordthực3042–4282 vàPass2cònđủframe. Ghi bug/đềxuất sửa sauaudit,khôngchỉnhbounds/runtime/overlay/report hoặcqueue model.
- Fingerprint8video,hash5runtimefiles/refine vàstat sourcevideo trướcsaukhớp;đãxemảnh/diagnostics/diffdocs. Evidence ignored `data/debug/x63/`;khôngbuild/publish/restart.

## X.62 — Bỏ đoạn chuyền bóng bị nhận thành pha16

2026-12-08 · [X.62](../tasks/X.62.md) DONE · BUG-0073 CLOSED.

- Theo xác nhận người dùng và ảnhsource, loại8434–8623 (4:41,13–4:47,43) làchuyềnbóngqua lại bằngmetadatareview hiệncó. Clip26→25pha,17cũ thành16mới; không còntracking/heatmap/contacts/nhậnxétAItrongđoạnloại,auto-skipbỏqua.25range còn lại vàcácsửa pha7/13/24trướcđó giữ nguyên.
- Rebuildlocalreport/stats/export/contact384→365,giữ365contactIDs;report8tips từcácứngviênhợplệ,khôngLLM/CV. Publishatomiccósnapshot/fingerprint/rollback;rawball/visual/pose/IDsv15/profile/reference/sourcevideo và7clipkhác khôngđổi. Khôngsửathuậttoánphânđoạntoàncục.
- 54pytest/5nodefixtures/8nhómChromePASS:25thẻ/adapter/API,16mớiseek291,62s,canvastrống ở8434/8484/8570/8623,auto-skip cuối15đến16mới. Đãxemảnh8484 khôngtracking; evidenceignored `data/debug/x62/`.

## X.61 — Giữ đường bóng qua phần đang đánh của pha7, tắt đúng cuối điểm

2026-12-08 · [X.61](../tasks/X.61.md) DONE · BUG-0071/0072 CLOSED cho ca pha7 · [DEC-0029](DECISIONS.md#dec-0029).

- Sửa display-terminal không được bỏ bằng chứng hit/qua lưới yếu rồi kết luận điểm đã chết. Quan sát mạnh mới tạo cutoff, full track có thể phủ quyết; fitted/weak không tạo phép đo mới. Pha7 trước bị tắt3974/2:12,467 khi vẫn đang đánh, nay giữ đến cuối cóảnh4158/2:18,6.
- Review pha7 từ3724–4282 thành3834–4158 (2:07,8–2:18,6), bỏ chờ trước giao/đuôi sauđiểm; publishatomic/snapshot/fingerprint/rollback. Giữ26pha/8tips/25range khác,rawball/ball_visual/pose/IDsv15 và7DBclip khác. Contacts400→384,384ID giữ lại. Sharedruntime có4clip hồi quy giữcut muộn hơn0,1–2,5s khiảnh cònđánh; không đổi dữliệu của các clip đó.
- Cùng325frame:head70→148,trailframes115→246 từ điểmđãlưu; không nới gap/đoán điểm hoặc chạyCV/LLM.91pytest/6fixtures/build/compile vàChrome8sourceframe/4rates/toggle/fullscreen/autoskip/testingPASS; đãxemảnh head3977 vàcanvastrống4159. Khoảngdetectorgap/lob4017–4073 còn giữ ngắt,khôngclaimrecallmodelđãhoànthiện. Evidence ignoreddata/debug/x61/.

## X.60 — Kết thúc pha13 trước đoạn đi nghỉ

2026-12-08 · [X.60](../tasks/X.60.md) DONE · BUG-0070 CLOSED.

- Review video nguồn xác nhận pha13 kết thúc tại frame6584/3:39,467. Thu ngắn6437–6891 thành6437–6584 (4,9s), đồng bộ playback/ball/player bounds và loại hơn10giây đi nghỉ khỏi heatmap/contacts/report/export. Dùng metadata review hiện có, không thay heuristic toàn cục hoặc raw events.
- Publish atomic có snapshot/fingerprint/rollback guard; giữ26pha,8tips,25range khác,rawball/pose/physicalIDsv15/reference/sourcevideo và7clip khác. Contacts dựng lại trong cùng pha,420→400;399ID giữ lại. Không CV/LLM hoặc thay runtime/frontend.
- 87pytest/6nodefixtures/9nhómChrome PASS: giữ cú cuối và4ID tại6572/6584, không overlay ở6585/6630/6817, auto-skip ngay cuối pha→Pha14. Đã xem ảnh live và đối chiếu fingerprint sau publish; evidence ignored `data/debug/x60/`. Phạm vi sửa riêng pha13 đã audit.

## X.59 — Chọn pha và nhận xét theo P1–P4 trong một khung

2026-12-08 · [X.59](../tasks/X.59.md) DONE · BUG-0069 CLOSED · [DEC-0028](DECISIONS.md#dec-0028).

- Bỏ scrubber phân đoạn riêng ở workspace thường; gom thời gian/pha đang phát vào selector dưới video. Thẻ pha có số nhận xét thật, mở danh sách timestamp/người chơi/nội dung và nút tua. Nhãn ưu tiên physical P1–P4, giữ nhận xét ngoài pha và trạng thái chưa rõ người. Cột phải giữ AI settings/ghi chú, bỏ feed trùng; ẩn scrollbar ngang, giữ arrows/Tất cả pha.
- Sửa lựa chọn nhận xét cũ tự mở lại khi đổi clip; giữ initialTipId và helper tua có một giây dẫn vào. Fullscreen giữ native seek/rally tray, /testing không đổi. Không sửa backend hoặc dữ liệu phân tích.
- `npm.cmd run build`,6 fixture scripts,16nhómChrome và initialTip workspace PASS:26pha/8tips,8feedbackseeks,keyboard,6layouts1280/1440/1920,fullscreen,clip reset,unknown/team/unmatched/empty. `/testing` smoke PASS; fingerprint cả8video khớp trước task. Ảnh/evidence ignored `data/debug/x59/`; không gọi LLM hoặc lưu notes trong review.

## X.58 — Tách pha24 và bỏ đường bóng từ đoạn trả bóng đầu pha

2026-12-07 · [X.58](../tasks/X.58.md) DONE · BUG-0067/0068 CLOSED.

- Review theo ảnh nguồn tách11848–12774 thành11940–12090 và12315–12588 (6:38–6:43;6:50,5–6:59,6). Loại prefix trả bóng, khoảng nhặt/trả giữa hai lượt và đuôi đã hết điểm; không cho nét bóng nối từ các khoảng này vào pha mới. Clip có26pha, các pha sau tăng số1.
- Publish atomic cósnapshot/fingerprint; overlay/rawball/ball_visual/physicalIDsv15 và24rangeskhác/correctionPHA2/3/9clip khác giữ nguyên.420contacts/417IDgiữlại,8tips/localreport/summary/export/heatmap cập nhật. KhôngCV/LLM hoặc đổi code runtime.
- 73pytest,5fixtures,6cliprenderer và14nhómChrome live PASS;clickPHA24/25,auto-skip,sourceFrame/head cóảnhđo vàẩnreturn/gap/footglitch đãkiểm tra. Evidence ignored data/debug/x58/. Điểm bóng chưa đủbằngchứng vẫnẩn;khôngclaim sửa detector tựđộng cho mọi pha.

## X.57 — Giữ đúng cá nhân P3/P4 sau đổi sân

2026-12-07 · [X.57](../tasks/X.57.md) DONE · BUG-0065/0066 CLOSED.

- ThêmfullshirtHS/footwear đểgiữP4áo sọcđỏ/giàyđen vàP3viềnvai/giàysáng khi đổi sân;giữlegacyorientation,observe roster trướcmembership vàcache1lần/sourceframe. Probe giữpose neutral;frame mơhồ khôngbịépgánID.
- Repairv15 khôi phụcpose bịbỏ từsnapshot cùngmedia/calibration/ball/frame,khôngCVinference/LLM;publishscoped cósnapshot/fingerprint.12.282frame,0IDtrùng,454contacts/354IDgiữlại,8tips/heatmap/export cậpnhật.25ranges/correctionPHA2/3,rawball/video/referenceauthority/9clip khác nguyêntrạng.
- 76core+115hồi quy PASS;90bodyảnhmanualreview:86IDđúng/4unknown/0hoánđổi trênstaged/live,Chrome6frame trước/sauđổi sân PASS. Đãxemảnhngười thật1605/7922,diffcheck/reviewđạt;backend đãnạpcode mới. Evidence ignored data/debug/x57/. Khôngcoikếtquả này làGTidentity mọi frame/video.

## X.56 — Giữ P1/P2 khi đổi sân ở videopick7

2026-12-07 · [X.56](../tasks/X.56.md) DONE · BUG-0063/0064 CLOSED.

- Tracker dùng reference bất biến,phiếu đồngthuận vàbằngchứng theo thời gian để nhậnđổi sân khi ba áo tươngtự làm loãng margin;không đảo ngược do một đoạn pose/màu nhiễu. Frame mơhồ abstain. Không đổi vòngchân/nhãnnhỏP1–P4.
- Đã sửa clip hiện tại bằngrepair v14 cósnapshot/fingerprint/publishatomic:12.282frame,0IDtrùng,417contacts/8tips/heatmap theoID mới;203contactID không đổi giữlại.25ranges vàcorrectionPHA2/3,rawball/video/referenceauthority/9clip khác nguyêntrạng. Backend đãnạpcode mới.
- 46tracker/repair,108hồi quy cuối,27contacts/profile và5frontendfixtures PASS;Chrome/API live1605/7922/11903/12000 xácnhậnP1 áođỏ/P2 đúng đội trước/sauđổi sân. Diffcheck/review đạt,bằngchứngignored data/debug/x56/. Chỉ nghiệmthu cađổi sân này,khôngđóng các vấnđề identity lịch sử khác.

## X.55 — Rút gọn nhãn dưới chân thành P1–P4

2026-12-07 · [X.55](../tasks/X.55.md) DONE.

- Đổi Player1–4 thành P1–P4 trong foot-ring consumer,giữ font nhỏ0,72,vòng/anchor/ID. Cập nhật fixtureexpected vàhướng dẫn frontend.
- Fixture overlay/build/Chrome frame2144 PASS:4nhãn đúng,font20/22/18/18px/default nội bộ33px không đổi. Diffcheck/review đạt,evidence ignored data/debug/x55/. Không đổi data hoặcphát hiện bug mới.

## X.54 — Thu nhỏ chữ Player dưới chân

- Theo yêu cầu giảm tiếp: badgeScale0,85→0,72,nhỏ thêm khoảng15% so lần trước (tổng28% so bản gốc). Fixture overlay/build vàChrome frame2144 PASS:font20/22/18/18px,default nội bộ33px;vòng giữ nguyên. Evidence ignored data/debug/x54-smaller/.

2026-12-07 · [X.54](../tasks/X.54.md) DONE.

- Giảm15% font vàpadding capsule riêng nhãn Player dưới chân trong overlayDraw. Vòng tròn/anchor/ID vàbadge mặc định nội bộ giữ nguyên.
- Fixture overlay vànpm.cmd run build PASS;Chrome frame2144 xác nhận font24/26/21/21px,ảnh thựcnhỏ/gọn/dễđọc,default nội bộ33px;diffcheck/review đạt. Evidence ignored data/debug/x54/. Không đổi backend/data hoặc phát hiện bug mới.

## X.53 — Tách hai lượt giao trong PHA3 videopick7

2026-12-07 · [X.53](../tasks/X.53.md) DONE · BUG-0062 CLOSED.

- Áp dụng review có nguồn để tách đoạn51,43–79,8s thành PHA3 mới51,43–59,2s vàPHA4 mới66–76,5s,loại nghỉ/nhặt-trả giữa hai lượt vàđuôi nghỉ.24→25playback segments;giữ correctionPHA2 và23range khác,không đổi thuật toán tự động/renderer/media/overlay/reference.
- Contacts/coaching template local/summary/export/heatmap dùng cùng range mới;publish metadata+derived qua transaction fingerprint cósnapshot rollback.9clip khác nguyên trạng.57pytest/5nodefixtures/9nhómChrome live PASS,click/tua/auto-skip/ngoài pha/API/adapter/heatmap vàPHA2 được xác minh. Evidence ignored data/debug/x53/;diffcheck/review đạt.

## X.52 — Vòng tròn dưới chân và nhãn Player 1–4

2026-12-07 · [X.52](../tasks/X.52.md) DONE.

- Thay box/skeleton và badge trên đầu trong consumer VideoPreview bằng ellipse cyan dưới chân và capsule Player N bên dưới, theo ảnh được người dùng duyệt. Hai ankle đủ tin cậy làm anchor, thiếu pose/estimated dùng đáy box; unknown không tự gán nhãn. Giữ giới hạn frame, provenance và ID sẵn có. Default drawPlayers của VideoPlayer nội bộ vẫn box/skeleton; không đổi backend/data/model/metrics.
- 4nodefixtures overlay/integration/clock/seek vànpm.cmd run build PASS. Chrome11nhóm đạt: frame1595/1605/1062, đủ4nhãn khi data có đủ4ID, toggle,fullscreen,800px,playing,2chế độ/ngoài pha,default renderer vàguard/testing. Review diff riêng/bounds/data immutability vàdiffcheck đạt; evidence ignored data/debug/x52/. Không phát hiện bug mới.

## X.51 — Loại đoạn trả bóng trước giao khỏi pha2 videopick7

2026-12-07 · [X.51](../tasks/X.51.md) DONE cho ca báo · BUG-0061 CLOSED.

- Đối chiếu video gốc vàảnh người dùng, sửa đầu pha2 từ30,47s về35s bằng analysis_review scoped, giữ thả bóng/giao thật khoảng35,4s. Cuối pha/cutoffs và23range khác giữ nguyên. Không dịch đồng hồ nguồn; thuật toán tự động phân biệt serve/return cho mọi video chưa được tuyên bố hoàn tất.
- reviewed_spans xuất cả phần đầu/đuôi/khoảng tách bị review loại vào excluded_rallies để ẩn feedback cache sai; atomic validation, ID và manual authority giữ nguyên. Dựng lại contacts/coaching template local/summary/export;publish cùng metadata trong transaction có fingerprint/snapshot.9clip khác,video/overlay/reference vàrefine JSON nguyên trạng.
- 103pytest thuộcreview/waiting/heatmap/publish/contact/readiness/bounds/summary PASS,15reviewtest chạy lại với frame1050 PASS;5nodefixtures PASS;11nhómChrome live PASS (tile0:35–0:42/seek35,02s,skip30→35s,2chế độ,heatmap/API/adapter vàguard/testing).diffcheck/UTF8/review đạt. Evidence/rollback ignored tại data/debug/x51/.

## X.50 — Tác dụng chức năng và nơi dữ liệu được chuyển tiếp

2026-12-04 · [X.50](../tasks/X.50.md) DONE.

- Thêm mục1.10 vào workspace docs/LUONG_HOAT_DONG_VA_DU_LIEU_PHAN_TICH_PICKLEIQ.md:12chức năng/tác dụng/đầu ra/nơi nhận, sơ đồ nhánh Pass2 và bảng nguồn dữ liệu giao diện. Phân biệt luồng dữ liệu với số model/màn hình/thứ tự thực thi phần cứng.
- JSON/link/anchor/fence/diff PASS; phần API và các mục sau giữ nguyên. Chỉ docs/tracking, không thay runtime hoặc chạy lại video. Snapshot/diff ignored data/debug/x50/.

## X.49 — Cập nhật tài liệu luồng và dữ liệu đầu ra

2026-12-04 · [X.49](../tasks/X.49.md) DONE · BUG-0060 CLOSED.

- Cập nhật workspace docs/LUONG_HOAT_DONG_VA_DU_LIEU_PHAN_TICH_PICKLEIQ.md: luồng4bước và chi tiết xử lý nền, autoidentity/Pass1/Pass2/refine/readiness/contacts/stats/LLM/heatmap/playback. Sửa tên endpoint/field, contact pose-only và giới hạn các chỉ số; bỏ cam kết tốc độ/độ chính xác chưa có benchmark.
- 5JSON/24links/5anchors và review nguồn mã PASS; snapshot/diff file ngoài Gitroot tại data/debug/x49/. Chỉ thay docs/tracking, không chạy lại phân tích hoặc thay runtime.

## X.48 — Heatmap bám ngay dưới thanh chọn pha

2026-12-04 · [X.48](../tasks/X.48.md) DONE · BUG-0059 CLOSED.

- Gom toàn workspace vào hai stack độc lập: video/selector/heatmap/cự ly bên trái, kết quả/nhận xét/vùng+AI bên phải. Bỏ grid analytics riêng khiến heatmap phải chờ cột nhận xét cao hơn. Giữ cùng trục/gutter và mọi chức năng.
- Build/seek/heatmap fixtures/diff PASS;9nhóm Chrome ở800/1280/1440/1920 xác nhận gap16px ổn định khi cột phải cao hoặc mở selector, không overflow; seek/.5x/KPI/video/fullscreen đạt. Evidence data/debug/x48/.

## X.47 — Đưa tổng kết AI vào khoảng trống dưới vùng đánh bóng

2026-12-04 · [X.47](../tasks/X.47.md) DONE · BUG-0058 CLOSED.

- Tổng kết4VĐV nằm ngay dưới tổng điểm chạm trong card vùng đánh bóng, giữ lưới2×2 và nội dung cũ; bỏ card riêng phía dưới. Hai cột xếp tự nhiên, cự ly ngay dưới heatmap, không ép chiều cao tạo khoảng trống.
- Build/fixture heatmap/diff và8nhóm Chrome PASS ở800/1280/1440/1920: nội dung/thứ tự/gap16px, cùng trục/no-overflow, seek/KPI/heatmap đạt. Không sửa dữ liệu hoặc tạo lại AI. Evidence data/debug/x47/.

## X.46 — Căn thẳng các hàng phân tích và nội dung thẻ

2026-12-04 · [X.46](../tasks/X.46.md) DONE · BUG-0056/0057 CLOSED.

- Video/kết quả, heatmap/vùng đánh bóng và sân/đánh giá dùng cùng trục cột/gutter16px. Hai cột cân bằng, trái vẫn cap960px; feedback2×2 và nội dung bám đầu thẻ. HUD cột hẹp xuống dưới hàng nút overlay, không chồng/ẩn chức năng.
- Build/heatmap/seek fixtures/diff PASS;14nhóm Chrome ở800/1280/1440/1920/2560 xác minh trục/mép/gap, không overflow/HUD chồng và giữ KPI/heatmap/seek/fullscreen. Evidence data/debug/x46/.

## X.45 — Gom thống kê vào kết quả, thu gọn video thường

2026-12-04 · [X.45](../tasks/X.45.md) DONE · BUG-0055 CLOSED · [DEC-0025](DECISIONS.md#dec-0025).

- Chuyển nguyên4KPI vào card Kết quả trận đấu, lưới2×2 gọn. Video thường tối đa960px/khoảng62% vùng nội dung; controls xuống hàng khi hẹp, giữ tỷ lệ hình và fullscreen nguyên vẹn. Không đổi dữ liệu hoặc các chức năng khác.
- Build/seek/frame-clock/heatmap fixtures/diff PASS;11nhóm Chrome gồm5viewport800–2560, số liệu/nội dung, seek/play/rate/mute/fullscreen/overlay đạt. Video hình1920px giảm1217→958px chiều rộng. Evidence data/debug/x45/.

## X.44 — Màu heatmap xanh–vàng–đỏ theo ảnh mẫu

2026-12-04 · [X.44](../tasks/X.44.md) DONE.

- Palette xanh lam/cyan/xanh lá/vàng/đỏ; nội suy mật độ trước tô màu, zero trong suốt, vùng loang mềm và tâm nóng rõ. Legend dùng cùng palette. Ảnh memoized, tooltip/raw/coverage và thang chung không đổi.
- Fixture heatmap/build/diff và7nhóm Chrome PASS: P1/P4, match/rally, ẩn/hiện, ô bàn phím,800px và trạng thái video. Không sửa backend/dữ liệu nguồn. Evidence data/debug/x44/.

## X.43 — Heatmap vị trí VĐV thay biểu đồ thời lượng pha

2026-12-04 · [X.43](../tasks/X.43.md) DONE · BUG-0054 CLOSED · [DEC-0024](DECISIONS.md#dec-0024) · [Hợp đồng heatmap](../PLAYER_HEATMAP.md).

- Heatmap dùng vị trí sân đã đo của P1–P4 (đơn:P1/P2); chọn Toàn trận/Pha đang xem, ẩn/hiện, xem giây từng ô bằng chuột/phím. Thời gian theo vùng/ngoài biên và coverage rõ mẫu số, thang màu chung/làm mượt chỉ hiển thị. Giữ3KPI và mọi chức năng video/AI/vùng cú đánh.
- Endpoint chỉ đọc có ownership/range validation, grid0,5m và buffer2m, không fill gap/dùng khung dự đoán. Snapshot/fingerprint+cache8kết quả, abort/generation bảo vệ phản hồi muộn; không reprocess/model/migration hoặc sửa dữ liệu nguồn. Ranh giới bóng sống vẫn là ước lượng hiện có.
- 62pytest,5Nodefixtures,build/diff PASS;23nhóm Chrome ở800/1280/1440/1920 đạt, gồm error/retry/no-data/late response/đổi clip/đơn/playback/fullscreen. Audit3frame của3pha kiểm tra chiều sân và mapping; không phải benchmark GT toàn tracking. Live200/ready, fingerprint nguồn giữ nguyên. Evidence data/debug/x43/.

## X.42 — Mở rộng trang phân tích theo màn hình

2026-12-03 · [X.42](../tasks/X.42.md) DONE · BUG-0052/0053 CLOSED · [DEC-0023](DECISIONS.md#dec-0023).

- Bỏ giới hạn root riêng khi consumer hiện; workspace video dùng toàn vùng còn lại bên phải menu, lề20px, video linh hoạt và thống kê300–360px. Dưới1280 xếp dọc. Giữ mọi điều khiển, selector/AI/xuấtJSON/biểu đồ và tỉ lệ video/overlay.
- Build/4Nodefixtures/diff PASS; Chrome800/1280/1440/1920/2560 không overflow, canvas khớp và controls giữ nguyên. Chọn pha/tua/rate/mute/fullscreen và navigation/root testing guard đã xác minh; ảnh/log tại data/debug/x42/.

## X.41 — Thu gọn danh sách pha dưới video

2026-12-03 · [X.41](../tasks/X.41.md) DONE · BUG-0051 CLOSED.

- Mặc định một hàng pha cuộn ngang, có nút trước/sau và Tất cả pha/Thu gọn. Bảng đầy đủ cuộn riêng trong chiều cao giới hạn; active tự vào vùng nhìn, đổi clip reset gọn.
- Dùng lại RallyPicker/callback tua, giữ trạng thái video và fullscreen. Build/seek fixture/diff check PASS; 10 nhóm Chrome PASS ở 800/1440, bao gồm bàn phím, pha cuối, fullscreen, rate/mute và đổi clip.

## X.40 — Thanh tua và bộ chọn pha trong toàn màn hình

2026-12-03 · [X.40](../tasks/X.40.md) DONE · BUG-0047–0050 CLOSED · [DEC-0022](DECISIONS.md#dec-0022).

- Fullscreen có seek bar và transport ở đáy, nút mở/đóng bảng pha cuộn ngang. Cùng video và state với chế độ thường; không restart khi mở panel, chọn pha giữ fullscreen và play/rate/mute.
- Kéo tua pause/preview/commit/resume, tôn trọng chế độ chỉ pha; hủy cảm ứng hoặc thoát giữa drag khôi phục an toàn. Controls tự ẩn sau 3 s, giữ hiện khi tương tác/dừng/mở bảng; hỗ trợ keyboard và Escape.
- Node playback-seek/integration/overlay/frame-clock, build 72 modules PASS. Chrome 21 nhóm core/bổ sung, màn hình 800/1440, mouse/touch/cancel/đổi clip/default preview đạt; đã xem ảnh. Không đổi dữ liệu, model hoặc ranh giới pha; server đang phục vụ giao diện mới.

## X.39 — Bắt lại bóng từ ảnh khi thiếu seed và phục hồi vệt sân xa

2026-12-03 · [X.39](../tasks/X.39.md) · BUG-0046 VERIFIED ca audit/live · [DEC-0021](DECISIONS.md#dec-0021).

- Thêm image search v3 với ba điểm chuyển động trong sân, theo tiếp bằng component ảnh; history độc lập giữ nguyên mọi observed cũ. Loại cold ngoài sân, chuyển động gắn cổ tay và glint trắng sát vợt/tay. Full-frame/ROI TrackNetV2 chỉ làm gợi ý tìm ảnh, không đổi mô hình hoặc analytics.
- Publish scoped 199 điểm mới (100 frame thiếu raw/fit); pha 2/5/10 thêm 8/15/8 điểm. Giữ raw/world/event/player/contact/report, 25 ranh giới và tám clip khác. Vệt vàng nét liền/cutoff không đổi, không cần người dùng chạy lại phân tích.
- 116 pytest, node overlay/integration/clock, build PASS; GPU full/ROI và crop review; Chrome staging 32 seek/6 playback + live 6 seek, 800/1440/fullscreen đạt. Fingerprint/rollback và bằng chứng trong hồ sơ; benchmark chính xác toàn clip còn IN_REVIEW, không cam kết hết mọi khoảng mất ảnh.

## X.39 — Nét bóng liền vàng hổ phách và dừng vệt đuôi chết/lăn

2026-12-03 · [X.39](../tasks/X.39.md) · BUG-0045 CLOSED · [DEC-0020](DECISIONS.md#dec-0020).

- Refined API thêm trajectory_end_frame chỉ dành cho vệt bay; chặn terminal quan sát/đuôi landing chậm thẳng đủ mẫu, giữ mọi ranh giới phát, khung người và dữ liệu phân tích. Clip hiện tại dừng vệt sớm hơn ở đuôi pha 5/22/24, pha 5/10 vẫn 8,4/3,7 s; không migration hoặc chạy lại model.
- Ribbon nét liền vàng hổ phách viền tối, head viền trắng; uncertainty giảm opacity, vẫn chặn gap dài/khác segment và không thêm tọa độ giả.
- 65 pytest, node overlay/integration/frame-clock, Vite build PASS; Chrome server chính hai chế độ, 18 seek/6 playback, ảnh 800/1440/fullscreen đạt. Giữ X.39 IN_REVIEW cho benchmark chính xác toàn clip và các ca detector thiếu chứng cứ.

## X.25 / X.39 — Giữ đuôi pha 5/10 và phục hồi đường bóng từ ảnh

2026-12-03 · [X.25](../tasks/X.25.md) / [X.39](../tasks/X.39.md) · [DEC-0019](DECISIONS.md#dec-0019) · BUG-0043 CLOSED, BUG-0044 VERIFIED cho ca audit; parent tasks giữ review các ca rộng/historical.

- Pha 5 vdpick6: 1:38–1:46 (8,4 s), pha 10: 3:26–3:30 (3,7 s). Sửa double-bounce giả, audit lần đánh cuối và review context trong vùng đã xử lý; 23 pha khác và các correction cũ giữ nguyên.
- Recovery ba ảnh thêm 196 vị trí ở frame trước thiếu raw/fit. Image track có segment, không nối khác track; nét lịch sử mờ dần nhưng không đầu stale. Trên common intervals frame có nét 3.319→4.234; con số này là visibility, không phải accuracy. GPU ROI được thử nhưng không tích hợp.
- Publish scoped/rollback cùng contacts 568→576 (giữ 567 ID cũ), coaching/summary/export; giữ raw ball/world/event kind, P1–P4/profile và tám clip khác. Loại backend cũ cùng cổng rồi kiểm tra live ba lần.
- 90 pytest, node overlay/integration/frame-clock, build/compile/diff PASS. Chrome hai chế độ phát qua hai mốc cũ vẫn ở đúng pha, P1 còn khung cuối pha 5, frame 6250 có bóng từ ảnh dù raw trống, 1556/3474 không marker sai; 800/1440/fullscreen đạt. Chưa khẳng định mọi gap/sai quỹ đạo đã hết; X.39 còn review benchmark độc lập.

## X.39 — Phát hành bản vẽ đường bóng và đồng bộ frame; tiếp tục review độ chính xác

2026-12-03 · [Hồ sơ X.39](../tasks/X.39.md) · [DEC-0018](DECISIONS.md#dec-0018) · BUG-0042 VERIFIED các ca audit, task IN_REVIEW.

- Vệt cam 0,45 s, đầu nhỏ chỉ ở frame có quan sát, nét đứt cho ước lượng, toggle bóng riêng. Loại interp/zero-confidence/stale marker và các điểm coarse thiếu hỗ trợ chuyển động; compositor mediaTime giữ hình ảnh/overlay đồng bộ.
- Tâm ROI ảnh additive ball_visual cho Pass 2 và vdpick6 hiện tại; manual giữ tọa độ. Publish scoped có snapshot/fingerprint: raw ball/world/evt, P1–P4, 25 pha, contacts/report và 8 clip khác không đổi.
- 69 pytest, node overlay/integration/frame-clock và build/compile/diff PASS. Chrome hai chế độ, tua/toggle, bốn tốc độ qua UI, 800/1440/fullscreen; 114+45 mẫu frame lệch 0, live API đạt.
- Audit 200 crop và overview 25 pha; đo tâm chỉ trên 12 mốc thủ công phóng lớn, chưa đủ benchmark 200 nhãn độc lập. Giữ IN_REVIEW và không khẳng định đường đúng ở mọi frame; mất dấu dài vẫn có thể đứt nét.

## X.25 — Đối chiếu video và sửa ba ranh giới rally (BUG-0041)

2026-12-02 · [Hồ sơ X.25](../tasks/X.25.md) · BUG-0041 CLOSED · [DEC-0017](DECISIONS.md#dec-0017). Parent X.25 vẫn IN_PROGRESS.

- Sửa kết quả vdpick6 đã review: pha 11 cũ thành 3:38–3:46 và 3:53–4:01; nối/trim 15–16 cũ thành 5:02–5:11; loại 17 cũ 5:18–5:30 là serve fault/nhặt trả bóng. 25 tile được đánh số lại, pha 17 mới bắt đầu 5:38. Full video giữ nội dung gốc.
- Helper review chung API/readiness, source ranges phải khớp, không thay nhãn human hoặc mở lại bước vẽ. Staging/publish metadata và contacts/report có fingerprint/rollback; contacts 604→568, 561 ID cũ giữ nguyên, tracking/profile và tám clip khác nguyên trạng.
- 79 pytest, node integration/overlay, compile/diff PASS; Chrome hai chế độ, 8 lượt seek và phát qua các ranh giới đạt, API live 25 pha. Đây là sửa clip cụ thể theo raw video, không tuyên bố thuật toán tự động đã chính xác trên mọi video.

## X.25 — Tách pha 11 bị gộp qua padding (BUG-0040)

2026-12-02 · [Hồ sơ X.25](../tasks/X.25.md) · BUG-0040 CLOSED · [DEC-0016](DECISIONS.md#dec-0016). X.25 vẫn IN_PROGRESS cho các ca lịch sử.

- Chuẩn hóa padding giữa các record có serve mới rõ, dùng chung API/readiness. vdpick6 có 26 tile; pha 11/12 tách 26,9 s và 14,9 s thay cho một đoạn 41,9 s. Không cắt theo mất bóng hoặc đổi tracking P1–P4.
- Contact 606→604, giữ ID sự kiện còn lại, rebuild coaching/summary/export local và publish scoped có rollback. Overlay/profile/labels và 8 clip khác nguyên trạng.
- 64 pytest, node fixtures, compile/diff PASS; browser hai chế độ, bấm/seek/phát chuyển tiếp và API live đạt.

## X.38 — Loại người ngoài trận và ổn định khung P4

2026-12-02 · [Hồ sơ X.38](../tasks/X.38.md) · BUG-0036/0037/0038/0039 CLOSED · [DEC-0015](DECISIONS.md#dec-0015).

- Ghép đội một-một có margin, admission theo roster gần đây, measured continuity qua ID tạm, fallback torso khi cúi và giữ team qua nhiễu chân sát lưới. Reconcile gap ngắn có hai đầu rõ, giữ pose thật; không ép nhãn lên người lạ hoặc tạo xương/metric từ MIL.
- Publish vdpick6 mới revision 90f394cd0ae06ebc: bỏ người ngoài tại 1557, P4 có ID 7.447→12.500 và có khung 8.334→13.764; hai khoảng báo lỗi không còn gap. Rebuild contact/coaching/export, giữ profile, bóng và ranh giới, 8 clip khác nguyên trạng; có snapshot/rollback scoped. Che khuất/gap dài ở phần khác vẫn được giữ không chắc chắn.
- 151 pytest, compile/diff và node fixtures PASS; GPU các mốc lỗi và 42 ca Chrome/hai chế độ đạt, VĐV ra biên và tắt khung cuối pha đúng. Backend local mới đã chạy; server/browser thử đã dừng.

## X.37 — Bỏ bước vẽ người, trở lại luồng bốn bước tự động

2026-12-02 · [Hồ sơ X.37](../tasks/X.37.md) · BUG-0034/0035 CLOSED · [DEC-0014](DECISIONS.md#dec-0014).

- Studio tải video → tìm pha → tự tracking người/bóng → tổng hợp AI; Auto/Đơn/Đôi không cần khoanh P1–P4. Clip pending/confirmed cũ tiếp tục một lần, không trùng job và không thay anchor đã duyệt.
- Hồ sơ automatic riêng, chọn khung rõ trong pha và kiểm tra ba frame; giữ ready qua reprocess, ưu tiên manual confirmed, thiếu bằng chứng tiếp tục mà không mở trang vẽ. Migration/export/import/repair/rollback tương thích, chặn payload lỗi trước ghi và sửa lỗi bộ lọc bóng gọi hàm chưa định nghĩa.
- 133 pytest PASS, node integration/overlay fixtures, build, compile/diff check PASS. GPU/bootstrap và Chrome đầy đủ Auto→results, frame 180 đủ P1–P4; pending/confirmed resume và `/testing` phân quyền đạt. Dùng DB thử, prose local; 8/8 video live giữ nguyên, không gọi LLM ngoài để kiểm thử. Backend local mới đã chạy.

## X.36 — Auto upload được trước khi xác nhận P1–P4

2026-12-02 · [Hồ sơ X.36](../tasks/X.36.md) · BUG-0032/0033 CLOSED · [DEC-0013](DECISIONS.md#dec-0013).

- Bỏ chặn Auto ở UI/API, lưu pending và gợi ý thể thức bằng spot-check trước xác nhận; chưa rõ/bận vẫn chọn tay. Không queue trước anchor, không để gợi ý muộn ghi đè thao tác người dùng. Pass 1 giữ thể thức đã confirmed; legacy Auto tiếp tục nhận diện như cũ.
- 53 pytest PASS, fixture tích hợp + build PASS, AST/diff check đạt. Browser upload Auto thật → gợi ý đôi/bốn picker → sửa đơn/hai picker; pending/no job và phản hồi muộn giữ lựa chọn tay đã xác minh. Xóa riêng clip kiểm thử, không sửa clip/kết quả cũ hoặc model/schema; không chạy phân tích trên video người dùng.

## X.35 — Giữ quan sát VĐV ngoài biên và giới hạn khung người theo pha

2026-12-02 · [Hồ sơ X.35](../tasks/X.35.md) · BUG-0031 CLOSED · [DEC-0011](DECISIONS.md#dec-0011).

- Bổ sung sau mở lại ca P4 frame 7370: theo dõi ảnh MIL với provenance riêng visual_players, nét đứt, tuổi/gate rõ; không tạo pose hoặc metric giả. Publish 52 box hiển thị cho đoạn pha 12, mọi trường đo/ID/contact/coaching cũ giữ nguyên. Đã xem toàn bộ 52 crop, Chrome exact 7370 đủ P1–P4 ở hai chế độ/fullscreen, reload và tắt tại 7797 đạt; 127 pytest + node fixtures/build PASS. [DEC-0012](DECISIONS.md#dec-0012). Detector vẫn thiếu pose ở ca này, không tuyên bố khôi phục xương bằng dự đoán.

- Theo VĐV đã xác nhận bằng detection thật, ngoại hình/chuyển động và ghép một-một trước bộ lọc sân; ROI theo người để phục hồi ngắn. Vùng nhận người mới vẫn chống khán giả. API player_end_frame và adapter playerSpans tách giới hạn người khỏi bóng/skip/padding; dừng cả dự đoán ngoài pha trong hai chế độ.
- Publish v9 cho vdpick6: +359 quan sát, đủ bốn box 12.000→12.302/14.384 frame, có snapshot/rollback; geometry cũ và ball/world/evt không đổi. Contacts 522→525, coaching local/export tạo lại. Không đồng nhất độ phủ với độ chính xác 100%; giới hạn unknown/ranh giới chưa xác nhận ghi trong hồ sơ.
- 120 pytest PASS, node fixtures overlay/integration + npm build PASS; AST và diff check PASS. GPU hồi quy khán giả đạt; Chrome 28 ca/hai chế độ, nút tốc độ 0,5×/1×/1,5×, fullscreen/reload/testing đạt. `pyflakes` không có trong venv, không coi lệnh đó PASS.

## X.34 — Đường bóng gọn hơn, nối gap ngắn và tắt đúng cuối pha

2026-12-01 · [Hồ sơ X.34](../tasks/X.34.md) · BUG-0030 CLOSED · [DEC-0010](DECISIONS.md#dec-0010).

- Tách giới hạn bóng sống khỏi auto-skip, giữ gap qua merge/padding, áp dụng ở cả toàn video và chỉ xem pha. Sửa null ball end và tải đuôi qua biên chunk.
- Vệt đỏ san hô 0,55 giây, đầu rõ/đuôi mờ, một marker; nối ngắn có giới hạn bằng nét đứt, tham số theo fps và độ dày theo CSS pixel. Giữ debug và player overlay.
- `node frontend/verify-overlay-draw.mjs`, `node frontend/verify-pickleiq-integration.mjs`, `npm.cmd run build`, `git diff --check` PASS. Chrome clip thật: 28 ca pause/tua × chế độ/viewport, 3 tốc độ, fullscreen và `/testing` đạt; frame 1934 không còn vệt, 1370/1385 có nối. Giữ nguyên 14.384 overlay entry, không chạy lại model hoặc thay báo cáo.

## X.32 — Khôi phục P4 và bỏ badge P? ở giao diện người dùng

2026-12-01 · [Hồ sơ X.32](../tasks/X.32.md) · BUG-0028 CLOSED · [DEC-0009](DECISIONS.md#dec-0009).

- Giữ raw pose trước ByteTrack; bổ sung crop sân xa có kiểm tra calibration/truncation/NMS và confidence chân. Identity có continuity dựa trên box, hồ sơ gốc bất biến và mẫu góc nhìn đã xác minh.
- Giao diện người dùng giữ khung trung tính cho uncertainty, không hiện badge P?; dự đoán ngắn có nét đứt chỉ ở lớp hiển thị, không tạo pose/metrics giả. Debug vẫn đọc được trạng thái.
- Đã áp dụng v8 cho `vdpick6.mp4`: 3455/3539 đủ P1–P4; đủ bốn box 7.319→12.000 trên 14.384 frame, P4 pha 7 159→333/370 frame. Bảo toàn source geometry/ball/world/events và nhãn pha; tạo lại contact/coaching/summary/export theo snapshot, có rollback.
- 115 pytest PASS, overlay/adapter fixtures PASS, frontend build PASS; kiểm chứng CUDA và Chrome seek/reload, canvas đủ số tại mốc bắt buộc và không P?. GPU steady khoảng 69,92ms khi cần crop, 32,53ms khi đủ người toàn ảnh. Không commit/push trong lượt triển khai này.
- Lỗi dev server reload ngoài phạm vi được ghi BUG-0029 / X.33, có cách chạy server riêng để tiếp tục kiểm chứng.

## X.31 — Git history mới và repo cá nhân

2026-12-01 · [Hồ sơ X.31](../tasks/X.31.md).

- Tạo lịch sử mới từ working tree PickleIQ và push `main` lên `totuan1225/doantotnghiep`; không force push. Git metadata cũ được giữ local trong `data/backups/`.
- Ignore secrets, database/video/export/ảnh debug/model/installer/dependencies/cache và output shell rỗng; giữ mã frontend/backend, tài liệu và 12 script backend. README có lệnh cài đặt và giữ nguồn gốc upstream.
- Dockerfile không COPY trọng số ngoài Git; thêm `.dockerignore`. Staged scan không phát hiện secret theo mẫu hoặc payload local bị loại; frontend build PASS. Chưa build lại Docker/GPU trong task Git.
- GitHub đã nhận initial commit `b1cb04e`; commit bàn giao bổ sung hồ sơ và dọn file rỗng. Dữ liệu người dùng không được đưa lên GitHub.

## X.23 — đang triển khai

2026-12-01 · Xác nhận P1–P4 trước khi phân tích (tiếp tục BUG-0015).

- Thêm bảng `player_identity_confirmations` (pending/confirmed, frame gốc, box chuẩn hóa) và API `GET/PUT /videos/{id}/player-identities` + `GET .../frame`; owner-only, idempotent, từ chối khi job đang chạy hoặc clip đã có kết quả.
- Upload Studio gửi `confirm_players` và **không queue Pass 1**; `require_confirmation` chặn `start_processing`, `_build_do_pass2*`, `process-single-rally`, `process-selection(s)` trước mọi side effect.
- `ConfirmedIdentityTracker` (mới) dùng frame/box xác nhận làm profile bất biến, hai vùng ngoại hình, continuity ngắn có kiểm tra; khi overlap/hoà/thiếu bằng chứng thì để trống số thay vì đoán. Pass 2 và `reidentify_stored_pass2` dùng tracker này và ghi `unidentified_players`.
- Studio có bước 2 mới "Xác Nhận P1–P4" (vẽ/kéo trên frame, nhập toạ độ bằng bàn phím, đổi khung xoá vùng); resume clip `pending` quay lại đúng bước; bước tải video buộc chọn Đơn/Đôi.
- **Chưa kiểm thử**: phiên hiện tại chặn Bash nên chưa chạy `pytest`/`npm run build`/verify fixtures. Cần chạy `pytest app/tests/test_player_identities.py app/cv/tests/test_confirmed_identity.py -q`, `node frontend/verify-pickleiq-integration.mjs`, `npm run build` trước khi chuyển `IN_REVIEW`.
- [Hồ sơ X.23](../tasks/X.23.md)

## X.29

2026-11-30 · Trang quản trị PickleIQ Mốc A tại `/admin`.

- Bổ sung sửa BUG-0023: tài khoản ADMIN đăng nhập hoặc khôi phục phiên ở `/` tự vào `/admin`; learner vẫn vào Studio. Build và Chrome kiểm tra 7 luồng điều hướng/deep link đạt, không lỗi runtime.

- Thêm tổng quan, tìm/lọc/phân trang tài khoản và video, khóa/mở/đổi role, theo dõi và hủy/thử lại tác vụ, nhật ký quản trị, trạng thái máy chủ và module chưa tích hợp. Route/API chỉ dành cho ADMIN; Studio có liên kết Quản trị, deep link/reload và history hoạt động.
- Thêm bảng audit và phiên bản phiên đăng nhập để thu hồi token khi đổi quyền/trạng thái; backup SQLite tự động trước migration, giữ ID/owner/media. Dữ liệu thật trước/sau có đủ 12 video, có backup `.pre-admin-*`.
- Theo yêu cầu bổ sung, tạo admin local riêng với mật khẩu ngẫu nhiên băm Argon2, backup `.pre-admin-account-*` và audit `account.bootstrap`; HTTP thật xác nhận login/me/overview, giữ đủ 12 video. Thông tin đăng nhập chỉ cung cấp cho người dùng, không lưu trong tài liệu/mã nguồn.
- `npm.cmd run build` đạt; `pytest app/tests/test_admin.py app/tests/test_auth.py -q` đạt 14 tests. Chrome headless dùng DB/video tổng hợp xác nhận login/deep link/reload, cập nhật role/audit, phát video, chặn non-admin, trạng thái module/cloud, bố cục 1280/1440 và bảo toàn Studio khi quay lại từ admin.
- Sửa/đóng BUG-0021 (SQL phân trang join) và BUG-0022 (unmount Studio khi chuyển sang admin). Mốc LMS/webcam/classifier/chiến thuật-highlight sẽ theo các task tích hợp phụ thuộc, chưa có CRUD giả. Không chạy lại pipeline CV/GPU nặng.
- [Hồ sơ và bằng chứng X.29](../tasks/X.29.md) · [Quyết định DEC-0006](DECISIONS.md#dec-0006--quản-trị-theo-module-và-thu-hồi-phiên-khi-đổi-quyền).

## X.28

2026-11-27 · Bảo đảm mốc nhận xét AI có đại diện cho người chơi có ứng viên hợp lệ.

- Thêm `_ensure_player_tip_coverage()` trong [coaching.py](../../backend/app/rallyanalysis/coaching.py): dành một mốc cho mỗi người chơi có ứng viên lỗi vượt ngưỡng; nếu model bỏ hết ứng viên của một người, dùng template góp ý theo category đã có. Các mốc còn lại theo thứ hạng, tối đa 8 và không trùng giây.
- Tạo lại báo cáo live `original1.1.mp4` (`b24a034c36b5437090a2e7f1b274df89`) qua `deepseek-v4.1-flash`: 8 tips gồm P1=3, P2=2, P3=2, P4=1; GET xác nhận kết quả đã lưu và có đủ tổng kết 4 người. `py_compile` thành công; không chạy automated test theo hướng dẫn cấp phiên.
- Sửa và đóng [BUG-0020](BUGS.md#bug-0020).
- [Hồ sơ và review X.28](../tasks/X.28.md)

## X.21

2026-11-26 · Sửa lỗi không phát được video nặng non-faststart (`original1.mp4`) và tối ưu streaming / hydration.

- Bổ sung [mp4_faststart.py](../../backend/app/cv/mp4_faststart.py) dời atom `moov` lên trước `mdat` (`stco`/`co64`) hoàn toàn bằng Python không re-encode; nối vào `upload_video` tại [media.py](../../backend/app/api/media.py) và chạy dời an toàn cho 4 clip nhàn rỗi (`0409fe48`, `1119421f`, `3c717a3f`, `8608e934`).
- Chuẩn hóa endpoint `/videos/{video_id}/stream` ([media.py](../../backend/app/api/media.py)): hỗ trợ `HEAD`, `_parse_byte_range` chuẩn `bytes=-N` & `416`, `Cache-Control: no-transform`, và generator bất đồng bộ `_CHUNK = 256 KB` kiểm tra `request.is_disconnected()`.
- Thêm `OverlayReader` vào [overlays.py](../../backend/app/cv/overlays.py) và truyền dùng chung qua [readiness.py](../../backend/app/rallyanalysis/readiness.py), [report_stats.py](../../backend/app/rallyanalysis/report_stats.py) (`10.86s -> 2.13s`), [match_summary.py](../../backend/app/rallyanalysis/match_summary.py) và [annotate.py](../../backend/app/api/annotate.py); tách `getReportStats` chạy nền trong [StudioApp.jsx](../../frontend/src/studio/StudioApp.jsx).
- Bổ sung `onError`, `onPlaying`, trạng thái đệm và nút **Thử tải lại video** trong [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx) và [pickleiq.css](../../frontend/src/pickleiq/pickleiq.css).
- Sửa và đóng [BUG-0013](BUGS.md#bug-0013). Kiểm thử [test_mp4_faststart.py](../../backend/app/cv/tests/test_mp4_faststart.py) (`6/6`), `readiness`/`report_stats`/`match_summary` self-check, `test_match_summary.py` (`8/8`), `test_llm_client.py` (`7/7`), `verify-overlay-draw.mjs`, `verify-pickleiq-integration.mjs`, `npm run build` (`1.21s`) và phát live `original1.mp4` trên Chrome headless (`readyState=4`, `HEAD 200`, `206`, frame `98 -> 173` kèm overlay) đều đạt.
- [Hồ sơ và kết quả review X.21](../tasks/X.21.md)

## X.20

2026-11-26 · Chuyển trang Tổng quan thành Trang Cá Nhân và dồn toàn bộ phân tích trận đấu vào Phòng Video AI.

- Thêm bảng `user_profile` ([db.py](../../backend/app/db.py#L269-L279)) và endpoint `GET/PUT /api/profile` ([settings.py](../../backend/app/api/settings.py#L31-L82)), nối qua [api.js](../../frontend/src/api.js#L161-L166) và `durationSeconds` ở [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js#L413-L421).
- Chuyển [OverviewDashboard.jsx](../../frontend/src/studio/OverviewDashboard.jsx) và mục sidebar ở [StudioApp.jsx](../../frontend/src/studio/StudioApp.jsx) thành **Trang cá nhân** (hồ sơ VĐV sửa & lưu SQLite, 4 KPI tổng hợp sự nghiệp/video, lịch sử trận đấu, bỏ nút tải video khỏi Trang cá nhân & topbar).
- Chuyển toàn bộ khối phân tích chuyên sâu (**Diễn biến thời lượng pha**, **Phân bổ vùng đánh bóng**, **Bản đồ sân & cự ly từng VĐV**) cùng thẻ **Tổng kết huấn luyện AI từng VĐV** sang [VideoAnalysisWorkspace.jsx](../../frontend/src/studio/VideoAnalysisWorkspace.jsx#L848-L1095).
- Kiểm thử `test_llm_client.py` (`7/7`), `test_match_summary.py` (`8/8`), `verify-overlay-draw.mjs`, `verify-pickleiq-integration.mjs`, `npm run build` (`60 modules`, `1.12s`) và HTTP live `/api/profile` đều đạt.
- [Hồ sơ và kết quả review X.20](../tasks/X.20.md)

## X.19

2026-11-26 · Khắc phục lỗi bỏ sót Player 4 trong nhận xét coaching (`_cap_categories_fairly`).

- Bổ sung `_cap_categories_fairly` trong [coaching.py](../../backend/app/rallyanalysis/coaching.py#L889-L940) chia lượt công bằng theo từng `player_id` khi cắt `category_cap`, tránh tình trạng 3 VĐV đầu chiếm hết suất một hạng mục áp đảo (`transition`) và làm rớt VĐV thứ 4 dù CV tracking đã nhận diện đầy đủ; đồng thời nhắc model OpenAI phủ đủ tất cả `player_label` hiện diện.
- Thêm test hồi quy `test_category_cap_preserves_fair_player_coverage_when_dominant_category_caps` vào [test_coaching.py](../../backend/app/rallyanalysis/tests/test_coaching.py#L1501-L1519).
- Sửa và đóng [BUG-0012](BUGS.md#bug-0012). Kiểm thử `test_coaching.py` (`98/98`), `test_llm_client.py` (`7/7`), `test_match_summary.py` (`8/8`) và tạo lại báo cáo live trên clip `44940d65` qua `deepseek-v4.1-flash` xác nhận đủ cả 4 VĐV (`Player 1..4`) trong `tips` và `general_feedback`.
- [Hồ sơ và kết quả review X.19](../tasks/X.19.md)

## X.18

2026-11-26 · Bỏ bước duyệt pha thủ công, tự động đưa toàn bộ pha Pass 1 sang Pass 2 Tracking.

- Rút gọn quy trình tại [PipelineWorkflow.jsx](../../frontend/src/studio/PipelineWorkflow.jsx) & [studio.css](../../frontend/src/studio/studio.css) thành 4 bước (`Tải Video` → `Tìm Pha Bóng` → `Tracking Chi Tiết` → `Tổng Hợp AI`), bỏ `ReviewStep` thủ công, thêm `proceedToPass2` tự động đẩy toàn bộ `retainedRallies` sang `submitRallySelections` ngay khi Pass 1 hoàn tất, đồng thời hiển thị chip tiến độ từng pha trong `Pass2Step`.
- Cập nhật [StudioApp.jsx](../../frontend/src/studio/StudioApp.jsx), [OverviewDashboard.jsx](../../frontend/src/studio/OverviewDashboard.jsx) và [ClipsLibrary.jsx](../../frontend/src/studio/ClipsLibrary.jsx) để clip trạng thái `needs-review` (đã có Pass 1) bấm vào là tự chạy thẳng Pass 2 Tracking luôn.
- Kiểm thử `verify-overlay-draw.mjs`, `verify-pickleiq-integration.mjs`, `npm run build` (`60 modules`, `3.90s`) và HTTP live trên Vite đều đạt.
- [Hồ sơ và kết quả review X.18](../tasks/X.18.md)

## X.17

2026-11-26 · Hiển thị danh sách đầy đủ các pha & thanh timeline trực quan ở Bước 3 Duyệt pha.

- Thiết kế lại `ReviewStep` trong [PipelineWorkflow.jsx](../../frontend/src/studio/PipelineWorkflow.jsx) và [studio.css](../../frontend/src/studio/studio.css): bổ sung bản đồ thanh timeline toàn bộ các pha dưới video theo màu trạng thái (`ĐÃ GIỮ`, `CHỜ DUYỆT`, `BỎ QUA`, pha vẽ tay), HUD mốc pha đang xem, nút **Phát Pha X** tự dừng cuối pha, cột danh sách đầy đủ `Pha 1..N` (giờ, thời lượng, frame, toggle `✓ Giữ`/`✕ Bỏ` từng thẻ, `Giữ hết`/`Đặt lại`), và hộp `Bổ sung pha bị sót bằng tay` thu gọn không che danh sách.
- Kiểm thử `verify-overlay-draw.mjs`, `verify-pickleiq-integration.mjs`, `npm run build` (`60 modules`, `1.19s`) và HTTP `200` trên Vite (`PipelineWorkflow.jsx`, `studio.css`) đều đạt.
- [Hồ sơ và kết quả review X.17](../tasks/X.17.md)

## X.16

2026-11-26 · Làm rõ badge đánh số player (`P1–P4`) trên lớp overlay video.

- Nâng cấp `drawPlayers` với `drawPlayerBadge` trong [overlayDraw.js](../../frontend/src/overlayDraw.js): co giãn cỡ chữ theo độ rộng canvas (`22 * scale`, tương đương `33px` đậm `800` trên `1920x1080`), nền tối `rgba(10, 14, 22, 0.94)` bo góc `roundRect` với viền màu đội (`#58a6ff` / `#ff9248`) và chữ `#ffffff` căn giữa phía trên hộp VĐV kèm kẹp mép an toàn.
- Cập nhật kiểm tra kích thước canvas trong [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx) và fixture trong [verify-overlay-draw.mjs](../../frontend/verify-overlay-draw.mjs).
- Kiểm thử `verify-overlay-draw.mjs`, `verify-pickleiq-integration.mjs`, `npm run build` (`60 modules`, `1.39s`) và HTTP `200` trên `src/overlayDraw.js` đều đạt.
- [Hồ sơ và kết quả review X.16](../tasks/X.16.md)

## X.15

2026-11-26 · Tích hợp AI chuẩn OpenAI Chat Completions và xây dựng Trang Cài đặt Cấu hình (URL, API Key, Model).

- Bổ sung SDK `openai` (`openai==3.59.0` trong `.venv`, khai báo `openai>=1.50.0` ở [requirements.txt](../../backend/requirements.txt)), mở rộng [config.py](../../backend/app/config.py) & [.env.example](../../.env.example), tạo bảng SQLite `llm_settings` trong [db.py](../../backend/app/db.py).
- Xây dựng module [llm_client.py](../../backend/app/llm_client.py) hỗ trợ chuẩn OpenAI `/v1/chat/completions` (`https://api.pgsgrove.com/v1`, `deepseek-v4.1-flash` và danh sách model cấu hình), chuẩn hóa URL, che API Key (`mask_api_key`), bóc `<think>` / fenced JSON, auto-retry khi gateway từ chối `response_format` hoặc `image_url`, và vòng lặp `tool_calls`.
- Tạo router [settings.py](../../backend/app/api/settings.py) gắn vào [main.py](../../backend/app/main.py) (`GET/PUT /api/llm/settings`, `DELETE /api/llm/settings/key`, `POST /api/llm/settings/test`, `POST /api/llm/models/discover`); nâng cấp [coaching.py](../../backend/app/rallyanalysis/coaching.py), [rally_analysis.py](../../backend/app/api/rally_analysis.py) (`model`, `strict`), [reporter.py](../../backend/app/analysis/reporter.py) và [chat.py](../../backend/app/api/chat.py).
- Tạo trang [SettingsPage.jsx](../../frontend/src/studio/SettingsPage.jsx) (form URL/Key/Model, preset PGSGrove/OpenAI/Ollama, khung Dán nhanh từ `.env`, Test kết nối, tải `/models`), tích hợp vào [StudioApp.jsx](../../frontend/src/studio/StudioApp.jsx), [api.js](../../frontend/src/api.js), [studio.css](../../frontend/src/studio/studio.css), và thêm cụm chọn model + **"Tạo lại AI"** vào [VideoAnalysisWorkspace.jsx](../../frontend/src/studio/VideoAnalysisWorkspace.jsx) & [OverviewDashboard.jsx](../../frontend/src/studio/OverviewDashboard.jsx).
- Sửa và đóng [BUG-0011](BUGS.md#bug-0011). Kiểm thử `compileall`, [test_llm_client.py](../../backend/app/rallyanalysis/tests/test_llm_client.py) (`7/7`), [test_match_summary.py](../../backend/app/rallyanalysis/tests/test_match_summary.py) (`8/8`), [test_coaching.py](../../backend/app/rallyanalysis/tests/test_coaching.py) (`97/97`), `verify-pickleiq-integration.mjs`, `verify-overlay-draw.mjs`, Vite `npm run build` (`60 modules`, `1.03s`) và HTTP live (`8420`/`5173`) đều đạt.
- [Hồ sơ và kết quả review X.15](../tasks/X.15.md) · [DEC-0005](DECISIONS.md#dec-0005)

## X.14

2026-11-25 · Thiết lập Google Stitch MCP và chuyển giao diện chính sang PickleIQ Studio.

- Cấu hình `stitch` MCP toàn cục ngoài Git (`C:\Users\Tuan\.gemini\config\mcp_config.json`) bằng `agy.exe mcp add`, kết nối thành công tới project Stitch `1309400391315724966` (*Nền Tảng Phân Tích Thể Thao*).
- Xây dựng giao diện mới trong `frontend/src/studio/` ([StudioApp.jsx](../../frontend/src/studio/StudioApp.jsx), [OverviewDashboard.jsx](../../frontend/src/studio/OverviewDashboard.jsx), [VideoAnalysisWorkspace.jsx](../../frontend/src/studio/VideoAnalysisWorkspace.jsx), [ClipsLibrary.jsx](../../frontend/src/studio/ClipsLibrary.jsx), [PipelineWorkflow.jsx](../../frontend/src/studio/PipelineWorkflow.jsx), [studioStats.js](../../frontend/src/studio/studioStats.js), [studio.css](../../frontend/src/studio/studio.css)) áp dụng hệ màu/bố cục Stitch (`#0f131c` + `#ccff80` + `#4cd7f6`) và đấu nối hoàn chỉnh vào dữ liệu thật (`listPastClips`, `match-summary`, `report-stats`, `coaching-report`, `overlays`, `user_notes`, upload 5 bước).
- Chuyển [AppRoot.jsx](../../frontend/src/AppRoot.jsx) từ `PickleIQApp` sang `StudioApp` (bảo toàn `/testing`), mở rộng nhẹ [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx) và [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js), thêm font tại [index.html](../../frontend/index.html) và [main.jsx](../../frontend/src/main.jsx).
- Kiểm thử `verify-pickleiq-integration.mjs`, `verify-overlay-draw.mjs`, Vite `npm run build` (`1.00s`) và kiểm tra HTTP `200` các module trên `localhost:5173` đều đạt.
- [Hồ sơ và kết quả review X.14](../tasks/X.14.md) · [DEC-0004](DECISIONS.md#dec-0004)

## X.13

2026-11-25 · Thiết kế bảng kết quả trận đấu và bỏ phân tích player ở cột trái màn hình Results.

- Loại bỏ khối phân tích từng người chơi (`GeneralFeedback`: `PLAYER X Key Takeaways`) khỏi cột trái của [ResultsScreen.jsx](../../frontend/src/pickleiq/ResultsScreen.jsx), thay bằng thẻ tổng kết trận đấu [MatchResultsCard.jsx](../../frontend/src/pickleiq/components/MatchResultsCard.jsx) theo bố cục mẫu `KẾT QUẢ TRẬN ĐẤU` hài hòa trên giao diện tối PickleIQ.
- Tạo module backend [match_summary.py](../../backend/app/rallyanalysis/match_summary.py) và endpoint `GET /api/rally-analysis/{video_id}/match-summary` tại [rally_analysis.py](../../backend/app/api/rally_analysis.py) tổng hợp tỉ số hai đội (`Đội A` sân xa / `Đội B` sân gần), tổng pha bóng, tổng cú đánh, trung bình cú/pha, pha dài nhất, thời lượng trận đấu, quãng đường di chuyển VĐV chính (`m`), `Forward Pressure (%)` và `Finishing Ability (%)` từ dữ liệu Pass 2 thật (thoái lui về `null` / `—` khi clip thiếu track bóng).
- Cập nhật [api.js](../../frontend/src/api.js), [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js) (`formatMatchDurationVi`, `normalizeMatchSummary`), [pickleiq.css](../../frontend/src/pickleiq/pickleiq.css) và bổ sung test tại [verify-pickleiq-integration.mjs](../../frontend/verify-pickleiq-integration.mjs).
- Kiểm thử backend (`py_compile`, `match_summary`, `report_stats`, `48` ca hồi quy `rallyanalysis`), API thực tế (`5aaab11b`, `502c4bf9`, `1119421f`) và frontend (`verify-pickleiq-integration.mjs`, `verify-overlay-draw.mjs`, `npm run build`) đều đạt.
- [Hồ sơ và kết quả review X.13](../tasks/X.13.md) · [DEC-0003](DECISIONS.md#dec-0003)

## X.12

2026-11-25 · Lọc đường bóng vẽ lung tung và sửa kẹt tua/phát tại một số pha bóng.

- Khắc phục tình trạng đường bóng đỏ vẽ nhảy chéo sân qua người chơi khi TrackNet bắt nhầm và lỗi bấm vào một số pha bóng rồi bấm Play không xem được.
- Cập nhật [overlayDraw.js](../../frontend/src/overlayDraw.js): bổ sung `sanitizeBallTrail` gom điểm thành chuỗi liên tục hợp lệ (`dist <= 130 * scale`, `dist / df <= 65 * scale`, bỏ qua nhiễu 1 frame xen giữa) và bật `sanitizeTrail: true` trên [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx) (giữ nguyên mặc định cho `/testing`).
- Cập nhật [pass2.py](../../backend/app/cv/pass2.py): siết `_has_continuous_ball_neighbor` (`max_step_px = 65.0`, `max_jump_px = 130.0`).
- Cập nhật [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js), [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx) và [ResultsScreen.jsx](../../frontend/src/pickleiq/ResultsScreen.jsx): thêm `SEGMENT_BOUNDARY_EPS_S = 0.08`, bù `+0.02s` khi seek vào đầu pha, debounce skip `350ms`, không auto-skip khi `paused`/`seeking`, và hỗ trợ seek chờ `loadedmetadata`.
- Sửa và đóng [BUG-0009](BUGS.md#bug-0009), [BUG-0010](BUGS.md#bug-0010). Kiểm thử `verify-overlay-draw.mjs`, `verify-pickleiq-integration.mjs`, `npm run build` và `pass2.py` đều đạt.
- [Hồ sơ và kết quả review X.12](../tasks/X.12.md)

## X.11

2026-11-25 · Ngừng vẽ đường bóng và gọt đuôi pha ngay khi pha bóng bị hỏng.

- Khắc phục tình trạng vẫn vẽ đường bóng đỏ và giữ đoạn nhặt bóng cuối pha sau khi bóng nảy 2 nhịp, nảy ra ngoài biên, chạm lưới lăn chậm hoặc bay khỏi sân.
- Cập nhật [active_play.py](../../backend/app/rallyanalysis/active_play.py): bổ sung phát hiện thời điểm hỏng bóng (`_confirmed_net_crossings`, `find_rally_dead_frame` với các luật `double_bounce`, `bounce_out` loại trừ pha cứu bóng cuối sân, `dead_roll` theo phối cảnh gần/xa và `out_of_court_exit`), hàm `trim_active_play_spans_with_ball_end` trả `(start, end, ball_end)` và gọt đuôi pha về `min(b, dead_frame + 0.35s)` trong khi giữ nguyên `trim_active_play_spans`.
- Cập nhật [annotate.py](../../backend/app/api/annotate.py): trả `ball_end_frame` trên từng đoạn của `GET /api/videos/{id}/refined`.
- Cập nhật [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js), [overlayDraw.js](../../frontend/src/overlayDraw.js) và [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx): truyền `ballEndSeconds` và dừng vẽ đường bóng ngay khi vượt `ballEndSeconds` hoặc khi vệt bóng cũ quá `4` frame (`maxFrame`, `maxStaleFrames`), giữ nguyên mặc định cho `/testing`.
- Sửa và đóng bug [BUG-0008](BUGS.md#bug-0008). Kiểm thử backend (`active_play` 9 ca, `readiness`, `test_frame_metrics` 28 ca, DB tests 15 ca), frontend (`verify-pickleiq-integration.mjs`, `verify-overlay-draw.mjs`, `npm run build`), và làm mới API thực tế cho `5aaab11b` & `502c4bf9` đều đạt 100%.
- [Hồ sơ và kết quả review X.11](../tasks/X.11.md)

## X.10

2026-11-25 · Loại bỏ trùng mốc thời gian nhận xét và hiển thị rõ các đoạn được chọn phân tích.

- Khắc phục tình trạng nút mốc nhận xét trên `ResultsScreen` bị trùng giây hiển thị (`0:05`, `1:42`) và không hiển thị trực quan những đoạn nào của video đã được chọn để phân tích.
- Cập nhật [active_play.py](../../backend/app/rallyanalysis/active_play.py): lọc nhiễu tracklet bóng đứng yên cô lập làm cầu nối khoảng chết và loại đoạn con không qua lưới, giúp Pha 5 trên `vid pcik2.mp4` gọt đúng từ `[3028..3306]` (`100.93s–110.20s`).
- Cập nhật [coaching.py](../../backend/app/rallyanalysis/coaching.py): gộp cặp cảnh báo `team_spacing` đối xứng giữa 2 đồng đội, dàn đều các pha cùng độ ưu tiên qua nhiều `rally_id`, và ngăn trùng lặp giây hiển thị `M:SS` ở cả `select_tip_candidates` và `build_report`.
- Nâng cấp [ResultsScreen.jsx](../../frontend/src/pickleiq/ResultsScreen.jsx), [RallyTimeline.jsx](../../frontend/src/pickleiq/components/RallyTimeline.jsx), [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx), [TimestampFeedback.jsx](../../frontend/src/pickleiq/components/TimestampFeedback.jsx), [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js) và [pickleiq.css](../../frontend/src/pickleiq/pickleiq.css): bổ sung thanh timeline các đoạn được phân tích với con trỏ phát trực tiếp và chấm mốc nhận xét, chip bấm tua từng pha (`Pha 1..8 · M:SS–M:SS`), nhãn `Pha #` trên từng nút feedback và kẹp điểm tua vào trong pha bóng.
- Sửa và đóng bug [BUG-0007](BUGS.md#bug-0007). Kiểm thử backend (`active_play`, `test_frame_metrics`, `test_coaching` mới & trọng tâm, `test_readiness`/`test_rally_source_default`/`test_debug_timeline`), frontend (`verify-pickleiq-integration.mjs`, `verify-overlay-draw.mjs`, `npm run build`) và làm mới API trên `5aaab11b` & `502c4bf9` đều đạt (8/8 mốc không trùng).
- [Hồ sơ và kết quả review X.10](../tasks/X.10.md)

## X.09

2026-11-25 · Chỉ phân tích và hiển thị tracking trong pha bóng đang diễn ra (Active-Play Trimming).

- Khắc phục tình trạng vẫn phân tích, chấm lỗi và vẽ khung xương khi vận động viên đứng ngoài sân chờ giao bóng hoặc đi bộ nhặt bóng sau khi pha bóng kết thúc.
- Thêm module [active_play.py](../../backend/app/rallyanalysis/active_play.py) (`trim_active_play_spans`) gọt các pha bóng đã qua `refine` sát về khoảng thời gian bóng thực sự trong sân và tách khoảng chết $\ge 3.5$s (fallback giữ nguyên nếu thiếu điểm `world`).
- Nối `trim_active_play_spans` vào [annotate.py](../../backend/app/api/annotate.py) (`GET /videos/{id}/refined`) và [readiness.py](../../backend/app/rallyanalysis/readiness.py) (`human > pass2 > refined > pass1`), giúp `contact_detect` và `coaching` chỉ phân tích trong pha bóng thực tế.
- Cập nhật [frame_metrics.py](../../backend/app/rallyanalysis/frame_metrics.py) (gate `partner_depth_stagger_m` theo `established`), [coaching.py](../../backend/app/rallyanalysis/coaching.py) (loại bỏ đoạn đứng chờ trước cú serve ở đầu pha), và [pass2.py](../../backend/app/cv/pass2.py) (lọc nhiễu TrackNet cô lập 1 frame).
- Cập nhật [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js), [overlayDraw.js](../../frontend/src/overlayDraw.js), và [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx): dùng trực tiếp `refinedSegments` không đệm lề, ẩn hoàn toàn khung xương/bóng khi ở ngoài active rally và tự động nhảy qua thời gian chết trên `rAF` / `onPlay`, bảo toàn `/testing`.
- Sửa và đóng bug [BUG-0006](BUGS.md#bug-0006). Kiểm thử backend (`active_play`, `readiness`, `test_frame_metrics` 28 ca, `coaching`, `test_readiness`/`test_rally_source_default`/`test_debug_timeline` 15 ca), kiểm thử frontend (`verify-pickleiq-integration.mjs`, `verify-overlay-draw.mjs`, `npm run build`) và làm mới báo cáo qua API thực tế cho `5aaab11b` và `502c4bf9` đều đạt 100%.
- [Hồ sơ và kết quả review X.09](../tasks/X.09.md) · [DEC-0002](DECISIONS.md#dec-0002)

## X.08

2026-11-20 · Tích hợp mô hình AI TrackNetV2 và vẽ đường quỹ đạo bay của bóng.

- Khắc phục tình trạng "vẫn chưa nhận diện được đường đi của bóng", bóng bị mất dấu khi di chuyển nhanh hoặc bay gần người chơi.
- Tải và cài đặt trọng số mạng nơ-ron TrackNetV2 (`data/models/tracknet_v2.pt`, 45.4MB), kích hoạt pipeline tracking bóng bằng deep learning thay vì thuật toán cổ điển 3-frame differencing.
- Cập nhật [pass2.py](../../backend/app/cv/pass2.py): bảo toàn các vị trí bóng do TrackNet phát hiện có độ tin cậy cao ($\ge 0.60$) khi lọc cung RANSAC, tránh loại bỏ nhầm các điểm xoáy thực tế.
- Cập nhật [overlayDraw.js](../../frontend/src/overlayDraw.js): nâng cấp `drawBall` vẽ dải ribbon phát sáng mềm (glowing trajectory ribbon) cùng đường line trung tâm liên kết các vị trí bóng liên tiếp, mang lại hiệu ứng quỹ đạo bay mượt mà và trực quan như truyền hình trực tiếp.
- Sửa và đóng bug [BUG-0005](BUGS.md#bug-0005). Kiểm thử tự động `verify-overlay-draw.mjs` và `verify-pickleiq-integration.mjs` đạt 100% pass.
- [Hồ sơ và kết quả review X.08](../tasks/X.08.md)

## X.07

2026-11-20 · Bảo toàn khung cử động và overlay khi phóng to video toàn màn hình.

- Khắc phục lỗi khi phóng to video (fullscreen) làm mất toàn bộ khung cử động người chơi (bounding box, skeleton) và vệt bóng.
- Cập nhật [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx): bọc toàn màn hình cho phần tử cha `<figure>` (thay vì chỉ phóng to một mình thẻ `<video>`); thêm `controlsList="nofullscreen"` trên video; bổ sung nút phóng to chuyên dụng `⛶` / thu nhỏ `✕` và hỗ trợ nhấp đúp để bật/tắt toàn màn hình.
- Cập nhật [pickleiq.css](../../frontend/src/pickleiq/pickleiq.css): bổ sung định dạng toàn màn hình `.pickleiq-video-preview:fullscreen` giữ cho canvas overlay luôn căn chỉnh khớp 100% với khung video được thu phóng theo tỷ lệ.
- Sửa và đóng bug [BUG-0004](BUGS.md#bug-0004). Kiểm thử tích hợp và build Vite thành công.
- [Hồ sơ và kết quả review X.07](../tasks/X.07.md)


## X.06

2026-11-20 · Cơ chế Fallback cho Pass 2 khi Serve-Gate từ chối toàn bộ ứng viên rally.

- Xử lý tình trạng bế tắc "NO USABLE RALLIES REMAINED" khi bộ lọc tự động `serve_gate` loại bỏ tất cả các ứng viên rally ở các video quay giữa trận hoặc góc quay che khuất bóng.
- Cập nhật [ProcessingError.jsx](../../frontend/src/pickleiq/components/ProcessingError.jsx) hỗ trợ thuộc tính `onAction`, `actionLabel`.
- Cập nhật [Pass2Screen.jsx](../../frontend/src/pickleiq/Pass2Screen.jsx) bổ sung xử lý fallback `handleUseCandidateRallies` cùng nút bấm "Tiếp tục phân tích với các pha bóng đã chọn", cho phép người dùng vượt qua màn hình lỗi và chuyển sang phân tích cầu thủ dựa trên dữ liệu Pass 2 đã trích xuất.
- Cập nhật [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js) trong `loadClipResults` dự phòng lấy `sections` khi `keptSections` rỗng để phục vụ hiển thị kết quả và phát lại các pha bóng.
- Sửa và đóng bug [BUG-0003](BUGS.md#bug-0003). Xác minh kiểm thử `verify-pickleiq-integration.mjs`, `verify-overlay-draw.mjs` và build frontend Vite thành công 100%.
- [Hồ sơ và kết quả review X.06](../tasks/X.06.md)


## X.05

2026-11-20 · Tự động nhận diện thể thức trận đấu (đơn 2 người vs đôi 4 người).

- Bổ sung tùy chọn thể thức `auto` (Tự động) làm mặc định tại màn hình tải video lên và API backend (`api/media.py`).
- Triển khai thuật toán suy luận thể thức `_auto_detect_match_type` trong `cv/pass1.py`: dựa trên thống kê số người chơi thực tế trên sân qua các mốc spot-check bằng YOLO Pose để tự động phân loại `doubles` (4 người) hoặc `singles` (2 người).
- Tự động cập nhật DB trước khi Pass 2 và Coaching chạy, đồng thời tự động sửa lỗi khi người dùng chọn nhầm `singles` cho trận đấu 4 người.
- Xác minh thuật toán đơn/đôi qua unit test và kiểm tra hồi quy tích hợp frontend chạy đạt.
- [Hồ sơ và kết quả review X.05](../tasks/X.05.md)

## X.04

2026-11-19 · Lọc người ngoài sân và bổ sung gợi ý coaching dự phòng.

- Cập nhật ma trận hiệu chỉnh homography góc sân chuẩn cho camera thi đấu vào `data/app.db`.
- Thu hẹp biên sân trong `cv/players.py` và lọc bỏ triệt để khán giả ngoài sân trong `cv/pass2.py` (chỉ ghi nhận người chơi có slot thi đấu chính thức `o.slot is not None`).
- Bổ sung bộ sinh mẹo kỹ thuật và nhận xét tổng quan dự phòng (Rule-based Fallback) trong `coaching.py` khi LLM không khả dụng hoặc trả về rỗng, đảm bảo UI luôn hiển thị đầy đủ nhận xét và mẹo theo mốc thời gian.
- Đã tái tạo thành công báo cáo phân tích cho video `8608e9341d8e414c880ea4233354f9bd`, trả về đầy đủ 8 mẹo kỹ thuật theo mốc video, đầy đủ 4 người chơi thi đấu đánh đôi (Player 1, Player 2, Player 3, Player 4) và nhận xét tổng quan cho từng người chơi.
- [Hồ sơ và kết quả review X.04](../tasks/X.04.md)

## X.03

2026-11-19 · Khôi phục bảng tip_feedback và xử lý lỗi tạo báo cáo coaching.

- Bổ sung định nghĩa `CREATE TABLE IF NOT EXISTS tip_feedback` vào `SCHEMA` và `VIDEO_SCOPED_TABLES` trong `backend/app/db.py`, chạy cập nhật cơ sở dữ liệu SQLite `data/app.db`.
- Thêm xử lý lỗi phòng thủ `try...except` trong `_tip_feedback_history()` tại `backend/app/rallyanalysis/coaching.py` để việc đọc lịch sử feedback không làm dừng tiến trình tạo báo cáo phân tích.
- Sửa và đóng bug [BUG-0002](BUGS.md#bug-0002). Đã xác minh API tạo và lấy báo cáo coaching hoạt động bình thường, trả về HTTP 200 OK.
- [Hồ sơ và kết quả review X.03](../tasks/X.03.md)

## X.02

2026-11-19 · Đồng bộ test tua video với hợp đồng của adapter.

- Cập nhật assertion trong `frontend/verify-pickleiq-integration.mjs` cho phù hợp với hợp đồng của `resolveFeedbackSeekSeconds` (lùi 1.0 giây có chủ đích so với mốc hiển thị để người dùng quan sát diễn biến trước chạm bóng).
- Bổ sung assertion kiểm tra mốc hiển thị sự kiện gốc (`sourceTimestampSeconds === 12.4`) và ca kiểm thử biên sát đầu clip (`timestamp_s = 0.5` được chặn dưới tại `0s`).
- Sửa và đóng bug [BUG-0001](BUGS.md#bug-0001). Toàn bộ test tích hợp (`verify-pickleiq-integration.mjs`), test overlay (`verify-overlay-draw.mjs`) và build frontend (`npm run build`) đều thành công.
- [Hồ sơ và kết quả review X.02](../tasks/X.02.md)

## X.01

2026-11-19 · Thiết lập quy trình agent cho PickleIQ.

- Đặt hướng dẫn agent trong Git root của PickleIQ. Thêm mẫu hồ sơ task và các sổ theo dõi trạng thái, bug và quyết định kỹ thuật.
- Kiểm tra liên kết, lệnh và nội dung hướng dẫn frontend đã di chuyển. Script xác minh overlay chạy đạt. Ghi nhận lỗi có sẵn trong script xác minh tích hợp. [BUG-0001](BUGS.md#bug-0001)
- [Hồ sơ và kết quả review X.01](../tasks/X.01.md)
