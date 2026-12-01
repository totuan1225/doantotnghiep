# X.23 — Cố định danh tính cầu thủ xuyên suốt video (Player Identity Stabilization)

> **Trạng thái**: `IN_REVIEW` — đã áp dụng bản sửa clip báo lỗi, còn nghiệm thu toàn bộ phạm vi lịch sử
> **Bug liên quan**: `BUG-0015` — Cùng 1 người bị nhảy số P1↔P2 hoặc P3↔P4 giữa các pha bóng
> **Video tái hiện**: `original1.mp4` — PHA 1 (frame 28) P1 trái / P2 phải → PHA 4 (frame 2412) P2 trái / P1 phải

---

## Kế hoạch bổ sung 2026-12-01 — P3/P4 đổi số tại pha 3 của `vdpick6.mp4`

Yêu cầu hiện tại là **lập kế hoạch sửa**, chưa triển khai hoặc ghi lại kết quả phân tích. Dùng tiếp X.23 / BUG-0015 vì cùng lỗi danh tính vật lý; giữ lịch sử các lần triển khai trước. Kế hoạch bổ sung đã sẵn sàng; task tổng thể vẫn `IN_PROGRESS` vì bản code trước chưa nghiệm thu.

### Bằng chứng và giới hạn kết luận

- Người dùng xác nhận hai người sân xa ở pha 1–2 là trái=P3, phải=P4, nhưng cùng người đó bị đổi P3↔P4 khi sang pha 3. Ảnh đối chiếu: frame 134 (4.47 giây) và frame 1390 (46.34 giây).
- Đọc SQLite bằng URI `mode=ro`: clip `vdpick6.mp4`, 30 FPS, 15451 frame, chưa có dòng `player_identity_confirmations`. Vì vậy code hiện tại chọn `PlayerIdentityTracker`, không chọn `ConfirmedIdentityTracker`.
- Overlay Pass 2 frame 134: sân xa trái `id=num=3, track_id=28`, phải `id=num=4, track_id=7`. Frame 1390: trái `id=num=4, track_id=22`, phải `id=num=3, track_id=12`. Cả bốn quan sát đều `id_ambiguous=False`. Đây là bằng chứng mapping lưu đã đổi; xác nhận người thật dựa vào ảnh/phản hồi và cần audit video liên tục, không suy danh tính chỉ từ trái/phải.
- `overlayDraw.js` vẽ badge theo `num` rồi mới fallback `id`; chưa thấy logic tự đánh lại số theo trái/phải ở đường vẽ này. Điểm điều tra chính là dữ liệu identity backend và kết quả đã lưu.
- `identity.py::_assign_team_descs` vẫn nhận cặp ghép từ `_match` dù ambiguous và `allow_app_ema` chưa loại trừ ambiguous; điều kiện loại cost quá cao còn phụ thuộc số identity đã đủ hay chưa. Đây là các rủi ro nhìn thấy trong code, **chưa kết luận là nguyên nhân duy nhất của clip**.
- Đã đọc hướng dẫn repo, X.23, BUG-0015, tài liệu tích hợp chung và kế hoạch đầy đủ 5 repo. Phạm vi thuộc ổn định lõi X.23, liên quan X.26 (frame/seek) và X.27 (lọc người/trùng slot), không mở thêm module tích hợp. Các đường triển khai đều ở `PickleIQ/backend/` và `PickleIQ/frontend/`, không tạo cây `pickleball-unified/`. Không đưa mã/model/dữ liệu từ repo ngoài vào task này.

### Bất biến cần bảo đảm

- P1–P4 là bốn người cố định trong **một video**, không phải bốn vị trí trên sân. Lần neo đầu tiên xác định số; các pha sau không đánh lại số theo trái/phải, near/far, giao bóng hoặc track ID mới.
- Mỗi frame tối đa một quan sát cho mỗi player ID; mỗi quan sát chỉ thuộc một người. Đổi sân chỉ đổi phía sân hiện tại, không đổi player ID hoặc đội cố định.
- Khi mất dấu hoặc không đủ bằng chứng: giữ hồ sơ danh tính đã neo, quan sát hiện tại ở trạng thái chưa xác định; không mang badge cũ sang một box chưa xác minh, không đoán rồi làm nhiễm hồ sơ.
- Một lần ghép có margin cao cũng có thể sai; cần kiểm tra nhất quán nhiều frame và ngoại hình gốc trước khi chấp nhận track mới.

### Thứ tự triển khai dự kiến

