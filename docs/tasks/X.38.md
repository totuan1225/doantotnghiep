# X.38 — Loại người ngoài trận và ổn định khung P4

Trạng thái: `DONE`. Ngày: 2026-12-02.

Người dùng báo vdpick6.mp4 mới, frame 1557 (51,89 giây): người ngoài sân có box/pose và P4 chớp tắt. Đã có video mới ID 18a038110344435c95014933fcb17e98; không dùng ID clip đã xóa. Phạm vi lõi PickleIQ, không nhập mã/model repo khác.

## Phân tích

- Video mới có auto profile ready frame 180, không có manual confirmation; không có job đang chạy khi bắt đầu.
- Overlay 1557 có người chưa định danh track 20 tại far baseline được admission bởi margin sân; P4 thật track 4 đang thành unidentified. Cần phân biệt spectator admission với identity uncertainty; không siết mọi box ngoài biên vì VĐV vẫn phải được theo dõi khi ra biên.
- Đọc lại AGENTS, X.35/X.37, placement/continuation, confirmed_identity, visual_players, Pass 2 và repair. Bảo toàn thay đổi trước trong working tree.

## Kế hoạch

1. Snapshot DB, audit ảnh và scores tại 180/1557/7370 cùng các pha liên quan. Chốt nguyên nhân spectator/P4 và lưu baseline độ phủ/gap; ghi bug trước sửa.
2. Sửa admission theo roster và bằng chứng người tham gia; tăng độ ổn định bằng ghép một-một theo ngoại hình + chuyển động liên tục. Không tái gán số theo vị trí, không kéo ID qua che khuất/đổi người, không bịa pose khi thiếu detection. Giữ estimated/display box riêng khi phục hồi ngắn có bằng chứng ảnh.
3. Thêm regression người ngoài biên mới, VĐV ra biên, P4 tie/reacquire, duplicate/crossing/gap/end-of-rally. Kiểm tra CV/identity/contact/overlay và build khi ảnh hưởng frontend.
4. Rebuild trên DB staging cho clip báo lỗi, giữ profile và ranh giới/bóng gốc; nếu attribution đổi phải tạo lại contact/coaching/stats/export. Review ảnh và gap, browser exact 1557/đoạn P4/hai chế độ, publish một clip atomically với fingerprint và snapshot rollback; không queue lại clip khác.

| Tiêu chí | Kiểm chứng |
| --- | --- |
| Không box/pose/coaching người ngoài trận ở ảnh báo lỗi | Audit raw/staged frame 1557 + Chrome |
| P4 không chớp mất nhãn/khung ở đoạn có quan sát liên tục | So coverage/gap trước/sau, ảnh/clip, không chỉ một frame |
| VĐV ra biên vẫn được theo dõi trong pha | Regression + clip thật |
| Không trùng/đổi nhãn sang khán giả, không pose giả | Tests và audit roster/unknown/display provenance |
| Dữ liệu cũ khác nguyên trạng, sửa có rollback | Fingerprint và publish scoped |

## Khôi phục

Không đổi schema dự kiến. Snapshot ở data/debug/x38; publish chỉ video đích, so fingerprint trước ghi. Nếu không đủ bằng chứng cho attribution, giữ unknown và không ghi metrics từ dự đoán; ghi rõ giới hạn nghiệm thu.

## Nhật ký

- 2026-12-02 đã PLAN_READY rồi đọc lại trước triển khai: snapshot before.db, xem raw 1557; P4 áo xanh ở trong sân, người lạ áo đen đi phía sau baseline. Điểm P4→P3/P4 gần nhau (0,555/0,510), trong khi P3 thật rõ hơn (0,494/0,638). Chốt ghép cả đội một-một có margin phương án thay thế, continuity geometry và membership riêng; không nới ngưỡng độc lập.
- Baseline: P4 có ID 7.447 frame, 283 gap; P3 12.997 frame. Gap P4 dài gồm 7159–7315 và mất detection quanh 7370. Sửa cả nhãn khi detection có và display tracking có kiểm chứng khi detection mất.
- Audit staging v10: P4 11.519 frame có ID, 12.824 frame có khung; vẫn còn 11 khe nhãn ở 1320–1610 và ba khe đơn ở 7330–7420. Đúng kế hoạch xử lý gap, bổ sung reconciliation offline tối đa 0,25 giây: hai frame nhãn ổn định ở cả hai đầu, đúng đội, một detection duy nhất có motion/appearance phù hợp và không chồng người khác; giữ nguyên box/kp/confidence đo. Không gán lên chỗ trống hoặc qua che khuất/gap dài. Source temporal_bracket riêng, không tạo pose mới.
- GPU chạy thật 1545–1563 trên cuda:0: frame 1557 đúng bốn người P1–P4 và không nhận người lạ, đã lưu gpu-check.json/gpu-1557.png. Unit/regression đạt trước audit; review còn thực hiện trên browser và fingerprint.
- Điều tra khe còn lại: thử crop ROI không giải quyết 1524. Descriptor torso từ vai/hông chỉ cao 1–10 px khi cúi, có frame thành None dù body box gần như không đổi; thêm fallback chest band của box khi torso suy biến. Tại 7348/7357/7363 ByteTrack trả ID tạm âm, làm chờ lại ba frame dù ghép đội/ảnh/chuyển động vẫn rõ; continuity giờ có thể dựa trên box quan sát duy nhất chồng với lịch sử gần, không phụ thuộc ID tạm. Đã bỏ thử nghiệm ROI chưa đạt, không tăng inference trong bản cuối.
- GPU chỉ ra nhiễu chân quanh lưới còn đổi P4 sang team near tạm thời; resolve_team dùng body continuity duy nhất gần lưới để giữ team, không clamp cxy. Với detection bị ngắt ngắn, reacquire tức thời khi ghép duy nhất + ngoại hình mạnh + travel phù hợp (tối đa 0,75 s, score≤0,50); không kéo màu yếu hoặc link qua window. GPU cuối đã qua 1524/1526/1527/1535/1536/1537 và 7348/7357/7363/7379/7380.
- Bản replay cuối giữ MIL estimate đã kiểm chứng ảnh ở staging cũ chỉ nếu anchor vẫn đúng cùng P-ID/box (IoU≥0,8), đúng source frame/tuổi và không đè quan sát mới; không chạy MIL lặp lại và không tạo estimate mới bằng nội suy. Các frame đo được mới dùng quan sát thật, cache display vẫn không có cxy/kp dùng cho metrics. Ranh giới/ball/world/evt giữ theo snapshot.
- Bản cuối: P4 có ID 7.447→12.500; có khung nhãn P4 (gồm MIL) 8.334→13.764/14.384 entry xử lý. Hai khoảng 1320–1610 và 7330–7420 không còn frame mất P4. Không có ID trùng, profile/labels/selections và ball/world/evt không đổi. Hai frame 7379/7380 được reidentify bằng tracker mới trong context video, giữ nguyên box/kp/conf/cxy; có gap-proof.json và GPU đối chiếu, không nhập tọa độ tay.

