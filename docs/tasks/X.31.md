# X.31 — Tạo Git history mới và đưa PickleIQ lên repo cá nhân

Nguồn yêu cầu 2026-12-01: bỏ Git cũ, bổ sung `.gitignore` cho file không cần thiết và push tới `https://github.com/totuan1225/doantotnghiep.git`.

## Phân tích

- Git root là `PickleIQ/`; giữ toàn bộ mã/tài liệu đã chỉnh tại đây, không nhập bốn repo hoặc tài liệu nằm ngoài Git root.
- Repo đích đã được kiểm tra bằng `git ls-remote`: truy cập thành công, không có ref. Không force push hoặc ghi đè lịch sử từ xa.
- Mã chưa commit có nhiều module quan trọng; tạo lịch sử mới từ working tree hiện tại, không chỉ lấy HEAD cũ.
- Giữ README và thông tin nguồn gốc; không tự gán giấy phép mới. Model tải về, cài đặt AWS CLI và dữ liệu người dùng không đưa vào initial commit.

## Kế hoạch

1. `ANALYZING → PLAN_READY`: rà Git/status/file lớn, nguồn tải model và danh sách file. Đã đọc lại AGENTS và kế hoạch ngày 2026-12-01 trước chỉnh sửa.
2. `IN_PROGRESS`: cập nhật ignore cho bí mật, dữ liệu, export, model, cache và ảnh debug; giữ `.env.example`, frontend assets và `backend/scripts/`.
3. Bỏ `.git` khỏi vị trí đang hoạt động bằng cách chuyển vào `data/backups/` đã ignore, kiểm tra đường dẫn tuyệt đối trước khi move. Đây là bản khôi phục local, không upload.
4. Khởi tạo `.git` mới trên `main`, cấu hình `origin` đích và danh tính commit từ cấu hình Git có sẵn. Rà danh sách trước stage/commit, kiểm tra kích thước và secret theo mẫu mà không in giá trị nhạy cảm.
5. Tạo initial commit, push `main` không force; xác minh remote HEAD bằng hash và working tree sạch. Ghi bằng chứng vào hồ sơ/tracking/changelog.

| Tiêu chí | Kiểm tra |
| --- | --- |
| Chỉ mã/tài liệu cần thiết được commit | Rà `git ls-files`, staged statistics, file lớn và scan secret có che giá trị |
| Dữ liệu local vẫn còn, không lên remote | `git check-ignore`; kiểm tra `.env`, data DB, backup, videos, model, ảnh debug và exports |
| Repo dùng lịch sử mới | Root commit mới, không có parent; remote origin mới |
| Remote đã nhận đủ commit | `git push -u origin main`, đối chiếu local HEAD/remote `refs/heads/main` |

## Khôi phục

- Dữ liệu/mã không bị xóa. Git metadata trước thao tác được giữ ở thư mục backup local trong `data/backups/`.
- Nếu cần trở lại history cũ, giữ riêng Git mới rồi đưa metadata backup về `.git`; không dùng reset để thay đổi working tree hiện có.

## Nhật ký

- 2026-12-01: Đã đọc hướng dẫn repo, kiểm tra remote trống, chuẩn bị ignore và quy trình Git mới. Chưa push tại thời điểm lập hồ sơ.

## Tự review và bằng chứng

- Đã chuyển Git cũ vào `data/backups/old-git-20261201-141224/` sau khi kiểm tra cả hai đường dẫn thuộc PickleIQ và `.git` là thư mục thường. HEAD cũ được ghi trong `data/backups/git-migration-2026-12-01.json`. Mã và dữ liệu local vẫn còn nguyên.
- Git mới trên `main`, origin = `https://github.com/totuan1225/doantotnghiep.git`, giữ danh tính commit có sẵn. Repo đích được kiểm tra trống trước push.
- Initial commit `b1cb04e1e855ed7b9a05d4b8ffaa57aa9fd5c549` có 280 file, khoảng 3,01 MiB nội dung đã normalize; GitHub đã nhận nhánh main. Không dùng force push.
- Kiểm tra staged index không có match theo mẫu API key/token/private key; không có payload .pt/.pkg/.db/.jpg/.mp4/.pem/.key. Khóa Anthropic placeholder trong `.env.example` đã đổi thành trống.
- Giữ đủ 12 script backend, frontend assets, mã nguồn và tài liệu. Bỏ qua secrets/runtime/video/DB/export/model/installer/cache/dependencies. Hai file frontend rỗng do output shell (`frontend/vite`, `frontend/pickleball-rally-frontend@0.1.0`) được bỏ theo dõi và ignore trong commit bàn giao; không xóa file local.
- README có lệnh cài từ checkout mới và giữ nguồn gốc upstream. Dockerfile bỏ COPY trọng số ngoài Git; `.dockerignore` loại dữ liệu/secrets khỏi build context. Máy offline cần cấp model riêng.
- `npm.cmd run build`: PASS, 68 modules. Không chạy lại CV/GPU hoặc Docker trong task Git vì không đổi thuật toán; build Docker chưa được xác minh.
- Initial `git diff --cached --check` báo whitespace cũ trong một số tài liệu/mã, gồm Markdown hard-break; giữ nội dung thay vì sửa hàng loạt ngoài phạm vi. Commit bàn giao kiểm tra diff riêng.
- Git ngoài sandbox lúc đầu báo khác chủ sở hữu do `.git` được tạo bởi tài khoản sandbox. Đã thêm safe.directory đúng một đường dẫn `D:/pick1/PickleIQ` cho tài khoản Windows; không dùng wildcard. `git status` ngoài sandbox sau cấu hình thành công.
- Đã sửa phần nhật ký mới bị mất dấu do encoding pipe PowerShell trong lần ghi đầu; dùng bản UTF-8 đúng dấu cho commit bàn giao.

## Kết thúc

- Ngày: 2026-12-01. Trạng thái: `DONE` sau khi initial push thành công; commit bàn giao bổ sung hồ sơ và dọn file rỗng.
- Dữ liệu/video/tài khoản và Git backup vẫn local, không lên GitHub. Chỉ Git root PickleIQ được xuất bản.
- [Changelog X.31](../tracking/CHANGELOG.md#x31).
