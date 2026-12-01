# X.13 — Bảng Kết Quả Trận Đấu (Match Results Card) & Bỏ Phân Tích Player Bên Trái

Nguồn yêu cầu: Người dùng gửi ảnh mẫu giao diện `KẾT QUẢ TRẬN ĐẤU` (`media_1795596758340_7ed50c0e.png`) cùng ảnh vùng `PLAYER 4 / PLAYER 1 Key Takeaways` bên trái màn hình `Results` (`media_1795596799440_cbd6960b.png`) và yêu cầu: *"hãy thiêt kế cho tôi bảng kết quả trận đấu và bỏ phân tích player này đi"*.

## Phân tích

- **Mục tiêu và phạm vi triển khai**:
  - Loại bỏ khối phân tích từng người chơi (`GeneralFeedback`: `PLAYER X Key Takeaways`) khỏi cột trái màn hình [ResultsScreen.jsx](../../frontend/src/pickleiq/ResultsScreen.jsx).
  - Thiết kế và triển khai thành phần mới [MatchResultsCard.jsx](../../frontend/src/pickleiq/components/MatchResultsCard.jsx) theo đúng bố cục bảng `KẾT QUẢ TRẬN ĐẤU` trong ảnh mẫu (header `KẾT QUẢ TRẬN ĐẤU` + badge `ĐÃ PHÂN TÍCH`, 2 hàng tỉ số `Đội A` nhấn cam / `Đội B` nhấn xanh lá, lưới 2×2 `Tổng pha bóng` / `Tổng cú đánh` / `TB cú / pha` / `Pha dài nhất`, và 4 dòng chi tiết `Thời lượng thi đấu` / `Quãng đường VĐV chính` / `Forward Pressure` / `Finishing Ability`), đồng bộ hệ màu tối phân tích của PickleIQ (`docs/FRONTEND_GUIDELINES.md`).
  - Tính toán toàn bộ số liệu từ dữ liệu Pass 2 thật (`readiness.get_analyzable_rallies`, `overlays` `world` + `evt` + `cxy`, `contact_events`, `videos`) trên backend, chạy được ngay trên cả các clip đã phân tích từ trước trong `Past Clips` mà không cần chạy lại CV nặng hay gọi LLM, đồng thời hiển thị `—` trung thực khi clip thiếu dữ liệu bóng/homography (như `1119421f`).
  - Bảo toàn nguyên vẹn cột phải (`VideoPreview`, `RallyTimeline` + chip `Pha #`, `TimestampFeedback`) và công cụ nội bộ `/testing` (`App.jsx`, `Workspace.jsx`, `VideoPlayer.jsx`).

## Kế hoạch

1. Backend: tạo module thuần [match_summary.py](../../backend/app/rallyanalysis/match_summary.py) (`_debounced_crossings`, `_count_rally_shots`, `infer_rally_outcome`, `_player_motion_metrics`, `compute_match_summary`, `get_match_summary`) kèm `__main__` self-check; bổ sung endpoint `GET /api/rally-analysis/{video_id}/match-summary` trong [rally_analysis.py](../../backend/app/api/rally_analysis.py).
2. Frontend API & adapter: bổ sung `api.getMatchSummary` trong [api.js](../../frontend/src/api.js), `formatMatchDurationVi` và `normalizeMatchSummary` trong [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js).
3. UI & styling: tạo [MatchResultsCard.jsx](../../frontend/src/pickleiq/components/MatchResultsCard.jsx), cập nhật [ResultsScreen.jsx](../../frontend/src/pickleiq/ResultsScreen.jsx) (thay `<GeneralFeedback />` bằng `<MatchResultsCard />`, tải `/match-summary` theo `videoId` ở cả luồng live và `Past Clips`, giữ nguyên `GeneralFeedback.jsx` để không phá vỡ file hiện hữu) và bổ sung CSS tại [pickleiq.css](../../frontend/src/pickleiq/pickleiq.css).
4. Kiểm thử & hồ sơ: bổ sung test tại [verify-pickleiq-integration.mjs](../../frontend/verify-pickleiq-integration.mjs), khởi động lại backend daemon, kiểm tra API thực tế trên `5aaab11b`, `502c4bf9`, `1119421f`, chạy hồi quy backend (`48` ca) & build frontend, cập nhật sổ theo dõi.

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| Cột trái `ResultsScreen` bỏ `GeneralFeedback` và hiển thị bảng `KẾT QUẢ TRẬN ĐẤU` theo đúng cấu trúc yêu cầu trên theme tối PickleIQ | Kiểm tra mã nguồn [ResultsScreen.jsx](../../frontend/src/pickleiq/ResultsScreen.jsx), [MatchResultsCard.jsx](../../frontend/src/pickleiq/components/MatchResultsCard.jsx), [pickleiq.css](../../frontend/src/pickleiq/pickleiq.css) & `npm run build` |
| API `GET /api/rally-analysis/{video_id}/match-summary` trả số liệu thật cho `5aaab11b` / `502c4bf9` và thoái lui trung thực (`score=null`) cho clip thiếu `world` (`1119421f`) | Gọi HTTP thực tế qua `127.0.0.1:8420` và proxy Vite `localhost:5173` |
| Toàn bộ unit test mới + hồi quy backend & frontend đều đạt, không ảnh hưởng `/testing` và `report-stats` | Chạy `match_summary`, `report_stats`, 48 test `rallyanalysis`, `verify-pickleiq-integration.mjs`, `verify-overlay-draw.mjs`, `npm run build` |

