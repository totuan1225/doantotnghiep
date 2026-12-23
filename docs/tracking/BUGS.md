# Sổ bug PickleIQ

## BUG-0117

Backend phân tích không phản hồi khi kiểm tra hai dịch vụ

- 2026-12-23 · OPEN · Mức cao · [X.90](../tasks/X.90.md). `curl` cổng 8420 không kết nối được, `/api/health` qua Vite trả 500. Phiên tmux X.86 đã dừng. Mong đợi cả hai trả 200 cùng lúc với CVAT. Kế hoạch xác nhận không có ghi dở, giữ bản sao SQLite, chạy lại cấu hình GPU đã có và kiểm tra cả hai địa chỉ.
- 2026-12-23 · IN_PROGRESS · Không thấy tiến trình Uvicorn của PickleIQ hoặc phiên tmux. Chưa rõ tác nhân dừng. SQLite quick_check đạt và không còn job đang chạy hay chờ.
- 2026-12-23 · VERIFIED · Sao lưu SQLite bằng backup API rồi chạy lại `scripts/serve-gpu.sh` trong tmux `pickleiq-gpu`. HTTP 200 trực tiếp và qua Vite. So sánh SQLite bằng EXCEPT không có bản ghi cũ bị mất hoặc đổi trong sáu bảng đã kiểm tra.
- 2026-12-23 · CLOSED · Sau khi rà soát và chạy lại kiểm tra, cả hai cổng vẫn phản hồi 200 trong lúc CVAT hoạt động. Giữ log khởi động cục bộ để hỗ trợ chẩn đoán nếu tái diễn.

## BUG-0116

Bộ xuất TrackNet vẫn ghi nhận mẫu khi ghi JPEG thất bại

- 2026-12-23 · OPEN · Mức vừa · [X.90](../tasks/X.90.md). Dùng MP4 thử và một mốc ở frame 5, giả lập `cv2.imwrite` trả `False` trong `export_tracknet_dataset.py`. Bộ xuất trả một mẫu dù không tạo được ảnh nào. Mong đợi dừng trước khi tạo manifest tham chiếu ảnh thiếu. Kế hoạch kiểm tra kết quả ghi tại hàm dùng chung và thêm test hồi quy.
- 2026-12-23 · IN_PROGRESS · Đã tái hiện 1 mẫu, 0 JPEG. Vòng xuất thêm frame vào tập đã ghi mà không xem giá trị trả về.
- 2026-12-23 · VERIFIED · Kiểm tra giá trị trả về của `cv2.imwrite`, dừng với OSError và không công bố tập CVAT dở. Test mô phỏng lỗi, luồng cũ và smoke GPU với hai video thử đều đạt.
- 2026-12-23 · CLOSED · Rà soát diff và đối chiếu kết quả xuất clip hợp lệ trước và sau sửa, 18 ảnh và manifest giống nhau.

## BUG-0115

Điểm bóng và dấu ngắm khi gắn nhãn không hiện trên video trong Setup

- 2026-12-23 · OPEN · Mức vừa · Phát hiện khi [đánh giá X.88](../tasks/X.88.md), theo dõi sửa ở [X.89](TASK_STATUS.md). Trong `/testing`, mở clip, giữ tab Setup, bật Mark ground truth, nhấp tâm bóng rồi nhấn N. `Workspace.jsx` truyền nguồn overlay rỗng và `VideoPlayer.jsx` thoát trước khi vẽ dấu ngắm và điểm đã lưu. Dữ liệu vẫn có thể lưu nhưng người dùng không thấy điểm trên hình. Mong đợi hiển thị cả hai khi gắn nhãn dù không có overlay. Kế hoạch tách phần vẽ nhãn tay khỏi nhánh vẽ kết quả phân tích, kiểm tra các tab với và không có dữ liệu Pass 1/2.

## BUG-0114

Log fine-tune báo CPU dù model đang chạy trên GPU

- 2026-12-23 · OPEN · Mức thấp · [X.83](../tasks/X.83.md). Chạy `finetune_tracknet.py` trên CUDA với một mẫu train và một mẫu validation. Script in thiết bị yêu cầu rồi luôn báo CPU-bound. Mong đợi thiết bị thực sau khi chuyển model, cảnh báo CPU chỉ khi chạy CPU. Kế hoạch sửa log ở CLI, chạy lại cả CUDA và CPU.
- 2026-12-23 · IN_PROGRESS · Tái hiện log `device: cuda` và `CPU-bound` cùng lượt trên RTX 3090. Thông báo in vô điều kiện trước vòng lặp.
- 2026-12-23 · VERIFIED · In thiết bị sau khi chuyển model, chỉ cảnh báo nếu CPU. Thử lại 1 epoch trên cả hai thiết bị, chỉ CPU có cảnh báo. Cả hai tệp có tham số thay đổi và hữu hạn.
- 2026-12-23 · CLOSED · Rà soát diff, đối chiếu log CPU và CUDA, 25 test liên quan đạt.

- BUG-0106 · 2026-12-23 · CLOSED · [X.80](../tasks/X.80.md) · Gap confirmed_play làm lỗi biến i. Dùng enumerate và kiểm tra hàng cuối.
- BUG-0107 · 2026-12-23 · CLOSED · [X.80](../tasks/X.80.md) · DELETE mark của chủ video trả 403. Tra video theo đường dẫn lồng.
- BUG-0108 · 2026-12-23 · CLOSED · [X.80](../tasks/X.80.md) · Video thiếu vẫn trừ quota. Kiểm tra file trước khi ghi.
- BUG-0109 · 2026-12-23 · CLOSED · [X.80](../tasks/X.80.md) · Tổng chưa biết bị thay bằng số cú gap. Giữ None và ghi nhận riêng.
- BUG-0110 · 2026-12-23 · CLOSED · [X.80](../tasks/X.80.md) · Chat có thể đổi tham số chung. Giới hạn công cụ và thực thi cho ADMIN.
- BUG-0111 · 2026-12-23 · CLOSED · [X.80](../tasks/X.80.md) · Hai profile bật TrackNet ngoài ý muốn. Tắt mặc định và kiểm tra override.
- BUG-0112 · 2026-12-23 · CLOSED · [X.80](../tasks/X.80.md) · Upload chặn event loop. Chạy handler đồng bộ trong thread pool.
- BUG-0113 · 2026-12-23 · CLOSED · [X.80](../tasks/X.80.md) · Bearer còn hiệu lực sau logout. Tăng phiên bản xác thực và thử token cũ.

## BUG-0099 — Shot candidates ngoài selected rally spans không được rà cùng toàn video

- Reported 2026-12-16, severity high, `IN_PROGRESS`, [X.76](../tasks/X.76.md). Public summary chỉ đếm contact estimates bên trong rally spans. Pass 1 tìm hoạt động ngoài spans cho score coverage, nhưng các vùng đó không được kiểm contact candidates; Pass2 source reader còn dừng tại end frame của rally cuối.
- Expected: đọc timeline tới frame cuối video; vùng activity ngoài spans tạo candidates riêng cho review, không tự thêm vào rally hoặc shot total. Shot metrics phải hiển thị đúng phạm vi/ước tính và trạng thái coverage.
- Fix applied: full-timeline summary and separate Pass2 coverage overlay, with auto-queue and a backfill endpoint. Human coverage reviews persist `play`/`non_play` labels and confirmed shot additions. For videopick8, 8/8 regions were reviewed (1 play/fault with one manually confirmed shot, 7 non-play); summary now reports 109 estimated shots across 24 detected spans. Remaining: expose review controls in the UI and validate this workflow on other clips; automated contact totals remain estimates.

## BUG-0097 — Gemini reports `sdk_missing` after the request is queued

- Reported 2026-12-15, severity medium, `OPEN`, [X.75](../tasks/X.75.md). The saved Gemini pilot job for `videopick8.mp4` failed at 5% with `sdk_missing`; `google.genai` imports in `backend/.venv` but is absent from system Python. The API currently queues work and records daily usage before the worker imports the SDK, so a local environment failure looks like a provider attempt and consumes quota.
- Expected: check the SDK in the same backend interpreter before creating a job or usage record; the dev entry point should fail with an install hint if the required SDK is absent. A missing SDK must not consume Gemini quota.
- Fix applied: SDK loader reports the active interpreter; the endpoint checks it before quota reservation/job creation; `dev.ps1` checks the project `.venv` before starting; Studio explains how to restart after a saved `sdk_missing` failure. Preserved the failed job and usage audit row. Python compile, SDK import and frontend build pass; endpoint quota behavior still needs a live backend verification. Status remains `IN_PROGRESS`.

## BUG-0098 — Full-video Gemini review fails after about five minutes with a generic provider error

- Reported 2026-12-15, severity high, `OPEN`, [X.75](../tasks/X.75.md). The `full` job for `videopick8.mp4` ran 298.4 seconds and then failed at 5% as `provider_error`; the earlier 30-second pilot succeeded. No response token usage was recorded. The full-video exception detail was discarded, so its exact cause cannot be recovered from the saved job.
- Evidence: `google-genai` `APIError` exposes the HTTP code as `.code`, while the integration only checks `.status_code`, so rate limits and HTTP failures collapse into `provider_error`. The elapsed time is consistent with a provider request timeout but does not by itself prove that was the cause.
- Fix applied: configurable 15-minute SDK request/file-processing timeouts; stable classification reads Google SDK `.code`, status name, and timeout exceptions; logs only exception class and sanitized HTTP/provider status; jobs report upload, remote processing, and generation stages. Preserved the failed attempt's usage record. `py_compile`, synthetic 429/timeout/request-rejection classification checks, and frontend build pass. The original failure's exact provider response cannot be recovered. Status `IN_PROGRESS` pending a future provider run.

## BUG-0096 — Guard thống kê làm mất chức năng đo mà chưa có nguồn thay thế

- 2026-12-10, mức cao, `OPEN`, [X.73](../tasks/X.73.md). Sau X.72 public total_shotsluônnull, calibrationgatefail chặn190m, chỉ2outcomes; người dùng thấy bảng gầntrống. Guard phản ánh chưa đủ chắc chắn nhưng chưa xử lý cách đo. Hướng sửa trước triển khai: refit local court lines cho measurement, contact image/wrist evidence có frame audit, dùng estimated/partial rõphạmvi thay vì fake exact hoặc blanketnull, đồng bộAPI/UI/export và bảo vệ24bounds/source9clip. BUG-0089 calibration liên quan vẫnOPEN.
- 2026-12-11, mở rộng kế hoạch: tỷ số cũng không thể lấy 24 filtered spans làm coverage proof. Pass 1 overlay toàn video có repeated crossings ngoài spans; phải rà candidate gaps trước khi chốt. X.73 thêm coverage warnings bằng phép chiếu lại Pass 1 qua calibration đã kiểm, conservative observed bounce outcome proposals và local Studio review/tally. Build/py_compile PASS; còn mở: source review các gap/outcome, browser interaction và review persistence/API-export.

## BUG-0095 — Tổng pha summary lệch playback khi chỉ một phần overlay đủ coverage

- 2026-12-10, `VERIFIED` → `CLOSED` trong X.72: selected31/processed22/9unknown giữ đủtổngvà31exportsections, khớpcanonicalbounds9clip; không đọc thiếuoverlay thànhready.206tests/6fixtures/build/ChromePASS, nguồnkhôngđổi.

- 2026-12-10, mức vừa, phát hiện kiểm9clip [X.72](../tasks/X.72.md), `OPEN`. Clip0409fe… có31pha playback nhưng summary chỉ22vì `get_analyzable_rallies` bỏ9khoảng thiếucoverage. Mong đợi31pha phát hiện,22pha đủ dữ liệu,9pha chưa đủ; không đọc thiếu overlay như pha đã xác minh. Sửa tách selected ranges và analyzable IDs, đánh dấu missing trong quality; giữ cùng ball bounds và source dữ liệu.

## BUG-0094 — Export thay chỉ số thiếu bằng55/50 và coi pose peaks là cú thật

- 2026-12-10, `VERIFIED` → `CLOSED`: export2.1giữnull/zero/quality, confidence thiếu không thành.8; contactCandidatesunverified/shotCountnull/shotsempty. Null/zeroregression/APIexport/liveclip vàphầnsource31v22đạt. Khôngđếm646candidate thành646cú.

- 2026-12-10, mức cao, `OPEN`, [X.72](../tasks/X.72.md). `match_export.py` dùng `summary.get('forward_pressure_pct') or55`, finishing or50, missing distance thành0, shotCount từ toàn contact wrist peaks. Khi API trảunknown, export có thể phát số giả. Kế hoạch: giữnull/quality, tách contact candidates khỏi verified shots, không dựng skill hoặcscore fallback, thêm regression cho null/zero.

## BUG-0093 — Thống kê chuyển động và điểm tổng hợp thiếu biểu thị độ tin cậy

- 2026-12-10, `VERIFIED` → `CLOSED` với phạmvi côngbốX.72: quality/caligate/posecoverage, ngườiđixanhấtcólabelước tính; khônggaugeproxy56. Clip8distanceunknownvìpaintkhôngkhớp; khôngđổiraw/calibration hoặc tuyênbốđãđượcquãngđườngthật.206tests/6fixtures/build/ChromePASS;calibrationBUG-0089vẫnOPEN.

- 2026-12-10, mức vừa, `OPEN`, phát hiện qua audit chỉ đọc [X.71](../tasks/X.71.md). Screenshot190m thực tế189,6m của P4 tự chọn do quãng đường cao nhất, không phải VĐV được người dùng chọn. Tọa độ cxy phụ thuộc calibration lệch đã có BUG-0089. ForwardPressure53% là tỷ lệ mẫu cả4VĐV gần bếp/tiến lên; Finishing59% là tổ hợp heuristic từ outcome/kitchen;56/100 chỉ trung bình hai tỷ lệ. Chưa có ground truth định lượng/chuẩn kỹ năng để xác nhận độ chính xác, UI không thể hiện mức ước tính/chất lượng. Hướng sửa sau audit: kiểm calibration/quan sát/tính liên tục, nêu phạm vi đo, unknown khi thiếu dữ liệu và ghi rõ proxy; tách player đang chọn khỏi player xa nhất, kiểm chứng tập có nhãn trước diễn giải kỹ năng.

## BUG-0092 — Số cú đánh suy từ crossing có dùng world dự đoán/nội suy

- 2026-12-10, `VERIFIED` → `CLOSED` với đườngpublicX.72: khôngcôngbốcrossing/posepeaks thànhtổngcú; diagnosticlọcpredicted/interp,publictotal/TB/longest-shotsnull/qualityunknown. UI/exportkhônghồiphục131hoặc646từcachecandidate. **Chưa có tổngcú đãđếmđối chứng hoặc detectorcontacthoànchỉnh**; guardkhôngđồngnghĩasốcúđãchuẩn, needs_reviewgiữđúng.206tests/6fixtures/build/ChromePASS.

- 2026-12-10, mức cao về độ tin cậy thống kê, `OPEN`, audit [X.71](../tasks/X.71.md). `_count_rally_shots` ưu tiên `_confirmed_net_crossings(active_sub)` nhưng active_sub không loại obs=False/interp;131=124crossing debounce+7post-hit, chưa đếm từng va chạm vợt. Chạy lại chỉ với raw observed có116crossing,13/24pha đổi số crossing (không phải116cú đúng); phase5mới3crossing→0 khi bỏ predicted.646contact_events là ứng viên peak cổ tay, không phải646cú thật. Hướng sửa sau audit: hợp nhất bằng chứng hit/contact/flight có provenance và debounce, không dùng predicted làm xác nhận; annotate unknown/confidence và đối chiếu đếm tay. Chưa thay runtime/data.

## BUG-0091 — Winner fallback luôn suy đội thắng từ vị trí cuối khi chưa đủ bằng chứng

- 2026-12-10, `VERIFIED` → `CLOSED` cho fallbackX.72: bỏlast-positionwinner, dùngcanonicalterminalảnhcómeasurement+rostersides. Clip8chỉ2/24pha có bằngchứng,22unknown; UIghi1pha/đội trongtậpđãxácđịnh, không12–12điểmtrận. Roster/side-switch/predicted/missing/legacy/consumersPASS. Khôngkhẳngđịnhwinnercủa22phađãchuẩn.

- 2026-12-10, mức cao, `OPEN`, audit [X.71](../tasks/X.71.md). `infer_rally_outcome` có world point thì fallback `in_court_dead_winner`/`opponent_exit_out` dù không có terminal xác nhận; còn lấy cả điểm predicted/interp.24/24pha đều assigned outcome:11in_court_dead_winner,8opponent_exit_out,5opponent_out. UI12–12 là tổng pha thắng suy luận theo roster đổi sân, không có dữ liệu điểm trận thật;50/50 và Finishing59% phụ thuộc inference này. Summary chưa dùng image terminal X.70, phase4/23 vẫn cut2286/13411 thay2276/13400. Hướng sửa sau audit: chỉ assign winner từ terminal hợp lệ có quan sát, hỗ trợ unknown/coverage và shared bounds; phân biệt rally tally với match score; source-label winners trước xác nhận độ đúng. Chưa sửa ở lượt chỉ hỏi đánh giá.

## BUG-0090 — Fixture profile không gắn user khi kiểm router settings độc lập

- 2026-12-10, mức thấp, `OPEN`, ngoài phạm vi [X.70](../tasks/X.70.md). Bộ mở rộng tái hiện `test_llm_client.py::LLMClientTests::test_settings_http_endpoints`: FastAPI test chỉ include settings router, `/api/profile` đọc `request.state.user` nhưng fixture không có auth middleware/user. Settings/profile không thay đổi trong X.70. Cần bổ sung auth fixture đúng hợp đồng, không bỏ auth trong runtime để làm xanh test. Hai lỗi coaching đã có BUG-0027; kết quả mở rộng538pass/3fail không được ghi thành toàn bộ PASS.

## BUG-0089 — Hiệu chỉnh sân dùng lại không khớp hoàn toàn vạch sân clip mới

- 2026-12-10, mức vừa, `OPEN`, phát hiện khi audit [X.70](../tasks/X.70.md). Homography hiệu lực của videopick8 đặt near-baseline khoảngy806–810 trong khi vạch trắng ảnh nguồn khoảngy875–885, far-baseline cũng lệch. Polygon nguồn/ảnh lưu trong ignored x70/calibration90.jpg. Chưa đổi calibration hoặc raw; cần kiểm nguồn chọn calibration và độ lệch trên nhiều frame trước quyết định sửa/guard. Không quy mọi lỗi segmentation cho độ lệch này khi chưa đo quan hệ nhân quả.

## BUG-0088 — Khoảng pha chồng nhau làm API và giao diện khác số pha

- 2026-12-10, `VERIFIED` → `CLOSED`: cùng serve441,1333s bị mượn cho prep fragment không crossing và live fragment có crossing. Generic dedup bỏ prep, giữ serve/điểm thật; API/readiness/adapter/Chrome đều24pha không overlap.199tests liên quan,6Node fixtures và29nhóm Chrome PASS; snapshot/publication có rollback trong X.70.

- 2026-12-10, mức vừa, `OPEN`, [X.70](../tasks/X.70.md). API hiện trả24rally nhưng giao diện23 vì hai span13160–13264 và13261–13533 chồng4frame, adapter hợp nhất vùng playback. Cần làm rõ đó là padding cùng một lượt hay hai lượt khác; sửa nguồn segment tránh overlap/double count và giữ API/readiness/heatmap/contact đồng nhất. Không chỉ ép số tile ở frontend.

## BUG-0087 — Hai lượt chơi bị gộp trong pha12 videopick8

- 2026-12-10, `VERIFIED` → `CLOSED`: ảnh xác nhận possession ở giữa hai serve; barrier không bị merge lại, contact đang held bị loại kể cả ballistic fallback. Tự dựng5781–6193 và6254–6718 từ dữ liệu đo, không review timestamp riêng clip. Chrome hiển thị hai pha/seek lượt mới và blank trong possession. Không cắt197s vì source vẫn có bóng sống quanh200s. Các khoảng chưa đủ chứng cứ vẫn giữ bảo thủ; tests high-live/missing/đaFPS và shared consumers PASS.

- 2026-12-10, mức cao, `OPEN`, [X.70](../tasks/X.70.md). Người dùng báo pha12 chứa hai lượt chơi. Tái hiện qua refined API/browser của videopick8 sau Pass2 DONE; cần source audit serve/end của cả hai lượt. Mong đợi tự tách tại reset/giao bóng mới và loại nghỉ, không phụ thuộc ordinal/video cụ thể. Kế hoạch: snapshot, source GT, tìm merge/segmentation cause, sửa logic chung và negative tests cho dinks/dropout.

## BUG-0086 — Pha5 giữ thời gian chết quá nhiều

- 2026-12-10, `VERIFIED` → `CLOSED`: xác nhận ảnh bóng không qua tape rồi rơi lại sân near, terminal2276; output2154–2286 thay2154–2420 (8,9→4,4s). Hình lưới đo từ ảnh độc lập homography mặt sân, positive observations/opponent/return veto; không cắt từ missing. Browser dừng overlay sau terminal và bỏ nghỉ khi phát sang pha tiếp. Generic cue/negative tests25/30/60fps PASS.

- 2026-12-10, mức cao, `OPEN`, [X.70](../tasks/X.70.md). Người dùng báo phần đánh ít, phần nghỉ dài trong pha5 videopick8. Kế hoạch trước sửa: xác định serve/terminal thật, kiểm chính sách giữ end khi missing-ball; thay bằng chứng kết thúc/reset đủ mạnh, bảo vệ tail còn đánh và không cắt theo thiếu detection đơn thuần.

## BUG-0085 — Đoạn không thi đấu được nhận thành pha1 videopick8

- 2026-12-10, `VERIFIED` → `CLOSED`: gate lấy formation0,558 từ vùng khác để bù contact yếu6,1s; formation liền trước chỉ0,421. Local context1s bỏ prep88–340 và giữ serve thật12,2333s; source/Chrome first tile352–816, prep blank. Giữ direct contact mạnh/occluded fallback và manual authority; generic stale-formation regression PASS.

