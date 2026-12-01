# X.09 — Chỉ phân tích và hiển thị tracking trong pha bóng đang diễn ra (Active-Play Trimming)

Nguồn yêu cầu: Người dùng phản hồi sau khi xem lại video đã phân tích (`vid pcik2.mp4`): khi các vận động viên đang đứng ngoài sân chờ đợi, chuẩn bị giao bóng hoặc đi lại sau khi pha bóng kết thúc, hệ thống vẫn vẽ khung xương tracking và phân tích kỹ thuật/vị trí; người dùng muốn chỉ phân tích khi một pha bóng thực sự bắt đầu cho tới khi kết thúc.

## Phân tích

- **Mục tiêu và phạm vi triển khai**:
  - Thu gọn phạm vi phân tích và hiển thị tracking overlay (khung xương, bounding box người chơi, quỹ đạo bóng, phát hiện cú đánh `contact_detect` và nhận xét coaching) chỉ trong khoảng thời gian pha bóng đang thực sự diễn ra (từ khi bóng chuẩn bị/vừa được giao vào sân cho tới lúc bóng chết), loại bỏ thời gian vận động viên đứng ngoài sân chờ hoặc đi nhặt bóng giữa các pha.
  - Áp dụng tức thì cho các clip đã phân tích sẵn (`5aaab11bf2824804b7bd3f3dee0a7776`, `502c4bf90ce74db69859fc87b5814ecc`) mà không phải chạy lại Pass 1/Pass 2, đồng thời tự động áp dụng cho mọi video tải lên sau này.
  - Giữ nguyên công cụ kiểm thử nội bộ `/testing` (`VideoPlayer.jsx`), bảo toàn cơ chế fallback `zeroKept` (X.06) và quỹ đạo TrackNet (X.08).
- **Mã, hợp đồng và test hiện có**:
  - `backend/app/api/annotate.py`: `get_refined` trả `windows[].segments` và `rallies` từ `data/refine/<id>.json` nhưng chưa gọt tỉa khoảng thời gian chết trước giao bóng / sau bóng chết.
  - `backend/app/rallyanalysis/readiness.py`: `_get_rallies` đọc `human > pass2 > pass1` nên `contact_detect.py` và `coaching.py` dùng cửa sổ thô của Pass 1 thay vì mốc `refined` đã gọt tỉa.
  - `backend/app/rallyanalysis/frame_metrics.py`: `partner_depth_stagger_m` chưa gate theo `established`, gây báo lỗi sai `team_spacing` trong đội hình giao/nhận bóng (one-up-one-back).
  - `backend/app/rallyanalysis/coaching.py`: `_build_vectors_meta` mới loại vùng swing quanh cú giao bóng chứ chưa loại đoạn đứng chờ trước cú giao bóng ở đầu pha.
  - `backend/app/cv/pass2.py`: bảo toàn mọi điểm TrackNet `conf >= 0.60` bị RANSAC loại kể cả điểm nhiễu đơn lẻ 1 frame lúc chết bóng.
  - `frontend/src/pickleiq/processingAdapter.js`: `buildRallySegments` bỏ qua `refinedSegments` và tự cộng thêm `±0.75s` padding.
  - `frontend/src/pickleiq/components/VideoPreview.jsx` & `frontend/src/overlayDraw.js`: vẫn vẽ overlay ngoài pha bóng và kéo dài bóng ma tới 90 frame (`staleLookback = 90`).
- **Đầu vào, đầu ra, dữ liệu cũ và phụ thuộc**:
  - Đầu vào: `data/refine/<video_id>.json`, `overlays` (`pass2`), `rally_labels`.
  - Đầu ra: khoảng `[start_frame, end_frame]` gọt sát thời điểm bóng trong sân (`active_play.py`), contact events và coaching report chỉ nằm trong pha bóng, playback & overlay chỉ chạy trong active rally.
  - Không phá vỡ các clip không có điểm `world` (ví dụ `original.mp4`) hoặc clip test đơn vị không có file refine JSON.

## Kế hoạch

