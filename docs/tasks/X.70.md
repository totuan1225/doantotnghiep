# X.70 — Sửa chọn nhầm, đuôi nghỉ và gộp pha trên videopick8 bằng logic dùng chung

Trạng thái: `DONE`, 2026-12-10; đã qua `IN_REVIEW` sau staging và publication.

## Phân tích

Người dùng báo pha1 không có lý do được phân tích, pha5 chứa quá nhiều thời gian chết và pha12 gộp hai lượt chơi của videopick8.mp4. Yêu cầu sửa cả thuật toán để áp dụng cho video tiếp theo, không chỉ sửa ba timestamp. Clip a761e6f3e5554606b9d21cd27276f63f, 1920×1080/30fps/14049frame; Pass2 và contacts đã DONE,7coarsewindows. Sẽ lấy API/refine/overlay hiện hành làm baseline23pha và xem ảnh nguồn trước khi xác nhận ranh giới thật.

Đã đọc AGENTS, CONTEXT, boundary maintenance contract, active_play/refined_bounds/readiness, refine/postprocess/serve_gate và đường API. Đây là sửa lõi PickleIQ, không nhập mã/model từ repo ngoài. Kế hoạch tích hợp xác định PickleIQ sở hữu frame/rally/contact, các module khác đọc cùng nguồn. Không có đường pickleball-unified cần ánh xạ. Working tree nhiều thay đổi có sẵn phải giữ nguyên.

## Kế hoạch trước triển khai

1. Snapshot DB/fingerprints9clip, lưu API/readiness/refine và metadata; đọc ảnh nguồn quanh3pha và láng giềng để xác định serve, kết thúc điểm, nghỉ, lượt giao kế. Lưu phân tích tín hiệu trước/sau, phân biệt bóng trao tay, thiếu dữ liệu và trao đổi thật. Không chạy lại Pass2 toàn clip khi dữ liệu hiện có đủ.
2. Truy nguyên chỗ nhận nhầm (acceptance), giữ dead time (end policy), gộp (classifier merge/reset serve). Chốt thay đổi và tests trước sửa. Dùng bằng chứng theo thời gian từ ball image/pose, serve formation/contact/flight, terminal và reset; không đưa videoID/ordinal/timestamp vào logic. Không dùng mất detection đơn thuần để kết thúc một pha.
3. Sửa ở tầng segmentation/refine/active-play dùng chung, giữ quyền manual và reviewed spans cũ. API, readiness, heatmap, summary/export và contact phải dùng cùng tập pha. Thêm hồi quy real-derived/synthetic: false preparation/toss, rally thật ngắn/lỗi giao, dead tail, hai serve có nghỉ trong coarsewindow, dinks/dropout dài không bị cắt, tail còn đánh không bị mất.
4. Tạo kết quả mới trên staging. Vì phân đoạn/IDs thay đổi, regenerate contacts/derived report cục bộ từ pose thật, giữ contact IDs đo trùng, loại contact/nhận xét thuộc đoạn nghỉ; không gọi LLM. Giữ raw/pose/identity cũ; nếu cần thêm ảnh/pose/ball đo thì dùng GPU hiện có ở vùng nhỏ và lưu provenance. Các clip khác dùng làm holdout để kiểm generic policy; không publish sửa dữ liệu clip khác.
5. Pytest liên quan + Node adapters/overlay/seek/heatmap/feedback; replay toàn23pha cũ và tập mới; kiểm các ca X.61–X.69 và holdout. Browser actual API/tile/seek/ball/player/tip mapping ở đầu/cuối/giữa pha và chỗ split. Tự review mã mới và hợp đồng, cập nhật tài liệu boundary/spec cùng changelog/decisions.
6. Publish riêng clip atomic guarded fingerprint sau review staging; so raw/IDs/các clip khác, có rollback snapshot riêng. Chỉ DONE khi3ca được xác minh và general regression đạt; nêu rõ giới hạn, không hứa độ chính xác100% mọi video. Không commit/push.

## Tiêu chí nghiệm thu

| Tiêu chí | Xác minh |
| --- | --- |
| Pha1 chỉ được giữ nếu có lượt chơi thật; chuẩn bị/chuyền bóng không thành rally | Source sequence + automatic evidence test + API/browser |
| Pha5 bắt đầu/kết thúc sát lượt thật, không giữ nghỉ dài | Ground truth source + terminal/reset tests, không cắt phần đang đánh |
| Pha12 chứa hai lượt thì tách đúng serve/end, loại khoảng nghỉ | Ground truth + multi-serve/reset fixture + API/readiness/contact IDs |
| Logic dùng chung áp dụng video mới, không hardcode | Rebuild từ snapshot không có review riêng clip; kiểm holdout |
| Không phá dữ liệu cũ/các sửa trước | Raw/pose/identity invariants;9fingerprints; tests/manual authority/holdout |

