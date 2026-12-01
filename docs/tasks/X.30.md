# X.30 — Rà soát hiện trạng và lập lại kế hoạch tích hợp đầy đủ 5 repo

Nguồn yêu cầu: người dùng yêu cầu đọc tài liệu/mã hiện có, lập lại kế hoạch chi tiết và xác định đã làm đến đâu. Task chỉ cập nhật tài liệu; không triển khai module, sửa mã nguồn hay thay dữ liệu.

## Phân tích

- Đọc AGENTS workspace/PickleIQ, các file đang mở (BUGS, AuthScreen, X.29, 0.3, TASK_STATUS), WBS, kế hoạch/công nghệ tích hợp và nguồn liên quan trong 5 repo.
- Đối chiếu trạng thái hồ sơ với code đã nối vào entrypoint thực tế. Mã có trong repo tham chiếu không được tính đã tích hợp vào PickleIQ.
- Phân biệt bằng chứng lịch sử với kiểm tra đọc hiện tại; không chạy build/test/CV trong task lập kế hoạch này.
- Giữ các ID tích hợp đã có, các task/bug chưa nghiệm thu và dữ liệu người dùng. Không đóng 0.3/X.23/X.25–X.27 dựa vào việc có code.

## Kế hoạch

1. Kiểm kê commit/working tree, endpoint/schema/frontend/dependency và nguồn module trong 5 repo.
2. Rà tài liệu, bug, bằng chứng nghiệm thu; chỉ ra điểm cũ/mâu thuẫn và điều chỉnh kế hoạch theo codebase PickleIQ đang dùng.
3. Lưu kế hoạch tổng tại `docs/KE_HOACH_TICH_HOP_DAY_DU_5_REPO.md`: hiện trạng, sản phẩm đích, kiến trúc/đường dẫn, backlog có phụ thuộc, dữ liệu/migration, admin, các bước nghiệm thu/phát hành và thứ tự công việc tiếp theo.
4. Liên kết kế hoạch mới từ tài liệu workspace và bảng trạng thái; kiểm tra nội dung/liên kết/diff của phần tài liệu đã thay.

| Tiêu chí nghiệm thu tài liệu | Cách kiểm tra |
| --- | --- |
| Hiện trạng có bằng chứng code/hồ sơ, phân biệt local với tích hợp đầy đủ. | Đối chiếu route/schema/dependency, task/bug và commit snapshot. |
| Tất cả task WBS thực có được giữ ID và ánh xạ sang PickleIQ, có dependency và điều kiện hoàn tất. | Kiểm tra danh sách heading Task so với kế hoạch mới. |
| Bao quát 5 repo, learner/coach/admin, data/auth/media, học tập, webcam/classifier/tactics/highlight, vận hành và rollback. | Review các mốc và ma trận tính năng. |
| Người dùng biết phần đã làm, phần đang dở và các việc cần làm trước tiên. | Kiểm tra bảng hiện trạng, bug còn mở và thứ tự triển khai. |

## Nhật ký triển khai

- 2026-11-30: `ANALYZING`; đọc lại quy trình, kiểm kê tài liệu và đối chiếu source hiện có. Không chỉnh mã nguồn hay chạy test.
- Kiểm kê: HEAD 5 repo, entrypoint/schema/API/UI trong PickleIQ, nguồn LMS/webcam/classifier/tactics/export, package metadata và path model. SQLite đọc `mode=ro`: 2 users, 12 videos, 46 jobs, 8 coaching reports, 3.094 contact events, 1 audit. Không đọc/xuất thông tin đăng nhập.
- Lưu kế hoạch tổng có đủ 29 ID WBS, thứ tự/phụ thuộc, mapping thư mục, migration/cutover, user journeys/coach/admin, tiêu chí từng task, phần còn thiếu và danh sách việc nên làm ngay.
- Gắn banner/link kế hoạch mới vào ba tài liệu tích hợp và hai báo cáo thuyết trình; sửa câu “chưa triển khai mã” đã cũ ở đầu hồ sơ 0.3, vẫn giữ nguyên trạng thái IN_PROGRESS và bằng chứng cũ.

## Bug

- Không sửa bug trong task này. Ghi [BUG-0024](../tracking/BUGS.md#bug-0024--recipe-docker-cuda-chưa-khai-báo-dependency-của-auth-và-llm-mới), phát hiện tĩnh manifest Docker/requirements CUDA chưa theo kịp auth/LLM; chờ build clean trong 0.4/4.2. Các bug 0015–0019 và mâu thuẫn trạng thái X.24/0016 được giữ nguyên để xử lý theo task gốc.

## Tự review và bằng chứng

- Bằng chứng hiện trạng gồm code/manifest/entrypoint, task/bug/changelog và truy vấn chỉ đọc; không xem menu hay code ở repo tham chiếu là đã tích hợp.
- Kết quả kiểm tra build/test/Chrome cũ chỉ được dẫn như lịch sử, không chạy lại hoặc nâng thành bằng chứng mới của X.30.
- Kiểm tra tài liệu: PASS — 29 heading Task WBS có mặt đúng một lần trong kế hoạch mới, không thiếu/thêm ID; 5 liên kết file local trong kế hoạch/hồ sơ đều tồn tại; các tài liệu nguồn và tracker trỏ tới kế hoạch mới; hai tài liệu mới không có whitespace thừa cuối dòng. `git diff --check` trên phạm vi tài liệu trong PickleIQ không báo lỗi; vì nhiều tài liệu đang untracked nên đã kiểm tra nội dung/liên kết riêng thay vì chỉ dựa Git diff.
- Tài liệu tổng dài 542 dòng tại thời điểm review, gồm snapshot dữ liệu/trạng thái, 14 điều chỉnh so với kế hoạch cũ, 29 task chi tiết và các phần bổ sung vận hành/admin. Chỉ thay tài liệu và ghi bug phát hiện tĩnh; không thay code, role/tài khoản hoặc dữ liệu phân tích.

## Kết thúc

- Kế hoạch tích hợp sẵn sàng `PLAN_READY`; chỉ hoàn tất việc rà soát/lập kế hoạch, không đồng nghĩa đã triển khai hoặc nghiệm thu các hạng mục tích hợp. Không đóng task auth/CV còn dở và không tạo lại task 0.3/admin.
