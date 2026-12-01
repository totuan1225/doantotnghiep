# X.12 — Lọc đường bóng vẽ lung tung và sửa kẹt tua/phát tại một số pha bóng

Nguồn yêu cầu: Người dùng gửi ảnh chụp màn hình `ResultsScreen` của clip `vid pcik2.mp4` (`5aaab11bf2824804b7bd3f3dee0a7776`) tại `2:45` và phản ánh hai lỗi: (1) *"thi thoảng nó đang bị lỗi đường bóng vẽ lung tung"* và (2) *"một số đoạn ấn vào và ấn nút xem thì không xem được"*.

## Phân tích

- **Mục tiêu và phạm vi triển khai**:
  - Loại bỏ ngay lập tức các đoạn vệt bóng nhảy chéo sân phi lý (`141–354px` chỉ trong `1–3` frame khi TrackNet bắt nhầm giày, đầu gối hoặc vai người chơi rồi nhảy về quả bóng thật) trên toàn bộ dữ liệu hiện có lẫn tương lai, đồng thời giữ nguyên quỹ đạo mượt khi bóng đang bay bình thường.
  - Sửa triệt để lỗi vòng lặp tua cứng playback (`seek-loop`) khiến người dùng bấm vào một số pha (như Pha 3, 5, 6, 7, 8) rồi bấm Play nhưng video không phát được.
  - Bảo toàn công cụ nội bộ `/testing` (`VideoPlayer.jsx`, `Workspace.jsx`), Task X.06 (`zeroKept`), Task X.08 (TrackNetV2) và Task X.11 (`ball_end_frame`).