## Bug

- BUG-0085 — Pha chuẩn bị/trao bóng được nhận làm lượt thi đấu.
- BUG-0086 — Active span giữ đuôi nghỉ dù lượt thi đấu đã kết thúc.
- BUG-0087 — Hai lượt giao bóng bị gộp trong cùng một pha phân tích.

## Nhật ký

- 2026-12-10: bắt đầu phân tích, đọc lại quy trình và hợp đồng. Luồng hiện có7Pass1windows tạo23pha; cần source audit để chốt nguồn sai, chưa sửa thuật toán hoặc dữ liệu.
- Snapshot cho thấy API thực tế24span, UI23 do overlap4frame ở hai span cuối (BUG-0088). Baseline của9clip và13653entries/raw/identity đã lưu, không có active job. Source1 là đưa bóng/chuẩn bị;5 live khoảng72–76s rồi nhặt;12 có serve193,5s và209s với nghỉ ở giữa. Các mốc là GT audit, sẽ không chép vào thuật toán. Giả thuyết hand-raise đơn lẻ bị loại vì đó cũng là follow-through cú đánh thật.
- Phát hiện thêm độ lệch calibration (BUG-0089): polygon near baseline lệch khoảng70px so vạch trắng. Tạm giữ nguyên calibration/raw trong khi đo causal impact, không mở rộng sửa tùy tiện. Graphify graph không có trong workspace.
- PLAN_READY và đọc lại kế hoạch trước code: xác minh nguyên nhân pha1 là dùng formation tối đa ở thời điểm khác để bù contact yếu. Ở contact6,1s formation liền trước chỉ0,421 nhưng gate lấy0,558 từ vùng khác nên pass; serve thật12,23s có contact0,663/formation0,656. Sửa formation compensation phải cùng ngữ cảnh contact1s; giữ fallback occluded và direct contact như hợp đồng, thêm test stale-formation.
- Điều chỉnh trước triển khai cues: probe ảnh phát hiện bóng được giữ ở tay trái người giao quanh206,9–208,3s trước serve mới208,9s; đây là bằng chứng nghỉ, không phải chỉ thiếu detection. Thêm detector ROI nhỏ tại tay người ở baseline, xác nhận màu/kích thước/chuyển động cùng tay theo thời gian rồi ghi phase_hint riêng, không giả ball/visual/world. Refiner dùng barrier này để không merge hai lượt và không coi lúc đang cầm bóng là contact. Thêm kiểm tra net-hit trả về cùng sân từ quỹ đạo ảnh và đường lưới đo từ ảnh, để cắt đuôi pha5. Không dùng hand-raise đơn lẻ hoặc cắt chỉ vì ít ballpoints. Các mốc GT đầu tiên là ước lượng cần đối chiếu lại, không mặc định toàn khoảng198–208 đều nghỉ.

## Triển khai và review