1. **Audit và tạo bộ đối chiếu người thật.** Đọc video/overlay/ranh giới window và pha 1–3; tìm frame sai đầu tiên, lấy chuỗi trước/sau ranh giới, che khuất và đổi vị trí. Lưu crop đối chiếu nội bộ P3/P4, track ID, slot, number, cost/margin và nhánh tracker; phân biệt sai mapping với seek lệch frame. Không dùng trái/phải làm nhãn người thật cho các frame về sau. File: công cụ audit trong `backend/`, fixture kiểm thử trong `backend/app/cv/tests/`; dữ liệu lớn chỉ ở `data/debug/`, không commit clip/crop người dùng.
2. **Chốt một hồ sơ P1–P4 cho clip và tái sử dụng.** Rà `player_identities.py`, `cv/confirmed_identity.py`, `cv/identity.py` và điểm chọn tracker trong `cv/pass2.py`. Với clip này, bảo toàn mapping người thật từ pha đầu; clip cũ chưa có hồ sơ cần đường bổ sung/xác nhận neo cho kết quả đã tồn tại, vì API hiện có khóa sửa khi đã có kết quả. Khi không thể phân biệt từ dữ liệu, cho người dùng xác nhận trên frame rõ, không tự áp số theo thứ tự box. Không buộc upload lại hoặc thay đổi mapping đã xác nhận khi reprocess. Lưu phiên bản hồ sơ để biết kết quả nào cần tạo lại.
3. **Sửa nối identity trong và giữa các pha.** Track ID chỉ là khóa tạm của một sequence; kiểm tra ngoại hình/continuity trước khi tin nó, hủy liên kết khi che khuất hoặc xung đột. Qua `new_sequence/new_window`, giữ profile gốc và số, bỏ liên kết track hết hạn; nối bằng nhiều mẫu thân trên/quần đủ rõ và nhất quán nhiều frame. Vị trí chỉ hỗ trợ ngắn hạn theo thời gian thực, không khóa người vào bên trái/phải. Rà cả nhánh legacy để clip cũ không âm thầm rơi về cơ chế đổi số. Không ghi EMA khi ambiguous, crop kém hoặc khác profile gốc; không đánh lại số ở serve.
4. **Thống nhất hợp đồng chưa xác định.** Rà `cv/pass2.py`, `cv/players.py`, `overlayDraw.js`, adapter và các consumer player ID. Không cho `track_id` fallback thành P1–P4 khi identity chưa xác minh; truyền confidence/reason/provenance cần thiết. UI hiển thị chưa xác định khi cần; contacts, metrics, coaching, thống kê và JSON export không gán dữ liệu đó cho một người cụ thể. Bảo đảm cache overlay không giữ mapping cũ sau khi đổi phiên bản kết quả.
5. **Tạo lại kết quả cũ có kiểm soát.** Snapshot SQLite và overlay/report của clip trước khi ghi; chạy dry-run reidentify để so với nhãn người thật. `reidentify_stored_pass2()` chỉ đủ khi các box/keypoint/track cần thiết còn tồn tại; quan sát bị lọc/mất thì phải đọc video và chạy lại Pass 2 ở phạm vi cần thiết. Tạo lại contact, thống kê, coaching/report và export phụ thuộc ID, kiểm tra các artifact cùng phiên bản rồi mới thay kết quả đang hiển thị. Có rollback toàn bộ bộ kết quả; không chỉ đổi chữ P3/P4 ở frontend hoặc hoán đổi toàn pha một cách mù quáng.
6. **Nghiệm thu và tự review.** Chạy tests identity/API/downstream, adapter fixtures và frontend build; đối chiếu video thật trên `/` và kiểm tra tương thích `/testing`. Chỉ đóng BUG-0015 khi hết các ca sai đã báo của X.23, không chỉ hết swap ở hai ảnh.

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| Cùng người đã neo P3/P4 ở pha 1 giữ đúng số ở pha 2, pha 3 và mọi pha còn lại có thể xác minh. | Nhãn người thật + audit tất cả pha; bắt buộc frame 134 và 1390, chuỗi quanh lần swap đầu tiên và đầu/cuối mỗi window. Không yêu cầu P3 luôn đứng trái. |
| P1/P2 cũng ổn định; đổi trái/phải, đổi sân, track reset/tái sử dụng, mất dấu rồi xuất hiện lại không chuyển số sang người khác. | Regression synthetic cho cả hai cặp và clip `original1.mp4` frame 95/2412, clip hồi quy `vd3 oick.mp4`. |
| Không có ID trùng trong một frame hoặc profile bị ghi đè bởi quan sát mơ hồ; confidence sai phải bị phát hiện. | Test tie, ghép sai nhưng margin cao, same-kit, crop sân xa nhỏ, overlap, một người vắng mặt, detection ngoài sân; audit provenance. |
| Không che lỗi bằng cách ẩn hết người chơi. | Báo cáo riêng identity-switch count, tỷ lệ có ID đúng, tỷ lệ chưa xác định và số frame sai tự tin; mục tiêu 0 switch trên tập đã gán nhãn, các frame rõ ở mốc bắt buộc phải có đúng ID. |
| Overlay, sự kiện, coaching, thống kê và JSON cùng tham chiếu một người. | Kiểm tra contact/report/export quanh pha 1–3; frame chưa xác định không sinh thống kê cá nhân sai. Reload và seek qua các pha không dùng lại cache cũ. |
| Phân tích lại giữ nguyên neo, kết quả cũ còn đọc được và có thể khôi phục. | API tests xác nhận/reprocess/idempotency + dry-run và thử rollback trên bản sao DB. |

Các lệnh dự kiến từ Git root: `backend/.venv/Scripts/python.exe -m pytest backend/app/cv/tests/test_identity.py backend/app/cv/tests/test_confirmed_identity.py backend/app/tests/test_player_identities.py`; chọn thêm test contact/report/summary bị tác động; `node frontend/verify-overlay-draw.mjs`; `node frontend/verify-pickleiq-integration.mjs`; `npm.cmd run build`. Đây là **kế hoạch kiểm tra, chưa phải kết quả PASS**.

### Nhật ký và tự review cho lần lập kế hoạch này

- 2026-12-01: Chỉ đọc code và SQLite `mode=ro`, ghi thêm kế hoạch/bằng chứng vào X.23, BUG-0015 và bảng trạng thái. Không sửa code, không queue GPU, không thay dữ liệu clip.
- Hạn chế còn lại: chưa audit video liên tục để xác định frame gây swap đầu tiên, chưa đo chất lượng profile P3/P4, chưa chạy tests/build cho bản sửa trước. Khi triển khai phải đọc lại kế hoạch và ghi nguyên nhân được xác minh trước khi sửa.

## Kế hoạch thực hiện 2026-12-01 — Xác nhận P1–P4 trước phân tích