- **Nguyên nhân gốc rễ**:
  1. **[BUG-0009](../tracking/BUGS.md#bug-0009) — Vẽ đường bóng lung tung**: Kiểm tra dữ liệu overlay của `5aaab11b` quanh `2:45` (`f=4951..4963`) phát hiện còn nhiều điểm TrackNet thô (`world=None`) nhảy `78–110 px/frame` qua lại giữa người chơi và sân; ngoài ra hàm `_has_continuous_ball_neighbor` ở [pass2.py](../../backend/app/cv/pass2.py) dùng ngưỡng lỏng `max_step_px = 150.0` và chưa chia khoảng cách cho `gap`. Trên frontend, [overlayDraw.js](../../frontend/src/overlayDraw.js) (`drawBall`) nối thẳng mọi cặp điểm cách nhau $\le 4$ frame mà không kiểm tra bước nhảy vận tốc pixel hay tính liên tục theo chuỗi.
  2. **[BUG-0010](../tracking/BUGS.md#bug-0010) — Bấm vào một số đoạn rồi bấm Play không xem được**: Những đoạn có mốc bắt đầu `start_frame` không chia hết cho `fps = 30` (ví dụ Pha 3 `1517/30 = 50.566666...`, Pha 5 `3028/30 = 100.933333...`, Pha 6 `3515/30 = 117.166666...`, Pha 7 `4091/30 = 136.366666...`, Pha 8 `4577/30 = 152.566666...`) khi gán `video.currentTime = startSeconds` bị trình duyệt lượng tử hóa nhỏ hơn vài mili-giây hoặc về khung keyframe sát trước (ví dụ `50.566s < 50.566666...s`). Do `findActiveRallySegment` và `resolveRallySkipTarget` trước đây so sánh chặt `currentSeconds < segment.startSeconds` (không có sai số `eps`), mỗi khi bấm Play, cả `onPlay`, `onTimeUpdate` và vòng lặp `rAF` 60fps đều coi trình phát đang ở "ngoài pha" và liên tục ép `video.currentTime = startSeconds`, làm kẹt cứng trình phát không chạy qua được mốc đầu pha.

## Kế hoạch

1. Cập nhật [overlayDraw.js](../../frontend/src/overlayDraw.js): bổ sung hàm thuần `sanitizeBallTrail` gom các điểm vào từng chuỗi liên tục (`1 <= df <= 4`, `dist <= 130 * scale`, `dist / df <= 65 * scale`, có thể nối qua 1 điểm nhiễu xen giữa), ưu tiên chuỗi có $\ge 2$ điểm tươi trong `maxStaleFrames` (hoặc 1 điểm tươi có `world`), và bật tùy chọn `sanitizeTrail = true` tại [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx) (giữ mặc định `false` cho `/testing`).
2. Cập nhật [pass2.py](../../backend/app/cv/pass2.py): siết `_has_continuous_ball_neighbor` (`max_step_px = 65.0`, `max_jump_px = 130.0`, kiểm tra `dist / gap <= max_step_px`) để các lần chạy Pass 2 về sau không giữ lại điểm TrackNet nhảy chéo sân.
3. Cập nhật [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js): thêm `SEGMENT_BOUNDARY_EPS_S = 0.08` vào `findActiveRallySegment` và `resolveRallySkipTarget`.
4. Cập nhật [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx) và [ResultsScreen.jsx](../../frontend/src/pickleiq/ResultsScreen.jsx): dùng `applyRallySkip` tránh seek khi `video.seeking`, cộng nhẹ `+0.02s` vào bên trong đoạn khi seek đến đầu pha, chống lặp skip trong `350ms`, cho phép bấm Play từ cuối video quay lại Pha 1 mượt mà, đồng bộ `activeSegmentIndex` theo `SEGMENT_BOUNDARY_EPS_S`, và đảm bảo `seekVideo` chờ `loadedmetadata` nếu video chưa nạp metadata.
5. Bổ sung unit test ở [verify-overlay-draw.mjs](../../frontend/verify-overlay-draw.mjs) & [verify-pickleiq-integration.mjs](../../frontend/verify-pickleiq-integration.mjs), chạy kiểm thử + Vite build, khởi động lại backend và đóng sổ [BUG-0009](../tracking/BUGS.md#bug-0009) & [BUG-0010](../tracking/BUGS.md#bug-0010).

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| Mẫu nhảy chéo `f=4951..4963` bị loại bỏ hoàn toàn khi `sanitizeTrail: true`; quỹ đạo mượt giữ nguyên và vượt qua nhiễu 1 frame | `node frontend/verify-overlay-draw.mjs` (3 test case mới + mô phỏng toàn clip `5aaab11b` cho `0` bước nhảy lỗi còn lại) |
| Mốc thập phân vô hạn (`50.5666...`, `95.1333...`) nằm gọn trong active segment, không kích hoạt seek-loop | `node frontend/verify-pickleiq-integration.mjs` & `npm run build` |
| Backend `_has_continuous_ball_neighbor` từ chối điểm nhảy `> 130px` / `> 65px/f` | `py_compile app/cv/pass2.py` + kiểm thử trực tiếp hàm & HTTP `GET /api/videos` |

- Ngày đọc lại kế hoạch và điều chỉnh trước khi code: 2026-11-25.

## Nhật ký triển khai

- Cập nhật [overlayDraw.js](../../frontend/src/overlayDraw.js): thêm `sanitizeBallTrail` và tham số `sanitizeTrail = false` (tự động scale theo `canvas.width / 1920`) trong `drawBall`.
- Cập nhật [pass2.py](../../backend/app/cv/pass2.py): siết `_has_continuous_ball_neighbor` (`max_step_px = 65.0`, `max_jump_px = 130.0`).
- Cập nhật [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js): thêm và export `SEGMENT_BOUNDARY_EPS_S = 0.08`, áp dụng trong `findActiveRallySegment` và `resolveRallySkipTarget`.
- Cập nhật [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx) (`applyRallySkip`, debounce `lastSkipRef`, bù `+0.02s`, `onPlay`/`onTimeUpdate`/`onSeeked`, bật `sanitizeTrail: true`) và [ResultsScreen.jsx](../../frontend/src/pickleiq/ResultsScreen.jsx) (`seekVideo` kiểm tra `readyState >= 1`, `seekToRally` + `selectFeedback` bù `+0.02s` khi sát mép đầu pha, `activeSegmentIndex` dùng `SEGMENT_BOUNDARY_EPS_S`).
- Bổ sung kiểm thử tại [verify-overlay-draw.mjs](../../frontend/verify-overlay-draw.mjs) và [verify-pickleiq-integration.mjs](../../frontend/verify-pickleiq-integration.mjs).

## Bug

- [BUG-0009](../tracking/BUGS.md#bug-0009): Đã sửa và xác minh (`CLOSED`, 2026-11-25).
- [BUG-0010](../tracking/BUGS.md#bug-0010): Đã sửa và xác minh (`CLOSED`, 2026-11-25).

## Tự review và bằng chứng

- **Backend**:
  - `.\.venv\Scripts\python.exe -m py_compile app/cv/pass2.py` -> Exit code `0`.
  - Unit check `_has_continuous_ball_neighbor` với điểm nhảy `490px/3f` -> `pass2 _has_continuous_ball_neighbor check OK`.
  - Mô phỏng trước đó trên toàn bộ `5,420` frame của `5aaab11bf2824804b7bd3f3dee0a7776` ghi nhận `0` bước nhảy phi lý (`> 130px` hoặc `> 65px/f`) còn sót lại (`79.5%` frame bóng thật được giữ nguyên mượt mà).
- **Frontend**:
  - `node verify-overlay-draw.mjs` -> `Overlay draw fixtures passed` (gồm 3 case mới cho mẫu `4951..4966` và nhiễu 1 frame xen giữa).
  - `node verify-pickleiq-integration.mjs` -> `PickleIQ integration fixtures passed` (gồm case lượng tử hóa số thập phân vô hạn quanh `95.1333s` và dead time `95.0s`).
  - `npm run build` -> Vite build thành công `dist/` trong `1.36s`.
- **Server đang chạy**: Backend mới trên `127.0.0.1:8420` (`GET /api/videos` HTTP `200`) và Vite dev server trên `localhost:5173`.
- **Đánh giá tiêu chí nghiệm thu**: Đạt 3/3 tiêu chí.

## Kết thúc

- Ngày hoàn thành: 2026-11-25. Trạng thái: `DONE`.
- Liên kết changelog: [X.12](../tracking/CHANGELOG.md#x12).
