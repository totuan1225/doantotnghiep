# X.71 — Audit độ tin cậy các chỉ số kết quả trận videopick8

Trạng thái: `DONE` (audit chỉ đọc), 2026-12-10. Yêu cầu người dùng: các thông số trong ảnh có chuẩn không. Chưa sửa thuật toán, giao diện hoặc dữ liệu; các bug ghi nhận chờ task triển khai riêng.

## Phân tích và kế hoạch audit

- Đối chiếu ảnh với live summary, trace frontend adapter/gauge và backend match_summary:24pha,131cú/5,5TB,190m/P4,14cú,53%/59%/56,12–12/50–50.
- Đếm lại từng rally, nguồn count crossing/contact, lý do suy winner, frame cut và coverage; phân biệt công thức tính đúng với độ đúng so video gốc. Kiểm tác động calibration đã ghi BUG-0089 và matching terminal X.70.
- Lưu evidence ignored `data/debug/x71/`, xác minh fingerprint trước/sau. Không cần migration/rollback vì không sửa data/runtime; giữ working tree và8clip khác.
- Báo người dùng chỉ số nào xác minh được, chỉ số ước tính/chưa có ground truth; ghi bug phát hiện và hướng giải quyết, không triển khai sửa khi câu hỏi chỉ yêu cầu đánh giá. Repo tích hợp không cần nhập mã/model bên ngoài.

## Tiêu chí

1. Trace từng con số đến công thức/dữ liệu thực.
2. Nêu rõ12–12 có phải điểm trận thật và56/100 có phải thang chuẩn.
3. Không khẳng định shot/distance chính xác khi chưa đếm tay/hiệu chỉnh độc lập.
4. Không đổi live DB/refine/runtime trong audit.

## Kết quả đối chiếu

Đọc AGENTS, boundary/spec và hướng dẫn frontend đã có từ X.70; trace `match_summary.py`, `active_play.py`, `shot_context.py`, `processingAdapter.js`, `studioStats.js`, KPI trong `VideoAnalysisWorkspace.jsx`. Không cần tham chiếu repo/model ngoài cho phép tính hiện tại.

| Thông số ảnh | Dữ liệu/công thức | Mức xác nhận |
| --- | --- | --- |
|7phút48giây|14049frame/30fps=468,3s|Khớp metadata video; đây là toàn thời lượng, không phải thời gian bóng sống|
|24pha|24analyzable refined ranges|Khớp tập đang giữ sau X.70, chưa là ground truth số lượt của toàn video|
|131cú|124crossing debounce+7post-crossing evt hit|Ước tính, không phải đếm xác nhận từng va chạm vợt; include predicted/interp|
|5,5cú/pha|round(131/24,1)|Số học đúng với131, không xác nhận131đúng|
|14cú pha dài nhất|max(shots_per_rally), pha3và16mới|Dài theo số cú ước tính, không theo thời gian; chưa đếm tay|
|190m/P4|189,6m, max(P1=120,P2=174,4,P3=163,3,P4=189,6)|Ước tính từ cxy trong đoạn summary tự cắt; calibration BUG-0089 lệch, không có sai số được đo. P4 được chọn tự động do max distance|
|ForwardPressure53%|Tỷ lệ mẫu chuyển động stride0,2s của cả4người: cách bếp≤1,2m hoặc tiến lên≥0,35m/s|Proxy nội bộ cả trận, không phải riêng P4 hay pha14cú; chưa có validation kỹ năng|
|Finishing59%|Trung bình tỷ lệ reason chứa winner và tỷ lệ winner gần bếp2s cuối|Proxy từ inferred outcomes, không phải verified winner/finishing ability|
|56/100|round((53+59)/2)|Số học đúng; chưa có thang đánh giá kỹ năng được hiệu chuẩn|
|12–12,50/50|Đếm inferred rally wins theo roster ban đầu và đổi sân|Không đọc/nhập official scoreboard; chưa kiểm chứng winner từng pha. Không gọi là điểm trận thật|

## Evidence và giới hạn

- `data/debug/x71/audit.py` chỉ đọc live DB/refine và lưu audit.json ignored. Gọi live summary khớp tất cả screenshot, kể cảplayer rosters/swap. Đếm lại per-rally shots tổng131.
-24outcomes đều được assigned:11`in_court_dead_winner`,8`opponent_exit_out`,5`opponent_out`; không có terminal/no-data confidence riêng trước khi coi determined24. Fallback world có thể force winner khi bóng đang trong sân mà chưa xác nhận hết điểm. Summary còn tự cắt khác `/refined`: image terminals2276/13400 không được đọc, cut2286/13411.
- Full crossing124 so raw-observed-only116;13/24pha thay đổi crossing khi bỏ predicted/interp. Không coi116là đáp án đúng vì thiếu detection và logic debounce có thể thay đổi; đây là sensitivity/provenance audit.646stored wrist candidates không phải số cú thực.
- SHA refine giữ nguyên `2aee73d0f88ab708a02439caa90436a86dcc86eb8c9d412cd7d545808c6c6885`, target fingerprint trước/sau bằng manifest X.70 (`bfd99bd0…`). Không gọi regenerate, inference, LLM, sửa DB/video/refine hoặc chạy test có thể làm thay đổi runtime. Các đọc code và phép tính trực tiếp đủ để xác nhận nguồn số; không chạy full suite không liên quan cho audit này.
- BUG-0091/0092/0093 mới OPEN; liên kết calibration BUG-0089 đã có. Hướng giải quyết ghi từng bug, không sửa ứng dụng vì lượt này chỉ yêu cầu đánh giá. Audit đã trả lời đủ4tiêu chí, không có cam kết shot/distance/outcome chính xác hoặc sai số phần trăm khi chưa có ground truth độc lập.
