# X.61 — Đường bóng ổn định hơn và tắt khi hết điểm

Trạng thái: `DONE`, 2026-12-08.

## Phân tích

Người dùng vẫn thấy lúc có/lúc mất đường bóng và vệt bóng còn hiện sau điểm. X.60 chỉ sửa đuôi pha13; cần kiểm tra đường dữ liệu/renderer và các pha khác của videopick7, không coi correction một pha là đã sửa detector. Đã đọc AGENTS, FRONTEND_GUIDELINES, BALL_DETECTION và mã ball_recovery/trajectory_display/overlayDraw/VideoPreview. Không dùng repo/model/dữ liệu ngoài; task lõi, không có đường dẫn pickleball-unified.

## Kế hoạch audit trước sửa

1. Baseline toàn26pha: thống kê nguồn ball/visual, khoảng mất dấu, ball/trajectory/player bounds và ảnh nguồn quanh các đuôi/đoạn mất dấu. Hỏi thêm mốc cụ thể nhưng tiếp tục audit độc lập. Snapshot/fingerprint trước mutation.
2. Chốt nguyên nhân và thay đổi runtime/data dựa trên ảnh. Phục hồi chỉ từ ảnh đo; không tăng gap/đoán điểm hoặc dùng đường mượt để thay detection. Tách state current ball/đuôi/đã chết, giữ cutoffs theo frame nguồn. Chốt kế hoạch chi tiết trước sửa.
3. Nếu đổi visual-only: stage ball_visual cho clip báo lỗi, giữ raw ball/world/events/pose/physical IDs và các review. Nếu thay terminal display: giữ độc lập với playback/contacts, test không cắt rally đang sống khi detection mất. Nếu phải sửa khoảng pha thì audit ảnh và đồng bộ derived riêng.
4. Regression có nghĩa cho ca lỗi; build/browser thực hai chế độ, seek/pause/rates/fullscreen, /testing nếu renderer dùng chung. So trước/sau cùng frame và clip hồi quy; publish mộtclip guarded có snapshot/rollback. Báo rõ đoạn thực sự cải thiện và giới hạn quan sát.

## Tiêu chí

- Các ca mất/nhận nhầm/đuôi sau điểm đã tái hiện có ảnh nguồn và bản sửa kiểm chứng, không bịa measured point.
- Không vệt xuyên pha/ngoài cutoff; không cắt cú đang sống chỉ vì tạm mất dấu; không giảm thành chỉ ẩn hết bóng.
- Giữ corrections pha2/3/4/13/24/25, rawball/IDsv15/metrics và clip khác khi không thuộc thay đổi.
- Evidence/tests/browser và rollback đầy đủ; không claim chính xác tuyệt đối hoặc mọi frame.

## Nhật ký

- 2026-12-08: bắt đầu audit, chưa sửa runtime/data. Đã hỏi mốc bị lỗi để đối chiếu bổ sung; không phụ thuộc trả lời để tiếp tục.
- Người dùng xác nhận pha7. Ưu tiên source3724–4282 (2:04–2:23), trajectory_end3974 (2:12,467) khác ball_end4149/player_end4282. Baseline26pha đã lưu, có gaps dài và observed visual chiếm phần nhỏ; không diễn giải coverage thành accuracy. Phải xem toàn pha7 để phân biệt bóng còn sống/trả bóng và điểm nhận nhầm.
- Source sheets toànpha và step3 xác nhận P3 sân xa trái giao khoảng3843–3846, P1 trả3880; vẫn đánh ở4000/4080/4134–4143. Cú cuối P1 volley sang trái, bóng ra ngoài cột lưới ở4152–4158, các VĐV thả lỏng sau4161. Chốt reviewed span3834–4158 (2:07,8–2:18,6),ball/player_end4158,loại prefix3724–3833 và tail4159–4282. Không đổi rawball/IDs hoặc bỏ guard chỉ vì người qua vạch.
- Nguyên nhân mất đường: trajectory_display chỉ đưa obs/confidence cao vào terminal detector, loại bằng chứng bóng tiếp tục qua lưới sau3974; hai evt bounce3968/3974 bị coi là hai lần nảy không trả. Detector trên đầy đủ sub trảNone vì còn các đường bóng sau đó. Đây là false terminal giữa rally, không phải toàn bộ do thiếu model. Không cần thêm điểm giả hoặc nới gap renderer để sửa ca này.

## Kế hoạch triển khai đã chốt trước code

