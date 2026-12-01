# X.29 — Trang quản trị PickleIQ hợp nhất 5 repo · Mốc A

**Nguồn yêu cầu:** Ban đầu người dùng yêu cầu chỉ lập kế hoạch; sau khi đọc quy trình và xác nhận khu vực `/admin` dùng chung dự án, người dùng yêu cầu “hãy làm cho tôi”. Phạm vi triển khai hiện tại là Mốc A và khung theo dõi tích hợp. Đối chiếu theo [Kế hoạch tích hợp 5 repo](../../../KE_HOACH_TICH_HOP_5_REPO.md), [Danh sách task chi tiết](../../../docs/DANH_SACH_TASK_CHI_TIET_TICH_HOP.md) và [Tài liệu công nghệ](../../../docs/CONG_NGHE_DU_AN_HOP_NHAT_5_REPO.md).

## Phân tích

- **Mục tiêu:** Xác định cấu trúc, chức năng, quyền hạn, thứ tự triển khai và tiêu chí nghiệm thu cho trang admin trong ứng dụng hợp nhất. Trang quản trị phục vụ vận hành tài khoản, nội dung học tập, video/job phân tích và các năng lực AI khi được tích hợp.
- **Phạm vi hiện tại:** Triển khai Mốc A trong PickleIQ: route `/admin`, API quản trị, tài khoản, video, tác vụ, audit và tình trạng module. Mốc B/C vẫn là lộ trình theo phụ thuộc LMS, webcam, classifier và chiến thuật/highlight; không triển khai các module tích hợp đó trong X.29.
- **Tách khỏi task 0.3:** `0.3` cung cấp đăng nhập, JWT và role `LEARNER`/`COACH`/`ADMIN`; nó không bao gồm màn hình quản trị hay API CRUD người dùng. Không mở rộng hoặc ghi đè hồ sơ 0.3. Trang admin là task mới `X.29`.
- **Hiện trạng tích hợp:** Task 0.3 đang `IN_PROGRESS`; WBS đã có các phần RBAC (0.3), video và quyền tài nguyên (1.1–1.6), LMS (2.1–2.6), webcam (3A), bộ phân loại cú đánh (3B), chiến thuật/highlight (3C), feature flags (4.1). Các task này là phụ thuộc theo module, không đồng nghĩa các module đã có trong PickleIQ.
- **Tham chiếu năm repo:**
  - **PickleIQ:** `docs/tasks/0.3.md`, `docs/FRONTEND_GUIDELINES.md`, luồng upload/phân tích/video và dữ liệu gắn chủ sở hữu. Là lõi cho quyền tài khoản, hàng đợi video, trạng thái job, kết quả và theme giao diện.
  - **ai-enhanced-pickleball-learning-platform:** `pickleball/frontend/src/modules/admin/Dashboard.jsx`, `User/Users.jsx`, `Learnerning/CourseManager.jsx`, `Tests/Tests.jsx`; `pickleball/backend/.../UserController.java` và `UserService.java`. Tham khảo các nhóm tài khoản, dashboard, khóa học, quiz, thống kê vai trò. Đây là nguồn nghiệp vụ/mẫu hành vi; backend gốc Spring Boot và giao diện hiện tại chưa phải hợp đồng của PickleIQ.
  - **pickleball_coach:** `docs/PICKLEBALL_COACH_ARCHITECTURE_AND_ANALYSIS.md`, `README.md`. Đóng góp webcam trực tiếp, tiến độ xử lý, chỉ số vận động, rally, highlight và nhận xét HLV. Admin nên theo dõi trạng thái dịch vụ/sessions; không cần điều khiển camera riêng tư của người tập.
  - **pickle-pal:** `README.md`. Đóng góp nhận diện người/bóng/sân, pose, phân loại kỹ thuật và sự kiện cú đánh. Admin có thể theo dõi phiên bản/trạng thái model và lỗi phân loại sau khi có adapter/manifest; không tải model hay sửa trọng số từ trang web.
  - **pickleball-ai-coach:** `docs/PICKLEBALL_CHESS_ARCHITECTURE_AND_ANALYSIS.md`, `README.md`. Đóng góp điểm chiến thuật, bình luận AI, TTS và video highlight. Admin có thể xem tình trạng tạo nội dung và duyệt/xử lý đầu ra lỗi; các API key/secret không hiển thị.
