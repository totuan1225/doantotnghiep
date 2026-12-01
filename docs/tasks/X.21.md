# X.21 — Sửa lỗi không phát được video nặng non-faststart (`original1.mp4`) và tối ưu streaming / hydration

Nguồn yêu cầu: Người dùng gửi ảnh màn hình trình phát `original1.mp4` (`0409fe48648542ffb6b98e0b11cfd34f`) ở trạng thái kẹt đứng tại `FRAME: 28 / 18583` (`00:00.92`, nút Tạm dừng sáng, màn hình đen, không hiện overlay `P1–P4`) và hỏi: *"sao video không chạy"*.

## Phân tích

- Kiểm tra file nguồn `original1.mp4` (`786,173,347` bytes, `1920x1080`, `30 fps`, `18,583` frame, H.264 High@L4.0 + AAC) và so sánh với các clip phát tốt (`vd3 oick.mp4`, `vid pcik2.mp4`, `pickvid1.mp4`, `vd1.mp4`):
  1. Toàn bộ clip phát tốt đều có atom `moov` ở đầu file (`offset 28`, `faststart`), trong khi `original1.mp4` (`moov @ 785,850,533`) và 3 clip `original.mp4` đã lưu (`moov @ 545,006,788`) đều đặt `moov` ở cuối file sau toàn bộ `mdat`.
  2. `media.py` (`stream_video`) thiếu handler `HEAD`, xử lý sai suffix-range `bytes=-N` và không trả `416 Range Not Satisfiable`, đồng thời dùng sync generator `_CHUNK = 1 MB` qua threadpool mà không kiểm tra `request.is_disconnected()`. Khi trình duyệt probe `Range: bytes=0-`, hủy kết nối để nhảy xuống `785.85 MB` lấy `moov` rồi nhảy lại `0.92s`, server hứng dồn nhiều luồng `206 Partial Content` bị hủy (`net::ERR_ABORTED` trong trace Chrome và 9–13 request `206` liên tiếp trong log backend).
  3. Song song đó, `readiness.py`, `report_stats.py`, `match_summary.py` và `annotate.py` gọi `overlays.read_range` lặp lại hàng chục lần trên mỗi lần mở clip (`original1.mp4` có 31 pha -> ~200 lần mở SQLite/parse JSON chunk 900 frame), khiến `/report-stats` (`10.86s`), `/match-summary` (`5.16s`) và `/refined` (`14.11s` khi chạy đồng thời) làm nghẽn CPU/threadpool Python ~28s trong lúc trình duyệt cần đọc Range cho video, còn `StudioApp.jsx` đợi cả `getReportStats` trong `Promise.all` mới hiển thị `31 pha bóng`.
  4. `VideoPreview.jsx` chưa bắt `onError` / `onPlaying` / `onWaiting` / `onStalled`: nếu `<video>` lỗi hoặc đứt luồng sau seek `0.92s`, UI giữ nguyên biểu tượng đang phát và khung đen mà không báo lỗi hay cho phép thử tải lại.

## Kế hoạch & Triển khai

1. **Faststart MP4 không phụ thuộc ngoài ([mp4_faststart.py](../../backend/app/cv/mp4_faststart.py) & [media.py](../../backend/app/api/media.py))**:
   - Xây dựng `needs_faststart()` và `ensure_faststart()` đọc box ISO-BMFF, dời atom `moov` lên trước `mdat` đầu tiên và cập nhật toàn bộ `stco` / `co64` chunk offset bằng ghi file tạm + `os.replace` nguyên tử (không mã hóa lại, không thay đổi frame/PTS, file đã faststart chỉ đọc header < 0.1ms).
   - Gắn `ensure_faststart()` vào luồng upload (`POST /api/videos`) trước `probe()` / `start_processing()` và chuyển đổi an toàn 4 file MP4 nhàn rỗi đang có `moov` ở cuối (`0409fe48`, `1119421f`, `3c717a3f`, `8608e934`).
2. **Chuẩn hóa `GET/HEAD /api/videos/{video_id}/stream` ([media.py](../../backend/app/api/media.py))**:
   - Hỗ trợ `@router.head` và `_parse_byte_range` chuẩn RFC 9110 (gồm suffix range `bytes=-N`, trả `416` + `Content-Range: bytes */{size}` khi range không hợp lệ), `mimetypes` theo đuôi file, `Cache-Control: no-transform`, và `StreamingResponse` bất đồng bộ `_CHUNK = 256 KB` kiểm tra `await request.is_disconnected()` để nhả file/thread ngay khi trình duyệt hủy probe.