- 2026-12-10, mức cao, `OPEN`, [X.70](../tasks/X.70.md). Pha1 hiện khoảng0:03–0:11 bị người dùng nghi không có lượt thi đấu; cần xem nguồn để phân biệt chuẩn bị/trao bóng với serve thật. Kế hoạch: audit ảnh/tín hiệu acceptance, generic gate có bằng chứng, giữ short/fault serve và manual authority; không sửa metadata riêng ordinal1.

## BUG-0084 — White cold search bắt glint trên người ngoài roster

- 2026-12-09: `VERIFIED` → `CLOSED` sau review [X.69](../tasks/X.69.md). Parent foreground/contrast/rejected-person/body/wrist gates chặn chuỗi giả; thêm cả seeded cold foreground và glint trong lịch sử.189proposal cuối chỉ175điểm được publish sau source review;14điểm/chuỗi bị loại. Negative fixtures,3GT nguồn,182tests và38nhóm browserPASS. Không publish các bản thử249/241điểm.
- 2026-12-09, mức cao, `IN_PROGRESS`, [X.69](../tasks/X.69.md), phát hiện khi reviewcrops249proposaltrướcpublish. Các311–314/353–361/377–383 cówhiteglinttrênngườingoàitrận;entriescũchỉgiữ4VĐVnênbodymaskkhôngcóngườinày. Chưapublishbảnthử.
- Kếhoạchtrướcsửa:pass2truyềnrejectedpersonboxesvàongoại trừtìmbóng,khôngtạoplayer/IDmới;cachedrepair chạyYOLOchỉđểlấyboxloạingười,khôngsửaposeP1–P4. Thêmcaseoutside-rosterairglint,lọcproposalvàreviewảnhlại;giữtrueairball/syntheticnegatives.
- Bổ sung từ review staging: YOLO full-frame vẫn bỏ người nhỏ; glint thuộc parent foreground lớn (82–101px, 1361–2503px), còn lá cây chỉ có delta yếu. Thêm foreground/contrast guards độc lập model. Seeded recovery cũng chặn cold body và không chuyển lịch sử bóng sang white wrist glint (source3468), kể cả raw peak mạnh. Tất cả bản thử giữ trong staging, chưa publish điểm giả.

## BUG-0083 — Tìm lại bóng bỏ vùng bay cao và bóng trắng ở sân xa

- 2026-12-09: `VERIFIED` → `CLOSED` sau [X.69](../tasks/X.69.md). FarROI y0 và air corridor, white/slow4ảnh, full/far corroborated search seed; tâm đo tại4051/11155 sai lệch0,77/0,81px với nguồn độc lập. Full24replay và browser actual headPASS, không dùng homography làm tọa độ bay hoặc modelpeak làm observed.
- 2026-12-09, mức cao, `IN_PROGRESS`, [X.69](../tasks/X.69.md). GPU rerun42khoảng thêm0point dùsource4051/11155có bóngrõ trênbaseline. BallMotionSearch chỉchấpnhận tâmảnh chiếuxuốnggroundtrongsân,farROI y118cắt phầntrên;whitecoldphụthuộcmodelseed. Mongđợi phục hồi đượcblobảnhbaycao,khônggánworldgiả.
- Kếhoạch trước sửa:aircorridor dựatrênprojectionbaseline/courtx,whitefar chỉsau4motioncomponentsnhấtquán,giữplayer/wrist/empty/ambiguous guards;ROI model mởlêntopảnh. Syntheticnegative + independentimageGT vàholdout trướcpublish.

## BUG-0082 — Đường bóng pha5 bị tắt từ lần cuối world trong sân

- 2026-12-09: `VERIFIED` → `CLOSED` sau [X.69](../tasks/X.69.md). Observed-flight/terminal mở pha5 2717→2800;18/21 mở10352/11636 theo điểm thật; pha13 giữ7474 chặn rebound.24start/end/player_end vàraw/contacts không đổi. Pytest bounds, replay24pha và browser head2797/tắt sau terminalPASS.
- 2026-12-09: `IN_PROGRESS` tại [X.69](../tasks/X.69.md); người dùng đã yêu cầu sửa sau audit. Giới hạn chỉ báo cáo trong các dòng lịch sử dưới đây đã hết hiệu lực. Sửa dựa trên flight/terminal đã xác minh, có staging/rollback và hồi quy cả24pha.

- 2026-12-09, mức cao, `OPEN`, [X.68](../tasks/X.68.md). **Chỉ audit, chưa sửa theo yêu cầu người dùng.** Pha5 videopick7 cóball/trajectory_end2717 (1:30,567),nhưngảnh2710–2790cònđánh;visual2795–2798cònbóngbayvàout2800. Frontendđúnghợpđồngchặnđiểmsaicut,nênkhôngthểhiệncảcácvisualpointđãcó.
- Purehelperreplay trả(2513,2906,2717);nguồnworldtrongsânkếtthúcsớmnhưngkhôngđồngnghĩađiểmđãkếtthúc. Kếhoạchđềnghị: auditlanding/rallyend vàsửa policyball_enddựatrênbằngchứngterminal/lượttrả,khônglast_in;hồiquyđúngtắtsauđiểm,giữ24pha/IDs/snapshot. Chưa thaybounds,codehoặcoverlay.

## BUG-0081 — Đường bóng mất từng đoạn trong lúc lượt chơi tiếp diễn

- 2026-12-09: `VERIFIED` → `CLOSED` cho các failure modes đã xác minh trong [X.69](../tasks/X.69.md): phục hồi175điểm ảnh, xử lý high/white/dropout/duplicate/blur-seed và cutoff. Replay24pha visible4656→5035, pha20 blank27→3;182tests/6fixtures/38nhóm browserPASS. Vẫn có khoảng thiếu bằng chứng ảnh (liệt kê trong X.69), không coi việc sửa là tracking liên tục100% và không nối giả qua mất dài.
- 2026-12-09: `IN_PROGRESS` tại [X.69](../tasks/X.69.md); người dùng đã yêu cầu sửa. Phục hồi ảnh trong staging, kiểm độ đúng/case âm tính và24pha; không coi nối dài vệt là nhận diện thật.

- 2026-12-09, mức cao, `OPEN`, [X.68](../tasks/X.68.md). **Chỉ audit, chưa sửa theo yêu cầu người dùng.** Replayrenderer hiện tại trên7093frame/24pha với cacheđủ;mọiphacóvệtởmộtphần,nhưngcác1/6/7/8/17/20/23có khoảngmấttronglúcđangchơi. Pha6/7mỗi44framekhôngrawball/visualobserved;pha20còn24frame11141–11164thiếubóngdùbounds/playersđãsửa;pha23rawrờirạc bịuncertain/coarseguard.
- Renderermaxgap6frame/0,2s,đuôi14frame/~0,45s,khôngnângfitthànhobserved;thiếumẫu lâuthìvệtbiếnmất. Kếhoạchđềnghị:GTvisible/occluded/outofframe,phụchồiảnhROIsânxa/reacquire,đánhgiáguardtrênđiểmthậtrồiđốichiếu24pha;khôngnốigiả1–2giây hoặcbiếnnhặtbóngthànhflight. Missingafterpoint/preparation đượcghi riêng,khôngcoitànlỗilàdetector. Chi tiết/mốcnguồntrongX.68vàignoreddata/debug/x68.

## BUG-0080 — Wrist peaks ở pha 20 tạo contact khi người chơi chỉ chờ/chạy

- 2026-12-09, mức vừa, `CLOSED` sau VERIFIED, [X.66](../tasks/X.66.md), phát hiện trong staging trước publish. Khi pha20 đủcoverage lần đầu, detector tạo16wristpeaks;source cho thấy chỉcúgiaoP4~11075 vàreturnP2~11129,nhữngpeak khác làchuẩnbị/chạy/chờ. Khôngnênpublish16cúthậtchođoạn này.
- Kếhoạchtrướcsửa: giữ2measuredcandidates11076/P4 và11133/P2 khớpcúthật,giữconfidence/tọađộ đo,đặtserve từsource;khôngsửa timestamp/điểmbónghoặcđổiheuristicglobal. Giữ352contact siblings,khôngthêmhitgiảtrongđuôi11134–11177. Lưu16proposals/evidence vàstagefresh.
- VERIFIED/CLOSED2026-12-09: publishv3 giữ đúng2measuredcandidates đã đối chiếu;352siblingrows/IDs nguyêntrạng,354contacts tổng. Summary/export có2shot cho khoảng mới;khôngpháthitgiảđuôi. Lưu16proposals gốc;đây làcorrection riêng pha20,khôngclaimfixmọifalsepositivecủawristdetector.

## BUG-0079 — Heatmap không áp dụng review mở rộng ra ngoài Pass1

- 2026-12-09, mức vừa, `CLOSED` sau VERIFIED, [X.66](../tasks/X.66.md), phát hiện trong staging, chưa publish. API/readiness đã dùng coverage Pass2 cho external context nhưng intervals_for của heatmap chưa truyền nguồn coverage, nên cảreview của window bị bỏqua và prefix trảbóng vẫnđược tính.
- Kếhoạch trước sửa: truyềncoverage từsnapshotentries cùngnguồn heatmap, giữ read-only và thêmhồiquy dense/gap; stage lại trước publish.
- VERIFIED/CLOSED2026-12-09: heatmap dùngcoverage snapshot cùngsource,2regressions dense/gapPASS;liveintervals đúng11050–11177,prefixrỗng,khớpAPI/readiness. Nằmtrong92pytest/15nhómChromePASS;khôngpublishbảnđầu.

## BUG-0078 — Pha 20 kết thúc phân tích trước khi đánh xong

- 2026-12-09, mức cao, `CLOSED` sau VERIFIED, [X.66](../tasks/X.66.md). Người dùng báo pha20 videopick7 còn đánh nhưng phân tích đã kết thúc (thẻ hiện6:03–6:12). Mong đợi giữ đến điểm kết thúc có bằng chứng nguồn, không lấy mất tracking làm kết thúc.
- Kế hoạch: audit source và mọi cutoff, extension theo review trong processed window; cập nhật derived và kiểm cú cuối/auto-skip, giữ raw/IDs/corrections cũ.
- Nguyên nhân: Pass1/Pass2 dừng11133;refine chỉpad đến11158,ballcut11118. Source còn bóng bay/nảy out11177. Khôi phụcGPU44frame11134–11177,review ngoàiwindowchỉápdụngkhicócoverageđủtừngframe. VERIFIED/CLOSED2026-12-09: cả3cutoff/playback11177;Chromeheadlanding1525,85/832,91,canvastrống11178;vẫnPha20ở372,211s,chỉskip đếnPha21sau372,567s.92pytest/5fixtures/15nhómChromePASS;mọientrycũ và7clipkhác giữ nguyên.

## BUG-0077 — Pha 20 phân tích cả trả bóng trước giao

- 2026-12-09, mức cao, `CLOSED` sau VERIFIED, [X.66](../tasks/X.66.md). Người dùng báo đầu pha20 videopick7 là VĐV trả bóng cho nhau; ảnhframe11072. Mong đợi bắt đầu tại chuẩn bị/giao thật, loại trả bóng khỏi tracking/coaching/metrics.
- Kế hoạch: đối chiếu source quanh đầu6:03, xác định serve, reviewed trim có provenance; snapshot/stage/rollback vàbrowser trước đóng. Chưa chốt timestamp từ ảnh tĩnh.
- Source xácnhận trước11050làtrảbóng/đivịtrí,P4chuẩnbịgiao11050 vàđánh11075. VERIFIED/CLOSED2026-12-09:reviewstart11050loại10883–11049,khôngtip/heatmap ởprefix;Chrome10940/11049canvastrống,đầupha11050đủP1–P4. Thẻ6:08–6:13/4,2s,24pha và23siblings/IDs giữ nguyên;review cùngfixđuôiBUG-0078 vàsnapshot/guardrollback.

## BUG-0076 — Đoạn không đánh bóng bị nhận thành pha 8

- 2026-12-09, mức cao, `CLOSED` sau VERIFIED, [X.65](../tasks/X.65.md). Người dùng báo pha 8 không có đánh bóng; ảnh frame4503 của videopick7. API vẫn giữ4424–4519 (2:27,47–2:30,63), đủ tracking/nhận xét như một pha.
- Mong đợi đoạn nghỉ/trả bóng không xuất hiện trong danh sách pha hoặc góp contacts/heatmap/coaching. Chưa chốt nguyên nhân từ score0,4584; cần xem source quanh4350–4680.
- Kế hoạch: audit nguồn; nếu xác nhận, reviewed drop exact4424–4519 và rebuild derived, giữ24range còn lại/IDs/raw/source vàclip khác. Snapshot/staging/fingerprint/rollback; tests vàbrowser trước đóng.
- Audit source4350–4670 xác nhận chờ/đi về vị trí. Refine gate thông qua contact0,5591/landing1 dù flight0 vàrally_evidence0; không world observations trong96frame nên waitingfilter không đủ chứng cứ tự loại. Chốt reviewed exclusion, không coi thiếu bóng là bằng chứng tổng quát; loại13contact candidates của đoạn này vàtạo lại derived.
- VERIFIED→CLOSED2026-12-09:publish reviewedsegments=[] loại4424–4519,25→24pha;365→352contacts giữ nguyên352rows/IDs,8tips khôngcótip ởđoạnloại. Chrome8nhómPASS:pha8 mới4688–5104/2:36–2:50,4sourceframes trốngtracking,auto-skip cuối7→8mới156,522261s;đãxemảnh4503.54pytest/5fixturesPASS.24siblings/rawvisual/physicalIDs/correctiontrước/refine/sourcefile và7clip khácgiữnguyên. Summary/export20→19rallies đủcoverage,khớphợpđồngreadiness;khôngđổithuậttoántoàncục.

## BUG-0075 — Tái chạy contacts khi chỉ mở rộng đuôi làm mất sự kiện cũ

- 2026-12-08,mức vừa,`CLOSED` sau VERIFIED,[X.64](../tasks/X.64.md),phát hiện trongstaging,chưa publish. Stageđầu365→364contacts,mấtserve3050/P4 vàdịchpeak3447→3450 do normalization thaykhi kéoend26frame,dùkhôngđổi quan sátgốc. Bản sửađuôikhôngnêntựlàmthayđổi cácstrokeđãlưutrongprefix.
- Kếhoạchtrướcsửa: giữsnapshotcontacts nguyêntrạng,nếuproposal ởđuôi chỉlàpeakcùngplayercáchstrokeđãcó≤4frame thìkhôngthêmtrùng;assertkhôngcóstrokemớiđộclậpởđuôi. Rebuildreport/summary/export/heatmapvớiboundsmới nhưngkhôngsavere-detectedcontacts. Stagefreshv2 vàso365rows/IDsbytebằngbefore,cácbounds/correctionskhácgiữnguyên.
- VERIFIED2026-12-08: stagev2 giữ365/365rows/IDs,serve3050/P4 nguyêntrạng;chỉtailproposal3450P4khớpold3447≤4frame,khôngnewstrokeđộclập. APIextension3474/report/heatmap/exportdùngrange mới;68pytest/5fixtures/drawauditPASS.Bảnstageđầu khôngpublish.
- CLOSED 2026-12-08: bản v2 đã publish; kiểm tra live sau 11 nhóm Chrome xác nhận toàn bộ 365 contact rows/IDs bằng snapshot trước sửa. Đã review script/delta và giữ bản stage đầu làm bằng chứng, không áp dụng bản đó.

## BUG-0074 — Pha6 bị cắt hụt đuôi bóng vì mất chuỗi nhận diện

- 2026-12-08,mức cao,`CLOSED` sau VERIFIED,[X.63](../tasks/X.63.md) audit/[X.64](../tasks/X.64.md) sửa. Người dùng banđầu yêu cầu **chỉkiểmtra,chưasửa**,sauđóđãchỉđạosửa. Publishedbounds3042–3448 (1:41,4–1:54,933),ball/trajectory_end3433 (1:54,433),player_end3448. Nguồn cóball3473–3480vàlanding3474 (~1:55,8),phầnđuôi bịcắt~0,87s;khôngkhẳngđịnh cóthêmcúđánh saucut.
- Nguyênnhânđãtáihiện bằnghelperthuần: rawrefinedrecord3042–4282 cònđủentries;active-playtrim chia2run,cắtrunđầutại last_in3433+TAIL_OUT15=3448. Sau3433 thiếu/khôngcóworldhợplệ;3474+worldnằmngoàisân,khôngtạorunhợplệ. full_explicit_terminal=None nhưngnhánhrunkhôngcuốivẫngiữb,choauto-skip trướcphầnlandingcuối. Khácvớiviệcriêngribbonbịtắtsớm.
- Phạmvimongđợi: giữđuôibóngthậtđếnlanding/pointendcóảnh,khôngkéoquađoạnbóngđãchết/nhặttrả. Đềxuấtsauaudit: xem lại trailing non-final-run khi mấtbóng màchưacóterminal,đốichiếuảnh3474,cósnapshot/stage vàkiểmtra boundary/tips/contacts/heatmap trướcpublish. **Chưatriểnkhaihoặcsửabounds/runtime**,theo đúngyêucầungườidùng;buggiữOPENcholượtsửađượcchỉđạosaunày.
- 2026-12-08: Người dùng đã yêu cầu sửa;triểnkhai tại[X.64](../tasks/X.64.md),giữX.63 làlịch sửauditreadonly. Chốt reviewedextension3042–3448→3042–3474/allcutoffs3474,contexttrongprocessedwindow,khôngsửaglobaltrimmerhoặcnuốtphasau;stage/rebuildderived/publishguarded/browser trướcđóngbug.
- VERIFIED/CLOSED 2026-12-08: extension đã publish atomic sau review stage v2. Live có 25 pha, pha 6 dài 14,4 giây với mọi cutoff tại 3474/1:55,8. Chrome thấy landing3474, canvas trống từ3475, phát qua mốc cắt cũ và chỉ auto-skip sang pha7 sau115,8. 68pytest/5fixtures/drawaudit/11nhómChrome PASS; đã xem ảnh live. Giữ365contacts/8tips,24range khác,rawvisual/pose/IDs/media/refine và7clipkhác. Correction theo nguồn pha6,khôngclaimđãsửaglobaltrimmer.

## BUG-0073 — Chuyền bóng qua lại bị nhận thành pha16 và có nhận xét AI

- 2026-12-08, mức cao, `CLOSED` sau VERIFIED, [X.62](../tasks/X.62.md). Người dùng xácnhận pha16 videopick7 chỉlàphát/chuyềnbóngqua lại,ảnhframe8484; appvẫn hiện26pha và1nhậnxét cho đoạn4:41–4:47 (8434–8623). Mong đợi loại toàn đoạn khỏi phân tích,không tính contacts/heatmap/tips hoặc vẽtrackingtrên đoạn nghỉ.
- Nguồnđãaudit trongX.62: hai lần đưabóng qua sân/cuốicúinhặt,nhưngserve_gate0,8718 giữcandidatevìcóchuyểnđộngbóng. Cần phân biệt chuyểnđộng qua lưới với lượt thiđấu; khôngsuy lại làrallychỉtừscore.
- Kếhoạch: reviewed drop exact8434–8623,stage/rebuildderived/các thốngkê,cósnapshot/fingerprint/rollback;publish mộtclip saureview,kiểm25pha/16mới/source8484blank/auto-skip. Giữraw/IDsv15/correctionpha7/13và7clipkhác,khôngglobalthreshold/LLM.
- VERIFIED/CLOSED2026-12-08: publish reviewedsegments=[] loại8434–8623,26→25pha;384→365contacts,365IDs giữlại;8tips mới khôngcótip ởđoạnloại,heatmaprỗng. Chrome8nhómPASS,16mớibắtđầu8748/4:51,6 vàseek291,62s,4frameđoạnloạiẩntracking/canvas,auto-skip từ15đến16mới;đãxemảnh8484.54pytest/5fixturesPASS.25range còn lại/rawvisual/IDsv15 và7clip khác bấtbiến,cósnapshot/guardrollback. Scoped user-confirmed correction,khôngclaimđãtrainclassifierphânbiệtmọichuyềnbóng.

## BUG-0072 — Vệt bóng còn xuất hiện sau điểm ở các pha chưa audit

- 2026-12-08, mức cao, `CLOSED` sau VERIFIED, [X.61](../tasks/X.61.md). Người dùng báo hết pha/điểm nhưng còn đường bóng sau sửa riêng pha13. Chưa có mốc cụ thể mới; audit26pha, các cutoff và stale trail, không mặc định cùng nguyên nhân X.60.
- Mong đợi vệt chỉ thuộc bóng đang chơi và dừng theo bằng chứng điểm kết thúc; không dùng mất detection làm chứng cứ duy nhất. Chốt fix sau đối chiếu ảnh/raw/render.
- Người dùng chỉpha7. Sourceaudit chốtchuẩn bịgiao3834,serve3843–3846 vàcuốiđiểm4158 (2:18,6),candidatecũ3724–4282 gồmchờvàđi nghỉ. Kếhoạchreview3834–4158,guardvệtphầnngoài,cậpnhậtderived màgiữ26pha/IDs/rawball.
- VERIFIED2026-12-08: reviewed3834–4158 đãpublish guarded cùngderived; Chrome3800/4159/4200canvastrống,khôngcònđuôi khiđãhếtđiểm/đangđi nghỉ; auto-skip138,6→Pha8đạt.26pha/8tips/25range khác/rawvisual/IDsv15 giữ nguyên;91pytest/6fixtures/buildPASS. Giới hạn verification này làpha7 đãchỉra,khôngđóngcácđềtàitổngquátX.39.

## BUG-0071 — Đường bóng lúc bắt được lúc mất dấu

