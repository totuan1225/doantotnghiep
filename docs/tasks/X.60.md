# X.60 — Kết thúc pha13 khi bóng chết, loại đuôi đi ra ngoài sân

Trạng thái: `DONE`, 2026-12-08.

## Phân tích và phạm vi

Người dùng báo videopick7/Pha13 vẫn được phân tích đến3:50 dù ởframe6817/3:47 người chơi đã đi ra ngoài sân. Cần audit video nguồn để xác định bóng chết, so sánh end_frame/ball_end_frame/player_end_frame và playback bounds. Giữ physicalIDs v15, các correction trước (pha2/3/4/24/25), nguồn video/raw overlay và các clip khác. Không coi người đang cứu bóng ngoài vạch là đã hết pha nếu chưa có bằng chứng bóng chết.

Task lõi ngoài tích hợp, không có đường dẫn pickleball-unified hay phụ thuộc repo tham chiếu. Đã đọc AGENTS, X.58 và cơ chế analysis_review; không mượn code/model/dữ liệu ngoài.

## Kế hoạch trước thay đổi

1. Audit ảnh nguồn quanh3:35–3:50, tìm cú cuối và lúc chuyển sang nghỉ/đi ra ngoài sân; đọc bounds/contacts/overlay hiện tại. Chốt điểm kết thúc có bằng chứng trước mutation.
2. Dùng analysis_review hiện có để thu ngắn pha được báo nếu hợp đồng đủ; nếu lỗi runtime thì ghi nguyên nhân và sửa phạm vi nhỏ. Snapshot/fingerprint toàn bộ trước khi stage; dựng lại derived contacts/local coaching/summary/export/heatmap theo cùng bounds, không gọi LLM/CV hoặc đổi identity.
3. Review staged data/ảnh, kiểm tra các range/overlay/reference khác nguyên trạng; publish atomic một clip với guard fingerprint và rollback snapshot.
4. Chạy tests phù hợp, browser chọn pha13/seek trước-sau end/auto-skip/full-video overlay; xác nhận không còn phân tích đuôi đi nghỉ, không cắt cú cuối. Cập nhật bug/changelog/status sau review.

## Tiêu chí nghiệm thu

- Pha13 kết thúc sát điểm bóng chết có ảnh đối chiếu, vẫn giữ cú cuối cần xem.
- Playback và tracking/heatmap/contacts/tips dùng cùng khoảng đã review; đuôi đi nghỉ không có overlay trong chế độ toàn video.
- Các correction trước, physicalID/rawball/sourcevideo và mọi clip khác không đổi; có snapshot rollback và kiểm tra browser sau publish.

## Nhật ký