1. Sửa `backend/app/rallyanalysis/trajectory_display.py`: quan sát mạnh mới tạo terminal, nhưng toàn bộ hit/crossing còn lại được dùng để phủ quyết cắt sớm. Candidate từ observed chỉ chấp nhận khi terminal detector đầy đủ cũng xác nhận; rolling dùng full crossings làm veto. Fitted/weak sample không tạo cutoff mới. Thêm regression trong test_trajectory_display cho hit weak/obsfalse và hai return yếu sau bounce; giữ true terminal/rolling tests.
2. Lưu baseline runtime/script và snapshot trước thay đổi; dry-run trên26pha/cliphồi quy để chắc không lan cutoff. Chỉ thay bounds/provenance review pha7 và dựng lại derived trên snapshot; không re-runCV/LLM/pose,không thay ball_visual vì các điểm saucutđã có trong dữ liệu. Đo renderer trước/sau trên cùng liveframes3834–4158, kiểm tra bằng ảnh các điểm mới được hiện sau3974, không gọi đó là benchmarkdetector.
3. Publish reviewed labels/derived atomic mộtclip với fingerprint/rollback. Runtime phải được backendlive nạp; kiểm tra process/cổng trước restart nếu cần, không kill server khác. Verify API/newUI khôngcòncut3974 vàtailoutsideẩnngay4159;ảnh ballhead3975+/cú cuối,toggleball/players,2mode/rates/fullscreen,/testing smoke và25range/corrections/7clip khác giữ nguyên.

- Đã đọc lại kế hoạch/code2026-12-08, lưu3baseline ignored x61 trước sửa. PLAN_READY→IN_PROGRESS. Quyền đọc processquaCIM bị từchối; sẽ kiểm tra bằng công cụ processđượcphép/health thực tế, không cần nângquyền để sửa code hoặc stage.
- Runtime đã thêm full-evidence veto cho terminal/rolling;4regressions mới PASS, tổng91pytest và6nodefixtures/build/compileall PASS. Không có pyflakes trongvenv (lệnh báo No module named pyflakes); đã review biến/import và chạy compile/tests, không cài thêm dependency. psutil đọc được server command uvicorn8420--reload, không restart thủ công.
- Dry-run26pha: chỉ pha7 cutoff3974→4149 trước datareview;25pha khác giữ nguyên. 7clip holdout/116rallies:4clip thay displaycut muộn hơn (vd3oick hai bản pha2:6548→6572;original1 pha9:6033→6036;original1.1 pha10:7075→7150),không thay data/playback. Đã xem ảnh3sceneholdoutold/new: tạicutcũ vẫn đang đánh, không có bằng chứng điểm đã kết thúc; không dùng holdout để chỉnh ngưỡng. vdpick6/25pha không thay cutoff. Vì runtime dùng chung, không claim mọi API displaycut của7clip khác bất biến, chỉ fingerprint/data bất biến.
- Stage target PASS:3834–4158/allcutoffs4158,26pha và25range khác/corrections13/24/25 giữ nguyên;heatmap chỉinterval3834–4158,removedprefix/tail rỗng. Contacts400→384,384ID giữ lại, thay đổi trongpha7;localreport8tips khôngLLM. Toàn bộ overlays/ball_visual/pose/physicalIDv15/profile/reference và7clip khác bytes/fingerprintkhớp before. Stage fingerprint0f87d3d1fe110477e850bae43de990c02ff2a0dbc0def986a2a1be31d7cbd79e.
- Renderer cùng325sourceframes3834–4158:head70→148,trailframes115→246;78head được hiện lại saucut3974,không tạo thêm điểm.7sampleheadtrùngtọađộvisualđãlưu,6frameprefix/tailkhôngvẽ. Đây là coveragehiểnthị của các điểm sẵn có,không phải đo accuracydetector. Đoạn4017–4073 còndetectiongap/lob cao,ảnhgap7 đãxem; khôngbịađường quađoạnkhôngđủquan sát,khôngclaimdetectorhếtmọigap.
- IN_PROGRESS→IN_REVIEW: đã reviewcode/data/script và sourceend. Tiếp tục publishatomic/backendlive/browserthực; có snapshot/guardrollback ởignoreddata/debug/x61/repair/.
- Publish PASS nguồn df6aafef…→0f87d3d1…; API8420 qua5173 trảđúng3834–4158/allcutoffs4158 chứngminh server đãnạp runtimefix. Fingerprint sau browserkhớp stage; raw/ball_visual/IDv15 và7DBclip khác giữ nguyên. Export/heatmap/8tips/26phaseđồng bộ.
- Browser seek8frame/toggle/4rates đãPASS trước bướcfullscreen; ảnh3977/4159 đãxem:headbám điểmnguồn lúc đánh,canvastrống ngay saucut. Fullscreen trong headless cần Browser.setPermission(fullscreen,allowWithoutGesture) cho profilekiểmtra riêng; saucấp permission,resume kiểmhead4088 trongfullscreen vàauto-skip138,6→Pha8/147,501701s PASS. Đang chạy lại scriptđầys đủ artifact. Không đổi permissionứngdụng/tài khoản hoặc codefrontend.
- Lần browserđầu khôngvàođược5173 vìfrontendserver đãdừng; netstat xácnhậnbackend8420cònchạy. Đã khởi động lại frontend bằngnpm run dev:frontend trong processhidden riêng (port5173),khôngkilldịchvụkhác. Ghi rõ đây làđiềukiện môi trường review,khônggánlỗi cache/video.
- Browserfinal PASS: kiểm lại4rate có recordframe/time (0,25→3995;0,5→3996;1→4004;1,5→4010),head4088 trongfullscreen,thoátbằngcontrolUI vàauto-skip→Pha8/147,962693s. Artifactbrowser.json ghép bằngchứng8sourceframe/toggle đãđạtởruns trước và4rates/fullscreen/autoskip chạycuối; khôngclaim7JSONitems làtoànbộcasetest. Harness đãsửa doubleclickfullscreen gâytransitionrace vàselectorUnicodebịmãhóa khi pipePowerShell,khôngsửaứngdụng đểkhớptest. /testingadminsmoke tải8clip/Pass1controlsPASS,cótesting.txt/png.
- Đã review toàn bộ incrementalruntime/testdiffso với2baseline vàscript/stagedreviewdata;91pytest/6fixtures/build/compilePASS,gitdiffcheckPASS. BUG-0071/0072 VERIFIED→CLOSED cho falsecut/đuôi pha7 đãxácminh. Khoảngthiếudetection/lobkhôngđượccoiđãsửa,phầnrecovery/benchmarkrộngtiếptụcX.39hiệncó. CậpnhậtBALL_DETECTION/DEC-0029/changelog/status,IN_REVIEW→DONE2026-12-08,khôngcommit/push.