- 2026-12-08, mức cao, `CLOSED` sau VERIFIED, [X.61](../tasks/X.61.md). Người dùng báo đường bóng không đều, lúc có lúc không trong videopick7. Cần phân biệt detector thiếu, visual rejection, segment/gap gates và canvas/cache đồng bộ. Mong đợi giữ đo đúng và phục hồi ảnh khi đủ bằng chứng, không nội suy giả để tăng coverage.
- Kế hoạch audit toàn26pha, chọn ca nhìn rõ bóng nhưng không vẽ, đo trước/sau cùng ảnh và hồi quy; không thay identity/raw metrics khi chỉ sửa visual.
- Tái hiệnpha7: trajectorycut3974trongkhiảnh4000/4080/4134–4143cònđánh;observed-onlyterminaltrả3974,fullterminaltrảNone. Lọc mấtfuturecrossings làmfalse doublebounce,khôngphải rendererbịcache. Chốt sửa veto từfullevidence vàreviewrange đúng;điểmanchor sau3974đã có,nênkhôngnới gap hoặcgán tọađộ giả.
- VERIFIED2026-12-08 cho falsecutgiữa pha7: runtimefull-evidenceveto/reviewmới giữhead3977/4008/4088/4142/4157 đúng tọađộảnhđãlưu; cùng325framehead70→148/trail115→246,khôngsửa overlayđo. Chrome4rates/toggle/fullscreen/2modePASS;91pytest có4caseveto mới và6fixtures/buildPASS. Khoảng4017–4073lobbổngcòndetectorgap;khôngcoilàđãtăngrecallmodelhoặcsửamọimấtdấu. Phần benchmark/recoveryrộngtiếptụctheoX.39,khôngẩnđiểmđođểclaimđúng.

## BUG-0070 — Pha13 kéo dài vào lúc người chơi đã nghỉ và ra ngoài sân

- 2026-12-08, mức cao, `CLOSED` sau VERIFIED, [X.60](../tasks/X.60.md). Ảnh người dùng tại frame6817/3:47 vẫn đang Pha13 (3:35–3:50), tracking bám người đi ra ngoài sân sau điểm. Mong đợi phát và phân tích dừng khi pha kết thúc, giữ cú cuối và bỏ vận động đi nghỉ khỏi thống kê.
- Kế hoạch trước sửa: audit source quanh cuối pha, đối chiếu các bounds và nguyên nhân, stage correction có provenance/snapshot, cập nhật derived cùng phạm vi và publish guarded. Chưa chốt frame kết thúc chỉ từ ảnh tĩnh; không dùng việc vượt vạch làm bằng chứng duy nhất.
- Đã audit ảnh nguồn: pha hết ở6584/3:39,467, nhưng accepted end/player_end=6891/3:49,7; ball_end6624 và trajectory_end6584 không cắt playback/player. Terminal detector gặp hit6576 từ obs=false nên không xác nhận hai bounce để cắt rally, fallback giữ refined end. Chốt scoped review6437–6584 với cả hai cutoff6584, giữ raw events/geometry/physical IDs.
- VERIFIED/CLOSED2026-12-08: đã publish review6437–6584 cho playback/ball/player; loại6585–6891 khỏi contacts/heatmap/report. Chrome9nhóm PASS: thẻ4,9s/3:35–3:39, giữ4ID/cú cuối6572/6584, canvas trống từ6585 (kể cả6817 ảnh báo), auto-skip cuối pha→Pha14 tại242,311284s.87pytest/6nodefixtures PASS; overlay/rawball/IDs v15 và25range khác/7clip khác nguyên trạng. Đã xem ảnh nguồn và tracking live, có snapshot/rollback guarded. Correction riêng pha13, không claim đã audit mọi đuôi pha.

## BUG-0069 — Nhận xét đã chọn tự mở lại sau đổi clip

- 2026-12-08, mức vừa, `CLOSED` sau VERIFIED, [X.59](../tasks/X.59.md). Chrome: chọn nhận xét trong videopick7, chuyển clip khác rồi quay lại; panel cũ mở lại dù chưa chọn nhận xét ở lần xem mới. Mong đợi lựa chọn/panel được đặt lại khi đổi video, vẫn hỗ trợ initialTipId rõ ràng từ điều hướng.
- Nguyên nhân: selectedTipId của VideoAnalysisWorkspace tồn tại qua đổi video; key trên RallySelector chỉ reset state cục bộ rồi effect mở lại theo ID cũ. Kế hoạch trước sửa: reset selectedTipId theo videoId trước effect xử lý initial targets; RallySelector đóng panel khi selectedTipId được xóa. Kiểm tra lại đổi clip cả hai chiều, initial tip, keyboard và feedback seeks.
- Reset selectedTipId theo videoId và đóng panel khi ID bị xóa đã triển khai. Chrome kiểm lại clip gốc→clip khác→clip gốc: panel rỗng đúng mong đợi; keyboard Enter/Space, 6 layout và fullscreen picker/seek vẫn đạt. Evidence ignored `data/debug/x59/browser.json` (16 nhóm).
- VERIFIED→CLOSED: review diff bản sửa và kiểm tra workspace đầy đủ với initialTipId: mở Pha2/P3, callback clear target chạy, video đến36,866666s đúng helper. Build cuối/feedback fixture/integration/seek PASS; harness đã xóa. Không còn bug mở trong phạm vi X.59.

## BUG-0068 — Đường bóng đầu pha24 bị lỗi

- 2026-12-07,mức cao,`CLOSED` sau VERIFIED,[X.58](../tasks/X.58.md). Người dùng báo đườngbónglúcđầuPHA24 sai,ảnhframe11849. Khi mởbugchưaxácđịnhrawdetection/visualrecovery/renderer hoặc ranhgiới. Mongđợi điểmvẽ khớpbóngnguồn vàkhôngcầu nối đoạnngoàipha. Auditảnh/overlay/provenance trướcchốt sửa,giữ nguyênphysicalIDsv15.
- Nguyên nhân ca được báo: oldstart11848 vẫn trong đoạn P1 nhặt/trả bóng vềP4; giao thật P4 ở11963. Return flight11855–11888 bịvẽnhưđầu pha. Raw11955/56 ởvùnggiàyP3 đãuncertain,rendererkhôngđủcoarse support nênkhôngvẽ; khôngphải lỗiđồnghồ hoặcID. RerunBVR thửkhôngthêm bằngchứngfastserve nênkhôngsửa tọađộ/visual bằngước lượng.
- VERIFIED/CLOSED2026-12-07:reviewstart11940 loại11848–11939 vàballFrameBounds chặnlookbackqua prefix/gap.6case renderer PASS:oldreturn11863 đãẩn,khôngheadfootglitch11956,headserve11959 đúng601,72/817,59;Chrome live kiểm11956/11959/11963/11969 vàcanvastrốngởprefix/gap/tail đạt. Toànbộoverlay/rawball/ball_visual/IDv15bytesame;chỉ đổi các khoảngđượcanalysis coi làpha vàderived. Điểm mơhồ vẫnẩn,khôngclaim trackingđầymọiframe.

## BUG-0067 — Pha24 gộp hai lượt đánh

- 2026-12-07,mức cao,`CLOSED` sau VERIFIED,[X.58](../tasks/X.58.md). Người dùng báo tilePHA24 gộp2pha;storedcandidate11848–12774 (~6:35–7:06) cần audit ảnh chết/giao lại. Mongđợi mỗi lượtgiao thànhpha riêng,giữcorrectionPHA2/3 vàIDv15. Kếhoạch reviewcóảnh/stage+derived/publishatomic/browser,khôngđổi toàn bộ segmentation chỉtừmộtvídụ.
- Source xácnhận P4 giao11963,returnP3 mắcnet12068–12078;P1 giao12324–12330,cuối lượtballra bênphải12573–12576. Giữa hai lượt còntrackedball nhặt/trả nêncandidatecũ khôngtách;đầu11848 cũngcòntrảball vàđuôi12774 đãnghỉ.
- VERIFIED/CLOSED2026-12-07: publish review source11848–12774→11940–12090(ball/player12078),12315–12588(ball/player12576);25→26pha. Số ứng viên contact454→420;417ID giữ lại (17chuyển sang childrally),3ID mới sau dựng lại.8tips/localreport/summary/export/heatmap cập nhật.73pytest/5fixtures/6cliprenderer/14nhómChrome PASS,clickPHA24/25seek398,02/410,52s vàauto-skip khoảng nghỉ đạt.24rangeskhác/correctionPHA2/3,overlay/IDv15/reference/video/refine và9clip khác nguyêntrạng. Scopedreviewcósourceevidence,không thayheuristicglobal.

## BUG-0066 — Descriptor mới nhạy với ánh sáng và làm chậm xác nhận đổi sân

- 2026-12-07, mức cao, `CLOSED` sau VERIFIED, [X.57](../tasks/X.57.md). Test verified_extra_view không giữ được P1 khi áo đỏ chỉ giảm V200→180; diagnostic mới đổi orientation7366,muộn hơn accepted start7264. Lúc phát hiện chưa publish.
- Nguyên nhân:full-shirt HSV3D chia bin độsáng quáthô;dùng cảfootwear mới cho teamorientation làm thay đổi bằngchứng đãnghiệmthu X.56. Sửa dựkiến:fullshirt chỉHS (giữ legacy luminance),teamorientation tiếp tục descriptorlegacy độc lập vớikit cá nhân;tests brightness vàorientation/individuals trướcfullstage.
- Bổ sung nguyên nhân:membershipfilter phụthuộc ID tạm vàpose bịbỏ khiabstain trongbản cũ làmroster thiếu. Observe-before-filter/cache1lầnsourceframe,giữpose neutral vàrestore từbackup cùngvideo/calibration/ball;diagnostic đầyđủ đổi7245,khôngfalse reverse.76test including brightness/ROI/cachemismatch/restore PASS;đangstage.
- VERIFIED/CLOSED2026-12-07:fullstage12.282frame chỉ đổiorientation7247,ngaytrướcacceptedstart7264;khôngđảo ngược cuối clip.76core/115hồi quy vàChrome6frame PASS saupublishv15. HSbrightness/legacyorientation/pre-admission/single-frame cache/neutralpose/restore guards đãkiểm tra. Code cũtrongcácthử nghiệm lỗi khôngđược publish.

## BUG-0065 — Hai người trong đội trắng P3/P4 bị hoán đổi sau đổi sân

- 2026-12-07, mức cao, `CLOSED` sau VERIFIED, [X.57](../tasks/X.57.md). Ảnh nguồn người dùng: P4 ban đầu áo trắng sọc đỏ/giày đen; sau đổi sân người này có nhãn P3, còn áo trơn thành P4. X.56 giữ nhóm đội đúng nhưng chưa đảm bảo cá nhân trong nhóm.
- Mong đợi P4 vàP3 bám đúng từng người qua hai sân, bất kể vị trí trái/phải. Kế hoạch:audit crops/reference/features vàdrift;chốt sửa trước code,tests/dryrun cá nhân rồi stage/publish scoped,giữ P1/P2/25ranges/9clip khác. Không đảo cứng P3/P4 cho toàn nửa clip vì có thể đổi chỗ/đã đúng ởmột số đoạn.
- Nguyên nhân:torso/quần trungtâm bỏqua panelhông vàgiày;viewP4back ở7922 gầnP3/P4nhưnhau0,5332/0,5335,cònP3thật gầnP4hơn. ThêmfullshirtHS/footwear histogram cóqualitygate,giữimmutable references/jointmatch/abstain,khônghardcodeID/side/time.
- VERIFIED/CLOSED2026-12-07:đãpublishv15từposebackup đượcvalidate,cùngvideo/calibration/ball/frame.90bodyảnhmanualGT từ18mốccũvà36quarter-frame sauđổi sân:86IDđúng/4unknown/0hoánđổi trênstagedvàlive. Chrome1605 trước/7500/7922/11903/12000/12500sauđổi sân đạt,P4panelđỏ/giàytối vàP3viềnvai/giàysáng;12000P4unknownthìẩnnhãn.454contacts/354IDsgiữlại,8tips/heatmap/export theoIDmới.25ranges/reviewPHA2/3/referenceauthority/rawball/video/9clip khác nguyêntrạng. Giới hạn:chưaGTmọiframe/video,khôngđóngcácbugidentitylịchsửkhác.

## BUG-0064 — Bản staging đảo orientation ngược khi appearance nhiễu ở cuối clip

- 2026-12-07,mức cao,`CLOSED` sau VERIFIED,[X.56](../tasks/X.56.md). Bảnstagingv11 đãđổi đúngnear_group ở7247 vàframe7922 đủP1/P2far,P3/P4near,nhưng strong-marginpathcũ đảo ngược11903–12008;frame12000 không cònnhãn. Lúc phát hiện chưa publish live.
- Nguyênnhân đangaudit:strongmarginpathchỉsoappearance trungbình,không veto với bodycontinuity từID vừaquan sát rõ. Mongđợi:body liên tục không đổi phe do1đợt màu/pose nhiễu;đổi sân thật phảiđược nhiều frame/court-side xácnhận. Kếhoạch bổsung anti-reversalguard từprofile witness/continuity,trắcnghiệm nhiễu,stage lại vàaudit cuốiclip trước publish.
- Nguyên nhân chốt: chi phí trung bình và ba frame đồng thuận vẫn có thể sai khi ba áo trắng giống nhau, giữa hai view reference rõ của P1. Veto từ nhãn vừa suy ra theo nhóm có nguy cơ vòng tròn ở đầu window nên không dùng. Bản v14 yêu cầu reference witness đồng thuận cho cả hai đường và nhớ bằng chứng sân hiện tại0,5s theo frame/fps; opposite proposal trong khoảng này abstain. Reset nhớ ởwindowgap. Diagnostic11600–13286 chỉ cónear_group1;11903 giữP1/P2far,12000 đủ4ID đúng. Đang fullstage trước nghiệm thu.
- VERIFIED/CLOSED2026-12-07:fullstage12.282frame chỉ đổiorientation7247 một lần;không false reverse11903–12008. Regression strongmargin/conflictingreference/source-timeexpiry/windowreset PASS trong46testtracker/repair;108hồi quy+27contact/profile PASS. Publish guarded vàChrome live11903/12000 xácnhậnP1 áođỏ/P2far;unknown vẫn abstain. Các bản thử lỗi không publish.

## BUG-0063 — P1/P2 bị chuyển thành P3/P4 sau đổi sân ở videopick7

- 2026-12-07, mức cao, `CLOSED` sau VERIFIED, [X.56](../tasks/X.56.md). Người dùng báoframe7922/PHA15 sau đổi sân:áo đỏP1 hiệnP3 ởsânxa,độiđốidiện nhậnP1/P2 ởsângần. Stored overlays đã sai num/id/tg trước renderer. Profileautomatic readyreference1920;không có manual confirmation.
- Mongđợi: ID gắn người/đội xuyên cả near/far,contacts/coaching/heatmap dùng cùngID. Kếhoạch:audit appearance/orientation vàranhgiới đổi sân,sửa/testtracker,stage từreference/pose cósẵn vàrebuildderived,publishscoped cósnapshot/fingerprint;giữ25ranges và9clip khác.
- Đãxácđịnh:orientationmarginframe7922 chỉ0,0799<threshold0,12 dù P1 áođỏ rõràng ởsânxa;3áotrắng làmchi phí trungbình chưađủđổi nhóm. Chốt thêm đườngwitness độcnhất từimmutableprofile +đủhaiđội +margin dương +nhiều frame,giữstrongmarginpathcũ vàabstain. Lưuplan trướccode.
- Chuyển `IN_PROGRESS`2026-12-07 trước code;baseline4files vàbằngchứngrawcost lưu data/debug/x56/.
- VERIFIED/CLOSED2026-12-07:referencewitness +margin dương đủroster +streak +hysteresis v14 giữ physicalIDs,bản hiện tại đã publish atomic từsnapshot. Frame7922 live đủP1/P2far,P3/P4near;Chrome1605 trước đổi sân và11903/12000 sau đổi sân đạt,canvasđúngsourceFrame. Mọi nhãn trong25playerSpans đúngnhóm;417contacts/8tips/heatmap tính theoID mới,203contactID cùngkey giữ lại. Refine/ranges/readiness/rawball/video/referenceauthority và9clip khác nguyêntrạng. Không tuyênbố giải quyết mọi ca identity khác của X.23.

## BUG-0062 — PHA3 videopick7 gộp hai lượt giao thành một đoạn

- 2026-12-07, mức cao, `CLOSED` sau VERIFIED, [X.53](../tasks/X.53.md). Người dùng thấyPHA3 0:51–1:20 chứa hai lượt đánh, ảnhframe2004/66,8s có cú giao mới. API/readiness lưu mộtspan1543–2394, không phải frontend gộp hai span.
- Source50–80s xác nhận đánh52–58s, nghỉ/nhặt-trả60–64s, giao tiếp khoảng66s. active_play nối các điểm world trong sân;gap lớn nhất79frame/2,63s nhỏ hơnngưỡng3,5s, bóng trong đoạn nhặt-trả cầu nối hai lượt. Không có terminal đủ bằng chứng nên vẫn một run. Mong đợi mỗi lượt giao thuộc một pha, loại nghỉ giữa.
- Kế hoạch: audit chính xácframe,review split có nguồn vàgiữ correctionPHA2, dựng lại contacts/coaching/summary/export trên staging, kiểm tra API/readiness/heatmap/browser vàpublish scoped cósnapshot. Lượt hiện tại chỉ trả lời nguyên nhân; chưa sửa runtime hoặc dữ liệu.
- Người dùng yêu cầu tách thực tế ở lượt tiếp theo; chuyển `IN_PROGRESS`2026-12-07, đọc lại kế hoạch trước triển khai vàaudit endpoints trước ghi dữ liệu staging.
- VERIFIED/CLOSED2026-12-07: source1543–2394 được review thành1543–1776 (ball/player1764) và1980–2295 (ball/player2283),loại khoảng nhặt/trả/chờ1777–1979 vàđuôi nghỉ2296–2394. Publish review+derived atomic/fingerprint/snapshot,clip24→25pha,correctionPHA2 và23range khác giữ nguyên. Contacts421→397,396IDs giữ lại (17chuyển đúng childrally);coaching local/summary/export cập nhật,không CV/LLM.57pytest/5fixtures/9nhómbrowserlive PASS,cácnútPHA3/4 tua51,45s/66,02s vàauto-skip qua khoảng nghỉ.9clip khác vàvideo/overlay/reference nguyên trạng. Bản sửa scoped cho pha đãaudit;không tuyên bố cải thiện detector tự động trên mọi video.

## BUG-0061 — Nội dung pha phân tích được báo sớm hơn video thực khoảng 6 giây

- 2026-12-07, mức cao, `CLOSED` sau VERIFIED cho ca pha2, [X.51](../tasks/X.51.md). Người dùng báo đã đánh ở 0:30 trong phân tích nhưng 0:36 trong video thực; ảnh7:23/13.288frame/24pha có metadata phù hợp videopick7.mp4. Lúc mở bug chưa xác nhận file đối chiếu và nguyên nhân. Mong đợi cùng ảnh có cùng mốc thời gian nguồn, overlay và ranh giới pha khớp video. Kế hoạch: đối chiếu nguồn stream, frame tuần tự/seek, timestamp và auto-skip/đồng hồ; chỉ sửa khi có bằng chứng, không cộng offset cố định theo ví dụ.
- Tái kiểm tra Chrome/OpenCV: cùng mốc30s/36s là cùng hình trong hai chế độ và file lưu gốc; chưa tái hiện lệch hình6s. PHA2 được đánh dấu30–42s trong khi nguồn còn chuẩn bị tới khoảng35s, ứng viên contact đã có ở30.833s. Đang phân biệt lỗi ranh giới/ứng viên contact với ca đồng hồ/hình người dùng mô tả trước khi chọn bản sửa. Chi tiết vàảnh local tại hồ sơX.51; chưa sửa dữ liệu hoặc chạy lại CV.
- Người dùng bổ sung ảnh Media Player: camera11:33:24 tại35s; audit34–56s xác nhận trả bóng/chờ trước giao bị gộp vào pha2. Chốt correction scoped qua analysis_review, không dịch timestamp, dựng lại contacts/coaching và sửa helper để phần đầu bị cắt cũng được đưa vào excluded_rallies (hiện chỉ xóa toàn pha mới loại feedback). Kế hoạch đã lưu trước code; bản tự động tổng quát chưa có benchmark và không thay heuristic cho clip khác.
- Chuyển `IN_PROGRESS` trước code và staging; snapshot bảo vệ bản gốc, các pha chưa audit giữ nguyên.
- VERIFIED/CLOSED2026-12-07: audit frame1044–1071 xác nhận giao quanh1062/35,4s; correction final đầu914→1050/35s giữ thả bóng trước tiếp xúc, cuối1257/cutoffs1247 giữ nguyên. Helper xuất prefix914–1049 vào excluded_rallies, không còn feedback/contact/heatmap lấy đoạn trả bóng. Contacts428→421,420ID không đổi giữ lại;coaching template local/summary/export cập nhật. Publish fingerprint/scoped có snapshot rollback;24playback segments,23range khác,9clip khác vàoverlay/video/reference nguyên trạng.103pytest/5fixtures/11nhómChrome PASS, clickPHA2 seek35,02s vàskip30→35s đạt. Đây là sửa ca được báo bằng review có nguồn; phân biệt serve/return tự động ở các pha/video khác chưa được nghiệm thu.

## BUG-0060 — Tài liệu luồng dùng sai API/schema và mô tả vượt khả năng đã kiểm chứng

- 2026-12-04, mức trung bình, `CLOSED` sau VERIFIED, [X.49](../tasks/X.49.md). Workspace docs/LUONG_HOAT_DONG_VA_DU_LIEU_PHAN_TICH_PICKLEIQ.md gán rallies/shot_count/winner_team cho readiness, dùng schema overlay/contact/summary/coaching không khớp code, mô tả contact phụ thuộc bóng và khẳng định tốc độ/độ chính xác/cắt hết thời gian chết chưa có benchmark. Đã sửa theo router/serializer/contracts và thêm minh họa/ước lượng/giới hạn;5JSON parse,24link và5anchor PASS, review nguồn mã đạt. Không đổi runtime.

## BUG-0059 — Heatmap bị đẩy xuống theo chiều cao cột nhận xét

- 2026-12-04, mức trung bình, `CLOSED` sau VERIFIED, [X.48](../tasks/X.48.md). Main grid chứa video/selector và kết quả/nhận xét; analytics grid tách bên dưới, nên cột phải dài tạo khoảng đen giữa selector và heatmap. X.47 đã sửa khoảng trống card vùng, chưa thay quan hệ hai grid này. Đã gom toàn bộ thành hai stack độc lập. Chrome4viewport xác nhận gap16px, kể cả tăng chiều cao nhận xét/mở selector; seek/rate/KPI/fullscreen và build/fixtures đạt.

