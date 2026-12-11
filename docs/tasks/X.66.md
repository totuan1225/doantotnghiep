# X.66 — Sửa đầu và cuối pha 20 của videopick7

Trạng thái: `DONE`, 2026-12-09. BUG-0077–0080 đã VERIFIED và CLOSED sau review.

## Phân tích

Người dùng báo pha 20 (sau X.65, video còn 24 pha) bắt đầu trong đoạn trả bóng và kết thúc trước khi đánh xong. Ảnh tại frame 11072, thẻ 6:03–6:12. Mục tiêu xác định lượt giao và điểm kết thúc bằng video nguồn, sửa cả playback, bóng/người và dữ liệu phân tích liên quan.

Đã đọc AGENTS, X.65/X.64 và helper reviewed_spans. Đây là sửa lõi PickleIQ, không nhập mã/model/dữ liệu repo ngoài, không có đường dẫn pickleball-unified. Giữ thay đổi working tree, corrections cũ và mọi clip khác.

## Kế hoạch trước sửa

1. Đọc API/readiness/refine/overlay; audit nguồn khoảng 5:58–6:24 và ảnh chi tiết quanh giao/cú cuối. Xác định bounds bằng ảnh, không dùng mất tracking làm bằng chứng kết thúc.
2. Ghi BUG-0077/0078; chốt review trim đầu và extension cuối trong processed window, không chồng pha kế. Snapshot/stage/fingerprint/rollback riêng clip; giữ rawball/ball_visual/pose/physical IDs/refine/source.
3. Stage 24 pha và 23 siblings bất biến. Loại contacts trong prefix trả bóng; giữ events/IDs trong phần không đổi. Chỉ thêm contact mới ở đuôi khi có dữ liệu thật và kiểm chứng nguồn, tránh normalization drift X.64. Tạo lại local report/stats/heatmap/export, không gọi LLM.
4. Test reviewed bounds/readiness/publication/heatmap và Node fixtures. Review trước publish atomic; browser kiểm đầu pha mới, giữ cú cuối, canvas tắt ngoài bounds, auto-skip đúng điểm kết thúc và các corrections cũ. Đóng bug sau bằng chứng live.

## Tiêu chí

- Không phân tích trả bóng trước giao; không chuyển pha khi lượt đánh chưa xong.
- Playback/ball/player/metrics dùng bounds đã audit, 24 pha và 23 ranges/IDs khác giữ nguyên.
- Có snapshot/rollback, tests, đối chiếu nguồn và browser; không tạo observation giả.

## Nhật ký và review

- 2026-12-09: bắt đầu đọc trạng thái hiện tại, chưa đổi dữ liệu live.
- Source10740–11460 vàcrops xác nhận P4 chuẩn bịgiao11050,thảbóng11063–11072,cúgiao11075;trướcđó làtrảbóng/đivịtrí. Pha kếtthúc bằngbóngnảyngoàibiênphải11177 (6:12,567),khôngphảicut11158. Chốt bounds11050–11177,ball/player_end11177;loại10883–11049.
- Pass2 thiếu11134–11333;nguồn đủhình. Label Pass1 kếtthúc11133 trongkhirefinepad đến11158. Helper review hiệncấm extensionngoài label nênkhôngthể chỉthêmmetadata. Kếhoạchbổsung trước code: cho phép contextngoàiwindow chỉkhi caller cungcấpOverlayReader vàđủtừngframe Pass2 trongtoànbộcontext;khôngtin bounds tựkhaitrongmetadata. Giữchặn overlap/stale/manual vàkhôngđổiautomaticthreshold.
- Tái chạyGPU Pass2 trongDBscratch/source riêng cho11040–11185 đểwarmup;chỉappend44frame đangthiếu11134–11177 vàgiữmọientry cũ. ĐốichiếuIDsv15 với4người thật/cácframe11133 vàảnhđuôi,tránhđảoP1–P4. Stage/proof yêu cầu dense10883–11177 sauappend. Thêmtesthelper/integration chặncoverage rỗng/gap/vàexternalcontextchưaxửlý.
- Đọc lại kếhoạch/code trước triểnkhai2026-12-09,PLAN_READY→IN_PROGRESS. GPU RTX3050 đãkhôi phục146frame scratch;44frame append đềuđủP1–P4,đốichiếu11133 boxes/nums khớp nguồn cũ. Ball_visual11165–11174/11177 khớpquỹđạo cuối;uncertain giữ nguyên,khôngnội suy thànhobserved.
- Helper/annotate/readiness6hồiquymới và90test liênquanPASS;5NodefixturesPASS. Stageđầu phát hiệnBUG-0079 trước publish:heatmap chưa truyềncontextcoverage nênbỏreview. Đã ghi bug trước sửa;thêmcoverage từsnapshotentries và2test dense/gap để3consumer đồngbộ. Dùngstagefreshrepair-v2,khôngpublishbản đầu.
- Reviewcontacts stagev2 phát hiệnBUG-0080:16wristpeaks gồmnhiềuchuyểnđộngchờ/chạy. Đã xemfarshots11090–11162/third11105–11145: chỉ2cú(P4giao11075/P2trả~11129),khôngcúthứba hoặcstrokemớiởtail. Chốtlọc giữ2measuredpeaks11076/P4,11133/P2 (khôngđổicoordinate/confidence/frame),serveP4theosource;giữ352siblings. Stagefreshrepair-v3trướcpublish,khôngclaim2timestampcandidate làGTcontactexact hoặcđãsửaaccuracyglobal.
- Stagev3PASS:24pha/23siblings nguyêntrạng;API/readiness11050–11177,trajectory_end11177,heatmapchỉ11050–11177,prefix10883–11049rỗng. Alloldpass2entries giữ nguyên,appendđúng44frames11134–11177;profile/confirmations/refine/source và7clip khácgiữnguyên. Contacts352→354 với2candidatesđãđốichiếu;report8tipskhôngởprefix. Fingerprint aea4c40f…→dca0c0a33153fb3bfbdf816089b4e0f58ed2a4851bcc9f5fec03628749d6629d.
- 92pytest gồm8regressionsmớiPASS,5NodefixturesPASS. pyflakeschưa cótrongvenv (No module named pyflakes),khôngclaimđãchạy. Đãreviewhelper/3callers/tests,stagev3/publish/rollback vàdelta;IN_PROGRESS→IN_REVIEWtrướcpublish. Khôngđổifrontend/build,khôngLLM hoặcghi model/nguồnclip vàoGit.

