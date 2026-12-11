# X.49 — Cập nhật tài liệu luồng hoạt động và hợp đồng dữ liệu

Trạng thái: `DONE`, 2026-12-04.

Người dùng yêu cầu sửa trực tiếp D:/pick1/docs/LUONG_HOAT_DONG_VA_DU_LIEU_PHAN_TICH_PICKLEIQ.md theo giải thích đã đối chiếu. File ở workspace docs, ngoài Git root PickleIQ; vẫn theo tracking repo chính. Không đổi runtime.

## Kế hoạch

1. Cập nhật4bước UI và diễn giải8công đoạn backend/frontend: upload/jobs, coarse gate, chuyển selections tự động, auto identity, Pass2, refine/cutoffs, readiness/contacts/metrics/coaching, playback/heatmap.
2. Sửa ví dụ endpoint/field sai: readiness không trả rallies, overlays entries/f/id/box/cxy, contact-events events, summary team_a/team_b, coaching GET/cache và POST; thêm heatmap. Đánh dấu JSON chỉ minh họa/lược trường.
3. Bỏ các cam kết tốc độ/độ chính xác/tỉ lệ cắt không có benchmark, mô tả contact pose-only và ngưỡng chỉ số từ code; phân biệt near/far với đội, tracking với phép đo, số pha thắng suy luận với điểm chính thức. Giữ tài liệu dễ thuyết trình, bổ sung nguồn mã và kiểm tra link/JSON/diff.

Nghiệm thu: file đích phản ánh code, luồng rõ, JSON minh họa đúng tên trường/endpoint; không để các khẳng định tuyệt đối cũ trái cơ chế. Backup local ignored để so sánh vì file ngoài repo. Không build/CV/test runtime cho thay đổi tài liệu. BUG-0060 ghi trước sửa.

## Nhật ký

- 2026-12-04: Đọc lại kế hoạch trước sửa, chuyển IN_PROGRESS. File gốc đã backup data/debug/x49/before.md vì nằm ngoài Git root; chỉ thay tài liệu, không đổi runtime/API.

- 2026-12-04: ANALYZING → PLAN_READY sau đọc toàn bộ file đích và code pipeline/media/PipelineWorkflow/processingAdapter, readiness/annotate/analyze/rally_analysis/contracts/match_summary/pass1 và heatmap.

- Đã cập nhật file workspace docs thành352dòng:4bước UI và các công đoạn upload/jobs, coarse gate/chuyển selections, autoidentity, Pass2, refine/cutoffs, readiness/contacts, stats/LLM/heatmap và playback. Sửa primary net-crossing/fallback motion của Pass1, contact pose-only, GET báo cáo không tựgọiLLM và Studio điều phối POST.
- Thay các ví dụ API/schema không khớp: refined riêngreadiness, entries/f/id/box/cxy và ballarray, contact-events events, summary team_a/team_b và scalar metrics; coaching dùng bảng trường thật. Bổ sung FPS/frame/giây, includes-end convention, trackingID/slot/team, nguồnquan sát/ước lượng, coverage và heatmap. Bỏ khẳng định FPS/tỉ lệ cắt/độ chính xác hoặc luật không có benchmark; viết lại đoạn thuyết trình1phút.
- IN_PROGRESS → IN_REVIEW: đọc lại nội dung so với router/contracts/serializer, ví dụ đều ghi số giả định/lược trường. Kiểm tra5khốiJSON parsePASS,24liên kết (gồm5anchor) hợp lệ,5anchor mục lục tồn tại; không có replacementcharacter/trailingwhitespace, codefence cân bằng. Diff file ngoài repo lưu ignored data/debug/x49/document.diff, bảntrước before.md.
- IN_REVIEW → DONE, BUG-0060 VERIFIED → CLOSED. Chỉ docs/tracking, không đổi runtime/API; không chạy build/CV/browser vì không có mã thay đổi. Không commit/push; file workspace ngoài Gitroot đã sửa đúng vị trí người dùng yêu cầu.