- **Ánh xạ đường dẫn tích hợp:** Các đường dẫn tương lai `backend-core/app/...`, `backend-ai/app/...` và `apps/web/...` trong WBS được triển khai vào repo chủ `PickleIQ/`: backend tương ứng dưới `PickleIQ/backend/app/`, frontend dưới `PickleIQ/frontend/src/`. Chưa chọn file code cụ thể cho đến khi lập kế hoạch thực thi và đối chiếu kiến trúc lúc đó.
- **Đề xuất sản phẩm:** Người dùng được tự gửi video; admin vận hành hàng đợi, đặt giới hạn/duyệt thủ công theo tải xử lý, xem lỗi và thử lại. Mặc định không để admin phải tự tải video của từng người lên thay người dùng.
- **Rủi ro/phụ thuộc:** Trang admin không tạo quyền nếu backend chưa bảo vệ endpoint. Cần hoàn tất và rà role/ownership từ 0.3; cần API quản trị và dữ liệu/trạng thái job, sau đó mới bật từng module. Xóa tài khoản/video có thể làm mất dữ liệu hoặc kết quả gắn với booking; phải có lưu trữ mềm, xác nhận, audit và quy tắc lưu trữ. Không gom secret, log chứa dữ liệu cá nhân hoặc file model vào UI.

## Kế hoạch

1. **Chốt khung và quyền truy cập:** Dùng route riêng `/admin`, chỉ `ADMIN` truy cập; backend kiểm tra role trên mọi API quản trị. Người không đăng nhập nhận `401`, role khác nhận `403`; không dựa vào việc ẩn menu ở frontend. Giữ `/` cho người dùng và `/testing` cho công cụ nội bộ hiện có.
2. **Mốc A — Vận hành PickleIQ hiện tại:** Tạo tổng quan gọn gồm số tài khoản theo role/trạng thái, video mới, job theo trạng thái, lỗi gần đây và tình trạng API/worker/storage. Tạo mục Tài khoản để tìm/lọc/xem hồ sơ, trạng thái và hoạt động cơ bản; hỗ trợ khóa/mở tài khoản, đổi role theo danh sách cho phép, không cho tự hạ quyền hoặc xóa tài khoản admin cuối cùng. Tạo mục Video & Phân tích để lọc theo chủ sở hữu/trạng thái/ngày, xem metadata và kết quả theo quyền, quản lý chờ phân tích, hủy job hoặc thử lại job lỗi; ghi người thực hiện và lý do cho thao tác nhạy cảm.
3. **Mốc B — Nghiệp vụ LMS sau khi tích hợp:** Bổ sung quản lý HLV/học viên và quan hệ; quản lý khóa học, bài học, bài tập và ngân hàng quiz; theo dõi booking, tình trạng thanh toán và giao bài. Chỉ hiển thị thao tác nào có API/hợp đồng và dữ liệu đã tích hợp. Chưa đưa chức năng hoàn tiền hay sửa giao dịch trực tiếp vào MVP admin; đối soát và giao dịch tài chính cần quy trình riêng.
4. **Mốc C — Năng lực AI mở rộng sau khi tích hợp:** Theo dõi phiên webcam theo trạng thái và số liệu vận hành tổng hợp, không xem stream mặc định; hiển thị phiên bản/trạng thái classifier và kết quả phát hiện; theo dõi chiến thuật, bình luận/TTS, highlight và trạng thái xuất bản/tạo file. Các thành phần thiếu model, dịch vụ hoặc feature flag phải hiện trạng thái “chưa cấu hình/tắt” rõ ràng, không giả lập như đã hoạt động.
5. **Thiết kế UX theo hệ PickleIQ:** Sidebar nhóm mục theo Vận hành, Học tập, AI và Hệ thống. Dùng theme tối hiện có với xanh lime làm màu nhấn; bảng có tìm kiếm/lọc/phân trang, trạng thái loading/empty/error, xác nhận thao tác phá hủy và thông báo kết quả. Thiết kế desktop trước, vẫn dùng được ở chiều rộng laptop phổ biến; giữ điều hướng và nội dung dễ tiếp cận bằng bàn phím.
6. **Quản trị hệ thống và audit:** Bổ sung nhật ký thao tác admin (actor, action, target, timestamp, lý do/kết quả) và bộ lọc tra cứu. Hiển thị health/feature flags và cảnh báo cấu hình thiếu; chỉ cho phép thay đổi cấu hình không nhạy cảm qua UI nếu có hợp đồng riêng. Secret LLM/TTS/JWT, hash mật khẩu và raw token không được đọc hoặc sửa qua trang này.
7. **Lập kế hoạch triển khai sau khi task được chọn:** Trước khi viết code, rà lại `0.3`, endpoints đang tồn tại, hợp đồng WBS và frontend routes. Chia các mốc A/B/C thành task thực thi nếu quy mô lớn; ghi API/schema/migration, tương thích dữ liệu cũ và rollback trong hồ sơ task tương ứng. Mốc A là sản phẩm admin tối thiểu độc lập; B/C chỉ phụ thuộc task tích hợp tương ứng, không chặn Mốc A.
8. **Kiểm chứng khi triển khai:** Kiểm tra ma trận quyền, các hành động admin và audit; xác nhận learner/coach không thể vào route hoặc gọi API admin. Kiểm tra quyền sở hữu chéo video và kết quả, hành vi khóa/mở tài khoản, retry/cancel job, trạng thái thiếu dịch vụ, dữ liệu rỗng/lỗi và bố cục laptop. Chỉ đánh dấu hoàn tất khi có kết quả API, UI, migration và kiểm tra hồi quy; không chạy kiểm tra trong task lập kế hoạch này.