- Đã đọc lại AGENTS, kế hoạch X.23, BUG-0015, frontend guidelines và code upload/pipeline/identity trước code. Yêu cầu mới: xác nhận người thật trước khi bắt đầu, tái sử dụng lựa chọn khi phân tích lại. Chuyển `ANALYZING → PLAN_READY → IN_PROGRESS` sau khi lưu phần này.
- Phạm vi: luồng Studio local; giữ YOLO Pose 1920 và TrackNet hiện tại, không thêm model/trọng số từ repo khác. Hai người cho singles, bốn người cho doubles; P1/P2 đội A và P3/P4 đội B khi đánh đôi. Legacy `/testing` và clip chưa có xác nhận vẫn tương thích, không tự viết lại overlay/report cũ.
- UI sẽ cho chọn frame nguồn và khoanh đủ người theo thứ tự; đây là xác nhận thủ công trên hình, không giả lập nhận diện AI. Có cách nhập tọa độ bằng bàn phím. Không chạy Pass 1/Pass 2 trước khi xác nhận trong luồng Studio mới.
- Các bước theo thứ tự:
  1. Thêm bảng `player_identity_confirmations` theo video, trạng thái pending/confirmed, frame và box chuẩn hóa. API GET/PUT theo owner, đọc ảnh frame nguồn; validate số người, box/frame, đội, duplicate/overlap và trạng thái job. Xác nhận cùng payload idempotent; không sửa mapping khi kết quả đã tồn tại hoặc job đang chạy.
  2. Upload Studio gửi cờ chờ xác nhận; backend chưa queue job. Sau khi save, gọi reprocess Pass 1 hiện có. Chặn các đường start/reprocess/Pass 2 khi clip pending. Thêm resume identity từ danh sách video sau reload. Cloud RUN_PROCESSING=0 chưa có hợp đồng chuyển anchor sang worker, nên từ chối luồng này trước upload thay vì phân tích không có anchor.
  3. Tracker riêng cho clip đã xác nhận: nạp profile từ frame/box gốc, cố định slot/number/team_group, dùng ngoại hình nhiều vùng và continuity có kiểm tra; profile gốc không bị EMA ghi đè. Khi mất bằng chứng/overlap/tie thì không xuất P1–P4 đoán. Các cửa sổ giữ profile và số, reset local track ID đúng ranh giới. Khởi tạo tương tự khi reidentify overlay đã lưu nhưng không tự chạy lên dữ liệu người dùng.
  4. UI bước xác nhận riêng trước Pass 1, preview/seek frame, vẽ box và nhập tọa độ, hiển thị 4 danh tính và nút xác nhận rõ ràng. Adapter/API/Studio resume đồng bộ, thử lại việc queue không yêu cầu xác nhận lần nữa.
  5. Test API auth/owner/validation/idempotency/job guards/resume, tracker swap/occlusion/window/reset/rerun/unknown, frontend fixtures/build và browser thao tác thực. Đối chiếu trên frame/overlay/video tham chiếu, kiểm tra `/testing`; ghi độ phủ/những ca chưa xác định, không hứa tracking tự động đạt 100% trong mọi che khuất.
- File dự kiến: `db.py`, API `player_identities.py`, helper `player_identities.py`, `cv/confirmed_identity.py`, `cv/pass2.py`, guard `pipeline.py`/API queue, `media.py`/`main.py`, `frontend/src/studio/PlayerIdentityConfirmation.jsx`, `PipelineWorkflow.jsx`, Studio resume, adapter/API và tests.
- Migration: chỉ thêm bảng, không đổi nhãn/video/report hiện có. Bảng nằm trong cleanup video-scoped. Giữ snapshot SQLite local trước chạy schema mới; rollback code/bảng mới không sửa media. Không regenerate report hoặc chạy lại toàn bộ GPU trên clip người dùng để nghiệm thu.

| Tiêu chí bổ sung | Cách kiểm tra |
| --- | --- |
| Studio chưa queue phân tích trước xác nhận đủ P1–P4; reload tiếp tục bước này. | API tests + browser, DB job count |
| Lưu frame/box hợp lệ và giữ nguyên khi phân tích lại; owner khác không truy cập được. | API tests real temp SQLite |
| Số player không phụ thuộc trái/phải, không đổi theo ByteTrack ID; khi mơ hồ không âm thầm gán số. | Synthetic swap/occlusion/window tests + frame clip tham chiếu |
| Đội và player ID trong overlay thống nhất; không dùng dữ liệu chưa xác định để chấm nhầm người. | Pass 2 integration + downstream contract tests |
| Có thao tác bàn phím, retry API và queue; lỗi không làm mất lựa chọn đã lưu. | Browser UI + fixtures/build |

## Nhật ký triển khai 2026-12-01

- Backend: bảng `player_identity_confirmations` ([db.py](../../backend/app/db.py)), helper [player_identities.py](../../backend/app/player_identities.py), router [api/player_identities.py](../../backend/app/api/player_identities.py) đăng ký trong [main.py](../../backend/app/main.py). Upload [media.py](../../backend/app/api/media.py) nhận `confirm_players`, từ chối khi `RUN_PROCESSING=0`/S3 hoặc `match_type=auto`.
- Guard: `require_confirmation` gọi ở `start_processing`, `_build_do_pass2`, `_build_do_pass2_range` ([pipeline.py](../../backend/app/pipeline.py)) và ở đầu `process-single-rally` / `process-selection` / `process-selections` ([rally_analysis.py](../../backend/app/api/rally_analysis.py)) — đặt trước các side effect (rewrite label, backfill user_drawn).
- Tracker: [confirmed_identity.py](../../backend/app/cv/confirmed_identity.py) thêm mới; [pass2.py](../../backend/app/cv/pass2.py) dùng cho `run_pass2` và `reidentify_stored_pass2` (đã sửa `SELECT *` vì tracker đọc `video["id"]`), ghi `unidentified_players` ở cả hai đường.
- Frontend: [PlayerIdentityConfirmation.jsx](../../frontend/src/studio/PlayerIdentityConfirmation.jsx) (bước 2 mới), [PipelineWorkflow.jsx](../../frontend/src/studio/PipelineWorkflow.jsx) thêm stage `identity` + buộc chọn Đơn/Đôi, [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js) thêm `startPickleIQAnalysis({confirmPlayers})`, `normalizePlayerIdentityState`, `confirmPlayerIdentities`, `queueFirstPass`, `resumeIdentityState`, trạng thái `needs-identity`; [api.js](../../frontend/src/api.js) thêm 3 endpoint; [StudioApp.jsx](../../frontend/src/studio/StudioApp.jsx) resume `needs-identity`/`resumeStage=identity`.
- Sau khi rà diff: chặn `PATCH match_type` khác giá trị đã xác nhận ([media.py](../../backend/app/api/media.py)); `listPastClips` coi clip `confirmed` chưa có job Pass 1 là `needs-identity` (lưu xong nhưng queue hụt); `save()` hiển thị trạng thái khoá anchor ngay cả khi queue lỗi để lần thử lại đi qua đường idempotent; `reidentify_stored_pass2` xoá `unidentified_players` cũ khi frame đã nhận diện lại.
- Test đã viết: [test_player_identities.py](../../backend/app/tests/test_player_identities.py) (API/owner/validation/idempotent/job guard/thứ tự guard), [test_confirmed_identity.py](../../backend/app/cv/tests/test_confirmed_identity.py) (swap/occlusion/window/abstain/singles), fixture `normalizePlayerIdentityState` trong [verify-pickleiq-integration.mjs](../../frontend/verify-pickleiq-integration.mjs).
- **Chưa chạy được** `pytest` / `node verify` / `npm run build` trong phiên này (Bash bị chặn). Không được coi là đã nghiệm thu cho tới khi các lệnh đó đạt.

