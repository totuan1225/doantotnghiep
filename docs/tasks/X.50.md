# X.50 — Bổ sung tác dụng và đích dữ liệu của từng chức năng

Trạng thái: `DONE`, 2026-12-04.

Người dùng yêu cầu đưa phần giải thích vừa trao đổi vào file workspace docs/LUONG_HOAT_DONG_VA_DU_LIEU_PHAN_TICH_PICKLEIQ.md. Giữ nội dung/schema đã rà soát X.49, bổ sung bảng chức năng → tác dụng → đầu ra → bước nhận, sơ đồ nhánh Pass2 và nguồn dữ liệu các vùng UI.

## Kế hoạch

1. Đọc lại bố cục/mục lục và thêm mục1.10 về chức năng/đường đi dữ liệu.
2. Bổ sung12chức năng, giải thích calibration là đầu vào được dùng trong xử lý, không phải bước luôn chạy sau tracking; sơ đồ Mermaid và ví dụ điểm chân→cxy→heatmap/quãng đường. Không gọi mọi bước là model hoặc mỗi bước tạo video mới.
3. Kiểm tra JSON/link/anchor/fence và diff file so với backup ignored, không chạy build/runtime cho docs-only.

Nghiệm thu: nội dung dễ hiểu, đúng luồng X.49, không mất nội dung cũ, sửa đúng file người dùng yêu cầu. File ngoài Gitroot, tracking trong repo PickleIQ. Không API/data/model/migration.

## Nhật ký

- 2026-12-04: Đọc lại kế hoạch trước sửa, chuyển IN_PROGRESS. Backup tài liệu hiện tại data/debug/x50/before.md, không đụng runtime hoặc nội dung schema đã sửa.

- 2026-12-04: ANALYZING → PLAN_READY sau đọc lại tài liệu đích và phần giải thích đã đối chiếu mã trong X.49. Chưa phát hiện bug mới.

- Bổ sung mục1.10 và link mục lục: bảng12chức năng với tác dụng/đầu ra/nơi nhận; sơ đồ nhánh người/bóng/calibration/overlay/hậu xử lý và stats/coaching; ví dụ chân→cxy→heatmap/quãng đường; bảng nguồn dữ liệu8vùng giao diện. Ghi rõ đây không phải12model/màn hình hoặc mọi bước tạo video mới, sơ đồ không khẳng định chạy đồng thời phần cứng.
- IN_PROGRESS → IN_REVIEW: đọc diff, đối chiếu luồng X.49. JSON/link/anchor/fence/whitespace PASS; kiểm tra toàn bộ phần từ mục2 trở đi giữ nguyên so với snapshot. Backup/diff ignored data/debug/x50/before.md/document.diff; không thay runtime.
- IN_REVIEW → DONE sau review, không có bug mới. Không chạy build/CV/browser cho docs-only, không commit/push. File được sửa đúng workspace docs ngoài Gitroot; tracking trong PickleIQ.
