# X.62 — Loại pha16 là chuyền bóng qua lại khỏi phân tích

Trạng thái: `DONE`, 2026-12-08.

## Phân tích

Người dùng hỏi pha16 sau khi báo lỗi đường bóng/phân đoạn. Cần xem nguồn trước khi kết luận pha thật, trả bóng/chờ giao hoặc sai detection. Baseline X.61:8434–8623 (4:41,13–4:47,43),ball/trajectory_end8588,player_end8623; visual38frame vàgap8480–8556. Chưa coi đây là bug chỉ từ số coverage.

Đã đọc AGENTS và hồ sơ X.61, giữ corrections pha2/3/4/7/13/24/25,rawball/pose/IDsv15 và7clip khác. Task lõi không nhập code/model/dữ liệu repo ngoài, không có đường dẫn pickleball-unified.

## Kế hoạch trước thay đổi

1. Audit source quanh4:40–4:49 và frame chi tiết lúc giao/cuối điểm, đối chiếu API/rally events/ball_visual. Hỏi người dùng đang thấy lỗi nào nhưng tiếp tục đọc nguồn độc lập.
2. Nếu có bug xác nhận, ghi bug và chốt fix/bounds theo ảnh trước sửa. Ưu tiên cơ chế review/metadata hiện có nếu là phân đoạn; nếu detector/render sai thì xác định đúng tầng và test trước khi đổi. Không biến bóng đoán thành observed.
3. Mọi mutation có snapshot/fingerprint/stage/rollback mộtclip; giữ raw/identity/các pha khác, rebuild derived nếu bounds đổi. Chỉ publish sau review và kiểm tra browser/sourceframe/auto-skip/overlay. Nếu không cần sửa, giải thích bằng mốc nguồn và ghi audit đã kiểm tra.

## Tiêu chí

- Giải thích được pha16 bằng hình ảnh nguồn cụ thể; sửa lỗi xác nhận trong phạm vi.
- Không cắt mất cú thật hoặc phân tích trả bóng/chờ như một lượt đánh.
- Đường bóng và cutoff khớp dữ liệu/nguồn, không chỉnh diện mạo để che thiếu detection.
- Giữ các corrections/identity/clip khác; có bằng chứng kiểm tra và rollback nếu sửa dữ liệu.

## Nhật ký

- Bắt đầu audit2026-12-08,chưa đổi runtime/data; câu hỏi làm rõ đã gửi song song.
- Đã xem source8370–8700 step15,crops8428–8473/8460–8514/8515–8569 vàcontact8478–8502 step2. P3 ởcuối sân gần phải đánh bóng khoảng8446–8449 (4:41,5–4:41,6);P1áođỏ sân xa trái hạvợt/thu bóng khoảng8480–8494, sauđó bóngđượcđưavề vàP3cúinhặt ở8595–8625. Không dùng nhãnserve_gate hoặc ảnhcúnhặtđểkếtluậnchắc chắn toànđoạn làpha thiđấuhợp lệ haytrảbóng.
- Data overlay cóvisualchuỗigiao8453–8479,sauđómấtdấu8480–8556 (4:42,67–4:45,20),rồinhậnlạibóng8557+. Đây là thiếu dữ liệu bóng trongđoạn,khôngphảifalsecut3974nhưpha7. Endplayback/player8623 giữcảđoạncúinhặt;ballcut8588khôngđồngnghĩavớiđiểmkếtthúcphađượcnguồnchứngminh.
- Đã hoàn thành phần độc lập đọc/đối chiếu,không sửa dữliệu vìcâu hỏihiệntạichưachỉrõngười dùngmuốnkiểmtra lỗi đườngbónghaynhậnnhầm trảbóngthànhpha. Câu hỏiasync đangchờtrảlời; chưachốt replacement/drop hoặcclaimfix. Evidence ignoreddata/debug/x62/context-*.jpg,near/far/return/contact-*.jpg vàapi/readiness/entries.json. Chưa córuntimechange đểchạytest/build;documentationdiffcheck.
- Người dùng đã xác nhận rõ cảbằngtextvàảnhframe8484: đây chỉlà chuyềnbóngqua lại,khôngphải mộtpha thiđấu. Chốt loại toàn8434–8623 bằng analysis_review segments=[]; không chỉcắtđuôi hoặc tôliềnđườngbóng. 26→25pha,pha17cũthành16; giữ sourceframe/IDs25pha còn lại vàmọicorrection trước.

## Kế hoạch thực hiện đã chốt