## 0. Cập nhật kế hoạch sau khi tái hiện lại — 2026-11-27

Người dùng xác nhận lại cùng lỗi trên `original1.mp4`: frame đầu khoảng `95` đang gán người đứng bên trái là P1; đến khoảng `1:20` (frame `2412`, PHA 4), chính người này bị đổi thành P2. Ảnh hiện tại xác nhận điểm bắt đầu; mốc 1:20 là đối chiếu hồi quy bắt buộc.

### Bất biến sản phẩm cần giữ

- Mỗi slot P1–P4 gắn với **một vận động viên vật lý** từ lần nhận diện tin cậy đầu tiên tới hết clip.
- Đổi vị trí trái/phải trong cùng đội, đi qua nhau, bị che khuất, qua ranh giới Pass 2 window hoặc đổi sân near/far không được tự đổi `slot`, `number` hay `team_group` của người đó.
- Vị trí trên sân chỉ là tín hiệu nối track ngắn hạn; không dùng vị trí trái/phải để định danh lâu dài.
- Khi không đủ bằng chứng nối người, giữ mapping tin cậy gần nhất và đánh dấu `identity_ambiguous`; không đổi P1/P2 theo phép ghép có chi phí gần hòa và không cập nhật appearance baseline bằng mẫu mơ hồ.

### Điều chỉnh so với giải pháp cũ

- Kiểm tra mã hiện tại: `PlayerObs` đã có `track_id`, nhưng `identity.py` chưa dùng nó trong `_assign_team_descs` / `_match`; `new_window()` xóa `court_xy`, nên ghép người ở đầu window mới dựa nhiều vào màu áo. `_match()` vẫn trả cặp chi phí thấp nhất khi `ambiguous=True`, rồi gán slot và có thể cập nhật EMA.
- Dùng `track_id → slot` như neo chắc trong cùng `PoseTracker` sequence; xóa map khi `new_sequence()` reset ByteTrack. Track ID chỉ là khóa tạm, không được xem là danh tính toàn clip.
- Qua window, nối tracklet bằng baseline appearance nhiều vùng (áo, quần và vùng phụ chỉ khi crop/keypoint đủ tin cậy), lịch sử slot đã xác nhận và trajectory ngắn quanh ranh giới. Position prior có thời hạn ngắn, không được vượt qua bằng chứng người đã đổi vị trí hoặc đổi sân.
- Tách profile ban đầu đáng tin cậy khỏi EMA cập nhật. Chỉ cập nhật profile khi assignment có margin đủ rõ; freeze baseline sau nhiều frame nhất quán để một lần gán sai không kéo theo drift toàn trận.
- Với tie không phân giải được, giữ số slot đã neo và báo ambiguity thay vì hoán đổi hai vận động viên. Không dùng `assign_numbers_at_serve()` để đánh số lại sau khi cả hai đội đã được anchor.

### Kế hoạch triển khai đã làm rõ

1. Tạo bản audit cho `original1.mp4`: đọc mapping P1/P2 và track ID tại frame `95`, trong các frame trước/sau `2412`, tại mọi window boundary và lúc hai người đổi vị trí; xác định thời điểm swap đầu tiên. Lấy thêm các mẫu ở nửa sau clip để bắt drift tích lũy.
2. Thêm neo track ID theo window và test đảm bảo ByteTrack giữ ID thì slot không đổi; test thêm trường hợp track ID reset ở window mới.
3. Bổ sung matching qua window với baseline appearance nhiều mẫu và trajectory ngắn hạn; chỉ dùng position làm tie-breaker ngắn hạn, không ràng slot vào bên trái/phải. Bỏ cập nhật appearance khi ambiguous hoặc profile distance bất thường.
4. Xử lý matching mơ hồ theo nguyên tắc không âm thầm đổi số; bảo toàn `identity_ambiguous` để overlay có thể phân biệt mapping suy luận với mapping chắc chắn.
5. Chạy lại identity trên clip chuẩn để sửa overlay cũ; xác định và tái tạo các contact/report phụ thuộc `player_id` nếu dữ liệu cache đang dùng mapping sai. Ưu tiên `reidentify_stored_pass2()` nếu đủ dữ liệu để khôi phục; nếu không, chạy lại Pass 2 cho `original1.mp4`.
6. Đo lại cùng danh tính vật lý tại toàn bộ 31 pha và kiểm tra hồi quy clip `vd3 oick.mp4`; so sánh số lần identity switch, ambiguity và độ phủ P1–P4 trước/sau.

### Tiêu chí nghiệm thu bổ sung

- `original1.mp4`: người bên trái được gán P1 tại frame 95 vẫn là P1 ở frame 2412/PHA 4 và đến hết clip, kể cả khi hai đồng đội đổi vị trí; P2 cũng giữ đúng người tương ứng.
- Không có swap `P1↔P2` hoặc `P3↔P4` xuyên window/đổi sân; nếu bằng chứng không đủ thì frame liên quan phải được đánh dấu ambiguous thay vì gán nhầm im lặng.
- Chỉ số đánh giá dùng nhãn người thật xuyên suốt clip, không chỉ so màu áo hoặc vị trí. Báo cáo riêng switch count, ambiguity rate và các frame không thể phân giải.
- `vd3 oick.mp4` và test synthetic cho crossing/occlusion/window reset tiếp tục giữ đúng slot.

## 1. Mô tả lỗi

Trong `original1.mp4`, hai vận động viên cùng đội sân gần (cùng mặc áo tối) bị hoán đổi số hiệu giữa các pha bóng:

| Thời điểm | Người bên trái gần | Người bên phải gần |
|-----------|--------------------|--------------------|
| PHA 1 (0:01, frame 28) | **P1** ✓ | **P2** ✓ |
| PHA 4 (1:20, frame 2412) | **P2** ✗ | **P1** ✗ |

Yêu cầu: mỗi người vật lý phải giữ cố định 1 số hiệu duy nhất từ đầu đến cuối video, bất kể đổi vị trí trái/phải trên sân hay đổi sân gần/xa.

## 2. Phân tích nguyên nhân gốc

### 2.1 Luồng hiện tại