- 2026-12-08: tiếp nhận ảnh sourceframe6817, đang audit, chưa đổi runtime hoặc dữ liệu.
- Audit source6420–6930 và ảnh sát cuối6560–6677: lần bóng cuối ở sân xa, hai người dừng đánh sau cú không trả được; frame6584 có bóng chạm đất giữa hai người, sau đó tất cả thả lỏng/đi nghỉ. API hiện6437–6891, ball_end6624, trajectory_end6584, player_end6891. Ball/trajectory cutoff khác playback/player nên video tiếp tục hơn10giây vào đoạn nghỉ.
- Chốt trước mutation: review6437–6891→6437–6584, cả ball_end/player_end=6584 (3:39,467); không thêm post-roll. Giữ raw evt/ball/players: evt hit6576 là obs=false, làm detector double-bounce không xác nhận kết thúc; trajectory helper lọc quan sát đã có cutoff6584 phù hợp ảnh. Không dùng heuristic global mới hoặc bỏ các guard chống cắt nhầm rally khác.
- Stage bằng script ignored data/debug/x60/stage.py, snapshot data/debug/x60/repair/before.db và staged.db, append analysis_review vào đúng window, giữ source labels. Dựng lại contact/report local và so sánh các event/range ngoài pha13, overlay/profile/reference,refine/sourcefile và mọi clip khác. Publish qua identity_repair.publish(...,reviewed_labels=True), rollback cùng guard từ snapshot.
- Đã đọc lại plan/code ngày2026-12-08 trước triển khai; PLAN_READY→IN_PROGRESS. Chỉ thay metadata review và derived một clip trên staged snapshot, không sửa runtime hay chạy model.
- Stage PASS:6437–6584 với ball/player/trajectory_end6584; loại6585–6891 (~10,233s).26rallies,25rallies/readinesssibling nguyên trạng; heatmap phần đuôi không có interval. Rebuildcontacts420→400,399contactIDs giữ lại,1ứng viên mới và các thay đổi đều trongpha13; reportlocal8tips,khôngLLM. Overlays/profile/confirmations và7clip khác bytes/fingerprint không đổi; refine/sourcefile giữ nguyên.
- 87pytest (reviewed_spans/refined_bounds/player_heatmap/trajectory_display/identity_repair) và6nodefixtures PASS. Đã review script/data/ảnh trước publish; có before.db,staged.db,manifest/rollbackguard trong ignoreddata/debug/x60/repair/. IN_PROGRESS→IN_REVIEW, tiếp tục publishscoped/browser.
- Publish atomic PASS: source fingerprint581e5d691e25339a9b5f50c2c1ddf0fc05514dc94a155fd2870f3f307ccb7447→live df6aafefceb018ef8db826ca1a0252510f7928d4c6326448f4c6e9ad7c3d990c. Kiểm tra lại fingerprint sau browser khớp stage;7clip khác nguyên trạng, toàn bộ overlays/profile/confirmations không đổi. Export có endFrame6584/endTimeSec219,467.
- Chrome live9nhóm PASS:26thẻ/8tips, chọnPha13 seek214,586666s, thẻ4,9s/3:35–3:39; frame6572/6584 còn4nhãn đúngP1–P4/cú cuối, frame6585/6630/6817 canvas trống. Full-video tại6817 không còn activepha hoặc tracking người đi nghỉ. Rerun script điều chỉnh assertionHUD6585 theo tolerance0,08s sẵn có; canvas vẫn tuân thủ exact end6584. Đây là sửa công cụ review, không đổi runtime. Auto-skip khi play qua219,467s đếnPha14 tại242,311284s, không đi qua đuôi nghỉ; chọn lạiPha2/24/25 và8feedback count vẫn đúng. Đã xem ảnh tracking6584 và6817.
- Review toàn bộ metadata/derived thuộc task và script stage/publish/rollback; không đổi source label authority, runtime/frontend/API/schema/refine/source video. BUG-0070 VERIFIED→CLOSED, không có bug mở trong phạm vi task. IN_REVIEW→DONE2026-12-08; cập nhật changelog/status, không commit/push. Giữ server5173/8420 chạy.

## Lệnh và bằng chứng

- Backend: `.\.venv\Scripts\python.exe -m pytest app/rallyanalysis/tests/test_reviewed_spans.py app/rallyanalysis/tests/test_refined_bounds.py app/rallyanalysis/tests/test_player_heatmap.py app/rallyanalysis/tests/test_trajectory_display.py app/tests/test_identity_repair.py -q` —87PASS.
- Frontend: `node frontend/verify-pickleiq-integration.mjs`, `verify-playback-seek.mjs`, `verify-video-frame-clock.mjs`, `verify-overlay-draw.mjs`, `verify-player-heatmap.mjs`, `verify-rally-feedback.mjs` (cùng thư mục frontend) —6PASS. Không build/restart vì không đổi code runtime.
- Ignored `data/debug/x60/`: context/terminal/raw source sheets,tracking6572/6584/6585/6630/6817,tail-hidden-live.png,browser.json; repair/before.db/staged.db/manifest.json/refined/readiness/heatmap/summary/export và rollback.py. Không đưa clip/snapshot vào Git.
- Rollback chỉ chạy script từbackend khi currentfingerprint còn khớp stagedfingerprint; publish lại snapshot theo mộtclip, không thay toànDB.
- Giới hạn: correction cóảnh cho pha13; giữ các guard tự động chống cắt nhầm khi mất dấu bóng, chưa audit mọi pha/video và không khẳng định sửa segmentation tự động toàn bộ.