| Tiêu chí của giai đoạn lập kế hoạch ban đầu (lịch sử) | Cách kiểm tra |
| --- | --- |
| Nêu rõ mục đích, route/role và ranh giới với task đăng nhập 0.3. | Đọc hồ sơ X.29 và đối chiếu `docs/tasks/0.3.md`; xác nhận không mở rộng phạm vi 0.3. |
| Xác định chức năng admin cần có cho lõi PickleIQ và phần sẽ xuất hiện sau khi các repo khác tích hợp. | Đối chiếu mốc A/B/C với các module WBS và tài liệu/mã tham chiếu năm repo. |
| Có thứ tự triển khai, dependency, quyền dữ liệu, rủi ro và tiêu chí kiểm tra đủ để chuyển sang task thực thi. | Review kế hoạch theo mẫu task và checklist quy trình trong `AGENTS.md`. |
| Không có thay đổi mã nguồn hoặc kiểm tra chạy ứng dụng trong task này. | Kiểm tra diff chỉ gồm hồ sơ task X.29 và dòng theo dõi trạng thái. |

- **Migration/khôi phục:** Không áp dụng ở giai đoạn lập kế hoạch. Khi triển khai, mọi schema mới cần migration tương thích và sao lưu; thao tác xóa người dùng/nội dung nên lưu mềm, giữ liên kết ownership và cung cấp quy trình khôi phục.
- **Điều kiện trước khi code:** Hoàn tất hoặc xác nhận hợp đồng role/API trong 0.3; xác định người tạo admin ban đầu và quy trình cấp role; chốt chính sách hàng đợi (tự chạy hay cần admin duyệt theo giới hạn tải); xác nhận API và dữ liệu của các module LMS/AI nào đã được tích hợp thật.
- **Ngày đọc tài liệu và đối chiếu repo:** 2026-11-30. Đã đọc hướng dẫn PickleIQ, mẫu task, trạng thái task, kế hoạch 5 repo, WBS, tài liệu công nghệ, frontend guidelines, hồ sơ 0.3 và các tài liệu/mã admin hoặc pipeline liên quan trong bốn repo tham chiếu. Không sửa mã.

## Nhật ký triển khai

- 2026-11-30: Mở lại `IN_PROGRESS` cho BUG-0023 từ ảnh người dùng: admin login tại `/` vẫn vào Studio. Đã đọc lại hướng dẫn, hồ sơ và AppRoot. Kế hoạch sửa trước code: chung callback đăng nhập/khôi phục phiên, ADMIN tại URL gốc dùng history.replaceState tới `/admin`, giữ deep link và nút Về ứng dụng; build và Chrome xác minh role/URL, không thay DB/API. Rollback chỉ hoàn nguyên callback điều hướng.