```
Pass 2 chia video → N cửa sổ (window, ~300–1500 frame mỗi cửa sổ)
  ├── Mỗi frame: YOLO Pose → ByteTrack track_id → PlayerObs
  ├── identity.py:  assign(frame, obs, frame_idx)
  │     └── _assign_team_descs(): match obs ↔ _Identity slots
  │           dùng: position (court_xy) + appearance (HS + V + Lab + dominant colour)
  └── Giữa 2 cửa sổ: new_window()
        └── XÓA court_xy → chỉ còn appearance để re-match
```

### 2.2 Điểm yếu

| Điểm yếu | Giải thích |
|-----------|-----------|
| **Mất vị trí giữa cửa sổ** | `new_window()` gọi `idn.court_xy = None` → 100% dựa vào ngoại hình |
| **ByteTrack track_id bị bỏ qua** | `identity.py` nhận `PlayerObs.track_id` nhưng **không dùng** — chỉ dùng appearance + position |
| **Đồng đội giống áo** | Hai người cùng đội mặc áo tối tương tự → histogram cost gần bằng nhau → `_match()` trả `ambiguous=True` → chọn may rủi |
| **EMA bị nhiễu** | Nếu frame N gán sai P1↔P2, EMA cập nhật profile sai → các frame sau càng khó sửa (drift tích lũy) |

### 2.3 Tái hiện bằng dữ liệu

```
original1.mp4 — cửa sổ 0 (frames 27–402):
  frame  27: near dets=[track_id=1 ← P1, track_id=2 ← P2]  ← gán lần đầu, OK
  frame 402: near dets=[track_id=1 ← P1, track_id=2 ← P2]  ← vẫn OK (cùng window)

Cửa sổ 1 bắt đầu (frames 657–963):
  new_window() → xóa court_xy → chỉ còn appearance
  frame 657: near dets=[track_id=3 ← ???, track_id=4 ← ???]
  → track_id mới (ByteTrack reset), appearance giống nhau
  → _match() trả ambiguous=True, chọn NGƯỢC → P1↔P2 bị hoán đổi
```

## 3. Giải pháp đề xuất — 4 tầng neo cố định

### Tầng 1: Neo bằng YOLO `track_id` trong cùng cửa sổ

**Vấn đề**: Trong cùng 1 cửa sổ, ByteTrack duy trì `track_id` liên tục frame-to-frame. Nhưng `identity.py` không dùng thông tin này — nó chạy lại appearance matching mỗi frame.

**Giải pháp**: Duy trì bảng `track_id → slot` trong mỗi cửa sổ.

```python
class PlayerIdentityTracker:
    def __init__(self, ...):
        ...
        self._tid_map: dict[int, int] = {}  # track_id → identity slot id

    def new_window(self):
        ...
        self._tid_map.clear()  # ByteTrack reset → map cũ vô nghĩa

    def assign(self, frame, obs, frame_idx):
        for o in obs:
            if o.track_id > 0 and o.track_id in self._tid_map:
                # track_id đã được gán → dùng lại slot cũ, KHÔNG match lại
                known_slot = self._tid_map[o.track_id]
                idn = self._identity_by_id(known_slot)
                if idn and idn.team == o.team:  # vẫn cùng bên sân
                    o.slot = idn.id
                    o.number = idn.number
                    o.team_group = idn.group
                    self._update(idn, o, ...)  # cập nhật position + EMA nhẹ
                    continue
            # track_id mới hoặc chưa map → chạy appearance matching như cũ
            ...
        # Sau khi match xong, ghi nhận track_id → slot cho các frame sau
        for o in obs:
            if o.track_id > 0 and o.slot is not None:
                self._tid_map[o.track_id] = o.slot
```

**Hiệu quả**: Trong cùng 1 cửa sổ (~300–1500 frame), ByteTrack ít khi mất track → gần như 0% hoán đổi. Chỉ cần lo ranh giới cửa sổ.

**Độ phức tạp**: Thấp — thêm ~20 dòng code.

---

### Tầng 2: Giữ vị trí prior qua ranh giới cửa sổ

**Vấn đề**: `new_window()` xóa `court_xy = None` → appearance matching thuần túy giữa 2 cửa sổ. Nhưng thực tế giữa 2 pha liên tiếp, cầu thủ thường vẫn ở gần vị trí cũ.

**Giải pháp**: Giữ lại `court_xy` như prior yếu với trọng số giảm dần.

```python
def new_window(self):
    for idn in self._identities:
        idn.position_prior = idn.court_xy  # lưu vị trí cuối cùng
        idn.court_xy = None                # vẫn xóa position tracking chính
        idn.prior_age = 0                  # đếm frame kể từ window mới
    ...

def _cost(self, o, hist, dom, idn, frame_idx, ...):
    pos = 0.0
    if idn.court_xy is not None:
        pos = math.hypot(...) / self.POS_SCALE
    elif idn.position_prior is not None and idn.prior_age < 10:
        # Prior yếu: trọng số giảm theo số frame đã qua
        decay = 1.0 - idn.prior_age / 10.0
        pos = decay * 0.4 * math.hypot(
            o.court_xy[0] - idn.position_prior[0],
            o.court_xy[1] - idn.position_prior[1]
        ) / self.POS_SCALE
    ...
```

**Hiệu quả**: Phá hòa appearance khi 2 đồng đội giống áo nhưng đứng ở 2 vị trí khác nhau giữa các pha.

**Độ phức tạp**: Thấp — thêm ~15 dòng code.

---

### Tầng 3: Đặc trưng cá nhân phụ (shorts, skin tone)

**Vấn đề**: Khi cả 2 người mặc áo giống hệt, torso histogram không phân biệt được. Nhưng họ thường khác nhau ở quần, giày, tone da, kiểu tóc.

**Giải pháp**: Trích thêm histogram phụ từ vùng bổ sung.

| Vùng | Cách trích | Trọng số |
|------|-----------|---------|
| **Quần** (1/3 dưới bbox, dưới hông kpts 11-12) | 8×8 HS histogram | 0.20 |
| **Da cánh tay** (vùng giữa shoulder kpts 5-6 và elbow kpts 7-8) | Lab mean | 0.10 |