## Bằng chứng và khôi phục

- Runtimefiles: `backend/app/rallyanalysis/trajectory_display.py`, `tests/test_trajectory_display.py`; không đổi frontend hoặc detector/pose. Build chạy thànhcông77modules; khôngthêm dependency.
- Backend91tests: `python -m pytest app/rallyanalysis/tests/test_trajectory_display.py app/rallyanalysis/tests/test_reviewed_spans.py app/rallyanalysis/tests/test_refined_bounds.py app/rallyanalysis/tests/test_player_heatmap.py app/tests/test_identity_repair.py -q` từbackendvenv. Pyflakes khôngcó trongvenv; compileall vàmanualreview đãlàm,khôngclaimlintPASS.
- Frontend6scripts: `verify-pickleiq-integration`, `verify-overlay-draw`, `verify-playback-seek`, `verify-video-frame-clock`, `verify-player-heatmap`, `verify-rally-feedback` trongfrontend/*.mjs. `npm.cmd run build` PASS.
- Ignored `data/debug/x61/`: baseline26rallies,rawentries,context/source/crops/holdoutảnh;renderer-comparison.json,holdouts.json,browser.json/browser-partial.json,tracking-*.png,testing.txt/png;repairmanifest/before.db/staged.db/refined/readiness/heatmap/export/published vàguardedrollback.py.
- Rollback data dùngsnapshotbefore.db chỉkhi livefingerprintcònkhớp stage; khôngthaytoànDB. Runtime rollback chỉincrementaldiffX.61,giữcácsửa cósẵn; backuptrajectory_display.before.py cótrongignoredx61. Data rollbackđơnthuầnkhôngđảo runtimefull-evidenceveto.
- Giới hạn: đây là sửa false terminal vàmetadata pha7 cóảnh,khônghuấnluyệnmodelhoặcphục hồi4017–4073. Không hứađườngliềnmọiframe/accuracy100%; không đổi độchínhxáccủa rawcontact/pose bằngđiểmvẽđẹp.