3. **Cache chunk overlay & tách tải thống kê nặng ([overlays.py](../../backend/app/cv/overlays.py), [readiness.py](../../backend/app/rallyanalysis/readiness.py), [report_stats.py](../../backend/app/rallyanalysis/report_stats.py), [match_summary.py](../../backend/app/rallyanalysis/match_summary.py), [annotate.py](../../backend/app/api/annotate.py), [StudioApp.jsx](../../frontend/src/studio/StudioApp.jsx))**:
   - Thêm `OverlayReader` đọc và `json.loads` mỗi chunk 900 frame tối đa 1 lần rồi cắt `[start_frame, end_frame]` qua `bisect`; truyền chung cho `_refined_rallies`, `get_analyzable_rallies`, `get_report_stats`, `get_match_summary` và `_tighten_refined_spans`. (`get_report_stats` trên `0409fe48` giảm từ `10.856s` xuống `2.125s`).
   - Trong `StudioApp.jsx` (`hydrateReadyClip`), tách `api.getReportStats(videoId)` chạy nền (có guard chống ghi đè khi đổi clip) để video, 31 pha và nhận xét mở lên không bị kẹt chờ thống kê khung hình.
4. **Xử lý lỗi & trạng thái đệm trên trình phát ([VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx), [pickleiq.css](../../frontend/src/pickleiq/pickleiq.css))**:
   - Bổ sung `onError`, `onPlaying`, `onCanPlay`, `onWaiting`, `onStalled` và nút **Thử tải lại video** khi luồng/codec lỗi thay vì kẹt màn hình đen với biểu tượng Pause.

## Tự review và bằng chứng

- Backend unit & self-checks:
  - `.\.venv\Scripts\python.exe -m compileall -q app`: Pass (exit 0).
  - [test_mp4_faststart.py](../../backend/app/cv/tests/test_mp4_faststart.py): **6/6 PASS** (`stco`, `co64`, skip non-MP4, `_parse_byte_range`, `HEAD 200` / `206` / `416` qua `TestClient`, `OverlayReader` khớp `read_range`).
  - `readiness`, `report_stats`, `match_summary` self-check: đều Pass; [test_match_summary.py](../../backend/app/rallyanalysis/tests/test_match_summary.py): **8/8 ok**; [test_llm_client.py](../../backend/app/rallyanalysis/tests/test_llm_client.py): **7/7 OK**.
  - Kiểm tra thực tế `ensure_faststart` trên bản copy 786 MB của `original1.mp4`: `VideoMeta(fps=30.0, width=1920, height=1080, frame_count=18583)`, `cv2.VideoCapture` đọc thông suốt frame `0`, `28`, `18582` giống nguyên bản. Chạy chuyển đổi an toàn cho 4 clip nhàn rỗi (`0409fe48`, `1119421f`, `3c717a3f`, `8608e934`).
- Frontend checks & build: `verify-overlay-draw.mjs` & `verify-pickleiq-integration.mjs` Pass; `npm run build` (`60 modules`, `1.21s`) Pass.
- Kiểm tra live qua Chrome headless (`http://localhost:5173/` + FastAPI daemon `8420`):
  - `HEAD /api/videos/0409fe48648542ffb6b98e0b11cfd34f/stream` trả `200 OK` (`Accept-Ranges: bytes`, `Cache-Control: no-transform`, `Content-Length: 786173347`).
  - Video `original1.mp4` tải xong `31 pha`, tự phát `ĐANG XEM PHA 1` từ frame `98 -> 173` (`3.635s -> 5.883s`), `readyState=4`, `1920x1080`, độ sáng khung `avgLuma=120.77`, overlay tracking vẽ đầy đủ (`cvNonZero=38022`), không còn vòng lặp `206` bất thường.

## Kết thúc

- Bug liên quan: [BUG-0013](../tracking/BUGS.md#bug-0013)
- Ngày hoàn thành: 2026-11-26
- Liên kết changelog: [Changelog X.21](../tracking/CHANGELOG.md#x21)