```python
@dataclass
class _Appearance:
    hs_hist: np.ndarray       # torso 16×16 HS (đã có)
    v_hist: np.ndarray        # torso 16-bin V (đã có)
    lab_mean: np.ndarray      # torso Lab mean (đã có)
    dom: tuple | None         # dominant colour (đã có)
    shorts_hist: np.ndarray | None = None  # MỚI: quần 8×8 HS
    skin_lab: np.ndarray | None = None     # MỚI: Lab mean da tay

def _appearance_desc(frame, box, keypoints):
    ...  # torso crop hiện tại
    # Thêm: crop quần (y từ hip đến đầu gối hoặc 2/3 dưới bbox)
    shorts_crop = _shorts_crop(frame, box, keypoints)
    if shorts_crop is not None:
        shorts_hsv = cv2.cvtColor(shorts_crop, cv2.COLOR_BGR2HSV)
        shorts_hist = cv2.calcHist([shorts_hsv], [0, 1], None, [8, 8], [0, 180, 0, 256])
        cv2.normalize(shorts_hist, shorts_hist, alpha=1.0, norm_type=cv2.NORM_L1)
    # Thêm: crop da tay
    skin_crop = _arm_skin_crop(frame, keypoints)
    skin_lab = cv2.cvtColor(skin_crop, ...).mean(...) if skin_crop ...
    return _Appearance(..., shorts_hist=shorts_hist, skin_lab=skin_lab)
```

**Hiệu quả**: Phân biệt cá nhân ngay cả khi áo giống hệt — quần, giày, tone da thường khác.

**Độ phức tạp**: Trung bình — cần viết `_shorts_crop()` và `_arm_skin_crop()`, cập nhật `_app_dist()` và `_Identity`.

---

### Tầng 4: Tích lũy confidence qua nhiều cửa sổ

**Vấn đề**: Nếu cửa sổ W₃ gán sai, EMA cập nhật profile sai → W₄, W₅ tiếp tục sai (drift tích lũy).

**Giải pháp**: Lưu "baseline appearance" đông cứng sau N frame đầu, dùng làm mỏ neo không bị drift.

```python
class _Identity:
    ...
    baseline_hist: np.ndarray | None = None  # đông cứng sau 30 frame đầu
    baseline_lab: np.ndarray | None = None

    def freeze_baseline(self):
        """Gọi 1 lần sau khi tích lũy đủ sample."""
        if self.hist is not None and self.baseline_hist is None:
            self.baseline_hist = self.hist.copy()
            self.baseline_lab = self.lab_mean.copy() if self.lab_mean is not None else None

def _app_dist(self, desc, dom, idn):
    # Khoảng cách bình thường (đã có)
    d_current = ...
    # Khoảng cách so với baseline đông cứng
    if idn.baseline_hist is not None:
        d_baseline = cv2.compareHist(idn.baseline_hist, desc.hs_hist, ...)
        return 0.6 * d_current + 0.4 * d_baseline  # neo về baseline
    return d_current
```

**Hiệu quả**: Ngăn drift tích lũy — nếu W₃ gán sai, baseline vẫn giữ profile đúng → W₄ có thể tự sửa.

**Độ phức tạp**: Trung bình — cần xác định thời điểm đông cứng và xử lý edge case.

---

## 4. Thứ tự triển khai

```mermaid
flowchart LR
    A["Tầng 1\nTrack-ID anchoring\n★★★★ hiệu quả\n~20 dòng"] --> B["Tầng 2\nPosition prior\n★★★ hiệu quả\n~15 dòng"]
    B --> C["Tầng 3\nShorts + skin\n★★★ hiệu quả\n~80 dòng"]
    C --> D["Tầng 4\nBaseline freeze\n★★ hiệu quả\n~30 dòng"]
```

| Bước | Nội dung | Độ phức tạp | Hiệu quả dự kiến | Ghi chú |
|------|---------|------------|------------------|---------|
| **1** | Track-ID anchoring trong cửa sổ | Thấp | ★★★★ — ~70% hoán đổi | Fix chính; hầu hết hoán đổi xảy ra khi ByteTrack vẫn giữ track |
| **2** | Position prior qua ranh giới | Thấp | ★★★ — Phá hòa đồng đội giống áo | Kết hợp với bước 1 → ~90% |
| **3** | Shorts + skin histogram phụ | Trung bình | ★★★ — Phân biệt cá nhân | Cho trường hợp 4 người mặc giống nhau |
| **4** | Baseline appearance freeze | Trung bình | ★★ — Ngăn drift | Bảo hiểm dài hạn cho video dài >10 phút |

> [!IMPORTANT]
> **Bước 1 + 2 kết hợp** đủ để fix `original1.mp4` và hầu hết video pickleball thực tế.
> Bước 3 + 4 cần thiết cho trường hợp đặc biệt (toàn áo trắng, video >15 phút).

## 5. File cần sửa

| File | Thay đổi |
|------|---------|
| `backend/app/cv/identity.py` | Thêm `_tid_map`, position prior, shorts/skin desc, baseline freeze |
| `backend/app/cv/players.py` | Truyền `track_id` vào `assign()` (đã có trong `PlayerObs`) |
| `backend/app/cv/pass2.py` | Đảm bảo `reidentify_stored_pass2()` cũng dùng track_id nếu có |
| `backend/app/cv/tests/test_identity.py` | Thêm test cho track-ID anchoring, position prior, baseline freeze |
| `frontend/src/overlayDraw.js` | Không đổi — hiển thị `p.num` như cũ |

## 6. Tiêu chí nghiệm thu

- [ ] `original1.mp4`: P1 và P2 giữ cùng số hiệu từ PHA 1 đến PHA 14 (trước đổi sân)
- [ ] `original1.mp4`: P1 và P2 giữ số hiệu sau đổi sân (PHA 15–31)
- [ ] `vd3 oick.mp4`: P1–P4 ổn định xuyên suốt 15 pha
- [ ] Unit test: `test_track_id_anchoring_prevents_swap_within_window`
- [ ] Unit test: `test_position_prior_breaks_tie_across_windows`
- [ ] Unit test: `test_baseline_freeze_prevents_drift`
- [ ] Video mới upload: phân tích lần đầu gán đúng từ đầu đến cuối

## 7. Rủi ro & giảm thiểu

| Rủi ro | Giảm thiểu |
|--------|-----------|
| ByteTrack gán sai track_id (2 người chạy qua nhau) | Track-ID chỉ là hint, không override appearance matching khi cost quá cao |
| Position prior sai (người đổi chỗ giữa 2 pha) | Prior decay 10 frame → ảnh hưởng rất ngắn, appearance vẫn quyết định |
| Shorts crop bị nhiễu (tay che quần) | Dùng keypoints confidence > 0.5 để gate; fallback = không dùng |
| Baseline đông cứng profile sai (gán sai từ đầu) | Chỉ freeze sau ≥30 frame consistent (ambiguous=False liên tục) |



