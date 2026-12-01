# X.10 — Loại bỏ trùng mốc thời gian nhận xét và hiển thị rõ các đoạn được chọn phân tích

Nguồn yêu cầu: Người dùng gửi ảnh chụp màn hình `ResultsScreen` của clip `vid pcik2.mp4` (`5aaab11bf2824804b7bd3f3dee0a7776`) và phản ánh hai vấn đề: (1) dòng thời gian các mốc nhận xét bên dưới video bị trùng lặp (`PLAYER 1 0:05` + `PLAYER 2 0:05`, `PLAYER 3 1:42` + `PLAYER 4 1:42`) và (2) trên màn hình kết quả không nhìn thấy video đang chọn những đoạn nào để phân tích.

## Phân tích

- **Mục tiêu và phạm vi triển khai**:
  - Loại bỏ triệt để tình trạng trùng mốc thời gian hiển thị (`M:SS`) giữa các nhận xét trong báo cáo coaching, xử lý triệt để cặp `team_spacing` đối xứng cùng một thời điểm cho hai đồng đội, và dàn đều các nhận xét cùng độ ưu tiên qua nhiều pha bóng thay vì dồn toàn bộ vào 1–2 pha đầu.
  - Gọt triệt để nhiễu bóng đứng yên 2 frame làm cầu nối khoảng chết trước giao bóng trong [active_play.py](../../backend/app/rallyanalysis/active_play.py) (đặc biệt Pha 5 của `vid pcik2.mp4`, đưa điểm bắt đầu từ `95.0s` về đúng lúc giao bóng `100.93s`).
  - Hiển thị trực quan ngay dưới `VideoPreview` trên [ResultsScreen.jsx](../../frontend/src/pickleiq/ResultsScreen.jsx) thanh timeline tỉ lệ các pha bóng đã được chọn phân tích, con trỏ phát hiện tại, các chấm mốc nhận xét nằm bên trong từng pha, danh sách nút `Pha # · M:SS–M:SS` có thể bấm tua trực tiếp, và gắn nhãn `Pha #` lên từng nút [TimestampFeedback.jsx](../../frontend/src/pickleiq/components/TimestampFeedback.jsx).
- **Nguyên nhân gốc rễ**:
  1. Trong Pha 5 (`2799..3713`), 2 frame nhiễu đứng yên ở vạch biên (`f=2994..2995`) nối liền đoạn bóng lăn trước giao bóng (`2869..2921`) với cú giao bóng thực (`f=3056`), khiến `DEAD_GAP_SPLIT_S = 3.5s` không tách được đoạn chờ `95.0s–100.9s`, làm phát sinh cảnh báo `team_spacing` tiền-giao bóng tại `t=101.57s` (`1:42`) cho cả `Player 3` và `Player 4`.
  2. Trong [coaching.py](../../backend/app/rallyanalysis/coaching.py), `partner_depth_stagger_m` phát sinh đồng thời cho hai đồng đội cùng đội hình tại cùng frame (`1:42` và `1:42`), đồng thời `select_tip_candidates` chưa lọc trùng theo giây hiển thị (`M:SS`, làm tròn như `0:05` từ `5.00s` và `5.30s`) và chưa trải đều các ứng viên đồng mức `salience` qua các `rally_id`.
  3. [ResultsScreen.jsx](../../frontend/src/pickleiq/ResultsScreen.jsx) không render [RallyTimeline.jsx](../../frontend/src/pickleiq/components/RallyTimeline.jsx) hay danh sách các đoạn được chọn phân tích từ `skipSegments`, và không đồng bộ thời gian phát hiện tại hay gắn `Pha #` vào các mốc nhận xét.
- **Giữ nguyên hành vi & bảo toàn test**:
  - Không sửa `select_worst_best()` để bảo toàn hợp đồng cho phép hai người chơi khác nhau ở gần thời gian (`test_different_players_close_in_time_both_survive`).
  - Bảo toàn công cụ nội bộ `/testing` (`VideoPlayer.jsx`, `Workspace.jsx`), cơ chế fallback `zeroKept` (X.06), TrackNetV2 (X.08), và bộ guard `1119421f`.

## Kế hoạch