## BUG-0058 — Khoảng trống trong card vùng đánh bóng đẩy tổng kết AI xuống dưới

- 2026-12-04, mức trung bình, `CLOSED` sau VERIFIED, [X.47](../tasks/X.47.md). Card vùng bị stretch theo heatmap, còn tổng kết AI nằm hàng kế tiếp, để trống một vùng lớn như ảnh người dùng. Đã gom tổng kết ngay sau vùng đánh bóng và dùng hai cột xếp tự nhiên; không xóa nội dung/báo cáo hoặc chạy lại AI. Chrome4viewport xác nhận gap16px, đủ4VĐV/đúng1vùng tổng kết, không overflow; build/fixture và8nhómChrome PASS.

## BUG-0057 — HUD video chồng nút overlay khi cột cân bằng hẹp

- 2026-12-04, mức trung bình, `CLOSED` sau VERIFIED, [X.46](../tasks/X.46.md). Đo Chrome1280 sau chia đều cột: HUD phải552,94px, controls overlay trái485,34px cùng hàng nên chồng khoảng67px. Đã sửa container query<=600px đưa HUD xuống dưới hàng nút, không ẩn controls/frame/status. Chrome5viewport không giao hình học, fullscreen vẫn hoạt động; build/fixtures PASS.

## BUG-0056 — Các hàng phân tích lệch trục cột sau khi thu nhỏ video

- 2026-12-04, mức trung bình, `CLOSED` sau VERIFIED, [X.46](../tasks/X.46.md). Video dùng grid62%/cap960px, heatmap8/4 và sân5/7 khiến đường chia cột không thẳng; space-between đẩy nội dung card ra xa. Đã sửa shared layout class scoped workspace, cân bằng hai cột và feedback2×2; Chrome800–2560 xác nhận x/width cùng trục, gutter16px và mép hàng dưới khớp<1px. Build/2fixtures/14nhómChrome PASS.

## BUG-0055 — Nhãn trợ năng bị mất dấu khi di chuyển KPI qua PowerShell

- 2026-12-04, mức thấp, `CLOSED` sau VERIFIED, [X.45](../tasks/X.45.md). Review phát hiện chuỗi aria-label mới qua pipeline PowerShell/Python thành dấu hỏi; nội dung JSX gốc vẫn nguyên. Đã sửa bằng apply_patch UTF8; Chrome xác nhận nhãn Kết quả trận đấu đúng dấu, build/fixtures/diff đạt.

## BUG-0054 — Refine record thiếu end có thể làm heatmap lỗi

- 2026-12-04, mức trung bình, `CLOSED` sau VERIFIED, [X.43](../tasks/X.43.md). Review phát hiện intervals_for kiểm tra start nhưng chưa kiểm tra end, trong khi record_frame_limits bỏ qua record thiếu end. Clip metadata cũ/ghi dở có thể KeyError thay vì no-data. Đã sửa guard cả hai đầu; test incomplete legacy PASS trong62pytest, build/5fixtures và23nhóm Chrome đạt. Backend cuối đã nạp, API live200/ready.

## BUG-0053 — Rule grid dùng chung có thể ghi đè bố cục phân tích mới

- 2026-12-03, mức trung bình, `CLOSED` sau VERIFIED, [X.42](../tasks/X.42.md). Review CSS phát hiện .studio-analysis-layout đặt trước .studio-bento-12, cùng specificity nên grid 12 cột phía sau sẽ thắng. Đã sửa bằng selector scoped theo .studio-main-analysis. Chrome1280–2560 xác nhận hai cột, stats300–360px; 800 một cột; build PASS.

## BUG-0052 — Root giới hạn chiều rộng tạo khoảng nền thừa ở trang phân tích

- 2026-12-03, mức trung bình, `CLOSED` sau VERIFIED, [X.42](../tasks/X.42.md). #root max-width1400/padding16 từ styles.css áp dụng consumer; studio-main còn max-width1600. Màn hình rộng có nền trống trong khi header/sidebar fixed toàn màn hình.
- Sửa dự kiến: override root chỉ khi consumer hiện, workspace main fluid và cột thống kê 300–360px; giữ mọi controls/chức năng, không đổi testing/admin. Đo trên Chrome nhiều viewport, kiểm tra fullscreen/overlay và navigation.
- Đã sửa, Chrome5viewport không overflow, lề20px desktop/16px hẹp, video16:9/canvas khớp;117 controls giữ nguyên qua resize, chọn/tua/fullscreen/rate/mute đạt. Overview giữ giới hạn đọc; root cũ phục hồi khi consumer ẩn và /testing guard còn nguyên. Build/4fixtures/diff PASS; evidence data/debug/x42/.

## BUG-0051 — Lưới pha bóng kéo dài trang phân tích

- 2026-12-03, mức trung bình, `CLOSED` sau VERIFIED Chrome, [X.41](../tasks/X.41.md). Clip 25 pha hiển thị khoảng bảy hàng tile dưới video, chiếm nhiều chiều cao. Mong đợi một hàng mặc định, mở tất cả khi cần, vẫn chọn được mọi pha.
- Kế hoạch sửa: panel dùng chung RallyPicker, cuộn ngang và lưới mở rộng có giới hạn chiều cao; kiểm tra Chrome mở/đóng/chọn pha và fullscreen.
- Đã sửa theo kế hoạch, Chrome 8 nhóm core + 2 bổ sung PASS/errors=[], build và seek fixture PASS. Chọn pha 25, thu gọn active, bàn phím, 800/1440, fullscreen và đổi clip đã xác minh; evidence data/debug/x41/.

## BUG-0050 — Tự ẩn controls bị bật lại khi focus chuột mất do visibility

- 2026-12-03, mức trung bình, `CLOSED` sau VERIFIED Chrome chuột thật, [X.40](../tasks/X.40.md). Ca chuột thật nhấn Play rồi rời controls vẫn thấy thanh sau 3,6 s, sau đó mới ẩn; activeElement chuyển về body. visibility:hidden làm blur nút vừa click, onBlur gọi wake nên thanh hiện lại một lần.
- Sửa: ẩn bằng opacity/pointer-events, giữ focus/tab order; focus bàn phím làm thanh hiện ngay. Xác minh tự ẩn sau click thật, paused/focus/panel vẫn giữ hiển thị.
- Đã xác minh extras.json pointer-play-auto-hide visible=false sau 3,6 s, cursor=none; core kiểm tra paused/panel vẫn hiện. Build/diff đạt.

## BUG-0049 — Pointer capture làm thanh range kết thúc kéo trước khi nhận giá trị

- 2026-12-03, mức cao, `CLOSED` sau VERIFIED native mouse/touch/cancel, [X.40](../tasks/X.40.md). Chrome thao tác chuột thật cho thấy gotpointercapture/lostpointercapture xảy ra trước input, currentTime vẫn ở mốc cũ sau kéo. Native range có cơ chế capture riêng, handler lostpointercapture của component commit sớm.
- Sửa dự kiến: để range native quản lý kéo, theo dõi pointerup/pointercancel trên document cho transaction, dọn listener khi kết thúc/unmount/đổi clip. Xác minh drag paused/playing, hai mode và cancel trước đóng bug.
- Đã sửa theo kế hoạch; mouse drag full mode 160 s, rally-only 187,15 s, paused/playing đúng; touchCancel và exit-mid-drag khôi phục mốc/trạng thái, seek cuối và đổi clip đạt. CSS range reset padding/border để tọa độ thumb không chịu style ô nhập; harness dùng đúng button/buttons.

## BUG-0048 — Biến transportProps đặt sai scope khi tách controls X.40

- 2026-12-03, mức cao, `CLOSED` sau VERIFIED workspace/Chrome, [X.40](../tasks/X.40.md). Review mã sau build phát hiện block props bị chèn vào callback avgMomentumAll, trong khi JSX workspace đọc ở scope ngoài. Build Vite không kiểm tra ReferenceError này.
- Mong đợi: tạo props sau khi các state/callback/duration đã được khai báo trong body workspace. Sửa vị trí và nghiệm thu mở workspace thực tế bằng Chrome, giữ node fixtures và build.
- Đã chuyển block về body trước return chính. Chrome mở workspace, normal/full controls, đổi clip và default probe đạt, errors=[]; node fixtures/build đạt.

## BUG-0047 — Phóng to video không có thanh tua và danh sách pha

- 2026-12-03, mức trung bình, `CLOSED` sau VERIFIED Chrome/ảnh/fixtures, [X.40](../tasks/X.40.md). Người dùng cung cấp ảnh fullscreen chỉ có video và các nút tracking ở góc trên, thiếu thanh tua/transport và bộ chọn pha bên dưới.
- Nguyên nhân xác nhận từ mã: fullscreen root là figure của VideoPreview, showControls=false trong workspace; transport/timeline/rally tiles là phần tử ngoài figure nên không xuất hiện trong fullscreen.
- Mong đợi: thanh tua/điều khiển ở đáy trong fullscreen, nút mở/đóng bộ chọn pha, chọn pha vẫn giữ fullscreen và đồng bộ cùng video/overlay.
- Kế hoạch 5 bước ở X.40: tách controls dùng chung, render bên trong fullscreen root, scrub liên tục, bảng pha thu gọn/tự ẩn, kiểm tra Chrome hai chế độ và overlay. Chưa sửa runtime hoặc xác minh tính năng mới.
- Đã triển khai và nghiệm thu: slot controls trong figure + seek bar + bảng pha mở/đóng/cuộn, giữ một video và state; canvas rect không đổi khi mở bảng, chọn ít nhất bốn pha giữ fullscreen/play/rate/mute. 14 nhóm core + 7 bổ sung Chrome, 800/1440, mouse/touch/keyboard/Escape và default Preview đạt; 4 node fixtures/build PASS. Dòng chưa triển khai ở trên là lịch sử lập kế hoạch.

## BUG-0046 — Khoảng mất vệt bên trong pha do thiếu seed và xác nhận quá chặt

- 2026-12-03, mức cao về chất lượng vệt, `VERIFIED` cho các ca ảnh/staging/live đã nghiệm thu, [X.39](../tasks/X.39.md). Parent giữ IN_REVIEW cho chất lượng toàn clip. Audit ban đầu thấy pha 2 có khoảng 89 frame không nét; ảnh gốc sau đó xác định đoạn cuối đã là nhặt bóng nên không phục hồi phần đó. Các gap bay thật của pha 2/5/10 được xử lý riêng.
- Trước bản sửa recovery chỉ seed từ raw confidence >=0,65 không interp hoặc image history <=0,18 s. Khoảng chỉ còn fitted/weak proposal hoặc mất hẳn seed không thể tự bắt lại dù bóng có trong ảnh; coarse renderer đòi ba raw mạnh gần nhau. Không kết luận mọi gap cùng nguyên nhân.
- Kế hoạch: snapshot/audit ảnh nguồn và freeze baseline; thử seed yếu chỉ để tìm ảnh, xác nhận chuyển động nhiều frame và loại người/giày; kiểm tra association khi hit/bounce; xử lý lại visual trên staging, giữ raw/world/event/player/boundary; đo ca lỗi + holdout và Chrome trước publish atomic có fingerprint. Không nâng gap toàn cục hoặc biến fit thành observed.
- Bản sửa: image search ba điểm có H court gate, history độc lập và ảnh theo tiếp; peak full-frame/ROI của cùng TrackNetV2 chỉ làm gợi ý, raw fit không thành đo thật. Chặn ngoài biên 1546–1548, wrist/paddle 5800/7618–19/13464 ở pilot; giữ bóng thật 6208/2977. Renderer nhận v3 và cho chuyển động nhanh đã xác nhận, vẫn giữ nét liền vàng/cutoff.
- Release thêm 199 điểm image-observed, gồm 100 frame thiếu raw/fit; 0 thay đổi toàn bộ metadata observed cũ, raw/player/event/contact/report/review và 25 ranh giới. Pha 2 path frame 76→103, pha 5 115→140, pha 10 62→78; đây là visibility, không phải accuracy toàn clip.
- 116 pytest, node overlay/integration/clock và build PASS. Review crop + ROI; Chrome staging 32 seek/6 playback, 800/1440/fullscreen, false-point/cutoff đạt; primary 8420 API bằng staging, 6 seek/live fullscreen đạt. Publish f59afa13… scoped, tám clip khác giữ fingerprint; rollback snapshot tại ignored data/debug/x39-recovery. Còn các khoảng thiếu ảnh/che khuất và benchmark GT độc lập, không cam kết mọi pha đã có vệt liên tục.

## BUG-0045 — Vệt bóng còn ở đuôi pha/bóng lăn, nét đứt khó nhìn

