# X.11 — Ngừng vẽ đường bóng và gọt đuôi pha ngay khi pha bóng bị hỏng

Nguồn yêu cầu: Người dùng yêu cầu: *"khi pha bóng bị hỏng thì không cần hiện đường bóng nữa"*.

## Phân tích

- **Mục tiêu và phạm vi triển khai**:
  - Tự động phát hiện chính xác frame pha bóng bị hỏng (`dead_frame`) bên trong mỗi đoạn active-play: bóng **nảy 2 lần cùng bên** (`double_bounce`), bóng **nảy ra ngoài biên** (`bounce_out`, có kiểm tra phân biệt pha cứu bóng hợp lệ ở cuối sân bay ngược nhanh về lưới), bóng **rơi/lăn chết chậm** sau khi chạm lưới hoặc đánh trượt (`dead_roll`, ngưỡng phân biệt theo phối cảnh gần/xa lưới), hoặc bóng **bay hẳn ra khỏi sân** (`out_of_court_exit`).
  - Ngay tại `ball_end_frame` (`dead_frame`, hoặc frame bóng cuối trong sân nếu pha kết thúc tự nhiên), trình phát frontend ngừng vẽ đường bóng và dấu bóng (`drawBall` với `maxFrame` và `maxStaleFrames = 4`), đồng thời thu gọn `end_frame` của pha bóng về `min(end_frame, dead_frame + DEAD_PLAY_TAIL_S)` (`0.35s`) để bỏ phần nhặt bóng/đi bộ sau khi bóng đã chết ra khỏi cả playback lẫn phân tích `contact_detect` / `coaching`.
  - Bảo toàn công cụ nội bộ `/testing` (`VideoPlayer.jsx`, `Workspace.jsx`), cơ chế `zeroKept` (X.06), quỹ đạo TrackNetV2 trong lúc đang đánh (X.08), và clip thưa điểm `world` (`1119421f`).
- **Nguyên nhân trước khi sửa**:
  1. [active_play.py](../../backend/app/rallyanalysis/active_play.py) chỉ cắt khoảng thời gian chết sau khi bóng rời sân hoặc ngắt quãng $\ge 3.5$s, nên khi bóng nảy 2 nhịp, nảy ra ngoài biên hoặc lăn chậm trên sân sau cú đánh hỏng (thêm `+0.5s` `TAIL_OUT_S`), cả backend và frontend vẫn giữ phần đuôi `1–5s` cuối pha và tiếp tục nối quỹ đạo bóng chết.
  2. [annotate.py](../../backend/app/api/annotate.py) mới trả `start_frame` và `end_frame`, chưa xuất mốc `ball_end_frame` cho từng đoạn phân tích.
  3. [overlayDraw.js](../../frontend/src/overlayDraw.js) (`drawBall`) và [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx) luôn vẽ vệt bóng nhìn lùi tới 24 frame không giới hạn `maxFrame` hay `maxStaleFrames`.

## Kế hoạch