## Nghiệm thu trên dữ liệu live

- Đã publish atomic bản `repair-v3`, có guard fingerprint. Pha 20 đổi từ 10883–11158 thành **11050–11177** (6:08,333–6:12,567), dài 4,233 giây. `ball_end_frame`, `trajectory_end_frame` và `player_end_frame` đều là 11177. Giữ 24 pha, toàn bộ 23 khoảng/IDs còn lại và các corrections trước.
- Chrome vượt **15 nhóm kiểm tra**. Thẻ pha 20 hiển thị 6:08–6:13 / 4,2s; bấm chọn seek 368,353333s. API, adapter và heatmap cùng bounds mới; không có tip hoặc heatmap trong 10883–11049. Mười frame kiểm tra gồm prefix, giao, biên coverage cũ, phần tracking bổ sung, landing và sau điểm.
- Đã xem ảnh nguồn và ảnh live `tracking-10940.png`, `tracking-11177.png`, `tracking-11178.png`: prefix không có tracking; frame11177 có đúng P1–P4 và đầu bóng tại1525,85/832,91; từ11178 canvas trống. Nhãn chọn pha có dung sai ở frame sát ranh giới, còn canvas dùng bounds chính xác.
- Playback ở 372,211251s vẫn là pha20, đã qua mốc cắt cũ 371,933s. Chỉ sau lần nảy cuối372,566667s mới tự chuyển đến pha21; ghi nhận381,897735s. Tổng8feedback khớp report. Harness ban đầu gặp frontend5173 đã dừng và lỗi selector/encoding; đã mở lại riêng frontend, sửa harness, lượt cuối exit0 với toàn bộ assertions đạt.
- Kiểm tra cuối sau publish: fingerprint live khớp `dca0c0a33153fb3bfbdf816089b4e0f58ed2a4851bcc9f5fec03628749d6629d`. Mọi entry Pass2 cũ giữ nguyên, chỉ thêm44frame; toàn352contact rows/IDs ngoài pha20, profile/confirmation, refine/source và7clip khác bất biến. Summary/export cùng20pha đủcoverage theo readiness (trước19); selector vẫn24pha. Không sửa user notes, model weights hoặc baseline học chung.

## Lệnh và bằng chứng

- Từ `backend/`: `.\.venv\Scripts\python.exe -m pytest app/rallyanalysis/tests/test_reviewed_spans.py app/rallyanalysis/tests/test_refined_bounds.py app/rallyanalysis/tests/test_waiting_segments.py app/rallyanalysis/tests/test_player_heatmap.py app/tests/test_identity_repair.py -q` → **92 passed**. Tám ca mới kiểm external context/no reader/gap/endpoints/overlap, API/readiness và heatmap dense/gap.
- Năm scripts Node `verify-pickleiq-integration.mjs`, `verify-overlay-draw.mjs`, `verify-playback-seek.mjs`, `verify-player-heatmap.mjs`, `verify-rally-feedback.mjs` → PASS. `git diff --check` các file thuộc task → PASS. Không có Graphify graph trong workspace; pyflakes chưa cài, đã ghi rõ phần chưa chạy.
- Ignored `data/debug/x66/`: audit/recover/stage/publish/rollback/review scripts; context/serve/finish/farshots/third/bounce-exact và ảnh live; `inference.db`, `recovered.json`; `repair-v3/{before.db,staged.db,manifest.json,published.json,final-verification.json}` và artifacts refined/readiness/contacts/summary/export. Bản stage đầu và v2 giữ làm bằng chứng, chưa từng publish.
- Khôi phục riêng clip: từ `backend/`, đặt `PYTHONPATH=.` rồi chạy `.\.venv\Scripts\python.exe ../data/debug/x66/rollback.py`. Helper chỉ khôi phục khi live fingerprint còn khớp bản đã publish; không thay toàn DB. Runtime vẫn giữ cơ chế xác minh coverage theo DEC-0030.
- Đã review thay đổi thuộc task và kết quả live; không còn bug mở trong phạm vi. Đóng task2026-12-09, [changelog](../tracking/CHANGELOG.md#x66--sửa-cả-đầu-và-cuối-pha-20). Không commit/push.
