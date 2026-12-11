# X.65 — Loại đoạn nghỉ bị nhận thành pha 8

Trạng thái: `DONE`, 2026-12-09. BUG-0076 đã VERIFIED và CLOSED sau review.

## Phân tích

Người dùng báo pha 8 không có đánh bóng, ảnh nguồn tại frame 4503. Kết quả hiện tại của `videopick7.mp4` có 25 pha; pha 8 là 4424–4519 (2:27,47–2:30,63), serve_gate_score 0,4584. Pha trước 3834–4158, pha sau 4688–5104. Cần đối chiếu video quanh đoạn này trước sửa. BUG-0076 được ghi trước mutation.

Đã đọc AGENTS, spec và X.62/X.64. Đây là sửa kết quả phân đoạn trong lõi PickleIQ, không nhập code/model/dữ liệu repo ngoài, không có đường dẫn pickleball-unified cần ánh xạ. Giữ mọi thay đổi working tree hiện có và các correction trước, nhất là pha 6/7/13 và đoạn chuyền bóng đã loại.

## Kế hoạch

1. Audit ảnh nguồn 4350–4680, đối chiếu overlays/refine/contacts để xác nhận đoạn chờ hoặc trả bóng. Không kết luận chỉ từ score hay thiếu detection.
2. Nếu đúng như người dùng báo, append analysis_review với source_spans=[[4424,4519]], segments=[] vào đúng label nguồn. Snapshot/stage/guard fingerprint và rollback riêng clip; giữ raw overlays/physical IDs/refine/source/các clip khác.
3. Stage API/readiness/heatmap cùng 24 khoảng; summary/export tiếp tục dùng tập con đủ coverage theo hợp đồng get_analyzable_rallies. Chỉ loại contact thuộc pha bị loại, giữ nguyên rows/IDs của pha khác; tạo lại report/stats bằng local templates, không CV hoặc LLM.
4. Review stage, chạy tests reviewed_spans/heatmap/publication và Node fixtures. Publish atomic sau khi các kiểm tra đạt. Browser kiểm 24 thẻ, pha 8 mới bắt đầu4688, canvas trống trong4424–4519 ở toàn video, auto-skip pha7→pha8 mới, không còn tip/heatmap/contact trong đoạn loại.

## Tiêu chí nghiệm thu

- Đoạn nghỉ không còn xuất hiện như pha thi đấu hoặc đóng góp nhận xét/thống kê.
- 24 khoảng còn lại và IDs giữ nguyên; corrections cũ/rawball/pose/physical IDs và các clip khác không đổi.
- Có evidence audit, stage, tests, browser và rollback guarded trước đóng bug.

## Nhật ký và tự review

