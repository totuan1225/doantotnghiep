# X.64 — Giữ đuôi bóng cuối pha6 đến lần nảy thực tế

Trạng thái: `DONE`, 2026-12-08. BUG-0074/0075 đã VERIFIED và CLOSED sau review.

## Phân tích và phạm vi

Người dùng đã yêu cầu sửa sau audit chỉ đọc X.63; giới hạn chưa sửa của lượt trước không còn áp dụng cho task này. BUG-0074 đã xác nhận: playback/player end3448/1:54,933 vàball_end3433/1:54,433 cắt trước lần bóng nảy3474/1:55,8. Video/Pass2 nguồn vẫn có đủframe vàảnhbounce3474; không có thêm lượtđánh được khẳngđịnh sau3448.

Giữ25pha,đầu3042,correctionpha7/13/drop16/24/25 vàphysicalIDsv15/rawball/visual/pose/sourcevideo/7clipkhác. Không thayheuristic toàncục chỉtừmộtca; không kéo hếtcoarsewindow3042–4282 vì sẽnuốt cả khoảngnghỉ vàpha7. Đã đọc AGENTS,X.63 vàcơchếreviewed_spans context_span;task lõi khôngnhậpmã/model/dữliệungoài/khôngcópickleball-unified.

## Kế hoạch trước mutation

1. Snapshot/fingerprint mới. Thêm analysis_review edit source_spans=[[3042,3448]],context_span=[3042,3474],replacement3042–3474 với ball_end/player_end3474. Evidence nguồn tạiX.63/raw3474/cropbounce,giữauthority/các reviewđãcó. Đây làextensionđượcaudittrongprocessedwindow864–5070,khôngoverlappha7start3834.
2. Stage API/readiness/heatmap/export dùngcùngbounds; giữ24range còn lại tuyệtđối. Rebuildcontacts/localreport/stats theo range mới,giữIDeventkhớp vàeventsngoàipha6;đốichiếu cácứngviên mới với nguồn. KhôngCV/LLM hoặc tạođiểmbóng/pose giả. Alloverlays/profiles/confirmations/source/refine/7clip khác phải bấtbiến.
3. Tests reviewed extension/publication/heatmap vàadapter/renderer/playback phùhợp;reviewstagedtrướcpublishatomicvớiguardfingerprint. Rollbackguarded từbefore.db;không thaytoànDB.
4. Browser25thẻ,pha6duration14,4s/end1:55,8;head3473/3474 vàplayer tớiend,canvastrốngsau3474ởfullvideo;auto-skiprallyonly phảiđợiqua3474rồimớiđếnpha7start3834. Kiểmcorrections7/13/drop16vàfeedback khôngdínhđoạnloại. ĐóngBUG-0074 sauverified/review.

## Tiêu chí

- Xem được đuôi/landing3474 thay vì nhảy tại3448;dừng khiđãhếtđiểm,khôngkéo sangnhặttrả/chờgiao.
- Video,ball/playerbounds vàthốngkê nhấtquán;25pha và24range khác/IDs/sourcegiữnguyên.
- Snapshot/rollback/tests/browsercóbằngchứng,khôngclaimphụchồi mọi detectiongap hoặcđộchínhxácmodel.

## Nhật ký