1. Cập nhật [active_play.py](../../backend/app/rallyanalysis/active_play.py): gom tracklet nhỏ (`<= 0.5s`), loại blip đứng yên `< 4` frame và `< 1.5m`, bỏ nhánh phụ 0 lần qua lưới khi một cửa sổ tách nhiều đoạn có nhánh qua lưới hợp lệ; thêm ca tự kiểm tra thứ 5.
2. Cập nhật [coaching.py](../../backend/app/rallyanalysis/coaching.py): thêm `_displayed_second`, `_dedup_symmetric_team_spacing`, `_spread_salience_ties_across_rallies`, kiểm tra chống trùng giây hiển thị `used_display_secs` trong `select_tip_candidates` và vòng bảo vệ trong `build_report`; thêm 3 unit test tại [test_coaching.py](../../backend/app/rallyanalysis/tests/test_coaching.py).
3. Cập nhật [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js): export `formatTimestampLabel` và `matchTipToRallySegment`; mở rộng `resolveFeedbackSeekSeconds(..., segments = null)` để kẹp điểm tua vào trong pha bóng khi có `segments`.
4. Cập nhật [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx) (`onTimeChange`, `onDurationChange`) và [RallyTimeline.jsx](../../frontend/src/pickleiq/components/RallyTimeline.jsx) (`showBackdrop`, `currentTimeSeconds`, `activeSegmentIndex`, `markers`, `onMarkerClick`).
5. Cập nhật [ResultsScreen.jsx](../../frontend/src/pickleiq/ResultsScreen.jsx), [TimestampFeedback.jsx](../../frontend/src/pickleiq/components/TimestampFeedback.jsx) và [pickleiq.css](../../frontend/src/pickleiq/pickleiq.css) để hiển thị thanh đoạn phân tích, chip pha bóng, trạng thái xem hiện tại và nhãn `Pha #` trên từng mốc; bổ sung assertion trong [verify-pickleiq-integration.mjs](../../frontend/verify-pickleiq-integration.mjs).
6. Khởi động lại backend, chạy bộ kiểm tra backend + frontend + build, làm mới dữ liệu API trên `5aaab11b` & `502c4bf9`, kiểm tra hồi quy `1119421f` và đóng sổ [BUG-0007](../tracking/BUGS.md#bug-0007).

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| Không còn trùng mốc `M:SS` trong tips trả về của báo cáo coaching | `GET /api/rally-analysis/{id}/coaching-report` và 3 unit test mới ở `test_coaching.py` |
| Pha 5 (`5aaab11b`, `502c4bf9`) bỏ được đoạn chờ trước giao bóng (`>= 3000`) | `GET /api/videos/{id}/refined` và `active_play.py` self-check |
| `ResultsScreen` hiển thị đầy đủ thanh các đoạn được phân tích, chip pha bóng và gắn `Pha #` cho từng tip | `verify-pickleiq-integration.mjs`, `verify-overlay-draw.mjs`, `npm run build` |
| Không hồi quy các test backend và clip `1119421f` giữ nguyên 2 pha | `test_frame_metrics`, `test_readiness`, `test_rally_source_default`, `test_debug_timeline`, API `/refined` cho `1119421f` |

- Ngày đọc lại kế hoạch và điều chỉnh trước khi code: 2026-11-25.

## Nhật ký triển khai

- Cập nhật [active_play.py](../../backend/app/rallyanalysis/active_play.py): thêm hằng `TRACKLET_GAP_S = 0.5`, `MIN_TRACKLET_POINTS = 4`, `MIN_BLIP_DISPLACEMENT_M = 1.5`, `NET_CROSS_MARGIN_M = 0.4`, hàm `_count_net_crossings`, logic lọc tracklet đứng yên cô lập và đoạn con không qua lưới, cùng ca kiểm thử số 5 trong `__main__`.
- Cập nhật [coaching.py](../../backend/app/rallyanalysis/coaching.py): thêm `_displayed_second`, `_dedup_symmetric_team_spacing`, `_spread_salience_ties_across_rallies`, áp dụng trong `select_tip_candidates` (cả trước và sau bước chọn theo từng người chơi + `fill_to_limit`) và phòng thủ trong `build_report`. Bổ sung 3 unit test trong [test_coaching.py](../../backend/app/rallyanalysis/tests/test_coaching.py).
- Cập nhật [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js): export `formatTimestampLabel`, `matchTipToRallySegment`, và kẹp mốc tua trong `resolveFeedbackSeekSeconds` theo `segments`.
- Cập nhật [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx) và [RallyTimeline.jsx](../../frontend/src/pickleiq/components/RallyTimeline.jsx) giữ tương thích hoàn toàn với các màn hình Pass 1 / Review / Pass 2.
- Cập nhật [ResultsScreen.jsx](../../frontend/src/pickleiq/ResultsScreen.jsx), [TimestampFeedback.jsx](../../frontend/src/pickleiq/components/TimestampFeedback.jsx) và [pickleiq.css](../../frontend/src/pickleiq/pickleiq.css) để hiển thị rõ thanh `ĐOẠN ĐƯỢC PHÂN TÍCH · N PHA`, trạng thái đang xem, chip `Pha # · M:SS–M:SS`, các chấm mốc trên timeline và badge `Pha #` trên từng nút mốc nhận xét.
- Bổ sung kiểm thử tích hợp tại [verify-pickleiq-integration.mjs](../../frontend/verify-pickleiq-integration.mjs).

## Bug

- [BUG-0007](../tracking/BUGS.md#bug-0007): Đã sửa và xác minh (`CLOSED`, 2026-11-25).

## Tự review và bằng chứng

- **Backend**:
  - `.\.venv\Scripts\python.exe -m py_compile app/rallyanalysis/active_play.py app/rallyanalysis/coaching.py app/rallyanalysis/tests/test_coaching.py` -> Exit code `0`.
  - `.\.venv\Scripts\python.exe -m app.rallyanalysis.active_play` -> `active_play self-check OK`.
  - `.\.venv\Scripts\python.exe -m app.rallyanalysis.tests.test_frame_metrics` -> `28/28 ok`.
  - Targeted tests trong `test_coaching.py` (17/17 ca trọng tâm gồm 3 test mới + 3/3 test `generate_llm_tips`) -> Pass (lưu ý toàn tệp `test_coaching.py` có 2 test cũ `test_build_report_degrades_gracefully_when_llm_fn_returns_empty` và `test_build_report_warns_when_llm_drops_all_real_flagged_candidates` vốn xung đột từ trước với cơ chế fallback `X.04`, không thuộc phạm vi sửa của X.10).
  - Các bộ test DB: `test_readiness` (8/8), `test_rally_source_default` (2/2), `test_debug_timeline` (5/5) -> `15/15 OK`.
- **Frontend**:
  - `node verify-pickleiq-integration.mjs` -> `PickleIQ integration fixtures passed` (Exit code `0`).
  - `node verify-overlay-draw.mjs` -> `Overlay draw fixtures passed` (Exit code `0`).
  - `npm run build` -> Vite build thành công `dist/` trong `1.02s` (Exit code `0`).
- **Kiểm tra API thực tế sau khi khởi động lại uvicorn**:
  - `GET /api/videos/1119421f4a254172ab7683105b695f4d/refined` -> giữ nguyên 2 pha `[(3838, 3894), (6473, 6792)]`.
  - `5aaab11bf2824804b7bd3f3dee0a7776` (`vid pcik2.mp4`): `detect-contacts` còn `276` cú đánh (từ `293`), 8 pha bóng rõ ràng với Pha 5 rút gọn thành `[3028..3306]` (`100.93s..110.20s`), `coaching-report` trả `8` tips có **8/8 mốc `M:SS` không trùng lặp** (`0:05`, `0:28`, `0:52`, `1:14`, `1:42`, `1:49`, `2:00`, `2:22`) nằm trọn trong các Pha `[1, 2, 3, 4, 5, 6, 7]`.
  - `502c4bf90ce74db69859fc87b5814ecc` (`vid pcik2.mp4`): `detect-contacts` còn `286` cú đánh (từ `303`), Pha 5 rút gọn thành `[3028..3306]` (`100.93s..110.20s`), `coaching-report` trả `8` tips có **8/8 mốc `M:SS` không trùng lặp** (`0:05`, `0:28`, `0:52`, `1:11`, `1:42`, `2:22`, `2:32`, `2:38`) phân bổ qua các Pha `[1, 2, 3, 4, 5, 7, 8]`.
- **Đánh giá tiêu chí nghiệm thu**: Đạt 4/4 tiêu chí.

## Kết thúc

- Ngày hoàn thành: 2026-11-25. Trạng thái: `DONE`.
- Liên kết changelog: [X.10](../tracking/CHANGELOG.md#x10).