- 2026-12-09: xác định chính xác pha 8 từ API và readiness; chưa đổi dữ liệu live.
- Đã xem source4350–4670 step10: P1 áo đỏ đi từ biên trái sang vị trí gần lưới, P2 chờ cuối sân; không có lượt thi đấu trong4424–4519, khớp phản hồi người dùng. Refine nhận contact149,367s/landing1,0 dù flight0/rally_evidence0/netcrossings0; gate0,4584 vượt ngưỡng0,25 nên giữ. Pass2 đoạn này có96frame nhưng không world/obs thật, bộ lọc bảo thủ giữ vì thiếu quan sát, không thể suy đoạn chết chỉ từ thiếu bóng.
- Chốt correction bằng review nguồn cụ thể, không đổi ngưỡng toàn cục hoặc xóa các pha ngắn hợp lệ khác. Có13contact candidates trong đoạn bị nhận nhầm. Đọc lại kế hoạch/code2026-12-09; ANALYZING→PLAN_READY→IN_PROGRESS trước stage. Giữ nguyên mọi contact ngoài pha này, tránh normalization drift đã phát hiện ởX.64.
- Stage repair-v2 PASS:25→24pha, toàn bộ24rally rows/readiness IDs khớp siblings cũ, pha8 mới4688–5104. Heatmap4424–4519 rỗng, contacts365→352, giữ nguyên352rows/IDs ngoài đoạn;report8tips không cótip trong đoạn loại. Refine/source/overlays/profile/confirmations và7clip khác giữ nguyên. Stage đầu dừng ở assertion thứ tự excluded (chưa publish); bảnv2 so sánh theo start_frame, không đổi nội dung review.
- 54pytest reviewed_spans/player_heatmap/identity_repair và5Nodefixtures PASS. Đã đọc toàn stage/publish/browser scripts vàreview delta trước publish. Fingerprint nguồn aae918efe287f9f526a2e064b02d6b6388c7ec2a3b30944da398784ab5d24f91 →stage aea4c40fe167f078e6b96d6f2c5cee1363c710d8e8de4921b6bf3269aa1b595f. Snapshot/before/staged/manifest vàrollback guarded nằm ởignored data/debug/x65/;không sửa runtime/frontend,không cần build/restart.
- Publish atomic reviewed_labels=True đạt; live fingerprint khớp stage, cả7clip khác giữ nguyên. Kiểm toàn bộ bảng stage ngoài rally_labels/contact_events/coaching_reports khớp snapshot. Summary/export cùng19pha đủcoverage (trước20, loại đúng pha8);24pha là danh sách khoảng đã nhận, không đồng nghĩa mọi khoảng đều đủcoverage cho metrics. Giữ nguyên hợp đồng readiness, không đổi các khoảng stale ngoài phạm vi.
- Chrome8nhóm đã đạt: API/adapter/UI24pha, pha8 mới4688–5104/2:36–2:50 dài13,9s vàseek156,286667s; khôngtips/heatmap ởđoạn loại. Source4424/4475/4503/4519 đều canvas trống/khôngactivephase. Auto-skip từcuối pha7 chuyển thẳng đếnpha8 mới tại156,387911s. Tổng8feedback khớp report; corrections pha6/7/13 vàtấtcả24siblings giữ nguyên. Đã xem ảnh excluded-4503.png vànew-phase8-live.png. Harness ban đầu có sai port/Unicode stdout, không phải lỗi sản phẩm; dữ liệu evidence được lưu sau toàn bộ assertions.

## Bằng chứng và khôi phục

- Từbackend: `.\.venv\Scripts\python.exe -m pytest app/rallyanalysis/tests/test_reviewed_spans.py app/rallyanalysis/tests/test_player_heatmap.py app/tests/test_identity_repair.py -q` →54passed. Năm scripts Node integration/overlay/playback-seek/player-heatmap/rally-feedback →PASS.
- Ignored `data/debug/x65/`:audit.py/context-*.jpg/api-before/readiness-before/entries;stage.py/publish.py/rollback.py;repair-v2/before.db,staged.db,manifest.json,published.json,final-verification.json vàcác artifactAPI/report/export;browser.json vàhaiảnh đãreview.
- Rollback riêng clip: từbackend, đặtPYTHONPATH='.' vàchạy `../data/debug/x65/rollback.py`; publish helper chỉkhôi phục nếu live fingerprint cònkhớpstage,không thaytoànDB. Bảo toànraw overlays/ball_visual/pose/profile/reference/refine/sourcevideo vàcácclip khác.
- Đây là correction theo nguồn vàphản hồi người dùng cho đúng4424–4519, khôngclaim đã sửa classifier cho mọi đoạn chờ của video tương lai. Không commit/push hoặc gọiCV/LLM.
- Browser chạy cuối vớistdoutUTF8 exit0,8nhómPASS;auto-skip156,522261s,pha8 mớiđúng2:36–2:50. Đãreview toàn bộscript/artifact/diff thuộc task,54pytest/5fixtures vàpublication/livefingerprint đạt; khôngbugmở trongphạmvi. IN_REVIEW→DONE2026-12-09; [changelog](../tracking/CHANGELOG.md#x65--loại-đoạn-chờ-bị-nhận-thành-pha-8).

## Bug

- [BUG-0076](../tracking/BUGS.md#bug-0076) — đoạn chờ bị coi là pha 8.