- Đã đọc lại plan/code2026-12-08 trước triển khai;chỉthay metadata/derived trongstagingmộtclip,khôngsửaruntime.
- PLAN_READY→IN_PROGRESS sauđọccontext_span vàbằngchứngX.63;giữ25pha vàsnapshotnguồnhiện tại91eb8845… .
- Stageđầu đạtboundary3474 nhưngreviewcontactdelta phát hiệnBUG-0075 trước publish:re-detect làmserve3050mất,peak3447→3450,thêmcandidate3105yếu dùrawkhôngđổi. Chưaápdụngbảnnày. Cậpnhậtkếhoạch: extensionđuôikhôngcónewindependentstroke nên giữtoàn365contacts/IDs từsnapshot;tailproposal3450chỉdịch3frame soP4/3447,khôngtínhthêm. Stagefreshrepair-v2,assertkhôngcótailproposalđộclập,report/heatmap/exporttínhlạitheorange mới. Khôngsửadetectorhoặcbịađiểmbóng.
- Stagev2PASS: API/readiness/heatmap cùng3042–3474 vàball/player/trajectory_end3474;25pha/24range khác vàexcludedrangesđãreviewkhớptrước. Toàn365contactrows/IDsnguyêntrạng;report8tips,khôngCV/LLM. Newtailproposal3450cùngP4cáchold3447=3frame,khôngcóstrokemớiđộclậpđểthêm. Rawball/ball_visual/pose/IDsv15/profile/reference/refine/sourcefile và7clip khác bấtbiến.
- 68pytest reviewed_spans/refined_bounds/player_heatmap/identity_repair và5NodefixturesPASS; clipdraw-audit xácnhận2head3473/3474khớpvisual,cácframe3475/3480/3500khôngball/playerbounds. Đãreviewstagedv2/script/contactsdelta trước publish. Sourcefp91eb8845…→stagev2aae918efe287f9f526a2e064b02d6b6388c7ec2a3b30944da398784ab5d24f91. Snapshot/rollbackguardởignoreddata/debug/x64/repair-v2;stageđầuchỉlưulàevidence,khôngpublish. IN_PROGRESS→IN_REVIEW.

## Review và nghiệm thu

- Đã publish atomic bản `repair-v2`, có guard fingerprint và snapshot/rollback cho riêng clip. Live API có 25 pha; pha 6 là 3042–3474 (1:41,4–1:55,8), dài 14,4 giây. `ball_end_frame`, `trajectory_end_frame` và `player_end_frame` đều là 3474. Thẻ hiển thị làm tròn thành 1:41–1:56. Giữ nguyên 24 khoảng còn lại và các đoạn đã loại.
- Chrome thực tế vượt 11 nhóm kiểm tra: chọn pha, adapter/API/heatmap, sáu frame nguồn, playback qua mốc cắt cũ, auto-skip cuối pha và nhận xét. Video vẫn ở pha 6 tại 115,137 giây; chỉ sau mốc 115,8 mới chuyển đến pha 7, ghi nhận 127,860 giây. Frame 3473/3474 có đầu bóng đúng tọa độ visual đã lưu; canvas tại 3475/3480/3500 trống. Đã xem ảnh `tracking-3474.png` và `tracking-3475.png` để đối chiếu.
- Sau publish và browser review, fingerprint live khớp bản stage `aae918efe287f9f526a2e064b02d6b6388c7ec2a3b30944da398784ab5d24f91`. Toàn bộ 365 contact rows/IDs, overlays, hồ sơ/xác nhận danh tính, hash refine, stat file nguồn và fingerprint của 7 clip khác giữ nguyên. Report có 8 nhận xét; không có nhận xét trong đoạn chuyền bóng đã loại.
- Các lệnh đã chạy: từ `backend/`, `.\.venv\Scripts\python.exe -m pytest app/rallyanalysis/tests/test_reviewed_spans.py app/rallyanalysis/tests/test_refined_bounds.py app/rallyanalysis/tests/test_player_heatmap.py app/tests/test_identity_repair.py -q` → 68 passed. Từ Git root, `node frontend/verify-pickleiq-integration.mjs`, `node frontend/verify-overlay-draw.mjs`, `node frontend/verify-playback-seek.mjs`, `node frontend/verify-player-heatmap.mjs`, `node frontend/verify-rally-feedback.mjs` và `node data/debug/x64/draw-audit.mjs` → PASS.
- Script browser: từ `backend/`, `$env:PYTHONPATH='.'; .\.venv\Scripts\python.exe ../data/debug/x64/review.py`. Evidence cục bộ nằm trong ignored `data/debug/x64/browser.json`, ảnh tracking và `repair-v2/{manifest,published}.json`. Đã đọc script/staged delta và toàn bộ diff tài liệu thuộc task; không đổi runtime/frontend nên không cần build hoặc restart. Hai server ứng dụng được giữ chạy.
- BUG-0074 được xác minh bằng playback/ảnh cuối pha; BUG-0075 được xác minh bằng 365 contact rows giữ nguyên ở stage và live. Đóng cả hai sau review. Đây là correction pha 6 theo nguồn đã audit, không phải sửa thuật toán cắt pha toàn cục; các khoảng thiếu detection vẫn không được nội suy giả.
