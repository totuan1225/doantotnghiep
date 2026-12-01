# Task X.24 — Xuất File JSON Chuẩn Phân Tích Trận Đấu iSports / Tournament Format

> **Trạng thái:** `DONE` (Hoàn thành 2026-11-27)  
> **File mẫu chuẩn tham chiếu:** `C:\Users\Tuan\Downloads\match.json` (7,233 dòng)  
> **Mục tiêu:** Xây dựng tính năng xuất toàn bộ kết quả phân tích trận đấu của PickleIQ ra định dạng JSON chuẩn iSports (bao gồm cả `rawAnalysis`, `players`, `rallies`, `shots`, `ratings`, `forward_pressure`, `finishing_ability`...).  

---

## 1. Phân tích Cấu trúc File Chuẩn (`match.json`)

File chuẩn `C:\Users\Tuan\Downloads\match.json` gồm 2 tầng dữ liệu chính:

### Tầng 1: Thông tin Trận đấu & Kết quả (Match Metadata & Scores)
- `id`: Mã trận đấu (UUID của video).
- `name`: Tên trận đấu (ví dụ: `"Trận 4"`).
- `roundName`: Tên bảng đấu (ví dụ: `"Bảng F"`).
- `venueName`: Tên sân (ví dụ: `"Aura Sports"`).
- `startsAt`: Thời điểm bắt đầu (ISO timestamp).
- `analysisStatus`: Trạng thái xử lý (`"completed"`).
- `rallyCount`: Tổng số pha bóng trong trận (ví dụ: `29`).
- `durationSec`: Tổng thời lượng video tính bằng giây (`448.98s`).
- `thumbnails`: Mảng URL ảnh thumbnail ở các mốc 30s, 60s, 90s.
- `teamAScore`, `teamAWinner`, `teamBScore`, `teamBWinner`: Tỉ số và kết quả thắng/thua.

### Tầng 2: Chi tiết phân tích sâu (`rawAnalysis`)
1. **`players` (`p0` đến `p3` - 4 vận động viên):**
   - `ratings`: Điểm kỹ năng tổng hợp: `defense`, `offense`, `overall`, `court_iq`, `targeting`, `ball_control`, `kitchen_game`.
   - `court_coverage`: 
     - `total_distance_covered`: Quãng đường di chuyển (mét) — lấy từ PickleIQ Match Summary (`distance_m`).
     - `average_x_coverage_percentage`: Độ bao quát chiều ngang sân.
     - `heat_map_coordinates`: Tọa độ bản đồ nhiệt vị trí đứng.
   - `positional_performance`:
     - `forward_pressure`: Chỉ số áp lực lên lưới (lấy từ PickleIQ `forward_pressure_pct / 100`).
     - `finishing_ability`: Tỷ lệ dứt điểm thành công (lấy từ PickleIQ `finishing_ability_pct / 100`).
   - `trends`:
     - `shot_selection`: Tỷ lệ các loại cú đánh: `dink`, `drop`, `drive`, `reset`.
     - `shot_accuracy`: Tỷ lệ bóng `in`, `net`, `out`.
     - `serve_depth` & `serve_speed`: Độ sâu và tốc độ giao bóng.
2. **`rallies` (Danh sách toàn bộ các pha bóng `r0`, `r1`, `r2`...):**
   - `id`: Mã pha bóng (`"r0"`, `"r1"`...).
   - `startMs`, `endMs`: Thời điểm bắt đầu và kết thúc tính bằng mili-giây (`ms`).
   - `rallyIndex`: Số thứ tự pha bóng (0, 1, 2...).
   - `winningTeam`: Đội thắng pha (`0` hoặc `1`).
   - `shots` (Danh sách từng cú đánh trong pha bóng):
     - `id`: Mã cú đánh (`"r0-s0"`, `"r0-s1"`...).
     - `playerId`: Người thực hiện (`"p0"`, `"p1"`, `"p2"`, `"p3"`).
     - `shotIndex`: Cú đánh thứ mấy trong pha.
     - `startMs`, `endMs`: Thời điểm vung vợt và kết thúc cú đánh.
     - `strokeType`: Kỹ thuật đánh (`"forehand"` - thuận tay hoặc `"backhand"` - trái tay).
     - `strokeSide`: Phía đánh bóng (`"left"` hoặc `"right"`).
     - `quality`: Điểm chất lượng cú đánh (`overall`, `execution`).