## Tự review và nghiệm thu 2026-12-02

- Đọc toàn bộ phần sửa thuộc task: confirmed_identity, identity torso descriptor, players admission, temporal_players mới, Pass 2/reidentify/speed, stage_existing/CLI và tests mới. Không đổi schema, model, frontend hoặc luồng bốn bước. Bảo toàn working tree trước task; không commit/push.
- 151 pytest PASS: `app/tests/test_auto_player_profiles.py`, `test_identity_repair.py`, `test_player_identities.py`; `app/cv/tests/test_identity.py`, `test_confirmed_identity.py`, `test_match_type_preview.py`, `test_pose_observations.py`, `test_visual_players.py`, `test_temporal_players.py`, `test_pass2_player_keys.py`, `test_ball_filter.py`; `app/rallyanalysis/tests/test_contact_detect.py`, `test_waiting_segments.py`. Chạy từ backend bằng `.venv/Scripts/python.exe -m pytest ... -q`. Thêm regression ghép đội/tie thật/cutoff/teleport, track ID âm, torso ngang, nhiễu net, reacquire có hạn, temporal bracket/intermittent labels và không tạo chuỗi anchor suy diễn.
- `python -m compileall -q backend/app`, `git diff --check`, `node frontend/verify-overlay-draw.mjs`, `node frontend/verify-pickleiq-integration.mjs` PASS. Không sửa frontend nên không build lại trong X.38; không có pyflakes trong venv, không coi là PASS.
- GPU cuda:0 chạy PoseTracker thật trên nguồn mới: 1557 loại người ngoài, đủ bốn người; các frame 1524/1526/1527/1535/1536/1537, 7348/7357/7363/7379/7380 đều đủ bốn ID. Bằng chứng `data/debug/x38/gpu-check.json`, `gpu-recovery-check.json`, `gpu-negative-track-check.json` cùng ảnh raw/GPU. ROI thử nghiệm không đạt đã bỏ, bản cuối dùng model/nhánh inference cũ.
- Audit toàn bộ 14.384 overlay entry: 0 ID trùng; ball/world/evt/interp/obs không đổi, profile/labels/selections không đổi, không tạo manual confirmation. Xem contact sheet 16 mốc và crop P4. Hai khoảng báo lỗi không còn gap; contact rebuild 535→606, coaching bằng template local và summary/export dựng lại từ số đo mới, không gọi LLM ngoài để kiểm thử.
- Chrome 42 ca ở hai chế độ, gồm chín mốc chớp tắt, 7379/7380, 1557/7370/13528; đủ P1–P4. Frame 2040 giữ P1 ra biên; 1600 và 7797 hết pha không còn khung. Đã xem ảnh 1557/7370 và lưu `data/debug/x38/browser.json`. Các lượt test đầu dùng 1580/1600 làm điểm trong pha đã được sửa: end thật là 1576 nên 1580 tắt khung là đúng, không phải regression.
- Đã publish scoped bằng `repair_player_identity.py ... --output ../data/debug/x38/rebuild-v2 --publish`, revision **90f394cd0ae06ebc**, có `before.db`/manifest để rollback theo fingerprint. Live fingerprint bằng staged; **8 clip khác nguyên trạng**. Backend mới chạy 8420, frontend 5173 HTTP 200; API live các frame 1557/7370/7379/7380 đủ P1–P4, không có track 20. Server/browser thử đã dừng, giữ ứng dụng local hoạt động.
- BUG-0036/0037/0038/0039 qua VERIFIED và CLOSED; [DEC-0015](../tracking/DECISIONS.md#dec-0015). Không đóng thay BUG-0019 hoặc nghiệm thu toàn bộ lịch sử X.23/X.27.

## Giới hạn và khôi phục

- Còn các gap dài/occlusion ở phần khác clip; không tuyên bố 100% toàn video hoặc tạo khung đứng yên/pose giả để đủ số. Các đếm coverage gồm vùng Pass 2 rộng, khác phạm vi hiển thị accepted rally. Hai khoảng báo lỗi đã đạt liên tục theo dữ liệu và mốc Chrome.
- Rollback chỉ video này: dùng manifest/source/staged fingerprint và `repair_player_identity.py ... --output ../data/debug/x38/rebuild-v2 --rollback`; không thay toàn DB. Bản gốc, profile và media vẫn giữ nguyên.