1. Cập nhật [active_play.py](../../backend/app/rallyanalysis/active_play.py): bổ sung `_confirmed_net_crossings`, `find_rally_dead_frame`, `trim_active_play_spans_with_ball_end` (giữ `trim_active_play_spans` làm wrapper trả `(start, end)` tương thích ngược với [readiness.py](../../backend/app/rallyanalysis/readiness.py)), và thêm 5 ca tự kiểm tra mới (#6, #7a, #7b, #8, #9) trong `__main__`.
2. Cập nhật [annotate.py](../../backend/app/api/annotate.py): trả `ball_end_frame` trên từng phần tử của `windows[].segments` và `rallies` trong `GET /api/videos/{id}/refined`.
3. Cập nhật [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js) (`buildRallySegments` đọc và gộp `ballEndSeconds` kẹp trong `[startSeconds, endSeconds]`), [overlayDraw.js](../../frontend/src/overlayDraw.js) (thêm tham số tùy chọn `maxFrame = Infinity`, `maxStaleFrames = 24` cho `drawBall` giữ nguyên mặc định cho `/testing`), và [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx) (`maxFrame: maxBallFrame`, `maxStaleFrames: 4`).
4. Bổ sung unit test ở [verify-overlay-draw.mjs](../../frontend/verify-overlay-draw.mjs) và [verify-pickleiq-integration.mjs](../../frontend/verify-pickleiq-integration.mjs).
5. Kiểm tra backend + frontend + build, khởi động lại uvicorn, làm mới `detect-contacts` & `coaching-report` cho `5aaab11b` & `502c4bf9`, kiểm tra hồi quy `1119421f` và đóng sổ [BUG-0008](../tracking/BUGS.md#bug-0008).

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| Pha 1–8 của `vid pcik2.mp4` (`5aaab11b`, `502c4bf9`) trả `ball_end_frame` đúng thời điểm bóng hỏng | `GET /api/videos/{id}/refined` kiểm tra 8 giá trị `[245, 1138, 1593, 2519, 3198, 3661, 4282, 5296]` |
| `drawBall` ngừng vẽ ngay khi `frame > maxFrame` hoặc vệt bóng cũ quá `maxStaleFrames` | `node frontend/verify-overlay-draw.mjs`, `node frontend/verify-pickleiq-integration.mjs`, `npm run build` |
| `detect-contacts` và `coaching-report` nằm trọn trong pha đã gọt và không trùng mốc | `POST .../detect-contacts` + `coaching-report` trên `5aaab11b`, `502c4bf9` |
| Không hồi quy test backend, `/testing` và clip thưa điểm `world` (`1119421f`) | `active_play`, `readiness`, `test_frame_metrics`, `test_readiness`/`test_rally_source_default`/`test_debug_timeline`, `/refined` cho `1119421f` |

- Ngày đọc lại kế hoạch và điều chỉnh trước khi code: 2026-11-25.

## Nhật ký triển khai

- Cập nhật [active_play.py](../../backend/app/rallyanalysis/active_play.py):
  - Thêm hằng `DEAD_PLAY_TAIL_S = 0.35`, `MIN_DEAD_AFTER_START_S = 1.0`, `OUT_EXIT_MARGIN_X_M = 0.45`, `OUT_EXIT_MARGIN_Y_M = 0.2`, `FAULT_PREFER_WINDOW_S = 0.8`.
  - Thêm `_is_in_court_xy`, `_world_xy`, `_ball_px`, `_confirmed_net_crossings`, `find_rally_dead_frame`, `trim_active_play_spans_with_ball_end` và giữ nguyên chữ ký `trim_active_play_spans`.
  - Bổ sung kiểm tra `init_step` ở luật `dead_roll` để đảm bảo chỉ bắt điểm sau khi bóng thực sự giảm tốc thay vì trượt ngược lên phần bay nhanh trước đó; thêm 5 ca kiểm thử mới (#6, #7a, #7b, #8, #9).
- Cập nhật [annotate.py](../../backend/app/api/annotate.py): xuất `ball_end_frame` trong `_tighten_refined_spans`, `_group_windows` và `get_refined`.
- Cập nhật [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js), [overlayDraw.js](../../frontend/src/overlayDraw.js) và [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx), cùng kiểm thử trong [verify-overlay-draw.mjs](../../frontend/verify-overlay-draw.mjs) và [verify-pickleiq-integration.mjs](../../frontend/verify-pickleiq-integration.mjs).

## Bug

- [BUG-0008](../tracking/BUGS.md#bug-0008): Đã sửa và xác minh (`CLOSED`, 2026-11-25).

## Tự review và bằng chứng

- **Backend**:
  - `.\.venv\Scripts\python.exe -m py_compile app/rallyanalysis/active_play.py app/api/annotate.py app/rallyanalysis/readiness.py` -> Exit code `0`.
  - `.\.venv\Scripts\python.exe -m app.rallyanalysis.active_play` -> `active_play self-check OK` (9/9 ca).
  - `.\.venv\Scripts\python.exe -m app.rallyanalysis.readiness` -> `readiness self-check OK`.
  - `.\.venv\Scripts\python.exe -m app.rallyanalysis.tests.test_frame_metrics` -> `28/28 ok`.
  - `test_readiness` (8), `test_rally_source_default` (2), `test_debug_timeline` (5) -> `15/15 ok`.
- **Frontend**:
  - `node verify-pickleiq-integration.mjs` -> `PickleIQ integration fixtures passed`.
  - `node verify-overlay-draw.mjs` -> `Overlay draw fixtures passed`.
  - `npm run build` -> Vite build thành công `dist/` trong `1.06s`.
- **Kiểm tra API thực tế sau khi khởi động lại uvicorn (`http://127.0.0.1:8420`)**:
  - `1119421f4a254172ab7683105b695f4d`: giữ nguyên `[(3838, 3894, 3894), (6473, 6792, 6792)]`.
  - `5aaab11bf2824804b7bd3f3dee0a7776` (`vid pcik2.mp4`): 8 pha gọt gọn kèm `ball_end_frame` chính xác `[245, 1138, 1593, 2519, 3198, 3661, 4282, 5296]`, `detect-contacts` giảm còn `226` cú đánh, `coaching-report` trả 8 tips duy nhất trải đều khắp cả 8 pha `1..8` (`0:05`, `0:28`, `0:53`, `1:14`, `1:42`, `2:00`, `2:22`, `2:38`).
  - `502c4bf90ce74db69859fc87b5814ecc` (`vid pcik2.mp4`): 8 pha có cùng `ball_end_frame` `[245, 1138, 1593, 2519, 3198, 3661, 4282, 5296]`, `detect-contacts` giảm còn `240` cú đánh, `coaching-report` trả 8 tips không trùng qua các pha `[1, 2, 3, 4, 5, 7, 8]`.
- **Đánh giá tiêu chí nghiệm thu**: Đạt 4/4 tiêu chí.

## Kết thúc

- Ngày hoàn thành: 2026-11-25. Trạng thái: `DONE`.
- Liên kết changelog: [X.11](../tracking/CHANGELOG.md#x11).