1. Ghi BUG-0073 trước mutation, dùng snapshot/fingerprint mới, append reviewdrop exactcandidate8434–8623 vào labelnguồn đúngwindow; lưu provenance ảnhnguồn vàxácnhậnngười dùng trongreason/reviewevidence. Không đổi authority/manual label hay thuậttoán global chỉtừmột vídụ.
2. Stage25pha/readiness/export/heatmap; contact vàAIfeedback không còntrong8434–8623,giữIDs/contentscontactngoàiđoạn. Rebuild localreport/stats/export,khôngCV/LLM. Overlay/rawball/physicalIDv15/profile/reference/sourcefile và7clipkhác phải bytes/fingerprintkhớp snapshot.
3. Tests reviewed_spans/heatmap/publication vàNodeadapter/bounds; reviewstagedtrước publishatomic guarded. Rollback oneclip từbefore.db nếu livefingerprintcònkhớpstage. Browser25thẻ,16mớibắtđầu8748,canvastrốngở8484 trongfullvideo,auto-skip từcuốipha15 thẳngđến8748,khôngAI tip ởđoạnloại;correctionpha7/13/24cũgiữ.

- Đã đọc lại plan/cơchế reviewed_spans vàAPI groupwindows2026-12-08 trước sửa. Emptysegments đổi window thànhrejected nênfrontendkhôngfallbackhiệnlạiđoạnloại. PLAN_READY→IN_PROGRESS; chỉstage datareview mộtclip,khôngđổi runtime/thuật toán hoặc ghi usernotes.
- Stage PASS: drop8434–8623,26→25rallies/readiness; array25rallies còn lại khớp tuyệtđối25siblings cũ,16mớistart8748. Heatmap đoạnloại intervals=[],khôngcontacts/tips trongkhoảng. Contacts384→365,365IDgiữlại,ngoàiIDpha bịloại không đổi;reportlocal8tips (tipcũtrongđoạnđãloại,cóthểchọnứngviênhợplệkhác),khôngLLM.
- Snapshotbefore.db/staged.db/manifest cóguardrollbackignoredx62/repair. Sourcefingerprint0f87d3d1…→stage91eb8845d817c998f5b24588a466ee837397667a739cf795eaa7e500e4b7d6be. Overlays/rawball/ball_visual/pose/physicalIDv15/profile/reference/sourcefile/refine và7clip khác khớpbyte/fingerprint. Đã reviewscript/stageddata trướcpublish,5nodefixturesPASS. IN_PROGRESS→IN_REVIEW.
- 54pytest reviewed_spans/player_heatmap/identity_repair PASS;5Nodefixture scripts adapter/overlay/playbackseek/heatmap/rallyfeedback PASS. Không đổi runtime/frontend nên khôngbuild/restart/CV hoặc gọiLLM. Publication atomic reviewed_labels=True PASS,livefingerprint91eb8845…khớpstage sau browser;7DBclip khác vàraw/IDs khôngđổi.
- Chrome8nhóm PASS: API/adapter/UI đều25pha,khôngtip/heatmap trong8434–8623;25rallyrows khớptoànbộsiblingscũ,16mới8748–8964. Bấm16 mới seek291,62s,thẻ4:52–4:59/7,2s. Fullvideo8434/8484/8570/8623 canvastrống vàkhôngactivephase; đãxemảnh8484khôngcònball/playertracking. Auto-skip từcuối15 quađoạnchuyềnbóngđến16mới tại292,004837s.8tips mới phânvàođúngcácphasống,khôngcònnhậnxét đoạnloại.
- Đã review toànscript/diff thuộc task vàstaged/liveartifacts; BUG-0073 VERIFIED→CLOSED,khôngbugmởtrongphạmvi. Cậpnhậtchangelog/status,IN_REVIEW→DONE2026-12-08. Khôngcommit/push;server5173/8420 giữchạy.

## Bằng chứng và khôi phục

- `python -m pytest app/rallyanalysis/tests/test_reviewed_spans.py app/rallyanalysis/tests/test_player_heatmap.py app/tests/test_identity_repair.py -q` từbackendvenv:54PASS. Node5scripts `frontend/verify-pickleiq-integration.mjs`, `verify-overlay-draw.mjs`, `verify-playback-seek.mjs`, `verify-player-heatmap.mjs`, `verify-rally-feedback.mjs` trongcùngthưmục:PASS. `git diff --check` cho docs task/status/bugs/changelog PASS.
- Ignored `data/debug/x62/`:sourcecontext/crops/entries/api/readiness;user-confirmation.json;stage.py/publish.py;repair/before.db/staged.db/manifest/published/refined/heatmap/summary/export vàrollback.py;browser.json/excluded-8484.png/new-phase16-live.png.
- Rollback mộtclip bằngsnapshotbefore.db chỉkhi currentfingerprintkhớpstage,khôngthaytoànDB hoặcrawauthority; scriptguardedrepair/rollback.py. Khôngsửathuậttoántoàncục: đây làloạicandidateđượccảnguồnảnhvàngười dùngxácnhậnchuyềnbóng,khôngclaimmọiđoạnchuyềnbóngsau nàyđềutựnhậnra.