## 8. Nh?t k? tri?n khai ? 2026-11-27

- ?? x?c nh?n d? li?u `original1.mp4`: PHA 1 (frame 28) v? PHA 4 (frame 2412) thu?c hai c?a s? Pass 2 kh?c nhau; overlay l?u hi?n t?i th? hi?n P1/P2 ??i v? tr? tr?i/ph?i.
- ?? th?m neo `track_id ? slot` trong m?t sequence ByteTrack, x?a neo khi sang c?a s? m?i, v? d?ng ?i?m s?n c?a c?a s? tr??c nh? tie-breaker y?u khi t?i gh?p.
- ?? l?u `track_id` ri?ng trong overlay. Khi ??c overlay c? kh?ng c? tr??ng n?y, kh?ng c?n nh?m `id` P1/P2 th?nh ID detector.
- Ki?m tra c? ph?p: `python -m py_compile backend/app/cv/identity.py backend/app/cv/pass2.py` th?nh c?ng. Ch?a ch?y test CV ho?c ??i chi?u l?i ?? 31 pha; X.23/BUG-0015 v?n ?ang m? cho t?i khi c? ki?m ch?ng danh t?nh v?t l? tr?n clip.

## Tri?n khai b? sung ???c y?u c?u ? 2026-12-01

- ?? ??c l?i k? ho?ch, AGENTS v? m? th?c t? tr??c s?a. Ng??i d?ng ?? y?u c?u th?c hi?n, g?m s?a clip hi?n t?i. ?? ch?p b?n m? ??u phi?n t?i `data/debug/x23-identity/before/`.
- Audit crop x?c minh P3 ?o tr?ng, P4 ?o xanh ??m; t?i frame 1300/1390 mapping ?? ??o. So descriptor frame 1390 v?i neo frame 134 cho kho?ng c?ch ??ng th?p h?n r? r?ng (?o tr?ng?P3 0.291 so P4 0.528; ?o xanh?P4 0.300 so P3 0.470). Clip d?ng nh?nh legacy ch?a c? neo.
- ?i?u ch?nh tri?n khai: gi? API x?c nh?n ban ??u b?t bi?n; th?m c?ng c? repair local d?nh cho clip ?? c? k?t qu?, dry-run tr?n b?n sao DB tr??c khi publish atomically. T?i s? d?ng neo frame 134 theo ng??i d?ng ?? ch? r?. Kh?ng m? kh?a PUT mapping t?y ti?n gi?a l?c ?? c? report.
- Baseline tests tr??c s?a: 26 passed, 7 failed; 7 l?i ? fixture `_FullObs` thi?u `track_id` so v?i h?p ??ng `PlayerObs`. S?a fixture c?ng ki?m th? h?nh vi m?i, kh?ng coi baseline l? PASS.

### ?i?u ch?nh sau review staging ? 2026-12-01

- ?? t?m frame sai ??u ti?n quan s?t ???c ? ??u window m?i: frame 1256 g?n ?o xanh ??m th?nh P3; frame 1265 ?o tr?ng c?n P3 nh?ng t?i 1270 b? ??i th?nh P4. H? s? m?u ?o l?c ??u v?n ph?n bi?t ???c hai ng??i; track m?i v? c?ch gh?p/neo c? ?? duy tr? nh?m mapping.
- B?n staging v3 ???c xem to?n b? 26 m?c crop (m?c l?i + ??i di?n c?c pha) tr??c publish. Ph?t hi?n th?m frame 14755: P2 quay m?t tr??c ?o t?i b? gh?p sang P4; **kh?ng publish v3**. B? sung gi?i h?n theo ??i ?? x?c minh v? probe ??i s?n ?? hai ??i trong nhi?u frame cho `ConfirmedIdentityTracker`; ghi version v4.
- ?? b? sung histogram HSV v?ng qu?n ?? ph?n bi?t hai ?o tr?ng ? `original1.mp4`; ki?m tra tr?c ti?p source frames 95 v? 2412 x?c nh?n c? P1/P2 ??ng ng??i, kh?ng ch? n? b?ng unknown. Ph?p ??i chi?u `vd3 oick.mp4` hi?n ch? l? smoke/abstention tr?n 3 m?c, ch?a c? ground truth ?? ?? k?t lu?n h?t identity switch.
- K?t qu? tr??c final review: 47 test identity/API/repair ??t; 56 test contact/frame metrics/report stats/match summary ??t ? l?n ch?y tr??c (t?ng l?c ?? 101 v?i 45 test identity). Adapter fixtures v? overlay fixtures PASS, build PASS. Hai test coaching c? l?i ???c ghi ri?ng BUG-0027; kh?ng s?a logic coaching trong task n?y.

## K?t qu? tri?n khai v? t? review ? 2026-12-01