- 2026-12-03, mức trung bình, `CLOSED` sau VERIFIED fixture/ảnh nguồn/Chrome chính, [X.39](../tasks/X.39.md). Người dùng yêu cầu dừng đường bóng khi pha kết thúc/bóng lăn, dùng nét liền và đổi màu thuận mắt.
- Tái hiện: mở kết quả phân tích, theo dõi đuôi pha; detector vẫn có thể theo bóng lăn trong span và ribbon cố ý dùng nét đứt khi gap/uncertain. Giới hạn ball_end hiện có chưa phân biệt mọi đuôi lăn với chuyến bay cuối.
- Kế hoạch: audit dữ liệu/ảnh cuối pha, chặn phần hiển thị có bằng chứng chết/lăn mà giữ playback và người; đổi ribbon nét liền vàng hổ phách viền tối. Không tăng ngưỡng nối hoặc dùng ảnh thiếu để kết luận pha đã hết. Kiểm tra fixture và Chrome trước xác minh.
- Bản sửa: trajectory_end_frame additive chỉ giới hạn vệt, valid terminal/landing + đuôi chậm thẳng đủ mẫu và veto hit/net return; giữ ball_end/player/end/review/analytics. Vệt và đầu dừng ngay sau cutoff; nét liền vàng RGB(255,211,77), uncertainty giảm opacity thay nét đứt. Không nối gap dài/khác segment.
- 65 pytest, node overlay/integration/clock, build PASS; Chrome chính 18 seek hai chế độ + 6 playback, pha 5/22/24 hết vệt ở đuôi trong khi người còn, pha 5/10 giữ thời lượng; 800/1440/fullscreen xem ảnh đạt. Đóng cho phạm vi hiển thị/ca audit này, detector không đủ chứng cứ vẫn có thể thiếu phân biệt rolling; benchmark toàn clip còn trong X.39. [DEC-0020](DECISIONS.md#dec-0020).

## BUG-0043 — Pha 5 và 10 dừng trước khi trao đổi kết thúc

- 2026-12-03, mức cao, `CLOSED` sau VERIFIED raw/staging/Chrome/live, [X.25](../tasks/X.25.md). Người dùng báo pha 5/10 của kết quả hiện tại quá ngắn, vận động viên vẫn đánh nhưng đã kết thúc phân tích.
- Kế hoạch: audit khung trước/sau cuối hai pha, kiểm tra bounce/hit được suy ra có đúng không và bằng chứng tiếp diễn; sửa nguyên nhân dùng chung hoặc correction có evidence nếu thuật toán không đủ, rồi đồng bộ contacts/report qua staging/fingerprint. Không kéo tất cả pha bằng số giây cố định.
- Root: 3016/3031 là double bounce dựa trên world obs=False; 6232 bị coi bounce lần hai nhưng có observed net return tại 6275. Evidence phủ định + explicit terminal được dùng cho dữ liệu mới. Raw video còn cho thấy out 3137 là quá sớm so với lần đuổi bóng cuối của P1, nên review context giữ pha 5 tới 3180, ball/player end 3165; pha 10 tới 6295, ball/player end 6283. UI 8,4 s (1:38–1:46) và 3,7 s (3:26–3:30), 23 pha còn lại nguyên trạng.
- 90 pytest, node/build/compile/diff PASS; Chrome hai chế độ phát qua mốc cũ 3041/6242 vẫn ở đúng pha, P1 còn khung ở 3140. Publish atomic review/metadata/contacts/report, live API lặp ba lần xác nhận sau khi loại backend cũ cùng cổng. Snapshot/rollback và 8 clip khác không đổi. Parent X.25 giữ IN_PROGRESS cho các ca lịch sử.

## BUG-0044 — Đường bóng còn mất và sai sau hiệu chỉnh ROI X.39

- 2026-12-03, mức cao, `VERIFIED` cho follow-up đã audit/publish; giữ [X.39](../tasks/X.39.md) IN_REVIEW cho chất lượng toàn clip. Người dùng xác nhận bản đang chạy vẫn nhiều pha vẽ sai và có/mất nét. Bản ROI màu chỉ xác nhận một phần detection; loại fit nhưng chưa phục hồi bóng từ ảnh.
- Kế hoạch: audit các khoảng mất thật cùng nguyên nhân detector/association/renderer; thử phục hồi từ chuỗi ảnh có kiểm tra chuyển động/ngoại hình và độ liên tục. Ghi nguồn/độ tin cậy, không nối dài tùy ý hoặc ghi dự đoán thành phép đo. Kiểm tra coverage tại các ca đã xác nhận bên cạnh sai số, không chỉ đếm test hay mẫu frame clock.
- Đã bổ sung recovery từ ba ảnh, 1.835 điểm image-observed trong các khoảng bóng sống và 196 frame từng thiếu raw ball/fit. Renderer đọc được frame chỉ có ball_visual; tách segment, bỏ cap cứng chỉ cho cùng image track, giữ vệt lịch sử mờ dần nhưng không marker stale. Cùng các khoảng cũ: frame có nét 3.319→4.234, có đầu bóng 1.884→2.305 (đo hiển thị, không phải accuracy). Test/hồi quy và Chrome kiểm tra 6250 có bóng từ ảnh dù raw ball trống; 1556/3474 không vẽ marker sai.
- Phần GPU ROI đã thử và bỏ vì không tốt hơn; không cam kết mọi frame chính xác hoặc đã hết mọi khoảng mất. Vẫn cần benchmark độc lập để CLOSED toàn bộ chất lượng đường bóng. [DEC-0019](DECISIONS.md#dec-0019).

## BUG-0042 — Một số pha bóng còn sai đường bay; cần phân biệt nội suy và đo thật

- 2026-12-03, mức cao với chất lượng đường bóng, `VERIFIED` cho các ca đã audit/publish, [X.39](../tasks/X.39.md). Giữ review mở cho đánh giá định lượng rộng hơn; không tuyên bố mọi pha đã chính xác. Người dùng yêu cầu kế hoạch thiết kế lại quỹ đạo cho chính xác và dễ nhìn.
- Đọc mã xác nhận renderer chỉ truyền tọa độ/evt/world vào sanitizer, chưa phân biệt obs/interp/confidence; ribbon dùng gap frame để chọn nét đứt. Nội suy backend liên tiếp có thể thành nét liền. VideoPreview dùng requestAnimationFrame/currentTime*fps; cần đo khả năng lệch frame, chưa coi là đã tái hiện.
- Mong đợi: nét bám bóng gốc và đúng thời điểm, ước lượng có ký hiệu riêng, không kéo đường qua đoạn mất dài hoặc điểm chết; rõ trên khung nhỏ/fullscreen.
- Kế hoạch sáu bước ở X.39: baseline raw, sửa dữ liệu theo chứng cứ, đồng bộ frame, đổi nét, đo/hồi quy và stage/publish có rollback. Lượt này chỉ lập kế hoạch, không ghi PASS hay coi lỗi đã sửa.
- Đã triển khai: bỏ interp/zero-confidence anchor, không marker stale, coarse cần chuyển động đủ mạnh; thêm tâm ROI ảnh riêng ball_visual và frame clock compositor. 3452/4339/6993/9181 không còn marker fit lệch, 1556 không còn marker/nét vào người. 69 pytest + node fixtures + build PASS; Chrome frame/tốc độ/fullscreen đạt, publish metadata scoped giữ raw/25 pha/P1–P4 và 8 clip khác. Các dòng nói chỉ lập kế hoạch trên là lịch sử. Bằng chứng/giới hạn định lượng và việc review cuối trong X.39.
- Final smoke/live overlay đã VERIFIED; đối chiếu 200 crop định tính và 12 tâm đọc từ ảnh phóng lớn, chưa có bộ 200 nhãn tâm độc lập như đề xuất. Do đó chưa CLOSED cho toàn bộ chất lượng đường bóng. Các khoảng không đủ bằng chứng vẫn đứt/ước lượng; không dùng thêm fit giả để che thiếu detection.

## BUG-0041 — Ranh giới rally chưa đúng nội dung video sau sửa padding

- 2026-12-02, mức cao, `CLOSED` sau VERIFIED staging/Chrome và API live, [X.25](../tasks/X.25.md). Người dùng xác nhận pha 11 vẫn chứa hai lượt; pha 15–16 là một lượt bị tách; pha 17 là đoạn lỗi không nên đưa vào danh sách phân tích. Số pha theo giao diện 26 tile sau BUG-0040.
- BUG-0040 chỉ loại chồng padding giữa record, chưa chứng minh mỗi record/span là một rally thật. Không dùng số tile hay không chồng frame làm tiêu chí chất lượng duy nhất.
- Kế hoạch: đối chiếu video gốc và overlay quanh cả ba vị trí, xác định giao bóng mới/điểm chết/đoạn nhặt bóng. Sửa đường phân đoạn dùng chung API/readiness; đồng bộ contact/report trên bản staging có snapshot trước publish. Kiểm tra nội dung frame và luồng phát thực tế, giữ hồi quy mất dấu bóng và nhãn thủ công.
- Đã đối chiếu raw frame: pha 11 có nhặt bóng/reset 227–232 s rồi giao mới ~233 s; 15 chỉ có bounce 8972 trước chờ giao, đoạn sau là tiếp diễn; 17 hit 9567 rồi bóng dội/net và nhặt/trả, không có trao đổi thật. Correction video-scoped theo DEC-0017: 6539–6780 + 6978–7240, nối/trim 8958–9140 + 9150–9462 thành 9070–9325, loại 9544–9914.
- Staging có 25 tile, contacts 604→568 (561 ID cũ được giữ). 79 pytest PASS, node integration/overlay PASS, compile/diff PASS. Chrome hai chế độ: 8 lần bấm/seek đúng, phát qua 305 s giữ cùng pha 16, chế độ chỉ rally bỏ đoạn lỗi tới 338 s; full video vẫn tua được 320 s. Chờ publish/API live để CLOSED. Đây là sửa dữ liệu clip đã review, không phải nâng độ chính xác tự động cho mọi video.
- Đã publish correction metadata và derived data trong một transaction; fingerprint live khớp staging 476ba27c…, 8 clip khác không đổi. Backend chính đã restart, API 8420 trả đúng 25 pha và frontend 5173 HTTP 200. Câu chờ publish trên là nhật ký trước hoàn tất. Giới hạn: chỉ đóng ca clip đã được review; chất lượng tự động/historical BUG-0017 vẫn thuộc X.25 IN_PROGRESS.

## BUG-0040 — Pha 11 gộp hai đoạn do ranh giới refine chồng nhau

- 2026-12-02, cao với phân đoạn, `CLOSED`, đã VERIFIED bằng API/readiness, fixture và browser rồi publish; [X.25](../tasks/X.25.md). Người dùng hỏi vì sao pha 11 vdpick6 mới không tách, sau đó yêu cầu sửa thực tế.
- API live video 18a03811 trả segment 6539–7362 (3:37,97–4:05,40) và 7348–7796 (4:04,93–4:19,87). Hai đoạn chồng 14 frame, khoảng 0,47 s. buildRallySegments gộp mọi span chồng nhau nên thành 6539–7796, tức 41,9 giây/pha 11 trên UI.
- Refine record trước có refined_end=245,4 s, record sau refined_start=244,867 s. Active-play giữ đuôi đoạn cuối tới record boundary khi thiếu dead-event; lead-in của đoạn kế tiếp chồng vào đuôi đó. X.38 chỉ sửa tracking, chủ động giữ ranh giới/bóng nên chưa xử lý ca này.
- Kế hoạch sửa trong X.25: audit video 3:38–4:20 để xác nhận kết thúc/giao bóng mới, tách các ranh giới có chứng cứ giữa record và kiểm tra backend/frontend không nối hai rally qua padding. Không chỉ giảm ngưỡng mất bóng hoặc cắt tùy ý giữa một rally; giữ hồi quy 6654–7085 từng bị mất dấu nhưng vẫn là một pha.
- Hệ quả đã xác nhận: contact frame 7360/P3 có cả rally `_s1` và `_s2`; sửa cần đồng bộ readiness và dữ liệu phụ thuộc, không chỉ đổi tile frontend. Bản sửa dùng bằng chứng serve_contact + formation/contact/flight rõ của record sau và chỉ cắt padding chồng nhỏ; không đổi manual hoặc record thiếu bằng chứng.
- Đã sửa record_frame_limits chung cho API/readiness. Pha trước 6539–7345, pha sau 7348–7796; UI 25→26 tile, pha 11/12 dài 26,9/14,9 s, bấm và phát chuyển tiếp đúng ở hai chế độ. 64 pytest + node fixtures/compile/diff PASS. Contact 606→604, giữ ID của cả 604 sự kiện còn lại; API live không còn duplicate 7360/P3. Tám clip khác và toàn bộ tracking/profile gốc không đổi; snapshot/manifest đã publish scoped. [DEC-0016](DECISIONS.md#dec-0016).

## BUG-0039 — P4 cúi sát lưới mất identity dù body vẫn liên tục

- 2026-12-02, cao, `CLOSED`, đã VERIFIED bằng GPU, fixture và Chrome rồi publish; [X.38](../tasks/X.38.md).
- Sau ghép roster vẫn có khe 1524/1526–1527/1535–1537 và 7348/7357/7363. P4 có box thấp, co ngắn hoặc confidence thấp; bốn detection khiến recovery không chạy, hoặc same_detection bỏ crop tốt vì trùng với box lỗi. MIL giữ unknown trung tính nên không lấp nhãn sai.
- Kế hoạch: spot-check ROI của đúng VĐV đã theo dõi khi chất lượng quan sát giảm, cho phép thay detection bằng quan sát crop tốt hơn có continuity và confidence. Không đổi box bằng dự đoán, không dùng lại score giả hoặc mở admission người lạ.
- Điều tra tiếp bằng GPU: crop không giải quyết được 1524; torso descriptor suy biến (cao <4 px) trả None, khoảng cách thành 0,782 thay vì 0,532 khi lấy band trên box. Những frame khác dùng track ID âm nên không được continuity dù body có thật. Chốt fallback torso khi suy biến và measured continuity qua ghép đội/box/lịch sử gần; bỏ nhánh ROI thử nghiệm chưa đạt.
- Phát hiện thêm chân nhiễu gần lưới gán tạm team near cho P4, làm chặn cả admission; sửa resolve_team dựa trên body đã xác định gần đây. GPU bản cuối qua đủ chín mốc lỗi, không tăng inference hay tạo pose mới. Chờ review/publish toàn clip trước đóng.
- Xác minh cuối thêm 7379/7380: GPU 11 mốc, Chrome 42 ca/hai chế độ; hai khoảng 1320–1610 và 7330–7420 không còn mất khung P4. 151 pytest PASS, source box/kp/conf/cxy giữ nguyên; published revision 90f394cd0ae06ebc, API live đạt. Câu “chờ publish” trên là nhật ký trước khi hoàn tất.

## BUG-0038 — Ghép đội không được coi cutoff là bằng chứng phân biệt

- 2026-12-02, cao, `CLOSED`, đã VERIFIED bằng cutoff regression trong 151 pytest PASS; [X.38](../tasks/X.38.md). Review helper mới: một quan sát có score 0,59/0,61 làm nhánh >0,60 bị loại, không còn phương án thay thế nên dễ bị coi là duy nhất dù margin chỉ 0,02.
- Sửa: khi không có phương án thay thế hợp lệ, vẫn cần margin ngoại hình trực tiếp hoặc chứng cứ đồng đội rõ trong phương án đầy đủ. Thêm regression không ép nhãn ở sát cutoff.

## BUG-0036 — Người ngoài trận hiện pose ở far baseline

- 2026-12-02, cao, `CLOSED`, đã VERIFIED raw/GPU/Chrome rồi publish; [X.38](../tasks/X.38.md), liên quan X.27/BUG-0019.
- vdpick6 mới ID 18a03811, frame 1557: unidentified track 20, cxy [6.05,-1.06], ngoài baseline nhưng được vùng admission -1,8 m nhận; renderer vẽ cả unidentified nên người ngoài trận hiện pose.
- Mong đợi chỉ roster trận được phân tích; vẫn cho VĐV đã xác định chạy ra biên. Audit ảnh/bằng chứng membership rồi sửa admission, không blanket-clamp tọa độ sân.
- Bản cuối loại track 20 ở 1557 khỏi cả players/unidentified; nhìn ảnh Chrome hai chế độ không còn box/pose người lạ, đủ P1–P4 thật. P1 ở ngoài biên tại 2040 vẫn có khung. 151 tests, publish scoped và API live đạt; không đóng thay các ca lịch sử khác của BUG-0019.

## BUG-0037 — P4 có detection nhưng mất nhãn và khung nhấp nháy

- 2026-12-02, cao, `CLOSED`, đã VERIFIED GPU/data/Chrome rồi publish; [X.38](../tasks/X.38.md), liên quan X.35.
- vdpick6 mới frame 1555–1559: track 4 có body/keypoints/confidence thực nhưng identity_uncertain, P4 không hiện; ảnh có khung trung tính thay cho P4. MIL không gán nhãn lên unknown nên không giải quyết căn nguyên.
- Kế hoạch audit scores/reference và toàn đoạn; ghép duy nhất theo ngoại hình/chuyển động, phục hồi ngắn có nguồn riêng; không đơn giản nới ngưỡng để nhãn nhảy sang người khác.
- Ghép đội, measured continuity, torso fallback và sửa nhiễu team ở lưới; P4 có ID 7.447→12.500, có khung P4 8.334→13.764 entry. Hai khoảng báo lỗi không còn gap, 42 ca Chrome/hai chế độ đạt; tắt đúng 1600/7797. Không cam kết mọi frame toàn clip đủ ID: che khuất/gap dài vẫn abstain, chi tiết trong X.38.

## BUG-0035 — Pass 2 lỗi NameError khi lọc bóng

- 2026-12-02, mức độ cao; trạng thái `CLOSED`, đã VERIFIED bằng filter regression và luồng GPU/browser chạy lại. Task [X.37](../tasks/X.37.md).
- Browser với clip kiểm thử thật: Pass 1 xong, Pass 2 dừng ở `pass2.py:528`, `_key` chưa định nghĩa; nhánh classical cũng gọi tên này. Bộ unit trước đó chưa chạy đường này.
- Kế hoạch: khóa riêng cho người đã xác định và local track chưa xác định, dùng chung ở hai nguồn bóng; kiểm tra filter và chạy lại luồng GPU/browser đầy đủ.
- Bản sửa `_ball_player_key` dùng namespace riêng cho slot/local track. Hai regression kiểm tra persistence không gộp người chưa rõ và giữ khóa khi tracker reset. Browser chạy lại WebM: Pass 1/Pass 2/contacts đều done, report mở được; frame 180 hiện đủ P1–P4. Nằm trong 133 pytest PASS.

## BUG-0034 — Profile tự động thiếu trường có thể làm đồng bộ dở dang

- 2026-12-02, mức độ trung bình; trạng thái `CLOSED`, đã VERIFIED bằng regression import không thay dữ liệu khi thiếu trường. Task [X.37](../tasks/X.37.md).
- Review bản triển khai: payload có status hợp lệ nhưng thiếu algorithm_version/updated_at chỉ lỗi lúc INSERT profile, sau khi merge_rally_labels đã commit. Kết quả có thể bị cập nhật một phần.
- Kế hoạch: kiểm tra toàn bộ hợp đồng profile trước mọi thao tác ghi; regression payload lỗi phải giữ nguyên rally/profile hiện có.
- Đã kiểm tra metadata/JSON/thời gian hữu hạn và roster trước ghi; chặn profile xung đột owner-confirmed. Regression payload thiếu trường giữ nguyên rally, roundtrip và legacy payload thiếu profile đạt; nằm trong 133 pytest PASS.

## BUG-0033 — Pass 1 có thể đổi thể thức sau khi đã xác nhận người

- 2026-12-02, mức độ cao với mapping người chơi. Trạng thái `CLOSED`, đã VERIFIED bằng regression pinned-format. Task [X.36](../tasks/X.36.md).
- Đọc mã `_auto_detect_match_type`: nhánh singles + tỷ lệ doubles >=0,40 cập nhật videos.match_type mà chưa kiểm tra immutable confirmation. Có thể làm số slot khác số người đã khoanh.
- Kế hoạch sửa trong X.36: bỏ cập nhật khi anchor đã confirmed, giữ auto/legacy chưa confirmed như cũ; test Singles confirmed không bị đổi dù mẫu có bốn người.
- Đã thêm guard confirmed trước cập nhật Pass 1; fixture xác nhận đơn rồi đưa toàn mẫu bốn người vẫn giữ singles. Fixture legacy Auto→Singles→Doubles chưa confirmed vẫn hoạt động. Nằm trong bộ 53 pytest PASS của X.36.

## BUG-0032 — Auto mặc định khóa upload khi cần xác nhận P1–P4

- 2026-12-02, mức độ cao với luồng upload. Trạng thái `CLOSED`, đã VERIFIED bằng API và browser upload thật. Task [X.36](../tasks/X.36.md).
- Chọn file ở Studio, giữ Tự động: nút disabled, thông báo không hỗ trợ. Bỏ chặn frontend vẫn gặp API 422 vì confirm_players+auto.
- Nguyên nhân: X.05 nhận diện thể thức sau Pass 1, trong khi X.23 phải xác nhận đủ 2/4 người trước Pass 1. Hai lớp chặn Auto nhưng Auto vẫn là lựa chọn mặc định.
- Kế hoạch: cho upload pending, gợi ý thể thức bằng spot-check trước xác nhận, cho người dùng sửa/chọn tay khi chưa rõ; giữ job/anchor guards và kiểm tra API/browser.
- Bản sửa cho Auto upload pending/no job, gợi ý read-only trước xác nhận; chưa chắc/bận thì chọn tay. Browser Auto upload đi đến identity, nhận gợi ý doubles/bốn picker, đổi singles/hai picker; phản hồi Auto muộn không ghi đè lựa chọn tay. 53 pytest, fixture tích hợp và build PASS; chưa chạy job thật cho clip kiểm thử. Không bỏ guard xác nhận trước Pass 1.

## BUG-0031 — VĐV vẫn mất khung phân tích trong pha, cần giữ khi ra biên sân

- Ngày: 2026-12-02. Mức độ: cao với tính đầy đủ tracking. Trạng thái: `CLOSED`, đã mở lại vì P4 frame 7370 rồi VERIFIED/CLOSED sau sửa bổ sung và kiểm tra đúng đoạn. Lịch sử v9 giữ bên dưới. Task: [X.35](../tasks/X.35.md), liên quan X.27/X.32 và ranh giới X.25/X.34.
- Tái hiện bổ sung: ảnh `vdpick6.mp4`, pha 12, frame 7370 (04:05.66), P4 sân xa vẫn thiếu khung. Audit riêng raw/full/ROI/filter/ID trên chuỗi trước khi sửa; v9 chưa giải quyết ca này, không kết luận do cache.
- Sửa bổ sung: detector vẫn thiếu P4 sau full/crop/flip và model thử mạnh hơn; MIL theo ảnh hiện tại khôi phục đúng khung/nhãn ở 7370. Visual_players riêng, nét đứt, tối đa 2 giây từ neo, kiểm tra ngoại hình/chuyển động/va chạm; không tạo pose/metric giả. Stage v2 publish 52 box hiển thị, mọi phép đo/ID/contact/coaching cũ không đổi. 127 test + fixtures/build PASS; Chrome 14 ca/hai chế độ, exact 7370/fullscreen/reload/testing đạt. Không xem đây là khôi phục pose detector; giới hạn được ghi trong hồ sơ.
- Người dùng báo một số đoạn vẫn mất khung, yêu cầu VĐV đứng rìa sân vẫn có phân tích và chỉ tắt khi pha kết thúc. Ảnh `vdpick6.mp4`, pha 22/24 khoảng 7:26–7:35, frame hiển thị 13528/15451, timestamp 07:30.93; cần xác nhận quy đổi source frame và người bị mất trên chuỗi video.
- Bằng chứng mã: `pose_observations.py::placement` loại tâm box trong polygon và chân vượt lề ngang 0,45m trước association/identity; ROI recovery hiện chỉ sân xa; UI prediction tối đa 0,2 giây. `VideoPreview.jsx` giới hạn người theo skipSegments, cần audit toàn-video khi skipSegments=null. Chưa xác minh yếu tố nào gây ca cụ thể trong ảnh.
- Mong đợi: người đã xác nhận, còn nhìn thấy trong pha phải được theo dõi cả ngoài đường sân; không nhận nhầm khán giả, không gán trùng/đổi P-ID; box/pose/prediction tắt đúng ngoài pha ở cả hai chế độ.
- Kế hoạch sửa: audit raw/filter/ID/cache tại pha 22; tách khởi tạo và tiếp tục track; ROI động theo VĐV khi cần; giới hạn người theo pha độc lập playback; kiểm tra clip gán nhãn và staging trước publish, có snapshot/rollback. Không dùng khung/pose giả để lấp đủ số.
- Bản sửa: admission theo continuity của VĐV đã xác nhận trước court/exclusion filter, ROI động theo người khi cần; giữ lề khởi tạo để chống khán giả. API thêm `player_end_frame`, adapter giữ playerSpans, renderer tắt cả box/pose/prediction ngoài pha ở cả hai chế độ. Không dùng mốc cuối thấy bóng làm bằng chứng pha chết.
- Dữ liệu v9 đã publish atomically cho clip báo lỗi, revision `eaae0ce03e39e72f`, có before.db/staged.db và rollback. Bổ sung 359 quan sát thật, đủ bốn box 12.000→12.302/14.384 frame; 74 quan sát bổ sung nằm trong playerSpans accepted. Ball/world/evt và geometry cũ giữ nguyên; tạo lại contact/coaching local. Frame 13528 vốn có đủ bốn box, người áo trắng vẫn trung tính khi ID chưa chắc; không bịa nhãn P3.
- Kiểm tra: 120 pytest + fixtures/build PASS; GPU live original1.1 frame 5653 không nhận khán giả. Raw/frame crops và snapshot được review, không có ID trùng. Chrome 28 ca/hai chế độ, ba tốc độ bằng nút thật, fullscreen/reload/testing đạt. Frame 2040 giữ P1 ngoài biên, không tạo người thứ tư đang bị detector bỏ sót. BUG-0028 giữ lịch sử đóng cho ca 3455/3539.
- Giới hạn: unknown vẫn có khung trung tính; không cam kết mọi frame đủ bốn số. Player end dùng terminal event hoặc accepted boundary; pha 22 dùng 13658 vì 13518 chưa có event xác nhận. Hoàn thiện nhãn kết thúc pha và identity tiếp tục theo X.25/X.23.

## BUG-0030 — Đường bóng bị đứt và còn hiển thị sau khi pha kết thúc

- Ngày: 2026-12-01. Mức độ: trung bình, độ đúng overlay. Trạng thái: `CLOSED`, đã qua `VERIFIED` bằng fixture, clip thật và Chrome trước khi đóng. Task: [X.34](../tasks/X.34.md).
- Người dùng báo đường bóng mất từng đoạn, hình thức chưa rõ và có pha kết thúc nhưng đường vẫn hiện. Chưa có frame cụ thể trong báo cáo mới; cần chốt source frame bằng audit clip thật, đầu tiên `vdpick6.mp4`.
- Bằng chứng từ mã: chế độ toàn video truyền `skipSegments=null`, khiến giới hạn đường bóng trong VideoPreview thành vô hạn; renderer/sanitizer chỉ nối gap <=4 frame và vệt cố định 24 frame; cache không tải chunk trước khi seek lạnh tới biên chunk. Đây là các điều kiện lỗi xác định trong mã, chưa phải kết luận mọi khoảng mất đều do frontend.
- Mong đợi: đường chỉ trong khoảng bóng sống ở cả hai chế độ; nối ngắn có bằng chứng, không nối sai/qua pha; đầu rõ, đuôi gọn và mờ dần.
- Kế hoạch: baseline theo frame, tách overlaySegments khỏi auto-skip, sửa cache và thời lượng theo fps, render có phân biệt nối ước lượng, kiểm tra ball_end_frame nếu còn lỗi; nghiệm thu clip thật và fixture biên. Chưa sửa/publish dữ liệu.
- Bản sửa: overlaySegments/ballSpans độc lập playback, cache lấy đuôi chunk trước, vệt 0,55 giây và nối gap có kiểm soát tối đa 0,20 giây theo fps; nét liền/đứt phân biệt quan sát/nối, một marker và đuôi mờ. Ball end null fallback đúng, merge/padding không xóa gap bóng sống.
- Xác minh: raw tại 1934 còn bóng nhưng sau mốc API 1933 không còn nét/marker ở cả hai chế độ; 1370/1385 khắc phục đứt do giới hạn 4 frame. Chrome 28 ca frame/mode/viewport, 3 tốc độ và fullscreen thật đạt, `/testing` smoke đạt; node fixtures + build PASS. Toàn bộ 14.384 overlay entry không đổi. Không cam kết nối mất dấu dài hoặc khắc phục mọi lỗi detector bằng renderer.

## BUG-0029 — Backend reload làm frontend dev npm dừng trên Windows

- Ngày: 2026-12-01. Mức độ: trung bình, môi trường dev. Trạng thái: `OPEN`. Task tiếp theo: [X.33](../tasks/X.33.md); phát hiện khi review X.32.
- Tái hiện đã quan sát: chạy hai server qua concurrently, sửa module Python, log WatchFiles báo reload rồi các tiến trình npm/cmd in `Terminate batch job (Y/N)?`; frontend thoát code 1, cổng 5173 ngừng đáp ứng trong khi backend có thể khởi động lại.
- Chưa kết luận nguyên nhân hệ điều hành; nghi tín hiệu console/process group và shell lồng nhau. Cần trace riêng thay vì sửa tùy tiện workflow deploy trong task tracking.
- Cách làm việc hiện tại: chạy frontend/backend trong phiên riêng, kiểm tra HTTP trước browser. Không sửa script dev trong X.32; cần nghiệm thu vòng reload/stop trong X.33.

## BUG-0028 — Thiếu box người thật trong sân tại pha 7 của vdpick6.mp4

- Ngày: 2026-12-01. Mức độ: cao với độ đầy đủ tracking và số liệu người chơi. Trạng thái: `CLOSED`, đã qua `VERIFIED` bằng GPU/source frames, dataset và browser trước khi đóng. Task: [X.32](../tasks/X.32.md), liên quan X.23/X.27.
- Tái hiện: ảnh người dùng ở frame 3455 (1:55.17) và 3539 (1:57.95) vẫn thấy người sân xa bên phải nhưng thiếu box/nhãn. SQLite hiện tại và snapshot trước repair đều chỉ lưu P1/P2/P3, không có unidentified detection ở hai mốc này; các frame sát hai mốc cũng thiếu.
- Mong đợi: người trong sân có box/ID đúng khi đủ bằng chứng; không thêm người giả, không nhận khán giả để lấp đủ bốn người.
- Nguyên nhân chưa xác minh: cần raw detector/ByteTrack/filter trace để phân biệt detector bỏ sót, polygon exclusion hoặc court/ankle filter loại nhầm. Không đủ dữ liệu để quy toàn bộ cho ngưỡng identity.
- Audit CUDA 2026-12-01: raw predict 1920/conf 0,25 tại 3455 chỉ có 3 người hợp lệ; hạ conf 0,10 vẫn không thấy P4. Tại 3539 raw predict có đủ 4 người, P4 confidence 0,827 nhưng overlay cũ chỉ có 3. Đã đọc callback tracking trong bản Ultralytics cài local: khi đã có track, callback giữ `result[idx]` theo danh sách track xác nhận, làm mất raw detection chưa được nối. Bản sửa sẽ chạy predict và nối ByteTrack riêng, giữ raw detection chưa xác nhận; thêm far-ROI recovery cho trường hợp raw detector thiếu.
- Kế hoạch: audit đúng frame, sửa lớp làm mất người, thử ROI sân xa khi cần, nối lại identity gốc, xử lý lại pose và các kết quả phụ thuộc trên staging. P? là trạng thái uncertainty riêng; có thể bỏ chữ trên UI nhưng không xem đó là sửa detection. Chưa thay mã/kết quả.
- Bản sửa đã áp dụng 2026-12-01: raw predict + ByteTrack riêng giữ detection mới, far ROI có đệm đầu/thân và chống crop nửa người/duplicate; giữ margin sân, kiểm tra confidence mắt cá và continuity có bằng chứng box độc lập. Bản staging v8 đã được publish theo snapshot. Frame 3455/3539 đều có box/ID P4 áo xanh, không dùng box dự đoán để nghiệm thu.
- Review: 115 test liên quan PASS, fixtures/build PASS, Chrome canvas ở 3455/3539/1390 đủ P1–P4 và không P?; reload đúng revision `d63f83510c30cfaf`. Pha 7 có P4 159→333/370 frame; toàn clip đủ bốn box 7.319→12.000/14.384 frame. Giữ ball/world/events và geometry source, tạo lại 522 contact và coaching local; có backup/rollback. Không suy độ phủ thành cam kết 100% nhận diện đúng trên mọi frame chưa có nhãn độc lập.

## BUG-0027 — Hai fixture coaching chưa khớp hành vi bảo đảm độ phủ player của X.28

- Ngày: 2026-12-01. Mức độ: thấp, xác minh hồi quy. Trạng thái: `OPEN`. Phát hiện khi kiểm tra [X.23](../tasks/X.23.md); hành vi liên quan [X.28](../tasks/X.28.md).
- Tái hiện: chạy `pytest backend/app/rallyanalysis/tests/test_coaching.py -q`; hai ca `test_build_report_degrades_gracefully_when_llm_fn_returns_empty` và `test_build_report_warns_when_llm_drops_all_real_flagged_candidates` chờ `tips=[]`, nhưng code hiện có tạo một template gắn ứng viên hợp lệ khi LLM bỏ hết. Các hàm này không dùng tracker; `coaching.py` không được sửa trong X.23 lần này.
- Mong đợi: xác định và kiểm tra đúng hợp đồng phân biệt ứng viên lỗi/praise/filler, độ phủ X.28 và log cảnh báo. Kế hoạch xử lý: đối chiếu X.28 trước khi cập nhật fixture hoặc điều kiện eligibility, không thay hành vi coaching chỉ để làm xanh test danh tính.
- Kết quả kiểm tra mở rộng: 152 passed, 2 failed; lỗi đã tồn tại trong phần coaching ngoài phạm vi thay đổi danh tính. Không coi bộ kiểm thử mở rộng là PASS.

## BUG-0026 — Khoảng chờ giao bóng 1:13–1:19 bị giữ thành pha phân tích

- Ngày: 2026-11-30. Mức độ: cao với độ đúng cắt pha. Trạng thái: `CLOSED`, đã qua `VERIFIED` bằng clip thực, API, tests và Chrome trước khi đóng. Task: [X.25](../tasks/X.25.md), bổ sung ranh giới/pha giả bên cạnh BUG-0017.
- Tái hiện: clip 515 giây `90ab745f4a46448e8b777a815a262de1`, kết quả có segment frame 2197–2357 (73.23–78.57 giây), người chơi còn đi về vị trí/chờ giao bóng.
- Bằng chứng: đã xem montage video gốc 70–92 giây ở `data/debug/x25-start-review/source-70-92.jpg`. Record refine có mean_p_live=0.5197, serve_gate_score=0.5484; dữ liệu không có crossing quan sát được trong segment, chỉ bounce/hit ở phía far. Pha kế tiếp 79.73–88.83 giây có 4 crossing. Cả clip hiện có 25 segment.
- Nguyên nhân sơ bộ: record qua ngưỡng classifier/serve gate nhưng active-play chỉ thấy một run bóng trong sân và giữ nguyên; chưa có bước loại segment có bằng chứng live yếu và bóng chỉ ở một nửa sân. World/điểm nội suy không đủ chứng minh pha đã bắt đầu.
- Kế hoạch: bộ xác minh dùng chung cho ranh giới tự động, chỉ loại trường hợp có đủ điểm quan sát một phía, điểm live yếu và không có crossing/serve-fault có bằng chứng; dữ liệu thiếu/pose-only giữ fallback. Đồng bộ API/refined, readiness và frontend fallback để không hồi sinh vùng đã bị loại; giữ vùng người dùng vẽ/nhãn tay. Kiểm tra tất cả segment clip báo lỗi, clip tham chiếu khác, test hồi quy và API/UI.
- Bản sửa: helper dùng chung lọc candidate live yếu bằng quan sát thật; API/readiness nhất quán và giữ ID ordinal của các pha còn lại. API thêm `excluded_rallies` ở mức segment, kể cả một record có cả đoạn chờ lẫn pha hợp lệ. Studio/ResultsScreen ẩn riêng feedback thuộc vùng bị loại; loader không fallback vào vùng xác định non-play. Không sửa nhãn/media/refine/report đã lưu hoặc tự gọi LLM.
- Xác minh/review 2026-11-30: **32 pytest passed**, adapter fixtures PASS, build PASS. Đối chiếu 9 clip chỉ loại đúng frame 2197–2357 của clip báo lỗi (**25 → 24**), các ranh giới khác và 8 clip còn lại không đổi. Chrome trên bản backend cuối: 24 nút pha, 7 nhận xét (ẩn tip cũ 78.03 giây, có thông báo), nút pha kế tiếp seek 79.753 giây, chọn mốc AI seek hợp lệ; `/testing` mở được và đọc chung API trả 24 segment. Bằng chứng local tại `data/debug/x25-start-review/`; hồ sơ X.25 ghi lệnh và giới hạn kiểm chứng. BUG-0017 vẫn chưa đóng.

## BUG-0025 — Pass 2 gọi cửa sổ xử lý là pha bóng, gây nhầm số lượng kết quả

- Ngày: 2026-11-30. Mức độ: thấp, gây hiểu nhầm UI. Trạng thái: `OPEN`. Luồng liên quan được tạo ở [X.18](../tasks/X.18.md); cần hồ sơ sửa UI riêng khi triển khai, lần này chỉ giải thích và ghi nhận.
- Tái hiện: clip dài khoảng 515 giây, màn hình Pass 2 ghi 5 pha nhưng kết quả ghi 25 pha.
- Bằng chứng đọc dữ liệu đã lưu: có 5 Pass 1 windows, 19 refine records, sau active-play trimming có 25 segment. Năm window lần lượt chứa 2/9/5/8/1 segment. Không chạy lại CV hoặc sửa dữ liệu phân tích.
- Nguyên nhân: `Pass2Step` ở `frontend/src/studio/PipelineWorkflow.jsx` đếm `sections` (window) và gắn nhãn Pha; `buildRallySegments`/workspace hiển thị các refined segments con và cũng gọi Pha.
- Mong đợi: UI phân biệt khoảng xử lý và đoạn/pha được nhận diện sau lọc; không hứa mỗi segment đã là một rally đúng nhãn chuẩn.
- Kế hoạch sửa khi triển khai: ghi rõ số khoảng tracking và số pha sau lọc, giữ được quan hệ window → segments, kiểm tra ca 5 → 25 và ca một window nhiều segment. Không thay thuật toán cắt chỉ để ép hai số bằng nhau.

## BUG-0024 — Recipe Docker CUDA chưa khai báo dependency của auth và LLM mới

- Ngày: 2026-11-30. Mức độ: cao đối với triển khai image mới. Trạng thái: `OPEN`. Phát hiện khi rà soát [X.30](../tasks/X.30.md); phần xử lý thuộc 0.4/4.2 trong kế hoạch tích hợp.
- Bằng chứng tĩnh: `Dockerfile` chỉ cài `backend/requirements_cuda.txt`; manifest này chưa có PyJWT, pwdlib/Argon2 và openai, trong khi `main.py` nạp auth/admin, `security.py` import jwt/pwdlib và lớp LLM mới dùng openai. `requirements.txt` đã có các thư viện đó nhưng không được Dockerfile này cài.
- Tái hiện cần thực hiện: build image clean theo Dockerfile, kiểm tra import/startup auth và gọi health/login. Chưa build image trong task rà soát nên chưa ghi nhận kết quả chạy lỗi thực tế; venv local có package không chứng minh image có package.
- Mong đợi: recipe cài đầy đủ dependency trực tiếp, khóa phiên bản tương thích, image clean khởi động và đăng nhập được.
- Kế hoạch sửa: đồng bộ dependency dùng chung giữa manifest local/CUDA, kiểm tra các import mới và build/smoke image trong task 0.4/4.2; giữ dữ liệu/volume và có rollback image trước. Không sửa code/manifest ở X.30.

## BUG-0023 — Admin đăng nhập tại trang gốc vẫn vào giao diện người dùng

- Task: [X.29](../tasks/X.29.md). Ngày: 2026-11-30. Mức độ: vừa. Trạng thái: `CLOSED` sau `VERIFIED` bằng Chrome.
- Tái hiện: đăng nhập tài khoản ADMIN ở `/` hoặc mở lại `/` với phiên admin hợp lệ; ảnh người dùng cho thấy Studio, có nút Quản trị nhưng không tự mở dashboard.
- Nguyên nhân: AppRoot chọn mode từ URL; cả login và khôi phục phiên chỉ gọi setUser, không điều hướng theo role. Mong đợi: admin vào `/admin` khi xác thực ở trang gốc, learner ở `/`, deep link `/testing` và `/admin` vẫn hoạt động.
- Kế hoạch: dùng chung callback chấp nhận phiên để replace URL gốc thành `/admin` với ADMIN; cho phép admin chủ động bấm Về ứng dụng trong cùng phiên. Kiểm tra build và luồng login/khôi phục/deep link trên Chrome bằng DB tạm.
- Bản sửa: AppRoot dùng acceptSession cho cả login và `/auth/me`; ADMIN tại URL gốc được chuyển `/admin` trước khi mount Studio. Không thay dữ liệu/API.
- Xác minh: `npm.cmd run build` PASS; Chrome headless trên DB tạm PASS 7 luồng: admin login ở `/`, khôi phục session ở `/`, deep link `/testing`, deep link `/admin`, chủ động quay về Studio, learner ở `/`, non-admin bị từ chối `/admin`; không có lỗi runtime.

## BUG-0022 — Chuyển sang admin làm tháo giao diện phân tích đang mở

- Task: [X.29](../tasks/X.29.md). Ngày: 2026-11-30. Mức độ: vừa. Trạng thái: `CLOSED` (đã qua `VERIFIED` với Chrome).
- Tái hiện qua review: AppRoot trả về AdminApp sớm khi mode=admin; React unmount Studio và làm mất trạng thái màn hình đang mở khi quay lại. Mong đợi: giữ phiên làm việc Studio khi chuyển giữa các khu vực trong cùng trang.
- Kế hoạch sửa: render admin cùng cây giao diện, giữ Studio/testing đã được mở dưới wrapper display:none; không khởi tạo Studio khi mở trực tiếp `/admin`.
- Bản sửa và xác minh: AppRoot theo dõi workspaceVisited và giữ nguyên cây Studio/testing đã mở. Chrome CDP xác nhận cùng DOM node Studio sau khi mở Quản trị và history.back; build đạt.

## BUG-0021 — Danh sách video admin lỗi SQL khi phân trang

- Task: [X.29](../tasks/X.29.md). Ngày: 2026-11-30. Mức độ: vừa. Trạng thái: `CLOSED` (đã qua `VERIFIED` với API tests và Chrome).
- Tái hiện: chạy `pytest app/tests/test_admin.py`, ca `test_lists_filters_pagination_details_and_no_private_columns`; gọi `GET /api/admin/videos` với admin.
- Thực tế: SQLite báo `ambiguous column name: id` do join users/videos và ORDER BY id không có tên bảng. Mong đợi: HTTP 200 và danh sách phân trang.
- Kế hoạch sửa: định danh bảng cho ORDER BY của các query join; chạy lại cả bộ admin/auth trước khi đóng.
- Bản sửa và xác minh: query join định danh alias bảng hoặc bọc thành subquery có tên cột duy nhất. Bộ admin/auth 14 tests đạt; Chrome mở danh sách video và phát video đạt.

Ghi mỗi bug thành một mục `BUG-NNNN` ngay khi phát hiện. Giữ các mục đã đóng để tra cứu và liên kết với hồ sơ task.

```markdown
## BUG-NNNN — Tên bug

- Ngày phát hiện, mức độ ảnh hưởng và trạng thái
- Task liên quan và luồng hoặc file xảy ra lỗi
- Bước tái hiện, kết quả thực tế và kết quả mong đợi
- Nguyên nhân nếu đã xác định và kế hoạch sửa
- Bản sửa và kết quả kiểm tra hồi quy
- Ngày xác minh và đóng
```

## BUG-0020

Nhận xét AI không có mốc nào cho một người chơi dù người đó có ứng viên lỗi hợp lệ trong shortlist.

- Phát hiện ngày 2026-11-27 từ `original1.1.mp4` (`b24a034c36b5437090a2e7f1b274df89`). Mức độ ảnh hưởng: trung bình. Trạng thái: `CLOSED` (2026-11-27).
- Task liên quan: [X.28](../tasks/X.28.md). File: [coaching.py](../../backend/app/rallyanalysis/coaching.py).
- Tái hiện: `/coaching-debug` trả về 15 ứng viên đã chọn, gồm P4=2; báo cáo đã lưu có 8 timestamp tips nhưng P4=0. Phần `general_feedback` có đủ 4 người.
- Nguyên nhân: model được phép tự bỏ ứng viên và hướng dẫn độ phủ chỉ là chỉ dẫn prompt. Hậu xử lý chấp nhận thiếu độ phủ, dù còn ứng viên lỗi đủ điều kiện.
- Bản sửa: `_ensure_player_tip_coverage()` ưu tiên một ứng viên lỗi cho mỗi người chơi đủ điều kiện; nếu model bỏ các ứng viên đó, dùng template category hiện có, rồi lấp các vị trí còn lại theo thứ hạng, trong giới hạn 8 tips và không trùng giây.
- Xác minh: báo cáo live của `original1.1.mp4` tạo lại thành công, có 8 mốc (P1=3, P2=2, P3=2, P4=1); GET xác nhận lưu đủ P1–P4 và 8 giây khác nhau. `py_compile` thành công.
- Đóng ngày 2026-11-27 trong task [X.28](../tasks/X.28.md).

## BUG-0001

Script xác minh tích hợp frontend kỳ vọng mốc tua cũ.

- Phát hiện ngày 2026-11-19 khi thử lệnh trong hồ sơ X.01. Trạng thái `CLOSED` (đóng ngày 2026-11-19). Lỗi làm dừng script xác minh tích hợp. [Task xử lý X.02](../tasks/X.02.md)
- Tái hiện từ Git root của PickleIQ bằng `node frontend/verify-pickleiq-integration.mjs`. Assertion ở dòng 57 kỳ vọng `12.4` giây và nhận `11.4` giây. [Assertion](../../frontend/verify-pickleiq-integration.mjs#L57)
- Nguyên nhân: Adapter có chủ đích tua sớm `SEEK_BUFFER_S = 1.0` giây (`Math.max(0, seconds - 1.0)`) để người dùng quan sát diễn biến trước thời điểm tiếp xúc/phản hồi, trong khi nhãn hiển thị vẫn giữ `sourceTimestampSeconds = 12.4`. Assertion trong test fixture viết trước đây so sánh nhầm giá trị trả về của `resolveFeedbackSeekSeconds` với mốc thời gian sự kiện thay vì mốc tua đệm. [Logic tua video](../../frontend/src/pickleiq/processingAdapter.js#L490)
- Bản sửa: Cập nhật assertion tại `frontend/verify-pickleiq-integration.mjs` kiểm tra rõ `sourceTimestampSeconds === 12.4` và `resolveFeedbackSeekSeconds === 11.4`; thêm test case biên kiểm tra mốc đầu clip `timestamp_s = 0.5` -> kết quả tua bằng `0`.
- Kết quả kiểm tra xác minh:
  - `node frontend/verify-pickleiq-integration.mjs` -> Pass (exit code 0).
  - `node frontend/verify-overlay-draw.mjs` -> Pass (exit code 0).
  - `npm --prefix frontend run build` -> Pass (exit code 0).
- Xác minh và đóng: 2026-11-19 trong task X.02.

## BUG-0002

Thiếu bảng tip_feedback gây lỗi 500 khi tạo coaching report.

- Phát hiện ngày 2026-11-19 khi người dùng phân tích video `8608e9341d8e414c880ea4233354f9bd`. Trạng thái `CLOSED` (đóng ngày 2026-11-19). [Task xử lý X.03](../tasks/X.03.md)
- Tái hiện: Gọi `POST /api/rally-analysis/{video_id}/coaching-report`. Backend ném `sqlite3.OperationalError: no such table: tip_feedback` tại `backend/app/rallyanalysis/coaching.py:1837`.
- Nguyên nhân: Bảng `tip_feedback` bị thiếu trong `SCHEMA` ở [backend/app/db.py](../../backend/app/db.py).
- Bản sửa: Bổ sung định nghĩa `CREATE TABLE IF NOT EXISTS tip_feedback` vào `SCHEMA` và `VIDEO_SCOPED_TABLES` trong `backend/app/db.py`; thêm xử lý lỗi phòng thủ `try...except` trong `_tip_feedback_history()` tại `backend/app/rallyanalysis/coaching.py`; chạy `db.init_db()` tạo bảng và khởi động lại backend.
- Kết quả kiểm tra:
  - Bảng `tip_feedback` đã được tạo đầy đủ trong `data/app.db`.
  - Gọi lại `POST /api/rally-analysis/8608e9341d8e414c880ea4233354f9bd/coaching-report` và `GET` đều thành công (HTTP 200 OK), trả về báo cáo phân tích đầy đủ.
- Xác minh và đóng: 2026-11-19 trong task X.03.

## BUG-0003

Pass 2 rơi vào trạng thái bế tắc "NO USABLE RALLIES REMAINED" khi bộ lọc tự động từ chối toàn bộ ứng viên rally.

- Phát hiện ngày 2026-11-20 khi người dùng phân tích video `502c4bf90ce74db69859fc87b5814ecc` (`vid pcik2.mp4`). Trạng thái `CLOSED` (đóng ngày 2026-11-20). [Task xử lý X.06](../tasks/X.06.md)
- Tái hiện: Video có 6 ứng viên rally từ Pass 1, người dùng xác nhận duyệt sang Pass 2. Khi `refine` chạy, 4 ứng viên bị loại vì `< 2.5s` (`too_short`), 2 ứng viên bị loại bởi `serve_gate` do thiếu bóng bay qua lưới có hướng ngay sau cú đánh phát (`no_serve`). Kết quả `keptSections.length === 0`, kích hoạt màn hình lỗi với duy nhất 2 lựa chọn "Retry Pass 2" và "Return home", làm người dùng bị mắc kẹt không thể tiếp tục vào bước phân tích cầu thủ dù Pass 2 đã track đầy đủ 4 người chơi và có 394 cú đánh.
- Nguyên nhân: `Pass2Screen.jsx` không cung cấp cơ chế fallback tiếp tục bằng các pha bóng đã chọn từ Pass 1 khi `zeroKept` xảy ra; `loadClipResults` không dự phòng `sections` khi `keptSections` rỗng.
- Kế hoạch sửa:
  - Cập nhật `ProcessingError.jsx` hỗ trợ `onAction`, `actionLabel`.
  - Cập nhật `Pass2Screen.jsx` thêm hàm fallback `handleUseCandidateRallies` và nút "Tiếp tục phân tích các pha bóng đã chọn".
  - Cập nhật `processingAdapter.js` khôi phục `keptSections` từ `sections` trong `loadClipResults`.
  - Bổ sung test kiểm thực và build frontend.
- Xác minh và đóng: 2026-11-20 trong task X.06.

## BUG-0004

Phóng to video (fullscreen) làm mất khung cử động (tracking overlay) do trình duyệt chỉ phóng to thẻ `<video>` thay vì container bọc cả `<canvas>`.

- Phát hiện ngày 2026-11-20 khi người dùng xem lại kết quả video đã phân tích và bấm phóng to video. Trạng thái `CLOSED` (đóng ngày 2026-11-20). [Task xử lý X.07](../tasks/X.07.md)
- Tái hiện: Tại màn hình xem video phân tích (`ResultsScreen`), bấm nút phóng to mặc định của thẻ `<video>` trên thanh điều khiển. Toàn bộ bounding box của cầu thủ, khung xương dáng người và vệt bóng biến mất; chỉ còn lại video trần.
- Nguyên nhân: Thẻ `<video>` trong `VideoPreview.jsx` chưa ẩn nút fullscreen (`controlsList="nofullscreen"`). Trình duyệt khi bấm nút này chỉ đưa một mình phần tử `<video>` lên fullscreen top-layer, bỏ lại `<canvas>` ở DOM bên dưới.
- Kế hoạch sửa:
  - Cập nhật `VideoPreview.jsx` bọc fullscreen cho phần tử cha `<figure>` (chứa cả `<video>` và `<canvas>`).
  - Thêm `controlsList="nofullscreen"` trên thẻ `<video>`.
  - Thêm nút phóng to/thu nhỏ toàn màn hình `⛶` / `✕` tùy chỉnh nằm cùng khối điều khiển overlay.
  - Lắng nghe sự kiện `fullscreenchange` tự động nâng cấp sang wrapper nếu trình duyệt nhận lệnh fullscreen trực tiếp trên `<video>`.
  - Bổ sung định dạng CSS cho `.pickleiq-video-preview:fullscreen` và `.pickleiq-video-controls-overlay`.

## BUG-0005

Thiếu trọng số TrackNetV2 và đường vẽ quỹ đạo rời rạc khiến không hiển thị quỹ đạo bay của bóng.

- Phát hiện ngày 2026-11-20 khi người dùng xem lại video phân tích `502c4bf90ce74db69859fc87b5814ecc` tại mốc 0:03. Trạng thái `CLOSED` (đóng ngày 2026-11-20). [Task xử lý X.08](../tasks/X.08.md)
- Tái hiện: Khi phát lại video, bóng pickleball di chuyển trên sân không có đường nét bay theo bóng (chỉ có các đốm mờ rời rạc xuất hiện ngắt quãng và mất hút khi bóng đến gần người chơi).
- Nguyên nhân:
  1. Trọng số mô hình TrackNetV2 (`data/models/tracknet_v2.pt`) chưa được cài đặt trong repo, khiến backend buộc phải fallback về bộ dò chuyển động cổ điển 3-frame differencing (`MotionBallDetector`), tỷ lệ phát hiện $<4.3\%$ frame.
  2. Tại Pass 2 `pass2.py`, thuật toán RANSAC arc fitting (`refine_track`) vô tình xóa bỏ các frame bóng dự đoán bởi TrackNet có độ tin cậy cao khi quỹ đạo thực tế hơi lệch so với đường parabol lý tưởng.
  3. Frontend `overlayDraw.js` (`drawBall`) chỉ vẽ các chấm tròn rời rạc (`g.arc`), không có nét vẽ đường đi (stroke trajectory ribbon) liên kết các vị trí bóng.
- Bản sửa:
  1. Tải và cài đặt mô hình deep learning TrackNetV2 chính thức (45.4MB) vào `data/models/tracknet_v2.pt`.
  2. Cập nhật `backend/app/cv/pass2.py`: giữ nguyên các điểm nhận diện của TrackNet khi độ tin cậy $\ge 0.60$.
  3. Nâng cấp `frontend/src/overlayDraw.js`: vẽ dải phát sáng (glowing trajectory ribbon + core line) kết nối các tọa độ bóng liên tiếp.
- Kết quả kiểm tra:
  - `node frontend/verify-overlay-draw.mjs` -> Pass.
  - `node frontend/verify-pickleiq-integration.mjs` -> Pass.
  - `app.cv.tests.test_ball_filter` -> Pass.
  - Số frame nhận diện bóng tăng từ 216 frames lên 1,731 frames, hiển thị đường bay rõ nét.
- Xác minh và đóng: 2026-11-20 trong task X.08.

## BUG-0006

Phân tích và vẽ tracking cả khi vận động viên đứng ngoài sân chờ đợi hoặc đi lại giữa các pha bóng.

- Phát hiện ngày 2026-11-25 khi người dùng xem lại video phân tích `vid pcik2.mp4` (`5aaab11bf2824804b7bd3f3dee0a7776`). Mức độ ảnh hưởng: cao. Trạng thái: `CLOSED` (đóng ngày 2026-11-25).
- Task liên quan: [X.09](../tasks/X.09.md). Luồng liên quan: `api/annotate.py`, `rallyanalysis/active_play.py`, `rallyanalysis/readiness.py`, `rallyanalysis/frame_metrics.py`, `rallyanalysis/coaching.py`, `cv/pass2.py`, `pickleiq/processingAdapter.js`, `pickleiq/components/VideoPreview.jsx`, `overlayDraw.js`.
- Tái hiện:
  1. Mở kết quả phân tích của `vid pcik2.mp4`: các pha bóng thô Pass 1 (ví dụ `[0..396]`, `[732..1380]`, `[3894..4428]`) bao gồm cả thời gian trước giao bóng và thời gian đi bộ sau bóng chết.
  2. Coaching report tạo tip tại `t=2.10s`, `101.57s`, `117.63s`, `132.77s` trong thời gian chờ / trước giao bóng.
  3. Khi phát lại video trên `VideoPreview.jsx`, `buildRallySegments` bỏ qua `refinedSegments` và cộng thêm `±0.75s` padding; `drawPlayers` vẫn vẽ khung xương cả trong dead-time và lưu ảnh ma tới 90 frame.
- Nguyên nhân:
  1. Backend `readiness._get_rallies` đọc `human > pass2 > pass1`, bỏ qua các mốc đã refine (`data/refine/<id>.json`) và chưa gọt khoảng trước khi bóng thực sự vào sân / sau khi bóng rời sân.
  2. `GET /videos/{id}/refined` trả trực tiếp mốc `refine` thô mà chưa gọt theo `world` ball trong sân, đồng thời frontend `buildRallySegments` không đọc `refinedSegments`.
  3. `frame_metrics.positioning_frame_values` không gate `partner_depth_stagger_m` theo `established`, gây cờ sai `team_spacing` trong đội hình nhận giao bóng; `coaching._build_vectors_meta` chỉ loại cửa sổ swing của cú serve chứ chưa loại đoạn đứng chờ trước serve.
  4. `pass2.py` giữ mọi điểm TrackNet `conf >= 0.60` bị RANSAC loại kể cả nhiễu cô lập 1 frame lúc bóng chết; `VideoPreview.jsx` không ẩn overlay khi ở ngoài active segment.
- Bản sửa:
  1. Tạo `backend/app/rallyanalysis/active_play.py` (`trim_active_play_spans`) cắt sát vùng bóng trong sân (`[-0.5, COURT_W+0.5] x [0, COURT_L]`), tách các pha có khoảng chết $\ge 3.5$s, giữ fallback an toàn khi `< 5` điểm `world`.
  2. Nối `trim_active_play_spans` vào `api/annotate.py` (`GET /videos/{id}/refined`) và `rallyanalysis/readiness.py` (`human > pass2 > refined > pass1`, giữ nguyên fallback `zeroKept` và `user_drawn`).
  3. Gate `partner_depth_stagger_m` theo `established` trong `frame_metrics.py`; mở rộng loại trừ vùng đứng chờ trước cú serve trong `coaching.py`.
  4. Lọc bỏ điểm TrackNet đơn lẻ không có lân cận liên tục trong `cv/pass2.py`.
  5. Cập nhật `processingAdapter.js` (`buildRallySegments` dùng `refinedSegments` không cộng pad, thêm `findActiveRallySegment`), `overlayDraw.js` (`minFrame`, `maxLookback`), và `VideoPreview.jsx` (chỉ vẽ overlay khi nằm trong active rally, tua nhảy ngay trên `requestAnimationFrame` và `onPlay`).
- Kết quả kiểm tra hồi quy:
  - `active_play`, `readiness`, `test_frame_metrics` (28 ca), `coaching` và DB tests (`test_readiness` 8 ca, `test_rally_source_default` 2 ca, `test_debug_timeline` 5 ca) đều Pass.
  - `node frontend/verify-pickleiq-integration.mjs`, `node frontend/verify-overlay-draw.mjs`, `npm run build` đều Pass.
  - API thực tế cho `5aaab11b` (`vid pcik2.mp4`): 8 pha bóng tinh gọn, `contact_events` giảm từ 395 xuống 293 (0 contact ngoài pha bóng), 8/8 tips đều nằm gọn trong active rally. Cho `502c4bf9`: 394 -> 303 contacts (0 ngoài pha bóng), 8/8 tips hợp lệ.
- Xác minh và đóng: 2026-11-25 trong task X.09.

## BUG-0007

Trùng lặp mốc thời gian hiển thị trong danh sách nhận xét và màn hình kết quả không hiển thị các đoạn video đã chọn để phân tích.

- Phát hiện ngày 2026-11-25 khi người dùng kiểm tra màn hình kết quả (`ResultsScreen`) của `vid pcik2.mp4` (`5aaab11bf2824804b7bd3f3dee0a7776`). Mức độ ảnh hưởng: trung bình–cao. Trạng thái: `CLOSED` (đóng ngày 2026-11-25).
- Task liên quan: [X.10](../tasks/X.10.md). Luồng liên quan: `rallyanalysis/active_play.py`, `rallyanalysis/coaching.py`, `pickleiq/processingAdapter.js`, `pickleiq/components/VideoPreview.jsx`, `pickleiq/components/RallyTimeline.jsx`, `pickleiq/components/TimestampFeedback.jsx`, `pickleiq/ResultsScreen.jsx`, `pickleiq/pickleiq.css`.
- Tái hiện:
  1. Trên `ResultsScreen` của `5aaab11bf2824804b7bd3f3dee0a7776`, hàng nút mốc nhận xét hiển thị `PLAYER 1 0:05`, `PLAYER 2 0:05`, `PLAYER 3 1:42`, `PLAYER 4 1:42` và dồn các tip vào chỉ 3 pha đầu thay vì phân bố qua các pha.
  2. Dưới trình phát `<video>`, chỉ có dòng chữ `Rally-only playback — dead time between rallies is skipped`, không có timeline các đoạn phân tích hay danh sách từng pha bóng khiến người dùng không biết những đoạn nào thực sự được chọn.
- Nguyên nhân:
  1. `active_play.py`: 2 frame nhiễu bóng đứng yên trên vạch biên (`f=2994..2995` trong Pha 5) làm cầu nối khiến không tách được đoạn bóng lăn trước giao bóng (`2869..2921`), kéo theo lỗi `team_spacing` trước khi giao bóng tại `t=101.57s` (`1:42`) phát sinh đồng thời cho cả hai đồng đội `Player 3` và `Player 4`.
  2. `coaching.py`: `select_tip_candidates` chưa gộp cặp `team_spacing` đối xứng cùng thời điểm, chưa chặn trùng theo giây hiển thị làm tròn (`M:SS`), và việc gom ứng viên theo `player_id` trước khi xếp đồng-`salience` khiến 8 tips dồn hết vào các pha đầu.
  3. `ResultsScreen.jsx`: chưa render `RallyTimeline`, chip chọn từng pha bóng, con trỏ phát hiện tại hay nhãn `Pha #` trên từng mốc nhận xét.
- Bản sửa:
  1. Cập nhật [active_play.py](../../backend/app/rallyanalysis/active_play.py): lọc tracklet blip đứng yên cô lập (`< 4` điểm và dịch chuyển `< 1.5m`) và loại đoạn con 0 lần qua lưới khi cửa sổ có nhánh qua lưới hợp lệ.
  2. Cập nhật [coaching.py](../../backend/app/rallyanalysis/coaching.py): thêm `_displayed_second`, `_dedup_symmetric_team_spacing`, `_spread_salience_ties_across_rallies` và khóa trùng `M:SS` trong `select_tip_candidates` + `build_report`.
  3. Nâng cấp [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js), [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx), [RallyTimeline.jsx](../../frontend/src/pickleiq/components/RallyTimeline.jsx), [TimestampFeedback.jsx](../../frontend/src/pickleiq/components/TimestampFeedback.jsx), [ResultsScreen.jsx](../../frontend/src/pickleiq/ResultsScreen.jsx) và [pickleiq.css](../../frontend/src/pickleiq/pickleiq.css) để hiển thị thanh đoạn phân tích, con trỏ phát, chấm mốc nhận xét, chip `Pha # · M:SS–M:SS` và badge `Pha #` trên từng mốc feedback.
- Kết quả kiểm tra hồi quy:
  - `active_play` (5 ca), `test_frame_metrics` (28 ca), targeted `test_coaching` (17/17 + 3/3 LLM tests), `test_readiness`/`test_rally_source_default`/`test_debug_timeline` (15 ca) đều Pass.
  - `node frontend/verify-pickleiq-integration.mjs`, `node frontend/verify-overlay-draw.mjs`, `npm run build` đều Pass.
  - API thực tế cho `5aaab11b` (`276` contacts) và `502c4bf9` (`286` contacts): cả 2 clip đều có Pha 5 gọt gọn `[3028..3306]`, 8/8 tips có mốc `M:SS` duy nhất hoàn toàn và phân bổ đều qua 7/8 pha bóng; guard `1119421f` giữ nguyên 2 pha.
- Xác minh và đóng: 2026-11-25 trong task X.10.

## BUG-0008

Đường bóng và phần đuôi nhặt bóng vẫn hiển thị sau khi pha bóng đã hỏng (bóng nảy 2 nhịp, ra ngoài biên hoặc chết bóng chạm lưới).

- Phát hiện ngày 2026-11-25 từ yêu cầu trực tiếp của người dùng ("khi pha bóng bị hỏng thì không cần hiện đường bóng nữa"). Mức độ ảnh hưởng: trung bình–cao. Trạng thái: `CLOSED` (đóng ngày 2026-11-25).
- Task liên quan: [X.11](../tasks/X.11.md). Luồng liên quan: `rallyanalysis/active_play.py`, `api/annotate.py`, `pickleiq/processingAdapter.js`, `overlayDraw.js`, `pickleiq/components/VideoPreview.jsx`.
- Tái hiện: Sau khi bóng nảy 2 lần (Pha 1, Pha 5), nảy ra ngoài sân (Pha 2, Pha 4, Pha 7), rơi lăn chậm (Pha 3, Pha 8) hoặc bay khỏi sân (Pha 6), người dùng vẫn thấy dải đường bóng đỏ vẽ theo trái bóng chết và khoảng đệm `+0.5s` kéo dài thêm `1–5s` cuối pha.
- Nguyên nhân:
  1. `active_play.py` chưa xác định frame kết thúc bóng sống (`dead_frame` / `ball_end_frame`), khiến cả phần sau khi điểm đã hỏng vẫn nằm trong `[start_frame, end_frame]`.
  2. `annotate.py` không trả `ball_end_frame`, còn `overlayDraw.js` (`drawBall`) luôn nối lịch sử tới 24 frame và không dừng khi vượt ngưỡng `maxFrame` / `maxStaleFrames`.
- Bản sửa:
  1. Bổ sung phát hiện thời điểm hỏng bóng (`double_bounce`, `bounce_out`, `dead_roll`, `out_of_court_exit`) và xuất `ball_end_frame` qua `trim_active_play_spans_with_ball_end` ở [active_play.py](../../backend/app/rallyanalysis/active_play.py) và [annotate.py](../../backend/app/api/annotate.py), đồng thời gọt đuôi pha về `min(b, dead_frame + 0.35s)`.
  2. Truyền `ballEndSeconds` qua [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js) vào [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx) và giới hạn `drawBall` (`maxFrame`, `maxStaleFrames = 4`) trong [overlayDraw.js](../../frontend/src/overlayDraw.js), giữ nguyên hành vi mặc định cho `/testing`.
- Kết quả kiểm tra hồi quy:
  - `active_play` (9 ca self-check), `readiness`, `test_frame_metrics` (28 ca), `test_readiness`/`test_rally_source_default`/`test_debug_timeline` (15 ca) đều Pass.
  - `node verify-pickleiq-integration.mjs`, `node verify-overlay-draw.mjs`, `npm run build` đều Pass.
  - Kiểm tra API thực tế trên `5aaab11b` (`226` contacts, 8/8 tips duy nhất qua Pha `1..8`) và `502c4bf9` (`240` contacts, 8/8 tips duy nhất qua Pha `1..5, 7, 8`) cho `ball_end_frame = [245, 1138, 1593, 2519, 3198, 3661, 4282, 5296]`, guard `1119421f` không đổi.
- Xác minh và đóng: 2026-11-25 trong task X.11.

## BUG-0009

Đường bóng vẽ các nét đỏ nhảy chéo sân phi lý khi TrackNet bắt nhầm giày, vai người chơi hoặc phông nền.

- Phát hiện ngày 2026-11-25 qua ảnh chụp màn hình `ResultsScreen` của `vid pcik2.mp4` (`5aaab11bf2824804b7bd3f3dee0a7776`) tại `2:45`. Mức độ ảnh hưởng: cao. Trạng thái: `CLOSED` (đóng ngày 2026-11-25).
- Task liên quan: [X.12](../tasks/X.12.md). Luồng liên quan: `frontend/src/overlayDraw.js`, `frontend/src/pickleiq/components/VideoPreview.jsx`, `backend/app/cv/pass2.py`.
- Tái hiện: Tại Pha 8 (`2:45`, `f=4951..4963`), các chấm bóng TrackNet chưa có `world` nhảy `141–354px` chỉ trong 3–4 frame khiến `drawBall` nối các đoạn thẳng đỏ chéo giữa giày/vai người chơi.
- Nguyên nhân: `pass2._has_continuous_ball_neighbor` dùng ngưỡng quá rộng (`max_step_px = 150.0` bất kể `gap`) và `overlayDraw.drawBall` nối mọi cặp điểm cách nhau $\le 4$ frame bất chấp vận tốc/khoảng nhảy.
- Bản sửa: Thêm `sanitizeBallTrail` theo chuỗi liên tục trong [overlayDraw.js](../../frontend/src/overlayDraw.js) và bật `sanitizeTrail: true` tại [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx); siết `_has_continuous_ball_neighbor` (`max_step_px = 65.0`, `max_jump_px = 130.0`) trong [pass2.py](../../backend/app/cv/pass2.py).
- Kết quả kiểm tra hồi quy: `verify-overlay-draw.mjs` (bao gồm 3 case mới cho mẫu `4951..4966` & outlier 1 frame), `npm run build`, và `_has_continuous_ball_neighbor` Pass; mô phỏng toàn clip `5aaab11b` còn `0` bước nhảy lỗi.
- Xác minh và đóng: 2026-11-25 trong task X.12.

## BUG-0010

Một số đoạn phân tích (ví dụ Pha 3, 5, 6, 7, 8) khi bấm chọn và nhấn nút phát (Play) thì video bị kẹt không xem được.

- Phát hiện ngày 2026-11-25 từ phản hồi người dùng trên `ResultsScreen`. Mức độ ảnh hưởng: cao. Trạng thái: `CLOSED` (đóng ngày 2026-11-25).
- Task liên quan: [X.12](../tasks/X.12.md). Luồng liên quan: `frontend/src/pickleiq/processingAdapter.js`, `frontend/src/pickleiq/components/VideoPreview.jsx`, `frontend/src/pickleiq/ResultsScreen.jsx`.
- Tái hiện: Bấm chọn các chip pha bóng có `start_frame` không chia hết cho `30` (ví dụ `1517/30 = 50.5666...s`), trình duyệt lượng tử hóa `video.currentTime` thấp hơn `startSeconds` vài mili-giây khiến video bị khóa seek tại chỗ khi bấm Play.
- Nguyên nhân: `findActiveRallySegment` và `resolveRallySkipTarget` không có ngưỡng dung sai `eps`, còn `VideoPreview` (`onPlay`/`onTimeUpdate`/`rAF`) lập tức seek lại đúng `startSeconds` ở tốc độ 60fps mà không debounce hay bỏ qua lúc `video.seeking` / `video.paused`.
- Bản sửa: Thêm `SEGMENT_BOUNDARY_EPS_S = 0.08` vào `findActiveRallySegment` / `resolveRallySkipTarget` ([processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js)), gom xử lý skip an toàn (`applyRallySkip`, debounce `350ms`, bù `+0.02s` vào bên trong đoạn, xử lý Play ở cuối video) tại [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx), và cập nhật `seekVideo`/`seekToRally`/`selectFeedback`/`activeSegmentIndex` tại [ResultsScreen.jsx](../../frontend/src/pickleiq/ResultsScreen.jsx).
- Kết quả kiểm tra hồi quy: `node verify-pickleiq-integration.mjs` (gồm các case lượng tử hóa quanh `95.1333s`) và `npm run build` Pass.
- Xác minh và đóng: 2026-11-25 trong task X.12.

## BUG-0011

`build_report()` tự chèn nhận xét mẫu tĩnh ngay cả khi `llm_fn` cố ý trả rỗng khiến unit test `test_build_report_degrades_gracefully_when_llm_fn_returns_empty` bị FAIL.

- Phát hiện ngày 2026-11-26 khi chạy baseline kiểm thử cho task `X.15`. Mức độ ảnh hưởng: trung bình. Trạng thái: `CLOSED` (đóng ngày 2026-11-26).
- Task liên quan: [X.15](../tasks/X.15.md). Luồng liên quan: `backend/app/rallyanalysis/coaching.py` (`build_report`, `generate_coaching_report`), `backend/app/rallyanalysis/tests/test_coaching.py`.
- Tái hiện: Chạy `.\.venv\Scripts\python.exe -m app.rallyanalysis.tests.test_coaching`. Ca `test_build_report_degrades_gracefully_when_llm_fn_returns_empty` (`llm_fn=lambda shots: {}`) nhận `report.tips` khác `[]` và báo `FAIL`.
- Nguyên nhân: Hai khối `if not tip_text` / `if not general_raw` gọi `_generate_fallback_tips` và `_generate_fallback_general` được đặt cứng bên trong `build_report()`, làm vi phạm hợp đồng ban đầu ("trả rỗng không bịa tip khi LLM/mock bỏ qua hoặc trả `{}`").
- Bản sửa: Thêm tham số `allow_fallback: bool = False` trong `coaching.build_report()` (mặc định `False` để giữ đúng hợp đồng `build_report`), còn `generate_coaching_report(..., strict: bool = False)` chỉ bật `allow_fallback = not strict` khi chạy luồng nền chưa gắn API Key và ném `LLMCallError` khi `strict=True` (nút **Tạo lại AI** trên giao diện).
- Kết quả kiểm tra hồi quy: Toàn bộ `97/97` ca trong [test_coaching.py](../../backend/app/rallyanalysis/tests/test_coaching.py) (gồm `test_build_report_degrades_gracefully_when_llm_fn_returns_empty`, `test_build_report_warns_when_llm_drops_all_real_flagged_candidates` và 4 ca Anthropic) cùng `7/7` ca [test_llm_client.py](../../backend/app/rallyanalysis/tests/test_llm_client.py) đều Pass.
- Xác minh và đóng: 2026-11-26 trong task X.15.

## BUG-0012

`select_tip_candidates()` cắt ngưỡng `category_cap` trước khi chia công bằng theo người chơi làm rơi toàn bộ mốc của `Player 4` dù YOLO Pose đã track đầy đủ.

- Phát hiện ngày 2026-11-26 từ phản hồi người dùng trên `vd3 oick.mp4` (`44940d65`). Mức độ ảnh hưởng: cao. Trạng thái: `CLOSED` (đóng ngày 2026-11-26).
- Task liên quan: [X.19](../tasks/X.19.md). File: [coaching.py](../../backend/app/rallyanalysis/coaching.py).
- Tái hiện: Clip đôi `44940d65` track đủ 4 VĐV (`P1: 14`, `P2: 20`, `P3: 27`, `P4: 19` mốc), nhưng `coaching-debug` chỉ chọn `{'Player 1': 4, 'Player 2': 4, 'Player 3': 3}` (`Player 4 = 0`).
- Nguyên nhân: `select_tip_candidates` chạy cắt `category_cap = 8` tuần tự trên danh sách gộp 48 mốc `transition` đồng salience `1.5`, khiến P1–P3 lấy hết cả 8 suất trước khi tới lượt chia quota từng `player_id`.
- Bản sửa: Thay vòng cắt tuần tự bằng `_cap_categories_fairly()` ưu tiên mỗi VĐV có mặt ít nhất 1 suất rồi điền phần còn lại theo salience kết hợp chia vòng tròn khi đồng điểm; cập nhật prompt phủ đủ `player_label`.
- Kết quả kiểm tra hồi quy: `test_coaching.py` **98/98 passed** (có test hồi quy mới); tái kiểm tra live `44940d65` qua `deepseek-v4.1-flash` trả về đủ `Player 1..Player 4` ở cả `tips` và `general_feedback`.
- Xác minh và đóng: 2026-11-26 trong task X.19.

## BUG-0013

Video nặng (`original1.mp4`, `786 MB`) bị kẹt đứng tại `FRAME: 28` (`00:00.92`) với màn hình đen và mất overlay tracking dù pipeline phân tích đã hoàn tất.

- Phát hiện ngày 2026-11-26 từ báo cáo người dùng khi mở `original1.mp4` (`0409fe48648542ffb6b98e0b11cfd34f`) ở phòng Phân tích Video AI. Mức độ ảnh hưởng: cao. Trạng thái: `CLOSED` (đóng ngày 2026-11-26).
- Task liên quan: [X.21](../tasks/X.21.md). File: [mp4_faststart.py](../../backend/app/cv/mp4_faststart.py), [media.py](../../backend/app/api/media.py), [overlays.py](../../backend/app/cv/overlays.py), [readiness.py](../../backend/app/rallyanalysis/readiness.py), [report_stats.py](../../backend/app/rallyanalysis/report_stats.py), [match_summary.py](../../backend/app/rallyanalysis/match_summary.py), [annotate.py](../../backend/app/api/annotate.py), [StudioApp.jsx](../../frontend/src/studio/StudioApp.jsx), [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx).
- Tái hiện: Mở `original1.mp4`, video hiển thị thời lượng `10:19`, giữ trạng thái Pause/Playing tại `00:00.92` (`FRAME: 28`), màn hình đen `#060910` và không vẽ khung `P1–P4`; log server ghi nhận 9–13 request `206 Partial Content` dồn dập cùng hàng loạt request `/refined`, `/match-summary`, `/report-stats` chạy đồng thời.
- Nguyên nhân:
  1. `original1.mp4` (cùng 3 file `original.mp4` khác) có atom `moov` nằm ở cuối file (`785.85 MB`), khiến trình duyệt phải mở `bytes=0-` rồi hủy kết nối để nhảy xuống cuối file đọc `moov` và quay lại đầu file; trong khi `media.py` đọc sync `_CHUNK = 1 MB` không kiểm tra disconnect, thiếu `HEAD` và sai suffix range `bytes=-N`.
  2. Với clip 31 pha bóng, `readiness.py`, `report_stats.py`, `match_summary.py` và `annotate.py` gọi `overlays.read_range` lặp lại (~200 lần mở DB/parse chunk JSON), ngốn `10.86s` cho `report-stats` và tới ~28s hydration trên backend 1 process làm nghẽn luồng Range streaming.
  3. `VideoPreview.jsx` không bắt `onError`/`onStalled` nên khi luồng/seek bị gián đoạn UI vẫn bật nút Pause trên màn hình đen.
- Bản sửa: Thêm [mp4_faststart.py](../../backend/app/cv/mp4_faststart.py) dời `moov` lên đầu file lúc upload và cho các file nhàn rỗi; chuẩn hóa `GET/HEAD /stream` bất đồng bộ ngắt ngay khi client hủy; thêm `OverlayReader` cache chunk một lần cho thống kê/readiness; tách `getReportStats` khỏi đường găng hydration trong `StudioApp.jsx`; thêm `onError`/`onPlaying`/`Thử tải lại video` trên `VideoPreview.jsx`.
- Kết quả kiểm tra hồi quy: `test_mp4_faststart.py` (`6/6`), `test_match_summary.py` (`8/8`), `test_llm_client.py` (`7/7`), `verify-overlay-draw.mjs`, `verify-pickleiq-integration.mjs`, `npm run build` (`60 modules`, `1.21s`), và kiểm tra Chrome E2E live trên `original1.mp4` phát thông suốt từ frame `98 -> 173` với đầy đủ overlay (`cvNonZero=38022`).
- Xác minh và đóng: 2026-11-26 trong task X.21.

## BUG-0014

Khi 2 đội đổi sân giữa trận (near ↔ far), P1–P2 bị đổi thành P3–P4 thay vì giữ nguyên số hiệu gắn với người thật.

- Phát hiện ngày 2026-11-26 từ phản hồi người dùng trên `original1.mp4` (`0409fe48`) tại PHA 15 (frame 10050). Mức độ ảnh hưởng: cao. Trạng thái: `CLOSED` (đóng ngày 2026-11-26).
- Task liên quan: [X.22](../tasks/X.22.md). File: [identity.py](../../backend/app/cv/identity.py), [pass2.py](../../backend/app/cv/pass2.py), [overlayDraw.js](../../frontend/src/overlayDraw.js), [match_summary.py](../../backend/app/rallyanalysis/match_summary.py).
- Tái hiện: `original1.mp4` R01–R14 near=P1,P2 far=P3,P4; R15–R31 sau đổi sân near hiển thị P3,P4 (đúng ra phải vẫn là P3,P4 nhưng team='near') nhưng trước fix P1,P2 bị gán cho sân gần sau đổi. Tương tự `vd3 oick.mp4` đổi sân giữa cửa sổ liên tục.
- Nguyên nhân: `identity.py` chỉ dùng appearance HS histogram để phát hiện đổi sân nhưng thiếu V+Lab → white vs black jerseys không phân biệt được; không có cơ chế phát hiện đổi sân giữa cửa sổ liên tục (`mid-window switch`); `assign_numbers_at_serve` ghi đè số khi chỉ thấy 1 phần đội; EMA appearance bị nhiễu khi VĐV đi ngang qua lưới.
- Bản sửa: Nâng cấp `_Appearance` thêm V histogram + CIE Lab mean + dominant colour; thêm `_probe_orientation()` multi-frame + `MID_SWITCH_FRAMES=15` guard cho đổi sân giữa cửa sổ; thêm `EMA_PAUSE_MARGIN` + `EMA_LOCK_SAMPLES` + `MAX_EMA_APP_DIST` chống nhiễu profile; sửa `assign_numbers_at_serve` đánh số từng đội độc lập; thêm `team_group` persistent trên `PlayerObs` + `overlayDraw.js` giữ màu box theo team group; thêm `reidentify_stored_pass2()` cập nhật overlay đã lưu; thêm `switched_sides` trong match_summary.
- Kết quả kiểm tra: `test_identity.py` 15/15 passed (5 test mới), `test_match_summary.py` 9/9 passed, `verify-overlay-draw.mjs` passed, `npm run build` passed. Re-ID live: `original1.mp4` R01–R14 near=1,2/far=3,4; R15–R31 near=3,4/far=1,2 ✓. `vd3 oick.mp4` R01–R05 near=1,2/far=3,4; R06–R15 near=3,4/far=1,2 ✓.
- Xác minh và đóng: 2026-11-26 trong task X.22.

## BUG-0016

Mở Phòng Phân tích Video AI làm toàn bộ nội dung biến mất do React ném `ReferenceError: video is not defined`.

- Phát hiện ngày 2026-11-27 từ ảnh màn hình người dùng tại `localhost:5173`. Mức độ ảnh hưởng: cao. Trạng thái: `VERIFIED`.
- Task liên quan: [X.24](../tasks/X.24.md). File: [VideoAnalysisWorkspace.jsx](../../frontend/src/studio/VideoAnalysisWorkspace.jsx).
- Tái hiện: Mở một clip đã phân tích rồi vào màn hình xem video phân tích. Khi render nút xuất JSON, JSX đọc `video?.id` trong khi component chỉ nhận `videoId`.
- Nguyên nhân: Biến `video` không được khai báo trong component; optional chaining không ngăn `ReferenceError`.
- Bản sửa: Dùng prop `videoId` nhất quán để điều kiện render, URL export và tên file tải xuống.
- Xác minh: Kiểm tra tĩnh các tham chiếu tại nút xuất JSON; cần xác nhận lại trên giao diện đang chạy để đóng bug.

## BUG-0015

Cùng 1 vận động viên bị nhảy số hiệu (P1↔P2 hoặc P3↔P4) giữa các pha bóng.

- Phát hiện ngày 2026-11-26 từ phản hồi người dùng trên `original1.mp4` (`0409fe48`). Mức độ ảnh hưởng: trung bình–cao. Trạng thái: `IN_PROGRESS`.
- Task liên quan: [X.23](../tasks/X.23.md). File: [identity.py](../../backend/app/cv/identity.py).
- Tái hiện: `original1.mp4` PHA 1 (frame 28) P1 trái / P2 phải → PHA 4 (frame 2412) P2 trái / P1 phải. Hai người cùng đội sân gần mặc áo tối tương tự → appearance matching trả `ambiguous=True` → chọn may rủi giữa các cửa sổ.
- Tái hiện lại ngày 2026-11-27: người dùng xác nhận chính người bên trái ở frame đầu (ảnh hiện tại tại frame 95) bị đổi số thành P2 khoảng `1:20`/frame `2412`; yêu cầu là giữ P1 tới hết đoạn phân tích, không phụ thuộc người đó di chuyển vị trí.
- Nguyên nhân: (1) `identity.py` không dùng ByteTrack `track_id` → mất continuity trong cửa sổ; (2) `new_window()` xóa sạch `court_xy` → mất tín hiệu vị trí qua ranh giới cửa sổ; (3) chỉ dùng torso histogram → không phân biệt được 2 người cùng áo; (4) EMA drift tích lũy khi gán sai.
- Bản sửa đề xuất: 4 tầng — Track-ID anchoring, Position prior, Shorts/skin histogram, Baseline freeze. Chi tiết tại [X.23](../tasks/X.23.md).
- 2026-12-01: Người dùng yêu cầu xác nhận cố định P1–P4 trước khi bắt đầu clip. Đã lưu kế hoạch trước code trong X.23: dừng queue trước xác nhận, lưu frame/box theo video, giữ profile gốc và số xuyên cửa sổ/phân tích lại, không gán số khi chưa đủ bằng chứng. Chưa coi việc neo track ID tạm thời là sửa xong danh tính vật lý.
- 2026-12-01 (tiếp): Đã code đường xác nhận + `ConfirmedIdentityTracker` và UI bước 2 trong Studio. Chưa chạy test/build nên trạng thái vẫn `IN_PROGRESS`; tiêu chí đóng bug là `original1.mp4` giữ đúng P1/P2 từ frame 95 tới hết clip trên overlay tạo lại, kèm test tracker swap/occlusion/window.
- 2026-12-01 (ca mới, chỉ lập kế hoạch): Người dùng báo `vdpick6.mp4` pha 1–2 sân xa trái=P3/phải=P4, sang pha 3 cùng người bị đổi số. SQLite chỉ đọc xác nhận frame 134 trái=P3 (`track_id=28`)/phải=P4 (`7`), frame 1390 trái=P4 (`22`)/phải=P3 (`12`), tất cả `id_ambiguous=False`; clip chưa có hồ sơ xác nhận nên dùng tracker legacy. Chưa xác định frame sai đầu tiên hoặc nguyên nhân duy nhất. Đã bổ sung kế hoạch audit người thật, giữ neo xuyên pha, chặn ghép sai/EMA drift, xử lý dữ liệu cũ và đồng bộ report/export tại [X.23](../tasks/X.23.md). Chưa sửa code hoặc thay kết quả người dùng; bug tiếp tục mở.
- 2026-12-01 (triển khai): Audit xác định frame 1256 đã gán áo xanh/P4 thành P3 ngay sau ranh giới window; frame 1265 áo trắng vẫn P3 nhưng tới 1270 thành P4. Bản staging v3 sửa đúng pha 3 nhưng audit cuối clip phát hiện frame 14755 gán P2 áo mặt trước tối thành P4 do nhánh confirmed so với mọi người mà chưa kiểm tra đội. Giữ nguyên live, bổ sung kiểm tra orientation bằng đủ hai đội nhiều frame và giới hạn matching theo đội đã xác minh trước khi tạo bản staging v4.
- 2026-12-01 (review/publish): Đã publish v4 cho clip `vdpick6.mp4` trong một transaction sau snapshot: 14.384 frame, 45.281/49.073 quan sát có ID (92,27%), 3.792 chưa xác định (7,73%), 0 ID trùng trong frame. Frame 134/1390 giữ P3 áo trắng, P4 áo xanh; frame 14755 không còn gán P2 sang P4. Contact tạo lại 446 sự kiện; coaching được tạo lại bằng template cục bộ. 103 test liên quan, fixtures và build PASS; server khởi động lại và API live xác minh đúng revision `30ef2cfe58197925`. Giữ bug `IN_PROGRESS` cho nghiệm thu toàn bộ các ca lịch sử, không suy từ các mẫu thành cam kết 0 switch trong mọi frame/video.

## BUG-0017

Một số đoạn video phân tích kết thúc khi pha bóng vẫn đang diễn ra hoặc bị chọn ranh giới quá ngắn.

- Phát hiện ngày 2026-11-27 từ phản hồi người dùng và ảnh màn hình `original1.mp4` (`0409fe48`). Mức độ ảnh hưởng: cao. Trạng thái: `IN_PROGRESS`.
- Task liên quan: [X.25](../tasks/X.25.md). File: [active_play.py](../../backend/app/rallyanalysis/active_play.py), [annotate.py](../../backend/app/api/annotate.py).
- Tái hiện: Pha 3 có Pass 1 `1938–2058`, nhưng `refined_end_frame=2086`; API chặn lại ở 2058. Khung hình gốc 2058–2086 cho thấy hai bên vẫn đang đánh bóng. Pha 21 cũng có ball track kết thúc tại `13322` nhưng không có dead-ball event; trimmer trước đó chỉ giữ tới `13337`.
- Nguyên nhân: `/refined` giới hạn refined end về raw Pass 1 end; đồng thời trimmer lấy điểm cuối quan sát bóng làm cuối pha khi detector mất dấu.
- Bản sửa: Giữ `refined_end_frame` sau raw Pass 1 end trong API; khi không có dead-ball, span cuối kéo tới refined end, còn `ball_end_frame` vẫn dừng ở quan sát cuối.
- Rà soát các ví dụ bổ sung: Pha 20 có bounce ngoài sân được ghi nhận ở `12634`, nên đoạn ngắn kết thúc tại đó có bằng chứng bóng chết; cú đánh `12660` xuất hiện sau bounce. Pha 27 dài khoảng 2.6 giây, chỉ có một serve/crossing và frame gốc từ 9:14–9:18 chưa cho thấy lượt trả bóng tiếp theo. Pha 28 dài khoảng 9.5 giây, không thấy cắt sớm rõ ràng.
- Xác minh: Sau khi khởi động lại backend, gọi trực tiếp `/refined` trả pha 3 `1973–2086` (trước đây `1973–2058`) và pha 21 `13044–13425` (trước đây `13044–13407`); `ball_end_frame` vẫn là frame quan sát cuối. API xác nhận đúng hai đoạn có ranh giới refined muộn hơn được giữ lại. Cần người dùng tải lại UI và xác nhận cảm nhận playback; chưa chạy test hồi quy.


## BUG-0018

Khi tua sang pha kế tiếp, tracking của frame đích có thể chồng lên frame video cũ, làm khung phân tích trông tách khỏi người chơi.

- Phát hiện ngày 2026-11-27 từ ảnh người dùng khi chuyển sang pha 2 (`FRAME 736`, khoảng `0:25`). Mức độ ảnh hưởng: trung bình. Trạng thái: `IN_PROGRESS`.
- Task liên quan: [X.26](../tasks/X.26.md). File: [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx).
- Tái hiện: Trong Phòng Phân tích Video AI, chuyển sang pha khác. Ảnh cho thấy banner buffering và tracking trông không khớp với người chơi trong video.
- Nguyên nhân: Overlay renderer đọc `video.currentTime` ngay sau khi bắt đầu seek; browser có thể vẫn hiển thị frame cũ trong khi canvas đã vẽ detections của frame đích.
- Bản sửa: `onSeeked` xóa cờ buffering nếu `readyState >= 2`; canvas được xóa và không vẽ khi video đang seek, chưa có frame hiện tại hoặc buffering.
- Xác minh: Cần kiểm tra trên trình duyệt bằng cách tua tới các pha có khoảng cách xa và quan sát banner/video sau `seeked`.

## BUG-0019

A spectator outside the right sideline is detected as a player and shares P2 with an on-court detection.

- Reported 2026-11-27 from original1.1.mp4, frame 5653. Severity: medium. Status: IN_PROGRESS.
- Task: X.27. Evidence: saved overlay has two P2 detections; the outside box projects to court x=6.84m while the old acceptance margin extended to court width +1.0m. The duplicate occurs because appearance matching can reuse a slot already assigned by the track-ID anchor in the same frame.
- Fix in progress: reduce sideline tolerance to 0.45m and exclude already-claimed identity slots from same-frame appearance matching. Applied the court filter to the saved overlay for this video (312 outside boxes removed); frame 5653 now has one P1 and one P2. Verify browser playback after reload.

## BUG-0103

2026-12-21 · Trung bình · OPEN · [X.76](../tasks/X.76.md), ngoài phạm vi đếm cú. test_metric_evidence.py:158 mong đợi ẩn quãng đường khi chỉ có 31/61 frame nhưng metric_evidence trả 0,5 m mỗi người. Đã tái hiện cả với metric_evidence từ HEAD. Cần đối chiếu hợp đồng quãng đường một phần với kiểm tra độ phủ trong X.73.

## BUG-0102

2026-12-21 · Cao · IN_PROGRESS · [X.76](../tasks/X.76.md). Pha đầu 4/9 cú, pha chuẩn bị vẫn xuất hiện. Số đối chiếu chỉ có trong CSV. Áp dụng meta review theo khoảng, kiểm tra bóng đến khi mất dấu bóng đi, đồng bộ tổng và timeline.

## BUG-0101

2026-12-18 · Cao · IN_PROGRESS · [X.76](../tasks/X.76.md). Trong stroke_evidence v1, hai cú đối diện cách nhau dưới 0,4 s luôn mất một cú. Fit chỉ có bóng đi vẫn chấp nhận mẫu đầu cách 9 frame ở 30 FPS (mốc 1533, 13767), chưa chứng minh có tiếp xúc. Cần kiểm tra bằng chứng gần tay, fit ngắn và tách hai cú nhanh khi có quỹ đạo nối. Chưa có nhãn kết luận hai mốc này đúng hay sai.

## BUG-0100

Số cú đánh theo `trajectory_pose_v1` chỉ là candidates, chưa có event-level human verdict hoặc bằng chứng rằng đã rà toàn bộ timeline. Vì vậy các báo cáo dễ bị hiểu nhầm là số chính xác, đồng thời người vận hành không có backend workflow chung để xác nhận/bác bỏ và bổ sung cú đánh bị bỏ sót.

- Phát hiện: 2026-12-18; task [X.76](../tasks/X.76.md); mức ảnh hưởng cao; trạng thái `VERIFIED` (2026-12-21).
- Sửa backend: lưu event review theo fingerprint của candidate set và lưu xác nhận hoàn tất timeline; summary chỉ công bố `verified` sau khi candidate, activity gaps và timeline được rà đầy đủ. Đã bổ sung `removals` trong `ShotReviewIn` (`PUT /api/rally-analysis/{video_id}/shot-review`) và nút `Xóa`/`Hoàn tác` trong `ShotReview.jsx` để xóa cú bổ sung thủ công.
- Xác minh: `pytest app/rallyanalysis/tests/test_shot_review.py` (`2 passed` với `--basetemp=d:\pick1\.pytest_tmp -p no:cacheprovider`) xác minh confirm/reject/add/remove, chặn xóa candidate (`422`), chặn `timeline_complete` khi thiếu candidate/gap (`409`), stale snapshot (`409`) và cập nhật summary `verified`; frontend `npm.cmd run build` PASS (`77 modules`). Chưa kiểm tra trực tiếp trên trình duyệt chạy live.

### BUG-0104 · Bảng pha thắng bỏ qua xác nhận đã lưu
- 2026-12-21 · [X.75](../tasks/X.75.md) · VERIFIED. Summary 23 pha có 5 kết quả nhưng đếm 4, UI dùng số pha thắng ở vị trí điểm. Tổng hợp lại sau khi ghép xác nhận và kiểm tra chuỗi tính điểm khi thiếu kết quả.
- Đã đối chiếu summary sau sửa, 5/23 pha (A 3, B 2), tạm tính sau pha 1 là 1–0. Bốn test tính điểm và build frontend đạt.

### BUG-0105 · Nhận nhầm cú trả bóng ở cuối sân
- 2026-12-21 · [X.78](../tasks/X.78.md) · CLOSED · mức cao. Chạy bộ dò giao trên clip 23 pha, thấy thêm lượt ở khung 6342 trong pha 11 dù bóng đã đi từ giữa sân về phía người đánh. Cần loại đường bóng đến trước tiếp xúc, kiểm thử lại cùng các lượt giao thật và trường hợp chỉ đứng chuẩn bị.
- 2026-12-21 · VERIFIED rồi CLOSED. Đã loại đường bóng đi về phía người giao trước cú chạm trong serve_detector.py. Khung 6342 không còn phát sinh lượt. Kiểm thử cả hai nửa sân, tư thế chờ và bóng trả đều đạt.
