# X.77 — Tách frontend thành Git repository riêng

Trạng thái: `DONE`, 2026-12-17.

## Yêu cầu

Chuyển `frontend/` ra repository Git độc lập tại `https://github.com/totuan1225/doadoantotngh2.git`, giữ đường dẫn frontend trong PickleIQ thông qua submodule và bảo toàn các chỉnh sửa chưa commit.

## Phân tích

- Git root hiện tại: `PickleIQ/`; frontend đang được theo dõi như thư mục thường và chưa có metadata Git riêng.
- Lịch sử frontend nằm trong commit của repo cha; dùng `git subtree split --prefix=frontend HEAD` để tạo lịch sử con chỉ gồm nội dung frontend.
- Repo GitHub đích được người dùng cung cấp. Không chứa `.env`, dữ liệu runtime, node_modules hoặc build output trong lịch sử con; các mục này đang bị ignore ở repo cha.
- Working tree có sửa đổi chưa commit tại `frontend/src/studio/VideoAnalysisWorkspace.jsx`; phải giữ nguyên và không đưa vào commit chuyển đổi.
- Thay đổi cấu trúc repo có ảnh hưởng cách clone/build: cấu hình submodule bảo toàn path `frontend/` khi checkout recursive; hướng dẫn clone mới cần dùng `--recurse-submodules`.

## Kế hoạch

1. Tạo lịch sử frontend bằng subtree split, khởi tạo `frontend/` trên nhánh `main`, giữ nguyên working tree chưa commit.
2. Thêm `.gitignore` phù hợp frontend, cấu hình remote GitHub, push lịch sử và xác minh remote.
3. Chuyển repo cha từ file thường sang submodule tại cùng path, cập nhật `.gitmodules` và hồ sơ task.

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| Repo con có lịch sử frontend riêng và remote đúng URL | `git -C frontend log`, `git remote -v`, `git ls-remote` |
| Repo cha tham chiếu frontend bằng submodule tại đúng path | Rà `.gitmodules`, `git ls-files --stage frontend` |
| Chỉnh sửa có sẵn được giữ nguyên, không bị đưa vào commit chuyển đổi | `git -C frontend status --short` và diff nội dung file |
| Không đưa secret, dependencies hoặc build output vào lịch sử con | Rà tree split và `.gitignore` |

## Nhật ký triển khai

- Đã xác nhận repo đích qua URL người dùng cung cấp; `git ls-remote` thành công và repo chưa có refs.
- `git subtree split --prefix=frontend HEAD` tạo commit `48800bfd5d45f03b351ff83444dfe8cc98558ca0`.
- 2026-12-17 · Chuyển lịch sử split vào repository `frontend`, thêm `.gitignore`, commit `7dd76e20bd78c2714ebe13f9977b62e85356c34d`, và push nhánh `main` lên `https://github.com/totuan1225/doadoantotngh2.git`.
- Tạo `.gitmodules`, stage `frontend` thành submodule tại cùng đường dẫn trong PickleIQ và cập nhật README dùng `git clone --recurse-submodules`. Thay đổi cấu trúc repo cha được stage để review; không commit/push repo cha.
- Giữ nguyên chỉnh sửa có sẵn `frontend/src/studio/VideoAnalysisWorkspace.jsx` dưới dạng thay đổi chưa commit trong repo con.

## Tự review và bằng chứng

- `git ls-remote origin HEAD refs/heads/main` trong repo con trả về cùng SHA `7dd76e20bd78c2714ebe13f9977b62e85356c34d`.
- `git ls-files --stage frontend` trong PickleIQ ghi mode `160000` và SHA `7dd76e20bd78c2714ebe13f9977b62e85356c34d`; `.gitmodules` trỏ tới repo do người dùng chỉ định.
- `git status` trong repo con chỉ còn file sửa sẵn `src/studio/VideoAnalysisWorkspace.jsx`; thay đổi không nằm trong commit đẩy lên.
- Không chạy frontend build vì không thay đổi mã ứng dụng; chỉ thay cấu trúc Git.
- Sau khi người dùng yêu cầu đẩy cả hai repo, đã push riêng thay đổi Studio lên `main` tại `474b3ff` và cập nhật submodule cho nhánh `dev`.

## Kết thúc

- `DONE` · 2026-12-17 · PickleIQ tham chiếu phiên bản frontend `474b3ff` tại `frontend/`.