- 2026-11-30 (bổ sung vận hành): Người dùng yêu cầu tự tạo một tài khoản admin riêng, không cần chỉ định tài khoản đã có. Kế hoạch: sao lưu SQLite bằng backup API; tạo email local duy nhất, mật khẩu ngẫu nhiên và hash bằng helper hiện có; thêm user ADMIN active và audit trong cùng transaction; kiểm tra đăng nhập/me/overview và bảo toàn số video bằng HTTP thật. Chỉ cung cấp mật khẩu trong phản hồi cho người dùng, không ghi vào tài liệu/mã nguồn. Đọc lại hướng dẫn/schema/security trước thao tác; có thể khôi phục bản backup nếu tạo sai dữ liệu.
- Kết quả bổ sung: đã tạo tài khoản quản trị local riêng, trạng thái active, mật khẩu ngẫu nhiên băm bằng helper Argon2 hiện có; ghi audit `account.bootstrap` và backup `.pre-admin-account-*`. HTTP thật xác nhận login, `/auth/me` trả ADMIN và `/admin/overview` truy cập được; giữ nguyên 12 video. Không sửa mã nguồn hoặc tài khoản đã có, không lưu thông tin đăng nhập vào hồ sơ.

- 2026-11-30: Người dùng yêu cầu triển khai sau khi đọc quy trình. Phạm vi thực thi là Mốc A, khung hệ thống/audit và danh sách module B/C chưa tích hợp. Đã đọc lại hồ sơ, auth middleware/dependencies, schema, runner, media/pipeline và AppRoot/Studio; chuyển `IN_PROGRESS`.
- Kế hoạch thực thi theo thứ tự: (1) thêm bảng audit và phiên bản phiên đăng nhập bằng migration cộng thêm, tự backup trước thay schema; (2) router `backend/app/api/admin.py` với overview, users/detail/update, videos/detail, jobs/action, audit; mọi endpoint dùng `require_role('ADMIN')`; giữ ID/media hiện có; (3) tạo `frontend/src/admin/` gồm API adapter, các màn hình và CSS giới hạn dưới `.admin-root`; route `/admin` ở AppRoot, liên kết từ Studio và xử lý deep link/login/history; (4) kiểm tra API trên DB tạm, build, kiểm tra UI nếu công cụ trình duyệt sẵn có, review diff và lưu bằng chứng.
- Hợp đồng dự kiến: `GET /api/admin/overview|users|videos|jobs|audit|system`, `GET/PATCH /api/admin/users/{id}`, `GET /api/admin/videos/{id}`, `POST /api/admin/jobs/{id}/{cancel|retry}`; danh sách có tìm kiếm/lọc/phân trang, update bắt buộc lý do. Retry chỉ Pass 1/Pass 2 lỗi hoặc đã hủy, không chạy trùng job/video; cloud mirror không hỗ trợ thao tác local thì trả lỗi rõ ràng. Chưa bổ sung cơ chế phê duyệt upload/quota mới vì pipeline hiện không có hợp đồng này; người dùng tiếp tục tự gửi video.
- Dữ liệu mới: `admin_audit` và `users.auth_version` (mặc định 0, tăng khi đổi role/trạng thái để phiên cũ không sống lại sau mở khóa). Giữ tương thích token cũ như version 0. Không xóa tài khoản/video qua admin ở mốc này. Rollback: dừng API/worker, phục hồi bản sao DB trước migration và bản mã tương ứng; media không thay đổi.
- Nghiệm thu thực thi: learner/coach bị chặn cả API/UI; khóa tài khoản/đổi role vô hiệu phiên cũ, chặn tự khóa/tự hạ quyền và bảo vệ admin cuối; mọi thay đổi có audit; tìm/lọc/phân trang thật; video detail phát được media theo quyền; retry/cancel dùng runner thật và từ chối cloud/loại không hỗ trợ; module chưa tích hợp hiển thị đúng; `/`, `/testing`, đăng nhập deep link và build còn hoạt động.

- 2026-11-30: Lập đặc tả admin theo ba mốc; chưa triển khai chức năng. Tạo task `X.29` vì WBS tích hợp chưa có task trang quản trị và `X.28` là ID ngoài danh sách gần nhất đang dùng.

## Bug