---

## 2. Nguồn dữ liệu tương ứng trong PickleIQ để trích xuất

| Trường trong `match.json` | Nguồn dữ liệu tương ứng trong PickleIQ |
|---|---|
| `id`, `name`, `durationSec` | Bảng `videos` trong `app.db` (`id`, `filename`, `frame_count / fps`). |
| `rallyCount` | Bảng `rally_labels` hoặc `readiness.get_analyzable_rallies(video_id)`. |
| `teamAScore`, `teamBScore` | `rallyanalysis.match_summary.build_match_summary(video_id)`. |
| `total_distance_covered` | `stats[player]["distance_m"]` trong `match_summary`. |
| `forward_pressure` | `stats[player]["forward_pressure_pct"] / 100.0`. |
| `finishing_ability` | `stats[player]["finishing_ability_pct"] / 100.0`. |
| `rallies` (`startMs`, `endMs`) | `rally_labels` (`start_frame * 1000 / fps`, `end_frame * 1000 / fps`). |
| `shots` trong từng pha | Bảng `contact_events` (`timestamp_s * 1000`, `player_id`, phân loại cú đánh). |
| `strokeType` (forehand/backhand) | Mô hình phân loại cú đánh PicklePal (`pickle-pal` MLP) hoặc mặc định từ hướng vung tay. |

---

## 3. Các bước triển khai cho Codex

### Bước 1: Đọc và tham chiếu file mẫu
Codex cần đọc file `C:\Users\Tuan\Downloads\match.json` để nắm trọn vẹn kiểu dữ liệu và thứ tự các key trong JSON.

### Bước 2: Viết module Backend `backend/app/match_export.py`
Tạo hàm `build_isports_match_json(video_id: str) -> dict`:
- Kết nối SQLite `app.db`.
- Ghép nối dữ liệu từ 4 bảng: `videos`, `rally_labels`, `contact_events`, `overlays` và hàm `build_match_summary`.
- Tạo đầy đủ 2 tầng dữ liệu: Metadata ở tầng ngoài và `rawAnalysis` ở tầng trong.

### Bước 3: Thêm Endpoint tải file vào `backend/app/api/media.py`
```python
@router.get("/videos/{video_id}/export-match")
def export_match_endpoint(video_id: str, request: Request, download: bool = True):
    from ..match_export import build_isports_match_json
    data = build_isports_match_json(video_id)
    headers = {}
    if download:
        headers["Content-Disposition"] = f'attachment; filename="match_{video_id[:8]}.json"'
    return JSONResponse(content=data, headers=headers)
```

### Bước 4: Thêm nút "Xuất JSON" trên giao diện React
- Cập nhật `frontend/src/api.js`: thêm URL tải file.
- Cập nhật `frontend/src/studio/VideoAnalysisWorkspace.jsx`: thêm nút bấm tải file JSON về máy.

### Bug phát sinh sau triển khai

- [BUG-0016](../tracking/BUGS.md#bug-0016): nút xuất JSON tham chiếu biến `video` chưa khai báo, khiến màn hình phân tích sập khi render. Đã sửa sang dùng prop `videoId`; xác minh giao diện đang chờ.

---

## 4. Tiêu chí nghiệm thu (Acceptance Criteria)
1. Gọi API `GET /api/videos/{video_id}/export-match` trả về JSON hợp lệ có đầy đủ cả `rawAnalysis`, `players` (p0-p3) và `rallies` (shots chi tiết).
2. Tải file về và so sánh cấu trúc với `C:\Users\Tuan\Downloads\match.json` đạt độ tương thích 100%.