- Ngày đọc lại kế hoạch và điều chỉnh trước khi code: 2026-11-25.

## Nhật ký triển khai

- Tạo [match_summary.py](../../backend/app/rallyanalysis/match_summary.py) tính:
  - Điểm hai đội (`Đội A` sân `far`, `Đội B` sân `near`) theo từng pha thắng dựa trên `find_rally_dead_frame`, sự kiện `evt` (`bounce` in/out, double bounce) và quỹ đạo `world` cuối pha.
  - Số pha bóng (`total_rallies`), tổng cú đánh (`total_shots` ưu tiên `_confirmed_net_crossings` đã chống rung `0.35s` + cú hit cuối, fallback gom cụm `contact_events` khi thiếu track bóng), trung bình cú/pha, pha dài nhất, thời lượng trận đấu, quãng đường di chuyển VĐV chính từ `cxy` (lấy mẫu mỗi `0.2s` để khử nhiễu pose), `Forward Pressure (%)` và `Finishing Ability (%)`.
- Mở endpoint `GET /api/rally-analysis/{video_id}/match-summary` tại [rally_analysis.py](../../backend/app/api/rally_analysis.py).
- Bổ sung `getMatchSummary` tại [api.js](../../frontend/src/api.js), `formatMatchDurationVi` và `normalizeMatchSummary` tại [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js).
- Tạo [MatchResultsCard.jsx](../../frontend/src/pickleiq/components/MatchResultsCard.jsx), thay thế `<GeneralFeedback />` trong [ResultsScreen.jsx](../../frontend/src/pickleiq/ResultsScreen.jsx) và định dạng giao diện tối tại [pickleiq.css](../../frontend/src/pickleiq/pickleiq.css).
- Bổ sung unit test cho `formatMatchDurationVi` và `normalizeMatchSummary` trong [verify-pickleiq-integration.mjs](../../frontend/verify-pickleiq-integration.mjs).

## Tự review và bằng chứng

- **Backend**:
  - `.\.venv\Scripts\python.exe -m py_compile app\rallyanalysis\match_summary.py app\api\rally_analysis.py` -> Exit code `0`.
  - `.\.venv\Scripts\python.exe -m app.rallyanalysis.match_summary` -> `match_summary self-check OK`.
  - `.\.venv\Scripts\python.exe -m app.rallyanalysis.report_stats` -> `report_stats self-check OK`.
  - Chạy `48` hàm test hồi quy trên `test_report_stats`, `test_readiness`, `test_rally_source_default`, `test_frame_metrics` với fixture cô lập `autouse` -> `All regression test functions passed: 48`.
- **API thực tế (`127.0.0.1:8420` & proxy `localhost:5173`)**:
  - `GET /api/videos` -> HTTP `200`, `count=8`.
  - `5aaab11b` (`vid pcik2.mp4`, `doubles`): `Đội A (P3, P4): 5` – `Đội B (P1, P2): 3`, `8` pha bóng, `42` cú đánh, `5.2` cú/pha, pha dài nhất `14 cú`, `180.7s` (`3 phút 01 giây`), VĐV chính `P3` `70.3 m`, `Forward Pressure: 64%`, `Finishing Ability: 68%`.
  - `502c4bf9`: `Đội A: 5` – `Đội B: 3`, `8` pha, `44` cú, `5.5` cú/pha, `14 cú`, `P3` `72.3 m`, `63%`, `68%`.
  - `1119421f` (`original.mp4`, `singles`, thiếu `world`): `Đội A: null` – `Đội B: null`, `2` pha, `8` cú, `4.0` cú/pha, `7 cú`, `428.9s` (`7 phút 09 giây`), `P1` `12.7 m`, `Forward Pressure: 45%`, `Finishing Ability: null` (thoái lui trung thực, không bịa số).
  - `GET /api/rally-analysis/5aaab11b.../report-stats` -> HTTP `200`, `rallies=8`.
- **Frontend**:
  - `node verify-pickleiq-integration.mjs` -> `PickleIQ integration fixtures passed`.
  - `node verify-overlay-draw.mjs` -> `Overlay draw fixtures passed`.
  - `npm run build` -> Vite build thành công `dist/` trong `949ms`.
- **Đánh giá tiêu chí nghiệm thu**: Đạt 3/3 tiêu chí.

## Kết thúc

- Ngày hoàn thành: 2026-11-25. Trạng thái: `DONE`.
- Liên kết changelog: [X.13](../tracking/CHANGELOG.md#x13) · [DEC-0003](../tracking/DECISIONS.md#dec-0003).