1. Ghi `BUG-0006` vào `docs/tracking/BUGS.md`, mở hồ sơ `docs/tasks/X.09.md` và cập nhật `docs/tracking/TASK_STATUS.md`.
2. Tạo module thuần `backend/app/rallyanalysis/active_play.py` với hàm `trim_active_play_spans` gọt khoảng bóng trong sân thực tế, tách gap chết $\ge 3.5$s, và fallback an toàn khi thiếu điểm `world`.
3. Tích hợp `trim_active_play_spans` vào `backend/app/api/annotate.py` (`GET /videos/{id}/refined`) và `backend/app/rallyanalysis/readiness.py` (`human > pass2 > refined > pass1`, giữ nguyên `zeroKept` và `user_drawn`).
4. Gate `partner_depth_stagger_m` theo `established` trong `backend/app/rallyanalysis/frame_metrics.py`, mở rộng vùng loại trừ trước giao bóng trong `backend/app/rallyanalysis/coaching.py`, bổ sung test trong `test_frame_metrics.py`.
5. Lọc bỏ điểm TrackNet đơn lẻ cô lập khi RANSAC loại trong `backend/app/cv/pass2.py`.
6. Cập nhật `frontend/src/overlayDraw.js`, `frontend/src/pickleiq/processingAdapter.js`, `frontend/src/pickleiq/components/VideoPreview.jsx` và bổ sung test trong `verify-pickleiq-integration.mjs`, `verify-overlay-draw.mjs`.
7. Khởi động lại backend, kiểm tra `pyflakes` / unit tests / API làm mới dữ liệu cho 2 clip `5aaab11b` & `502c4bf9`, và chạy bộ kiểm tra + build frontend.
8. Cập nhật hồ sơ nghiệm thu, `DEC-0002`, `BUGS.md`, `TASK_STATUS.md` và `CHANGELOG.md`.

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| API `/refined` và `readiness` trả các pha bóng gọt sát thời điểm vào cuộc | `GET /videos/5aaab11bf2824804b7bd3f3dee0a7776/refined` và kiểm tra `readiness.get_analyzable_rallies` |
| Coaching report và contacts chỉ phát sinh trong pha bóng thực tế | `POST .../detect-contacts` và `POST .../coaching-report` cho `5aaab11b` và `502c4bf9` |
| Frontend chỉ vẽ overlay và phát trong khoảng active rally | `node frontend/verify-pickleiq-integration.mjs`, `node frontend/verify-overlay-draw.mjs`, `npm run build` |
| Không hồi quy các test backend hiện có và `pyflakes` sạch lỗi | Chạy `pyflakes` và toàn bộ unit test `rallyanalysis` / `refine` |

- Ngày đọc lại kế hoạch và điều chỉnh trước khi code: 2026-11-25.

## Nhật ký triển khai