- Source audit: đọc chuỗi nguồn đầu clip, pha5/net-end, cả hai serve pha12, phần cuối có net-fault khác và overview đầu/giữa/cuối của24khoảng mới. Pha12 vẫn có bóng sống quanh200s, do đó không áp cắt suy đoán197s. Chỉ loại vùng đã chứng minh cầm bóng; khoảng chưa có chứng cứ giữ bảo thủ. BUG-0089 calibration lệch vẫn OPEN ngoài thay đổi này; đo tape/mesh từ ảnh để tránh coi mặt sân chiếu sai là lưới thật.
- Thay đổi runtime: `cv/phase_hints.py`, hook Pass2, loader optional evidence; local contact context1s; postprocess possession barrier; measured same-side net fault; version2 diagnostics/shared bounds API/readiness/heatmap; dedup fragment mượn cùng serve. Không có videoID/ordinal/timestamp cụ thể trong runtime. Cached artifacts cũ không bị regenerate toàn bộ; manual/review authority giữ nguyên.
- Staging `data/debug/x70/staged.db` + `refine-staged/`: chỉ thêm66phase_hints vào13653entries hiện có từ giải mã ảnh/pose đã đo. Không inference lại pose/GPU hoặc chạy Pass2 toàn clip; kiểm SHA raw sau bỏ trường additive và SHA identity bằng baseline. Thêm cue không sửa bất kỳ ball/world/evt/visual/kp/ID nào.
- Kết quả tự động: bỏ88–340 prep;2154–2420 →2154–2286 (8,9s→4,4s), terminal2276; pha12 cũ5781–6718 →5781–6193 và6254–6718, anchor208,9667s. Dedup prep13160–13264 mượn cùng serve441,1333s, giữ điểm thật13219–13411, terminal13400 đã kiểm nguồn. Phát hiện thêm lượt serve336,93s từng bị bỏ ở cached output; nguồn mới10093–10225 có trao đổi thật. API/readiness/adapter/tile kỳ vọng24pha, không ép count ở UI.
- Contacts646, giữ600ID theo frame/player; dựng lại8tip local từ ứng viên đo và stats, không gọi LLM. Xuất summary/export/heatmap mới trên staging; API/readiness thống nhất và các khoảng không chồng nhau.8clip còn lại: fingerprint, API toàn payload và readiness bằng baseline; giữ nguyên các review X.61–X.69, gồm videopick7 pha20 tail11177.
- Kiểm thử tập trung198PASS: refine toàn bộ + bounds/waiting/readiness/reviews/flight/trajectory/heatmap +phase_hints/terminal_evidence/identity_repair. Sáu Node fixtures PASS (integration, overlay, seek, heatmap, feedback, frame clock). Bộ mở rộng538PASS/3FAIL có sẵn ngoài phạm vi:2coaching BUG-0027 và auth fixture settings BUG-0090; không ghi toàn bộ suite PASS. Sửa test end-snap cũ để phản ánh hợp đồng đã có: synthetic tail chỉ mất bóng không chứng minh terminal; thêm positive net-fault và held-reset regression ở25/30/60fps.
- Publication: so source fingerprint/refineSHA và không có activejob; dừng đúng dev backend8420 đã xác minh cwd/cmdline trong thời gian thay JSON + publish clip transaction, khởi động lại ngay. Kiểm live API/readiness bằng staging,8fingerprints khác không đổi. Snapshot trước sửa + refine-before.json được giữ; không commit/push.

## Evidence và rollback

Ignored `data/debug/x70/`: before.db, fingerprints.json, raw-digests.json, phase-hints.json, ảnh source/overview, api/readiness trước và staging, manifest.json, published.json, summary/export/heatmap. Không đưa media/DB vào Git.

Rollback khi không có job: dừng dev backend, kiểm fingerprint hiện tại bằng published/manifest; khôi phục `data/refine/<video_id>.json` từ refine-before.json và publish riêng clip từ before.db với expected=current fingerprint bằng `identity_repair.publish`, rồi khởi động backend. Không thay toàn DB hoặc dữ liệu8clip khác.

Giới hạn: detector held-ball cần màu/vùng tay nhìn thấy, terminal net-fault hiện xác nhận hướng near-side với camera cố định và đủ điểm đo; mất ảnh/che khuất không được suy thành điểm kết thúc. Không thể chứng minh mọi video tương lai hết lỗi; tests bảo vệ các nhóm nguyên nhân đã xác minh, không hứa100%.

## Kết quả nghiệm thu cuối

- 199tests tập trung PASS sau self-review cuối (thêm veto cả ballistic contact và giới hạn terminal trước possession);6Node fixtures PASS. Regenerate từ staged raw với mã cuối so bằng chính xác toàn records đã publish, không chỉ count.
- Chrome29nhóm PASS: API/adapter/tile24, trước mỗi pha overlay blank và seek giữa24pha; prep bị loại, cả hai lượt12 có overlay, vùng cầm bóng blank; chọn tile mới đúng serve; phát pha5cũ qua cuối76,2s nhảy đúng85,26s tới pha kế; reload vẫn giữ payload mới. Script ban đầu click nhầm DIV wrapper bị timeout, sửa harness click nút `.studio-rally-tile-select` và chạy lại toàn bộ; không sửa UI để làm xanh kiểm thử.
- Đọc diff runtime/tests/consumer mới và toàn file mới; `git diff --check` phần task sạch sau sửa trailing blank test. BUG-0085/0086/0087/0088 VERIFIED→CLOSED. BUG-0089 calibration và BUG-0090/0027 fixture ngoài phạm vi giữ OPEN. Không còn bug mở thuộc3ca người dùng báo. Kết quả/dữ liệu đã lưu,8clip khác không đổi; không commit/push.
