# X.19 — Khắc phục bỏ sót Player 4 trong nhận xét coaching do `category_cap` trước vòng chia công bằng

Nguồn yêu cầu: Người dùng gửi ảnh màn hình `Mốc Nhận Xét & Ghi Chú HLV` (clip `vd3 oick.mp4` `44940d65`, `8` mốc AI chỉ hiện `Player 1, Player 2, Player 3`) và hỏi: *"toi thay o day chi nhan xet 3 nguoi con nguoi thu 4 thi khong thay co phai do AI khong nhan dien duoc"*.

## Phân tích

- Kiểm tra thực tế qua `/api/rally-analysis/{video_id}/coaching-debug` và `/match-summary` trên clip `44940d65` cho thấy **AI Tracking (YOLO Pose + CV) đã nhận diện đầy đủ cả 4 người chơi**, riêng **Player 4** được track `2,554` frame (`95.1 m` di chuyển), có `19` khoảnh khắc được phát hiện (`14` vượt ngưỡng, `12` còn lại sau khử trùng đồng đội, nhiều mốc đạt đỉnh `salience = 1.5`).
- Nguyên nhân `Player 4` vắng mặt hoàn toàn (`{'Player 1': 4, 'Player 2': 4, 'Player 3': 3}`, `Player 4 = 0`):
  - Trong `select_tip_candidates()` tại [coaching.py](../../backend/app/rallyanalysis/coaching.py), bộ lọc `category_cap` (`CATEGORY_CAP = 8`) chạy gộp toàn bộ VĐV **trước** vòng chia quota cho từng người (`for pid in players:`).
  - Khi nhóm `transition` có tới `48` mốc đồng hạng `salience = 1.5`, 8 suất đầu tiên bị `Player 1`, `Player 2`, `Player 3` chiếm hết → toàn bộ `12` mốc `transition` của `Player 4` bị cắt bỏ khỏi `worst` trước khi chọn suất công bằng, khiến `Player 4` không lọt vào danh sách gửi cho LLM cả ở `tips` lẫn `general_feedback`.

## Kế hoạch & Triển khai

1. Bổ sung hàm `_cap_categories_fairly(items, category_cap)` trong [coaching.py](../../backend/app/rallyanalysis/coaching.py#L889-L940):
   - Khi một nhóm vượt `category_cap`, ưu tiên đảm bảo ít nhất 1 ứng viên tốt nhất cho mỗi `player_id` có mặt trong nhóm đó ở Vòng 1, sau đó mới điền các suất còn lại theo thứ tự salience cao nhất kết hợp chia lượt vòng tròn (`round-robin`) giữa các VĐV khi cùng mức salience.
2. Bổ sung chỉ dẫn `PLAYER COVERAGE REQUIREMENT` vào `_openai_coaching_system_prompt()` ([coaching.py](../../backend/app/rallyanalysis/coaching.py#L1606-L1614)) để model OpenAI phân bổ nhận xét đủ mọi `player_label` hiện diện trong `shots`.
3. Thêm test hồi quy `test_category_cap_preserves_fair_player_coverage_when_dominant_category_caps` trong [test_coaching.py](../../backend/app/rallyanalysis/tests/test_coaching.py#L1501-L1519).
4. Khởi động lại backend `8420` và gọi tạo lại nhận xét thực tế qua `deepseek-v4.1-flash` (`https://api.pgsgrove.com/v1`) cho clip `44940d65`.

- Ngày đọc lại kế hoạch và điều chỉnh trước khi code: 2026-11-26.

## Bug

- Ghi nhận, sửa và đóng [BUG-0012](../tracking/BUGS.md#bug-0012).

## Tự review và bằng chứng

- `.\.venv\Scripts\python.exe -m compileall -q app`: exit code 0.
- `test_llm_client.py`: **7/7 OK**; `test_match_summary.py`: **8/8 ok**; `test_coaching.py` (toàn bộ `test_*` gồm ca mới `test_category_cap_preserves_fair_player_coverage_when_dominant_category_caps`): **98 passed, 0 failed**.
- Live backend `127.0.0.1:8420` trên clip `44940d65`:
  - `coaching-debug` selected candidates: `{'Player 4': 2, 'Player 1': 3, 'Player 2': 3, 'Player 3': 4}`.
  - `POST /api/rally-analysis/{vid}/coaching-report?strict=true` qua `deepseek-v4.1-flash`: trả về tips cho **cả 4 VĐV** (`{'Player 1': 3, 'Player 2': 1, 'Player 3': 3, 'Player 4': 1}`) và `general_feedback` cho **đủ 4 VĐV** (`['Player 1', 'Player 2', 'Player 3', 'Player 4']`), trong đó có mốc `Player 4 · 230.0s · transition`.

## Kết thúc

- Ngày hoàn thành: 2026-11-26
- Liên kết changelog: [Changelog X.19](../tracking/CHANGELOG.md#x19) · [BUG-0012](../tracking/BUGS.md#bug-0012)