- Quy?t ??nh: [DEC-0008](../tracking/DECISIONS.md#dec-0008). ?? review ph?n thay ??i so v?i b?n m? ??u phi?n t?i `data/debug/x23-identity/before/`; gi? nguy?n thay ??i c? s?n kh?c trong working tree, kh?ng commit/push.
- `cv/identity.py`: descriptor th?n/qu?n v? reference g?c; x?c minh track t?i s? d?ng, ch?n gh?p m? h?/cost qu? cao, c?n nhi?u frame cho track m?i, kh?ng EMA t? ambiguity; h?t h?n v? tr? c? v? kh?ng renumber ngay c? tr??c l?n serve ??u ti?n.
- `cv/confirmed_identity.py`: gi? h? s? g?c, n?i tracklet c? continuity, ba frame x?c nh?n, gate ??i/orientation v? abstention. Profile g?c/s? gi? qua window; tests ki?m tra ??i tr?i/ph?i, track ID t?i s? d?ng, che khu?t, ??i s?n v? ?o quay m?t tr??c kh?c m?u.
- `cv/pass2.py` v? canvas: kh?ng fallback track ID th?nh ID ng??i; l?u ??y ?? geometry c?a quan s?t ch?a x?c ??nh ?? s?a l?i ???c; v? P? trung t?nh; t?nh speed ch? t? ID tin c?y li?n ti?p, kh?ng n?i qua frame/window thi?u. Reidentify ghi tr?n overlay trong transaction.
- `identity_repair.py`, `repair_player_identity.py`: validate neo b?ng c?ng validator API; stage tr?n b?n sao SQLite, t?i t?o contact/coaching/summary/export, publish theo video atomically v? ch?n khi input thay ??i ho?c c? job ?ang ch?y. Test g?m clip t?ng h?p gi?i m? th?t, kh?i ph?c v? rollback gi?a transaction.
- `audit_player_identity.py`: ??c SQLite `mode=ro`, xu?t crop/frame/ID ??i chi?u, h? tr? DB staging. Crop/DB/export th?t ch? ? data/debug ?? ignore.

### Clip ?? s?a tr?n server

- Clip `vdpick6.mp4`, neo frame 134 theo ?nh ng??i d?ng: P1 h?ng/qu?n tr?ng, P2 v?ng neon/qu?n ?en, P3 ?o tr?ng, P4 ?o xanh ??m. ?? l?u confirmation ?? l?n ph?n t?ch l?i ti?p t?c d?ng ??ng neo.
- Th? m?c b?n ???c ?p d?ng: `data/debug/x23-identity/vdpick6-v4/`, g?m `before.db`, `staged.db`, `manifest.json`, `checks.json`, `match-summary.json`, `match-export.json` v? crop audit. Revision `30ef2cfe58197925`, algorithm `physical-player-v4`.
- X? l? 14.384 frame overlay; 49.073 quan s?t ngu?n ??u c?n geometry sau repair. 45.281 c? ID (92,27%), 3.792 ch?a x?c ??nh (7,73%), kh?ng ID tr?ng trong m?t frame. ?? ki?m tra ball/world/event kh?ng ??i tr?n m?i frame. 31 quan s?t P3 s?t l??i c? `team` near do nhi?u foot/court nh?ng crop v?n ??ng ?o tr?ng; kh?ng d?ng ph?a s?n t?c th?i ?? t? ??i danh t?nh.
- ?? xem 26 m?c crop ??i di?n c?c pha/m?c l?i; frame 134 v? 1390 ??u gi? P3 tr?ng/P4 xanh. Frame 14755 P4 ??ng ng??i ?o xanh s?n xa; P2 quay m?t tr??c t?i ???c ?? P? khi ch?a ?? b?ng ch?ng. Kh?ng tuy?n b? 0 switch tr?n c?c frame ch?a c? nh?n ng??i th?t ??c l?p.
- Contact t?o l?i: 446 s? ki?n. Coaching t?o l?i t? s? li?u m?i b?ng template c?c b?, kh?ng g?i LLM ngo?i; kh?ng gi? prose g?n nh?m ng??i t? report c?. Summary/stats/export truy v?n t? c?ng k?t qu? m?i. Kh?ng thay t?p demo `tran_dau_mau_export.json` c?a ng??i d?ng.
- Publish ?? ch?y th?nh c?ng: t? backend, `.venv/Scripts/python.exe repair_player_identity.py 90ab745f4a46448e8b777a815a262de1 --output ../data/debug/x23-identity/vdpick6-v4 --publish`.
- Rollback n?u c?n, tr??c khi clip c? thay ??i m?i: c?ng l?nh thay `--publish` b?ng `--rollback`. Fingerprint ch?n ghi ?? thay ??i sau repair; test ?? x?c minh kh?i ph?c ??ng clip v? kh?ng ch?m clip kh?c.

### Ki?m tra cu?i

- `pytest` cho `cv/tests/test_identity.py`, `cv/tests/test_confirmed_identity.py`, `tests/test_player_identities.py`, `tests/test_identity_repair.py`, `rallyanalysis/tests/test_contact_detect.py`, `test_frame_metrics.py`, `test_report_stats.py`, `test_match_summary.py`: **103 passed**.
- `node frontend/verify-overlay-draw.mjs`: PASS, g?m quan s?t unknown kh?ng ???c hi?n th? th?nh P3 t? track ID=3. `node frontend/verify-pickleiq-integration.mjs`: PASS. `npm.cmd run build`: PASS.
- `original1.mp4`: d?ng h? s? source frame 27, replay ?o?n ng?n tr??c m?c 95, 2412 v? 7000. Frame 95 P1/P2 ??ng th? t? neo; frame 2412 s?a ??ng ng??i P1 ?ang mang nh?n c? P2 v? ng??c l?i. Kh?ng s?a DB/clip n?y. B?ng ch?ng `data/debug/x23-identity/reference-regression.json`.
- `vd3 oick.mp4`: ch? smoke ba ?o?n source, c? quan s?t kh?ng x?c ??nh v? ch?a g?n nh?n ng??i th?t ?? k?t lu?n mappings sau ??i s?n. Ch?a nghi?m thu ??y ?? clip h?i quy n?y.
- Test coaching m? r?ng: 152 passed, 2 failed trong l?n ch?y tr??c; hai failure l? h?nh vi template coverage ?? t?n t?i trong coaching kh?ng s?a ? task n?y, ghi [BUG-0027](../tracking/BUGS.md#bug-0027). Kh?ng b?o to?n suite xanh.
- ?? kh?i ??ng l?i hai dev server b?ng `npm.cmd run dev` sau ki?m tra ??ng c?ng/PID. HTTP c? auth owner x?c nh?n confirmation frame 134; overlay frame 134/1390/14755 ??ng revision; GET match-summary/report-stats/coaching-report th?nh c?ng. `/` v? `/testing` ??u HTTP 200. ??y l? smoke HTTP v? canvas fixtures; ch?a thao t?c browser t??ng t?c v? phi?n kh?ng c? c?ng c? browser.
- C?n t?i l?i trang (Ctrl+F5) ?? b? cache overlay trong b? nh? c?a phi?n ?ang m?.

### Tr?ng th?i sau b?n giao

B?n s?a v? d? li?u c?a clip ng??i d?ng b?o ?? ?p d?ng. Gi? X.23 ? IN_REVIEW v? BUG-0015 m? cho ph?n nghi?m thu l?ch s? r?ng h?n: nh?n ng??i th?t to?n b? original1/vd3, m?i window/??i s?n, v? browser t??ng t?c cho lu?ng x?c nh?n c?. Kh?ng coi c?c ph?n ch?a ki?m ch?ng l? DONE. Kh?ng c?n thao t?c tri?n khai ?ang ch?y cho clip ?? s?a.