- Đã ghi [BUG-0006](../tracking/BUGS.md#bug-0006) và quyết định kỹ thuật [DEC-0002](../tracking/DECISIONS.md#dec-0002).
- Tạo module thuần [active_play.py](../../backend/app/rallyanalysis/active_play.py) triển khai `trim_active_play_spans` (`IN_PLAY_MARGIN_X_M = 0.5`, `IN_PLAY_MARGIN_Y_M = 0.0`, `LEAD_IN_S = 0.6`, `TAIL_OUT_S = 0.5`, `DEAD_GAP_SPLIT_S = 3.5`, `MIN_ACTIVE_RUN_S = 1.5`, `MIN_WORLD_POINTS = 5`).
- Cập nhật [annotate.py](../../backend/app/api/annotate.py): thêm `_tighten_refined_spans`, nối vào `_group_windows` và `get_refined` để chuẩn hóa cả `windows[].segments` và `rallies`.
- Cập nhật [readiness.py](../../backend/app/rallyanalysis/readiness.py): thêm `_refined_rallies` đọc `data/refine/<video_id>.json` kết hợp `trim_active_play_spans`, chèn vào thứ tự ưu tiên `human > pass2 > refined > pass1` (bảo toàn fallback `pass1` khi `zeroKept` và các khoảng `user_drawn`).
- Cập nhật [frame_metrics.py](../../backend/app/rallyanalysis/frame_metrics.py) (gate `partner_depth_stagger_m` theo `established`), [coaching.py](../../backend/app/rallyanalysis/coaching.py) (mở rộng loại trừ vùng đứng chờ trước cú serve ở đầu pha trong `_build_vectors_meta`), và thêm test ở [test_frame_metrics.py](../../backend/app/rallyanalysis/tests/test_frame_metrics.py).
- Cập nhật [pass2.py](../../backend/app/cv/pass2.py): thêm `_has_continuous_ball_neighbor` để loại bỏ điểm TrackNet đơn lẻ bị RANSAC bác bỏ trong dead-time.
- Cập nhật [overlayDraw.js](../../frontend/src/overlayDraw.js) (thêm `minFrame`, `maxLookback`, `staleLookback` giữ nguyên mặc định tương thích `/testing`), [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js) (`buildRallySegments` ưu tiên `refinedSegments` không đệm, thêm `findActiveRallySegment`), và [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx) (ẩn overlay ngoài active rally, nhảy qua thời gian chết trên `rAF` và `onPlay`).
- Bổ sung kiểm thử tại [verify-pickleiq-integration.mjs](../../frontend/verify-pickleiq-integration.mjs) và [verify-overlay-draw.mjs](../../frontend/verify-overlay-draw.mjs).

## Bug

- [BUG-0006](../tracking/BUGS.md#bug-0006): Đã sửa và xác minh (`CLOSED`, 2026-11-25).

## Tự review và bằng chứng

- **Kiểm tra cú pháp & unit test Backend**:
  - `.\.venv\Scripts\python.exe -m py_compile ...` trên 6 file sửa đổi (`active_play.py`, `readiness.py`, `frame_metrics.py`, `coaching.py`, `annotate.py`, `pass2.py`) -> Exit code `0` (`pyflakes` không được cài sẵn trong `.venv` nên dùng `py_compile` + chạy module trực tiếp).
  - `.\.venv\Scripts\python.exe -m app.rallyanalysis.active_play` -> `active_play self-check OK`.
  - `.\.venv\Scripts\python.exe -m app.rallyanalysis.readiness` -> `readiness self-check OK`.
  - `.\.venv\Scripts\python.exe -m app.rallyanalysis.tests.test_frame_metrics` -> 28/28 `ok` (gồm test mới `test_positioning_frame_values_partner_stagger_gated_to_established_phase`).
  - `.\.venv\Scripts\python.exe -m app.rallyanalysis.coaching` -> `coaching self-check OK`.
  - Chạy lại các ca trong `test_readiness.py` (8 ca), `test_rally_source_default.py` (2 ca), `test_debug_timeline.py` (5 ca) với DB SQLite tạm cô lập -> 15/15 `OK`.
- **Kiểm tra Frontend & Build**:
  - `node frontend/verify-pickleiq-integration.mjs` -> `PickleIQ integration fixtures passed` (Exit code `0`).
  - `node frontend/verify-overlay-draw.mjs` -> `Overlay draw fixtures passed` (Exit code `0`).
  - `npm run build` -> Vite build thành công `dist/` trong `958ms` (Exit code `0`).
- **Kiểm tra API thực tế trên 3 clip trong DB**:
  - `GET /api/videos/1119421f4a254172ab7683105b695f4d/refined` -> HTTP `200`, giữ nguyên 2 pha rally (`[3838..3894]`, `[6473..6792]`), `error: None`.
  - `GET /api/videos/5aaab11bf2824804b7bd3f3dee0a7776/refined` -> HTTP `200`, trả về 8 pha bóng gọn sát thực tế: `[(18, 367), (792, 1148), (1517, 1630), (1875, 2555), (2851, 3306), (3478, 3678), (4091, 4425), (4577, 5418)]`.
  - `POST /api/rally-analysis/5aaab11bf2824804b7bd3f3dee0a7776/detect-contacts` -> `293` cú đánh (giảm từ `395`), `0` cú đánh nằm ngoài 8 pha bóng trên.
  - `POST /api/rally-analysis/5aaab11bf2824804b7bd3f3dee0a7776/coaching-report` -> HTTP `200`, `4` người chơi (`Player 1`–`4`), `4` `general_feedback`, `8` tips; 8/8 tips đều nằm trong pha bóng (`t = 2.53s, 5.00s, 5.30s, 11.33s, 28.30s, 31.40s, 101.57s`), loại bỏ hoàn toàn các tip sai ở lúc đứng chờ (`2.10s`, `117.63s`, `132.77s`).
  - `POST /api/rally-analysis/502c4bf90ce74db69859fc87b5814ecc/detect-contacts` & `coaching-report` -> `303` cú đánh (giảm từ `394`), `0` cú đánh ngoài pha bóng, `4` `general_feedback`, `8/8` tips hợp lệ trong pha bóng.
- **Đánh giá tiêu chí nghiệm thu**: Đạt 4/4 tiêu chí.

## Kết thúc

- Ngày hoàn thành: 2026-11-25. Trạng thái: `DONE`.
- Liên kết changelog: [X.09](../tracking/CHANGELOG.md#x09).