- [BUG-0023](../tracking/BUGS.md#bug-0023--admin-đăng-nhập-tại-trang-gốc-vẫn-vào-giao-diện-người-dùng): đã sửa điều hướng theo role cho cả login và khôi phục session; build/Chrome đạt, đã đóng.

- [BUG-0021](../tracking/BUGS.md#bug-0021--danh-sách-video-admin-lỗi-sql-khi-phân-trang): sửa ORDER BY không rõ bảng trong query join; đã kiểm tra API phân trang.
- [BUG-0022](../tracking/BUGS.md#bug-0022--chuyển-sang-admin-làm-tháo-giao-diện-phân-tích-đang-mở): giữ Studio/testing đã mở trong cây giao diện khi chuyển sang admin; Chrome xác nhận cùng DOM node được giữ khi quay lại bằng history.

## Tự review và bằng chứng

- Bổ sung review BUG-0023 ngày 2026-11-30: `IN_PROGRESS → IN_REVIEW → DONE`. Đọc thay đổi callback acceptSession và hai chỗ gọi trong AppRoot; `npm.cmd run build` PASS. Chrome/DB thử xác nhận 7 luồng điều hướng theo role và deep link, không lỗi runtime. Khi mở lại `/` bằng phiên ADMIN sẽ tự đến `/admin`; nút Về ứng dụng vẫn cho phép dùng Studio trong cùng phiên. Không thay tài khoản, video hoặc API.

- Đã đối chiếu vai trò, bảo vệ route `/testing`, quyền ownership video và phân biệt API hiện có với module dự kiến tích hợp.
- Giai đoạn đầu chỉ lập kế hoạch; yêu cầu triển khai mới đã cho phép viết mã. Ngày 2026-11-30 chuyển `IN_REVIEW` sau khi hoàn tất Mốc A.
- Đã đọc diff của `db.py`, `security.py`, `api/deps.py`, `api/authz.py`, `main.py`, `AppRoot.jsx`, `api.js`, phần liên kết admin trong `StudioApp.jsx`; đọc toàn bộ file mới `api/admin.py`, `tests/test_admin.py`, `frontend/src/admin/{AdminApp.jsx,api.js,admin.css}`. Các thay đổi có sẵn trong working tree được giữ nguyên.
- `npm.cmd run build` từ PickleIQ — PASS, Vite 67 modules.
- `backend/.venv/Scripts/python.exe -m pytest app/tests/test_admin.py app/tests/test_auth.py -q` từ backend — PASS, 14 tests. Gồm 7 test admin và 7 auth: RBAC mọi endpoint, lọc/phân trang/chi tiết, không trả password hash/path, cập nhật tài khoản và audit, thu hồi phiên sau mở khóa/đổi role, bảo vệ tự khóa, validation/rollback, retry/cancel/cảnh báo cloud, cancel queued qua JobRunner thật, migration lặp và backup. Không chạy GPU hay CV nặng; retry pipeline được stub trong test.
- Chrome headless qua CDP, chạy app build thật và backend FastAPI trên DB/media tổng hợp tạm — PASS: direct `/admin` → login giữ route, reload, tổng quan, sửa role từ UI → audit, phát video, trạng thái cloud/disabled action, hệ thống “chưa tích hợp”, chiều rộng 1280/1440 không tràn ngang, `/` và `/testing`, bảo toàn Studio khi qua admin rồi history.back, non-admin bị từ chối. Không có Runtime.exceptionThrown. CSS/font Google bị chặn trong review để dùng font hệ thống khi ngoại tuyến.
- Ảnh bằng chứng tổng quan dữ liệu thử ở `C:/Users/Tuan/AppData/Local/Temp/pickleiq-admin-review-1ior6jmq/overview.png`; ảnh không chứa dữ liệu người dùng. Đã xem ảnh bằng công cụ kiểm tra hình ảnh.
- [DEC-0006](../tracking/DECISIONS.md#dec-0006--quản-trị-theo-module-và-thu-hồi-phiên-khi-đổi-quyền) ghi phạm vi API, dữ liệu và phiên bản phiên đăng nhập.
- Tại thời điểm nghiệm thu giao diện ban đầu chưa có admin active; sau đó đã tạo admin local riêng theo yêu cầu bổ sung của người dùng, có backup/audit và kiểm tra HTTP thật. Các module LMS/AI ngoài PickleIQ vẫn hiển thị chưa tích hợp; điều khiển worker từ xa không được hỗ trợ bởi pipeline hiện tại.
- Xác nhận local: Vite chạy tại 5173; backend 8420 hiện có đã nạp đủ `/api/admin/*` qua OpenAPI; `/admin` của Vite trả 200. Migration trên DB thật đã tạo `.pre-admin-*`, có auth_version, số video trước/sau giữ nguyên 12; không có job active tại thời điểm kiểm tra trước khởi động. Chưa thay đổi role/status của tài khoản thật.

## Kết thúc

- Hoàn tất Mốc A và tạo tài khoản admin local riêng ngày 2026-11-30, trạng thái `DONE`; không còn bug mở thuộc phạm vi. [Changelog X.29](../tracking/CHANGELOG.md#x29). Mốc B/C theo các task tích hợp tương ứng.
