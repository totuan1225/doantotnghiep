# Kế hoạch triển khai đầy đủ 5 repo trên PickleIQ

Ngày rà soát: **2026-11-30**. Hồ sơ: [X.30](tasks/X.30.md). Đây là kế hoạch cập nhật theo mã trong workspace, chưa phải bằng chứng hoàn tất tích hợp.

Tài liệu gốc: [Kế hoạch tích hợp](../../KE_HOACH_TICH_HOP_5_REPO.md), [WBS](../../docs/DANH_SACH_TASK_CHI_TIET_TICH_HOP.md), [Công nghệ](../../docs/CONG_NGHE_DU_AN_HOP_NHAT_5_REPO.md). Tài liệu này làm điểm vào cho thứ tự triển khai và các điều chỉnh đề xuất; giữ nguyên ID task gốc, không tạo lại 0.3 hoặc làm lại X.29.

## 1. Bạn đang làm đến đâu?

**Hiện đã có ứng dụng PickleIQ chạy local với phân tích video, tài khoản và admin cơ bản. Chưa có nền tảng hợp nhất đầy đủ 5 repo.** Các module có trong repo bên cạnh chưa được tính là đã nối vào sản phẩm chính.

### 1.1. Phần đã có trong PickleIQ

| Nhóm | Hiện trạng và bằng chứng | Giới hạn còn lại |
| --- | --- | --- |
| Video đầu vào | `backend/app/api/media.py`: upload, metadata, owner, danh sách, stream GET/HEAD/Range, thumbnail, xóa/reprocess. | Chưa có cổng Core `/api/v1/analyses`, idempotency xuyên dịch vụ, giới hạn upload/quota thống nhất. |
| Phân tích trận đấu | `pipeline.py`, `cv/`, `refine/`, `rallyanalysis/`: Pass 1, Pass 2, tracking, hiệu chỉnh sân, contacts, thống kê và coaching. | Còn bug danh tính, cắt pha, seek/overlay, người ngoài sân chưa nghiệm thu đầy đủ. |
| Giao diện người dùng | Studio, player/canvas, thư viện clip, hồ sơ cá nhân, timeline, báo cáo và export JSON. | Chưa có trang học tập, lịch học, thanh toán, phòng học, quiz và tự tập webcam trong ứng dụng chính. |
| Tự động phân tích | X.18 và `studio/PipelineWorkflow.jsx`: tự gửi tất cả rally Pass 1 sang Pass 2; không dừng chờ duyệt thủ công. | Điều phối tự động đang có phần nằm ở frontend; cần chuyển thành luồng bền ở backend khi xây Core. |
| Đăng nhập | `api/auth.py`, `security.py`, `api/deps.py`, `api/authz.py`: learner/coach/admin, Argon2, JWT, cookie media, owner check, auth_version. | Task 0.3 vẫn `IN_PROGRESS`; chưa đủ bằng chứng ma trận quyền mọi route và S3. Role COACH chưa có nghiệp vụ HLV–học viên/booking để chia sẻ video. |
| Admin Mốc A | X.29, `frontend/src/admin/`, `api/admin.py`: dashboard, khóa/mở/đổi role, video, jobs, audit, hệ thống; admin tự vào `/admin` sau login/khôi phục phiên tại `/`. | Chưa quản trị LMS/webcam/classifier/highlight. Danh sách module “chưa tích hợp” hiện là trạng thái khai báo, chưa phải dịch vụ feature flags/capabilities. |
| AI coaching | X.15/X.19/X.28, `llm_client.py`: cấu hình provider/model, nhận xét có mốc và người chơi. | Chưa có luồng HLV duyệt → giao bài → đo tiến bộ, chưa đồng nhất phiên bản báo cáo qua nhiều lần chạy. |
| Lưu trữ và worker | SQLite WAL, file local; có nhánh S3/cloud ingest; runner có queue/cancel/timeout. | Chưa chứng minh S3 đa tài khoản/worker thật sau auth; chưa có điều khiển retry/cancel cloud qua admin hoặc idempotency toàn hệ thống. |
| Đóng gói | Có Dockerfile cho engine. | Chưa có Compose của toàn nền tảng; manifest CUDA chưa theo kịp auth/LLM mới, xem BUG-0024. |

### 1.2. Dữ liệu hiện tại được đọc trực tiếp

Đọc SQLite `PickleIQ/data/app.db` bằng kết nối `mode=ro`, không chỉnh dữ liệu:

| Dữ liệu | Số bản ghi tại thời điểm rà soát |
| --- | ---: |
| Tài khoản | 2: một ADMIN active và một LEARNER active |
| Video | 12 |
| Job | 46 bản ghi lịch sử, không đồng nghĩa 46 phân tích hoàn chỉnh |
| Coaching report | 8, không đồng nghĩa 8 clip đã được HLV nghiệm thu |
| Contact event | 3.094 sự kiện detector lưu, không đồng nghĩa 3.094 cú chạm vợt đúng nhãn chuẩn |
| Audit quản trị | 1 |
| `bookings`, `courses`, `video_analyses` trong SQLite | Chưa có; cũng chưa thấy module Core/MySQL tương ứng được nối vào entrypoint |

Không đưa email, mật khẩu, token hay dữ liệu cá nhân vào kế hoạch. Số lượng là snapshot, sẽ thay đổi khi sử dụng.

### 1.3. Trạng thái hồ sơ, không quy thành phần trăm tích hợp

Trước khi thêm task rà soát X.30, bảng trạng thái có **30 task được ghi: 25 DONE, 4 IN_PROGRESS, 1 KẾ HOẠCH**. Phần lớn task DONE là cải tiến PickleIQ `X.*`; con số này không phải 25/29 task WBS tích hợp đã hoàn thành.

Trong 29 task có heading thực tế của WBS, chỉ **0.3** có dòng theo dõi và đang `IN_PROGRESS`. Các task tích hợp còn lại chưa có dòng được xem là `TODO` theo quy trình; một số đã có thành phần engine có thể tái sử dụng, nhưng chưa nghiệm thu ở kiến trúc hợp nhất.

| Việc đang dở | Hồ sơ thực tế | Cần làm để đóng |
| --- | --- | --- |
| Auth 0.3 | Đã có code và bằng chứng API; trạng thái `IN_PROGRESS`. | Rà quyền tất cả resource/media, stream bằng trình duyệt, S3 và cấu hình triển khai; không đăng ký lại task mới. |
| Danh tính X.23 / BUG-0015 | Bảng ghi `KẾ HOẠCH`, nhưng nhật ký đã có sửa track-ID/position prior và biên dịch. | Đối soát trạng thái hồ sơ; xác minh người vật lý trên các pha/đổi sân/video mới, không kết luận xong chỉ vì có patch. |
| X.25 / BUG-0017 | Có sửa biên pha và API, sau đó mở rộng stitching/refiner; chưa chạy lại đầy đủ. | Chạy hồi quy dead-ball/mất bóng/stitching trên clip tham chiếu và playback; đối chiếu nhãn tay. |
| X.26 / BUG-0018 | Có chặn overlay khi seek/buffering. | Kiểm tra Chrome trên clip lớn, seek gần/xa, pause/play và không chồng overlay sai frame. |
| X.27 / BUG-0019 | Có lọc ngoài biên và chặn slot trùng; đã lọc một phần overlay cũ. | Phân tích clip mới, kiểm tra người thật sát biên và không có 2 detection dùng cùng P-ID. |
| X.24 / BUG-0016 | Task X.24 ghi DONE, bug còn VERIFIED và thiếu xác nhận UI để đóng. | Kiểm tra nút xuất JSON và màn hình phân tích, hoàn thiện bằng chứng; giữ lịch sử, không tự đóng khi chỉ đọc hồ sơ. |
| BUG-0024, phát hiện tĩnh trong lần rà này | Dockerfile dùng `requirements_cuda.txt` thiếu PyJWT/pwdlib/openai so với code mới. | Đồng bộ manifest, build image clean và kiểm tra startup/login trong 0.4/4.2. Chưa build nên chưa khẳng định đã tái hiện lỗi runtime. |

Các BUG-0021/0022/0023 của admin đã CLOSED trong hồ sơ. Lần rà này không chạy lại test, build, CV hay S3; các kết quả PASS trong X.29 là bằng chứng lịch sử của phiên triển khai trước.

### 1.4. Snapshot nguồn của 5 repo

| Repo | HEAD đọc được | Thành phần dự kiến tích hợp | Trạng thái trong PickleIQ |
| --- | --- | --- | --- |
| PickleIQ | `43494c8` | Engine, Studio, auth/admin hiện có. | Đang là sản phẩm chính; nhiều thay đổi chưa commit, HEAD không phản ánh toàn bộ tính năng hiện tại. |
| ai-enhanced-pickleball-learning-platform | `7f670a0` | Nghiệp vụ LMS, coach/learner, curriculum, lịch, VNPAY, signaling, quiz. | Mới tham khảo nghiệp vụ auth/admin; chưa chuyển đầy đủ backend Java sang FastAPI. |
| pickleball_coach | `1d087a8` | Webcam, xử lý frame, góc khớp và phản hồi. | Chưa nối route/UI/phiên webcam vào PickleIQ. |
| pickle-pal | `7411b85` | MediaPipe + MLP Forehand/Backhand. | Chưa tích hợp; hai file model theo các đường dẫn chuẩn trong mã nguồn chưa có. |
| pickleball-ai-coach | `0efbc92` | Chiến thuật, bài tập, bình luận, TTS, renderer. | Chưa tích hợp engine chiến thuật và exporter. |

Đã có LICENSE MIT ở repo LMS; chưa tìm thấy tệp LICENSE/COPYING/NOTICE tương ứng trong bốn checkout còn lại qua kiểm kê file. Trước khi nhập/phân phối mã, model hoặc nội dung phải xác minh quyền sử dụng và lưu thông báo phù hợp; chưa rõ thì chỉ tham khảo phương pháp. Không suy ra “có GitHub” là đã có quyền dùng mọi tài sản.

## 2. Những điểm phải cập nhật so với kế hoạch cũ

1. **Repo chủ là `PickleIQ/`** theo AGENTS, không tạo một sản phẩm mới `pickleball-unified/` hay thay toàn bộ Studio bằng LMS.
2. **Giữ giao diện hiện có**: React 18/Vite 5, CSS giới hạn phạm vi; port component LMS theo từng màn hình. React 19/Vite 6/Tailwind/Router của LMS là dependency nguồn, chưa phải stack đã cài trong PickleIQ.
3. **Giữ luồng tự động X.18** cho learner. Duyệt/vẽ rally chỉ là công cụ tùy chọn của HLV/admin; không đưa lại bước chờ duyệt bắt buộc chỉ vì WBS 1.4 cũ yêu cầu.
4. **Không làm lại auth/admin từ đầu**. Hoàn tất 0.3 hiện tại rồi chuyển nguồn tài khoản sang Core/MySQL bằng kế hoạch migration; giữ UUID và hash.
5. **Một nguồn danh tính chính**: hiện là SQLite, đích là Core/MySQL. Không để hai nơi đăng ký, đổi role, khóa tài khoản độc lập.
6. **Không coi COACH là quyền xem mọi video**. Quyền theo từng analysis, học viên được giao/booking hợp lệ hoặc chia sẻ rõ ràng; engine hiện chỉ có owner/admin.
7. **WBS có 29 task có nội dung**, dù sơ đồ đầu file nhắc các dải 0.1–0.7, 1.1–1.8, 2.1–2.9, 3A/B/C.1–.5, 4.1–4.6. Các số chưa có mục nội dung không được coi đã có task thực thi; chỉ phân rã bổ sung khi cấp ID theo quy trình.
8. **`seed_data.sql` đang rỗng (0 byte)**, không dùng làm chuẩn đầy đủ để nghiệm thu MySQL. Đối chiếu Java `entity/` (không phải thư mục `model/` ghi nhầm ở WBS), DTO/service và fixture dữ liệu đã thống nhất. Nguồn gốc dùng Session/Debt; Booking/Payment là mô hình đích cần ánh xạ rõ.
9. **Contact hiện dựa trên pose/wrist-speed peaks** trong `contact_detect.py`. `shot_side` là phía trái/phải trên sân, không phải nhãn Forehand/Backhand. Không ghi đè trường này bằng kết quả MLP.
10. **MLP PicklePal chỉ có 2 lớp**: Backhand/Forehand. Nhãn Forehand Dink/Backhand Volley cần bộ phân loại hoặc luật được kiểm định riêng; không dùng làm điều kiện đã đạt khi chỉ mới tích hợp MLP hai lớp.
11. **Điểm chiến thuật phải tất định**. Mã tham chiếu có `random.uniform`, periodic shot fallback và chia thời gian `/30`; phải thay bằng dữ liệu contact thật và FPS/timestamp thực trước khi nhập vào sản phẩm.
12. **Số liệu chất lượng phải đo lại**. Những câu như “ổn định 100%”, “sai số <15 cm”, “tiết kiệm 75%”, “20 FPS webcam” trong báo cáo thuyết trình không thay thế benchmark có dataset, cấu hình và kết quả. Các mốc <50 ms/20 FPS là mục tiêu cần kiểm chứng, không phải thành tích hiện có.
13. **Môi trường thực khác mô tả cũ**: interpreter backend hiện là Python 3.13.7, metadata local có torch `2.14.1+cu126`, torchvision `0.29.1+cu126`, NumPy `2.5.4`. Đây là ghi nhận cài đặt, chưa xác minh CUDA trong lần rà. Không thay môi trường đang chạy chỉ để khớp tài liệu; xây môi trường tái lập riêng và kiểm tra tương thích trước migration. MediaPipe/SQLAlchemy/Alembic/PyMySQL/MoviePy chưa cài trong venv PickleIQ được kiểm tra.
14. **Docker và local phải dùng dependency thống nhất**; Dockerfile đang pin torch khác môi trường local và manifest CUDA chưa có auth/LLM mới. Không coi “local chạy” là “image phát hành chạy”.

Các điều chỉnh trên là đề xuất để chốt trong hồ sơ task trước khi triển khai. Không thay contract sản phẩm hoặc migration ở task lập kế hoạch này.

## 3. Sản phẩm hoàn chỉnh cần có gì?

### 3.1. Hành trình học viên

1. Đăng ký/đăng nhập, quản lý hồ sơ và người chơi của mình trong trận.
2. Tự tải video, chọn đơn/đôi/tự nhận diện và mục tiêu kỹ thuật/vị trí; nhận tiến độ và kết quả bền qua reload.
3. Tự động Pass 1 → Pass 2 → contacts; xem video, overlay, chỉ số, nhận xét theo thời gian, phân loại thuận/trái tay và chiến thuật khi module đủ dữ liệu.
4. Chọn HLV, đặt lịch, thanh toán, vào phòng học có quyền; cấp quyền xem video phù hợp.
5. Nhận bài tập/quiz do HLV duyệt; lưu kết quả học và theo dõi tiến bộ trên người chơi đã xác nhận.
6. Mở webcam tập lại, nhận phản hồi theo phiên; tắt camera và giải phóng tài nguyên khi rời trang.
7. Yêu cầu tạo/tải highlight có lựa chọn pha, overlay và lời bình/giọng đọc theo cấu hình.

### 3.2. Hành trình HLV

1. Admin duyệt hồ sơ/chứng chỉ; HLV thiết lập lịch trống và thông tin chuyên môn.
2. Xem đúng học viên/buổi học/phân tích được phân công, không xem toàn bộ thư viện người dùng.
3. Xác nhận người chơi cần huấn luyện, hiệu chỉnh sân/pha khi cần, nhận xét trên timeline.
4. Duyệt gợi ý AI, sửa hoặc từ chối nhận xét, giao bài tập và quiz có bằng chứng.
5. Vào phòng gọi theo lịch, theo dõi tiến bộ và lịch sử bài học của học viên thuộc quyền.

### 3.3. Hành trình admin

Giữ Mốc A X.29; bổ sung theo module thật: duyệt HLV, phân công, nội dung học/quiz, lịch và đối soát thanh toán, phiên/dịch vụ webcam, phiên bản/chất lượng model, export queue, chi phí/hạn mức và nhật ký. Admin vận hành hệ thống; việc huấn luyện chuyên môn thuộc HLV và việc tự gửi video thuộc người dùng.

Các route đích đề xuất: `/` Studio học viên, `/coach` khu vực HLV, `/admin` quản trị, `/testing` công cụ nội bộ. Những route mới như `/courses`, `/bookings`, `/practice` chỉ xuất hiện khi module đã tích hợp. Cầu lông, bóng đá, player matching, tournament, mobile app và camera sân tự động nằm ngoài phạm vi hợp nhất 5 repo hiện tại.

## 4. Kiến trúc và vị trí file đích

### 4.1. Cấu trúc triển khai trong cùng repo

```text
PickleIQ/
  frontend/src/                 Giữ React/Vite/Studio/admin hiện có
    learning/                   Khóa học, bài học, quiz, tiến độ (mới)
    coach/                      Khu vực HLV (mới)
    booking/                    Lịch, thanh toán, phòng học (mới)
    practice/                   Webcam (mới)
  backend/app/                  Engine hiện có, SQLite, CV và job
    adapters/                   Cầu nối classifier/chiến thuật/export (mới)
  core-api/app/                 FastAPI nghiệp vụ mới, môi trường riêng
    api/v1/                     Auth, analyses, courses, bookings, payments...
    models/                     SQLAlchemy models
    database.py                 MySQL sessions; không đụng backend/app/db.py
    services/                   Engine bridge, cấp quyền, outbox, nghiệp vụ
  core-api/alembic/             Migration MySQL (mới)
  services/webcam/app/          Dịch vụ webcam và tracker theo phiên (mới)
  services/quiz/app/            Adapter quiz đã kiểm soát dữ liệu (mới)
  services/shot-classifier/app/ MediaPipe/MLP nếu cần cách ly dependency (mới)
  services/video-export/app/    Render/FFmpeg/TTS (mới)
  contracts/                    OpenAPI/schema/fixture theo phiên bản (mới)
  models/                       Manifest nguồn/license/checksum, không commit weight
  infra/                        Compose/proxy/runbook (mới)
  docs/tasks/, docs/tracking/   Giữ quy trình và lịch sử hiện có
```

Đây là đường dẫn dự kiến, chưa tạo các module. Mỗi service chạy từ working directory và venv/image riêng để không trộn các package `app` hoặc dependency NumPy/MediaPipe/PyTorch. Không cài gộp requirements của 5 repo vào một venv.

| Đường dẫn khái niệm trong WBS cũ | Vị trí tương ứng ở PickleIQ |
| --- | --- |
| `pickleball-unified/backend-core/` | `PickleIQ/core-api/` |
| `backend-ai/app/` | `PickleIQ/backend/app/` |
| `frontend/` của sản phẩm hợp nhất | `PickleIQ/frontend/` |
| `backend-ai/app/cv/pipeline.py` ghi ở 3B.2 | Thực tế pipeline chính là `PickleIQ/backend/app/pipeline.py` |
| `apps/web/`, `services/core-api/` ở tài liệu công nghệ | Lần lượt frontend hiện có và core-api mới ở trên; không tạo hai bộ frontend/Core |

### 4.2. Ranh giới dịch vụ và quyền

```mermaid
flowchart LR
    User["Học viên / HLV / Admin"] --> Web["PickleIQ React"]
    Web --> Edge["HTTPS / reverse proxy"]
    Edge --> Core["Core API: danh tính, quyền, LMS, analyses"]
    Core --> SQL[(MySQL)]
    Core --> Engine["PickleIQ engine nội bộ"]
    Engine --> AI[(SQLite / kết quả theo frame)]
    Engine --> Media[(Volume hoặc S3 riêng tư)]
    Engine --> Shot["MediaPipe + MLP"]
    Core --> Cam["Webcam theo phiên"]
    Core --> Quiz["Quiz"]
    Core --> Export["Chiến thuật / highlight / TTS"]
    Export --> Media
```

- Core là nguồn quyền công khai. Browser dùng user JWT/session; engine/services không mở công khai để đi vòng qua Core.
- Khi tách service, Core cấp service grant ngắn hạn có audience riêng và phạm vi thao tác, actor, owner, analysis/video. Không dùng token ADMIN toàn quyền cố định để đại diện mọi học viên.
- Engine hiện dựa vào bảng users SQLite, nên cần adapter xác thực nội bộ trước khi chuyển authority. Không chỉ bỏ middleware owner rồi coi mạng nội bộ là đủ.
- Stream/thumbnail/export/overlay đều qua quyền Core hoặc URL ký ngắn hạn sau khi kiểm tra quyền. S3 bucket không công khai.
- Browser không gửi owner có tính quyết định; backend lấy từ principal đã xác thực. Thay role/khóa tài khoản/thu hồi chia sẻ phải ảnh hưởng tới cả media và WebSocket.

## 5. Dữ liệu chung và migration cần chuẩn bị

### 5.1. Quyền sở hữu dữ liệu

| Nơi lưu đích | Nhóm dữ liệu | Quy tắc |
| --- | --- | --- |
| MySQL/Core | users, profiles, coach approval, quan hệ HLV–học viên, lịch trống, booking/session, payment/debt, course/module/lesson, assignment/progress, quiz/attempt, analysis access, audit | Một nơi ghi tài khoản và nghiệp vụ; schema qua Alembic. |
| MySQL/Core | `video_analyses`, request key, run/version, result references, outbox/reconciliation, trạng thái tổng hợp | Giữ public analysis ID và liên kết engine video; không sao chép toàn bộ overlay vào MySQL. |
| SQLite/engine | video metadata, jobs, calibration, labels, overlays, contacts, model/config snapshot và kết quả CV | Một writer/worker có volume bền giai đoạn đầu; không đặt SQLite lên share để nhiều worker tự ghi không điều phối. |
| Volume/S3 | Video gốc/chuẩn hóa, thumbnail, artifact báo cáo, highlight, audio và manifest model | DB lưu metadata/reference; tệp chỉ truy cập đúng quyền. |

Một booking có thể có nhiều video, một video có nhiều lần chạy. Không khóa cứng `bookings.analysis_id UNIQUE` nếu nghiệp vụ cần nhiều clip/buổi học; dùng `video_analyses.booking_id` hoặc bảng liên kết theo thiết kế đã chốt. Quyền đọc kết quả không đồng nghĩa quyền chỉnh sửa/xóa/reprocess video của người khác.

### 5.2. Hợp đồng cần chốt trước khi code bridge

- Identity: `user_id` ổn định, `analysis_id` public, `engine_video_id` nội bộ, `run_id`, `rally_id`, `contact_id`; P1–P4 là identity trong video, không phải ID tài khoản.
- Xác nhận `user_id ↔ player_id` theo analysis, người xác nhận và thời điểm; không tự coi người upload là P1.
- Event: frame từ 0, FPS/timebase/timestamp nguồn, player/team identity, confidence, quan sát/nội suy/chỉnh tay, source/model/config version.
- Khoảng frame: ghi rõ đóng hai đầu hay nửa mở; adapter phải kiểm tra code thực tế và giữ nhất quán, không suy đoán từ tên trường.
- Video VFR: chuẩn hóa sang timebase ổn định hoặc lưu ánh xạ PTS; giữ liên hệ với bản gốc, không dùng mặc định 30 fps cho nhảy mốc và export.
- Tọa độ: pixel theo kích thước nào, normalized/crop transform, tọa độ mét trên sân đã calibration; near/far hiện tại tách khỏi team identity khi đổi sân.
- `contact_height_m` đang là proxy khoảng cách sân trong hợp đồng cũ; đổi tên ở contract mới hoặc đánh dấu ý nghĩa rõ, không dùng làm độ cao vợt/bóng thật.
- Forehand/Backhand lưu trong trường kết quả classifier riêng kèm confidence/version; giữ `shot_side=left/right` và contact gốc.
- API công khai thống nhất `progress` là 0..1 hoặc percent rõ ràng, trạng thái/lỗi/action, timestamps UTC và cách hiển thị Asia/Saigon; trạng thái tiền dùng số nguyên VND/DECIMAL, không float.
- Coaching/report/highlight lưu theo run + focus + config hash; chạy lại CV tạo phiên bản mới, đánh dấu kết quả cũ, không âm thầm gắn report cũ với overlay mới.
- Các ví dụ JSON trong tài liệu thuyết trình chỉ là minh họa; lấy payload từ router/API hiện có hoặc fixture contract đã xác nhận.

### 5.3. Trình tự chuyển dữ liệu

1. Sao lưu đồng bộ SQLite bằng backup API, video/artifact và manifest ánh xạ; không copy riêng file `.db` đang WAL rồi bỏ mất journal.
2. Tạo MySQL/Alembic và dữ liệu thử độc lập. Chụp số lượng, ID, checksum và quan hệ của bộ dữ liệu cũ.
3. Dry-run import 2 tài khoản hiện có (hoặc số thực tại lúc chuyển), account_profiles, role/status/auth_version và audit; giữ UUID/hash nguyên bản. Chuẩn hóa email, xử lý xung đột bằng đối soát, không ghi đè tự động.
4. Nếu có dữ liệu Java thật: đối chiếu User/Coach/Learner/Session/Debt, timezone, gói học, enum, hash BCrypt, giá tiền và liên kết. `seed_data.sql` rỗng không phải dữ liệu migration.
5. Tạo analysis mapping cho mọi video hiện có, giữ nguyên engine video ID, owner, path/S3 key; owner legacy không rõ phải được admin đối soát, không gán hàng loạt cho người đăng nhập đầu tiên.
6. Ngừng ghi account trong thời gian cutover ngắn; nhập phần thay đổi cuối, đối soát và chuyển auth/CRUD người dùng sang Core. Engine dùng principal/grant mới; không duy trì dual write tài khoản dài hạn.
7. Giữ adapter `/api` cho luồng cũ trong giai đoạn chuyển, route dần qua Core; chặn đường vòng engine. Không bật tất cả router mới cùng lúc khi chưa có quyền tài nguyên.
8. Kiểm tra đăng nhập, owner/HLV/admin, 12 video cũ (hoặc số thực lúc chuyển), stream/report/export và revoke role. Chỉ bật write sau khi đối soát đạt.
9. Rollback phải khôi phục cùng snapshot code, DB, mapping và media references. Sau khi có write mới trên MySQL, không ghi đè bằng snapshot cũ: dừng write, đối soát/replay hoặc sửa tiến trước để bảo toàn dữ liệu mới.

## 6. Thứ tự triển khai và điều kiện chuyển mốc

| Thứ tự | Mốc | Phụ thuộc | Khi nào được chuyển tiếp |
| --- | --- | --- | --- |
| 1 | Ổn định phần đang chạy | 0.3, X.23/X.25/X.26/X.27, BUG-0016/0024 | Không còn bug chặn đường phân tích/quyền; có bằng chứng dữ liệu cũ. |
| 2 | M0: repo/môi trường, baseline và Core/MySQL | 0.1–0.5; chuẩn bị feature flags 4.1 sớm | Danh tính/ID/contract và migration đủ rõ; môi trường clean chạy được. |
| 3 | M1: Core ↔ engine ↔ Studio | 1.1–1.6, quyền phải có trước khi public endpoint | Upload → tự phân tích → kết quả → reload; chống trùng và quyền media/HLV đạt. |
| 4 | M2: LMS và vòng huấn luyện | 2.1–2.6, mở rộng admin theo module | Đặt học → thanh toán → phòng học → HLV duyệt/giao bài → quiz/tiến độ đạt. Đây là MVP học tập. |
| 5 | M3A: webcam | 3A.1–3A.3; Core auth/capabilities | Hai phiên cô lập, camera dừng đúng, không làm nghẽn video. |
| 6 | M3B: classifier | 3B.1–3B.3; model có quyền dùng và dữ liệu kiểm định | Một nhãn/contact, đúng người đánh, chất lượng/coverage đạt. |
| 7 | M3C: chiến thuật và highlight | 3C.1–3C.3; contract/timebase/team đã ổn định | Điểm tất định, mốc đồng bộ, file xuất được bảo vệ và đọc lại được. |
| 8 | M4: tích hợp/phát hành đủ 5 repo | 4.1–4.3 và kiểm tra vận hành | Mọi module bắt buộc có luồng thật; test E2E/load/khôi phục và vận hành đạt. |

Chuẩn bị model/license/dataset có thể tiến hành sớm, không cần chờ LMS hoàn thành. Feature flags, cấu hình và logging bắt đầu từ nền móng, không dồn hết tới M4. Không cần Celery/Redis hay nâng GPU trước khi số đo chỉ ra nhu cầu.

## 7. Backlog chi tiết, giữ nguyên ID WBS

Các trạng thái “chưa” dưới đây mô tả việc còn thiếu để nghiệm thu tích hợp; không phủ nhận mã engine đã có. Mỗi task khi bắt đầu cần hồ sơ riêng theo mẫu, API/schema/file dự kiến, test được chọn và rollback.

### 7.1. M0 — Nền tảng

#### Task 0.1 — Chuẩn hóa repo và hợp đồng triển khai

- **Hiện có:** repo chủ và quy trình X.01, Studio/engine đang hoạt động; chưa có Core và cấu trúc hợp nhất đã nghiệm thu.
- **Việc làm:** kiểm kê working tree, giữ các sửa đổi hiện có; lập manifest 5 HEAD kèm thay đổi local; ghi nguồn/license/model; xác nhận cây thư mục mục 4; chọn port local Core 8000, engine 8420, web 5173 và mạng nội bộ đích.
- **Đầu ra/file:** `core-api/`, `contracts/`, `infra/`, tài liệu chạy; frontend/engine được giữ. Commit/stage/push chỉ khi người dùng yêu cầu, không tự gom thay đổi từ các task khác.
- **Phụ thuộc:** quyết định kiến trúc và phạm vi reuse; không phụ thuộc model PicklePal để dựng khung.
- **Nghiệm thu:** chạy riêng engine/Studio hiện có vẫn được; không import nhầm package `app`; danh sách artifact/source/checksum xác định được, không có secret/video/weight vào Git.

#### Task 0.2 — MySQL, SQLAlchemy và Alembic

- **Hiện có:** SQLite engine và schema auth; chưa có SQLAlchemy/Alembic/PyMySQL trong venv được rà, chưa có schema Core.
- **Việc làm:** ánh xạ Java `entity/`/DTO/service sang model users/profiles/coach approval/relations/curriculum/session/payment/quiz; thiết kế khóa/unique/index/trạng thái và transaction; chốt quan hệ nhiều video/buổi học.
- **Đầu ra/file:** `core-api/app/database.py`, `models/`, `core-api/alembic/`, cấu hình mẫu không secret; fixture sạch thay cho seed rỗng.
- **Migration:** theo mục 5.3; MySQL không giữ overlay frame. Tạo và nâng schema từ DB rỗng lẫn snapshot thử, kiểm tra migration lặp không trùng.
- **Nghiệm thu:** CRUD/FK/unique/transaction đúng, rollback được trên dữ liệu thử; số ID/owner/hash của tài khoản chuyển đúng, không mất media.

#### Task 0.3 — Hoàn tất auth hiện có và chuyển authority an toàn

- **Hiện có:** register/login/me/logout, role, ownership, cookie media và auth_version; trạng thái chính thức vẫn IN_PROGRESS.
- **Việc làm ngay:** liệt kê mọi route/ID tài nguyên con; thử hai learner, coach không quan hệ, coach được cấp quyền, admin, token thiếu/hết hạn/role cũ; kiểm tra stream/thumbnail/export/coaching/notes/settings và S3.
- **Việc làm khi có Core:** tái sử dụng hành vi Argon2/BCrypt/JWT hiện có, import UUID/hash/version, chỉ một nơi ghi users; service grants/introspection, không tin role/owner từ frontend. Session phải hết hiệu lực sau khóa/đổi quyền ở cả Core/engine.
- **Đầu ra/file:** hồ sơ 0.3 được cập nhật, router/dependency Core và bridge xác thực engine; AuthScreen/AppRoot dùng client thống nhất, admin đi `/admin`, coach đi khu vực HLV khi có.
- **Nghiệm thu:** ma trận quyền toàn API/media đạt; production thiếu secret/HTTPS cookie cấu hình sai phải được phát hiện; không dùng mật khẩu demo tài liệu làm mặc định. Quên mật khẩu/đổi mật khẩu/email là phần bổ sung mục 8, hiện nằm ngoài phạm vi ban đầu của hồ sơ 0.3.

#### Task 0.4 — Môi trường engine và dependency tái lập

- **Hiện có:** venv local, CUDA profile, Dockerfile engine; chưa có bằng chứng image clean sau các thay đổi auth.
- **Việc làm:** xử lý BUG-0024, khai báo đầy đủ dependency trực tiếp cho auth/LLM/CV, đồng bộ local/CUDA/image; chốt Python/torch/torchvision qua import và clip thật, lock theo từng service, không thay venv đang chạy bằng thao tác gộp requirements.
- **Đầu ra/file:** các manifest engine, Dockerfile hoặc common requirements, hồ sơ phần cứng/lock/report; dịch vụ MediaPipe dùng môi trường riêng khi xung đột NumPy/OpenCV.
- **Nghiệm thu:** cài từ môi trường sạch, import/startup/health/login đạt; chạy clip có nhãn, ghi RAM/VRAM/thời gian và device thực. `health ok` hoặc metadata torch có `cu` chưa đủ chứng minh suy luận GPU đúng.
- **Rollback:** giữ image/venv trước và snapshot dữ liệu, không uninstall dependency trong môi trường đang phục vụ để thử tương thích.

#### Task 0.5 — Baseline chất lượng và hiệu năng

- **Hiện có:** code đánh giá, dữ liệu nhãn và các số lịch sử; chưa có `docs/BASELINE_METRICS.json` tại đường dẫn WBS.
- **Việc làm:** chọn clip đơn/đôi, áo giống, đổi sân, far-court, che khuất, mất bóng, dead-ball/2 rally sát; tách nguồn trận/camera giữa chỉnh tham số và nghiệm thu; lập quyền dùng dataset và checksum.
- **Đo:** rally precision/recall/F1, sai số biên, gộp/tách pha; ID switch/slot trùng; contact precision/recall/time error; ball coverage/error theo nửa sân; thời gian/pass, RAM/VRAM và giây/phút video; phân biệt quan sát và nội suy.
- **Đầu ra/file:** `docs/BASELINE_METRICS.json`, manifest dataset, lệnh/phiên bản/config, mục tiêu nghiệm thu được chốt. F1 0.524 lịch sử không là kết quả hiện tại.
- **Nghiệm thu:** cùng dataset/config tái lập số đo; kết quả tốt/xấu đều ghi được, không chọn vài frame đẹp làm bằng chứng toàn bộ clip.

### 7.2. M1 — Core, video và quyền tài nguyên

#### Task 1.1 — Analysis mapping, run và idempotency

- **Hiện có:** video/job UUID trong SQLite, chưa có `video_analyses` MySQL và request key bền xuyên dịch vụ.
- **Việc làm:** thiết kế analysis/run/owner/booking/engine mapping, config/model versions, quyền chia sẻ; khóa yêu cầu theo người dùng + payload fingerprint. Retry cùng key/cùng payload trả cùng analysis; key cũ cho payload khác trả conflict.
- **Đầu ra/file:** model/Alembic Core, hợp đồng `contracts/analyses/`, request dedupe phía engine và endpoint tra cứu theo key; import mapping cho 12 video cũ mà không chạy lại CV.
- **Lỗi cần xử lý:** engine nhận request nhưng Core mất response, upload mới dở, kết quả tới muộn, restart; dùng outbox/intent record và reconciliation, không giả định một transaction bao trùm MySQL/SQLite/S3.
- **Nghiệm thu:** timeout/retry/restart không tạo video/job tính phí trùng; mapping owner đúng, có thể đối soát và xác định lần chạy cũ/mới.

#### Task 1.2 — Nhận video qua Core

- **Phụ thuộc:** 1.1, auth 0.3, quyền 1.6 đã có cho endpoint được mở.
- **Việc làm:** `POST /api/v1/analyses` lấy owner từ session; kiểm tra booking/share, MIME/nội dung, filename, dung lượng/thời lượng/capacity; lưu file bền và chuyển việc tới engine.
- **Đầu ra/file:** `core-api/app/api/v1/analyses.py`, `services/engine_client.py`, upload adapter Studio. Trả 202 cùng analysis/status URL khi đã tiếp nhận bền, không phải chỉ tạo một thread chưa lưu gì.
- **Chính sách:** learner tự upload/phân tích trong hạn mức; giới hạn cấu hình theo thiết bị/lưu trữ. Mức 500 MB trong WBS cần rà lại vì luồng cũ đã xử lý clip lớn hơn; không làm hỏng khả năng xem clip cũ. Chế độ admin duyệt là tùy chọn tương lai, không mặc định chặn mọi upload.
- **Nghiệm thu:** upload đơn/đôi/auto, lỗi codec/trống/quá lớn, ngắt upload, retry, disk full; dọn tệp tạm không xóa media của job khác; không nghẽn event loop khi ghi/probe file.

#### Task 1.3 — Theo dõi, điều phối tự động và phục hồi

- **Hiện có:** `GET /api/videos/{id}`/jobs, runner cancel/timeout; một số orchestration dựa frontend và admin không điều khiển worker cloud từ xa.
- **Việc làm:** Core trả status/stage/progress/error/next_action ổn định; backend tự chạy chuỗi mặc định, lưu selection intent/run, không cần tab browser còn mở. Xử lý restart, stale job, heartbeat và retry có attempt mới.
- **Đầu ra/file:** analysis status service/reconciler, adapter `pipeline.py`/runner khi cần, command hợp đồng cancel/retry local và cloud; job đang chạy chỉ hủy hợp tác nếu runner hiện tại hỗ trợ.
- **Nghiệm thu:** tắt browser sau upload vẫn tiếp tục hoặc có trạng thái chờ rõ; reload phục hồi đúng analysis; cancel/race/retry/lost response/cloud disconnect không báo thành công giả. Chỉ hiển thị queue position/ETA khi đo được.

#### Task 1.4 — Tích hợp luồng Studio và công cụ duyệt tùy chọn

- **Điều chỉnh có chủ đích so với WBS:** mặc định tự nhận pha rồi chạy tiếp theo X.18; không quay lại màn hình learner buộc duyệt pha.
- **Việc làm:** adapter frontend dùng public analysis ID/Core status; giữ 4 bước upload/tìm pha/tracking/tổng hợp, lỗi có thể thử lại và dữ liệu khôi phục. HLV/admin có công cụ xem/chọn/vẽ pha khi cần; lưu người sửa/nguồn/phạm vi frame.
- **Đầu ra/file:** `frontend/src/studio/PipelineWorkflow.jsx`, `pickleiq/processingAdapter.js`, client analyses mới và contract selections/version; bảo toàn `/testing` và trạng thái Studio khi điều hướng.
- **Nghiệm thu:** chuỗi tự động không dừng duyệt; chỉnh tùy chọn chỉ phân tích vùng được giao; reload/back/forward/tab đóng, zero-rally và mất mạng đều có hành vi rõ, không gửi process-selections trùng.

#### Task 1.5 — Stream và overlay qua Core

- **Hiện có:** engine Range/HEAD, chunked overlay và sửa faststart X.21; chưa có proxy Core được nghiệm thu.
- **Việc làm:** proxy chuyển tiếp header/range/status/content-length/type, hủy request khi browser disconnect; overlay đọc theo range với cache theo run; URL stream/thumbnail/export thống nhất auth.
- **Đầu ra/file:** router media Core, engine adapter, frontend stream/overlay client. Không tải toàn bộ clip lên RAM hoặc trả raw path/S3 key công khai.
- **Nghiệm thu:** GET/HEAD 200/206/416, suffix range, seek xa, file lớn/non-faststart, reload và thu hồi quyền; video và canvas khớp theo timebase gốc trên 30/60 fps và nguồn VFR đã xử lý.

#### Task 1.6 — Quyền learner/coach/admin xuyên mọi tài nguyên

- **Hiện có:** owner/admin trong engine; chưa có quan hệ booking/share cho coach.
- **Việc làm:** `verify_analysis_access` với read/comment/edit/process/delete tách rõ; learner owner, coach có grant/booking hợp lệ, admin theo chức năng; tài nguyên con truy ngược analysis, quyền media không bị đi vòng ở endpoint cũ.
- **Đầu ra/file:** Core access models/service/dependencies, adapter engine grants, private service network và test ma trận. Mở quyền coach sau khi quan hệ được tạo thật; trước đó mặc định từ chối.
- **Nghiệm thu:** B không đọc A; coach không quan hệ bị từ chối, coach được giao đọc đúng clip nhưng không có quyền xóa toàn bộ; khóa/đổi role/thu hồi share có hiệu lực. WBS dùng 403 còn engine có 404 để giấu tài nguyên: chốt nhất quán theo contract, test việc không lộ dữ liệu thay vì sửa mã chỉ để đổi mã lỗi.

### 7.3. M2 — LMS và vòng học tập

#### Task 2.1 — Khóa học, bài học, bài tập và tiến độ

- **Nguồn:** Java `entity/curriculum/`, CourseController/service, frontend learner/admin LMS; không có module tương đương trong PickleIQ hiện tại.
- **Việc làm:** CRUD course/module/lesson/drill, level/tag kỹ thuật, bản nháp/xuất bản, quyền enrollment/access; ghi learner progress và completion bền; nội dung có phiên bản khi được giao bài.
- **Đầu ra/file:** Core courses/lessons/progress APIs/models, `frontend/src/learning/`; mở rộng admin nội dung và trang học viên theo theme Studio, port component có chọn lọc.
- **Nghiệm thu:** admin tạo/xuất bản, learner được quyền học và lưu tiến độ qua reload, người không quyền không đọc nội dung riêng; lưu trữ/ngừng xuất bản không làm mất lịch sử bài đã giao.

#### Task 2.2 — HLV, lịch trống và booking/session

- **Nguồn thực:** Coach/Learner/Session/SessionService, trường lịch hiện có có chỗ là chuỗi; mô hình Booking chuẩn là phần phải thiết kế lại.
- **Việc làm:** duyệt HLV, hồ sơ/giá dạy, lịch trống, gói/buổi, timezone/duration; tạo/đổi/hủy booking; xác định quan hệ HLV–học viên và quyền video theo buổi học.
- **Đầu ra/file:** Core coaches/availability/bookings/models, calendar/booking UI và admin phân công/lịch. Gói trả trước, hoàn/hủy/lỡ lịch có bảng trạng thái rõ trước khi thu tiền.
- **Concurrency:** khóa cùng tài nguyên lịch HLV trong transaction; kiểm tra overlap `start < other.end AND end > other.start`, không chỉ so hai start_time giống nhau. Unique key đơn lẻ không ngăn mọi overlap.
- **Nghiệm thu:** nhiều request đồng thời vào slot/overlap chỉ một booking hợp lệ; booking chưa trả tiền/đã hủy không mở phòng học sai chính sách; notification retry không tạo lịch trùng.

#### Task 2.3 — Thanh toán và đối soát VNPAY

- **Hiện có nguồn:** VnpayController/Debt; chưa có payment API Python trong PickleIQ.
- **Việc làm:** lấy số tiền từ order/booking backend, không tin amount query từ client; tạo payment attempt/reference duy nhất; ký/verify callback đúng hợp đồng cổng; kiểm tra amount/currency/order/transaction/status và idempotency.
- **Đầu ra/file:** Core payment service/router/models, UI trạng thái/return, admin đối soát; outbox gửi xác nhận sau commit. Cấu hình sandbox/production riêng, không ghi secret vào log.
- **Nghiệm thu:** sandbox success/failure/pending/timeout, chữ ký sai/amount sai/order lạ/callback lặp hoặc đảo thứ tự, hai attempt cho một order; không cộng tiền/cấp quyền hai lần. Browser return không tự quyết định PAID.
- **Vận hành:** hoàn tiền/tranh chấp/công nợ cần workflow được chốt riêng, không nút admin sửa PAID tùy ý. Khi triển khai phải kiểm tra tài liệu nhà cung cấp hiện hành, không sao chép nguyên logic Java cũ.

#### Task 2.4 — Phòng học WebRTC

- **Nguồn:** SignalingHandler/WebSocketConfig và video-call UI; source có phòng nhận theo roomId, chưa đủ để coi là phân quyền đích.
- **Việc làm:** signaling FastAPI WebSocket với auth, booking membership/time window, giới hạn hai peer, offer/answer/ICE schema, reconnect/disconnect và thu hồi quyền; TURN/STUN cấu hình ngoài code.
- **Đầu ra/file:** Core webrtc router/room service, room UI dưới `frontend/src/booking/`, điều khiển camera/mic/device và lỗi mạng; không đồng nhất webcam tự tập với cuộc gọi HLV.
- **Nghiệm thu:** hai tài khoản đúng buổi gọi được qua hai mạng/TURN; tài khoản ngoài phòng, room đoán ID và token hết hạn bị chặn; đóng tab giải phóng media. Không khẳng định “độ trễ bằng 0”.

#### Task 2.5 — Quiz và lịch sử làm bài

- **Nguồn:** `Pickeball_AI_Quizz/quiz_generator.py`, ngân hàng Question/Option và learner UI.
- **Việc làm:** adapter theo provider/model cấu hình; topic/level/lỗi video, validate JSON/câu hỏi/đáp án/giải thích, HLV/admin duyệt ngân hàng; tạo attempt và chấm điểm server-side, lưu answer/version/history.
- **Đầu ra/file:** `services/quiz/`, Core quizzes/attempts APIs/models, learning quiz UI và admin ngân hàng câu hỏi. Không đưa correct answers xuống trước khi nộp; learner_id lấy từ quyền Core, không tin body từ browser.
- **Nghiệm thu:** tạo/duyệt/làm/nộp/chấm/đọc lại, request lặp không tạo điểm hai lần; provider lỗi/mất key/JSON sai có fallback ngân hàng đã duyệt hoặc thông báo đúng, không bịa quiz thành công.

#### Task 2.6 — Coaching → HLV duyệt → giao bài → tiến bộ

- **Hiện có:** metrics/coaching/tip feedback ở PickleIQ; chưa có assignment/coach review.
- **Việc làm:** xác nhận học viên là P nào, map metric/lỗi có confidence sang drill/lesson/topic; HLV xem bằng chứng/mốc, duyệt/sửa/từ chối rồi giao bài/quiz và thời hạn; lưu provenance và review history.
- **Đầu ra/file:** Core coaching_bridge/assignments/reviews, coach dashboard, learner lộ trình/tiến độ; báo cáo cũ và bài tập được gắn run/version cụ thể.
- **Nghiệm thu:** từ clip học viên đến đúng người chơi, đúng pha và bài tập; learner hoàn tất được, HLV theo dõi được; đổi video/role/report không gán nhầm người. Metric thiếu là null/chưa đủ dữ liệu, không biến thành nhận xét chuyên môn chắc chắn.

### 7.4. M3A — Webcam từ pickleball_coach

#### Task 3A.1 — API frame có phiên và quyền

- **Hiện trạng nguồn:** `/webcam/frame` nhận JPEG multipart `frame`, dùng processor global; không có session isolation hoàn chỉnh cho sản phẩm hợp nhất.
- **Việc làm:** tạo/đóng webcam session theo user, frame_idx/timestamp, hạn mức kích thước/tốc độ/TTL; context tracker theo session, pose/góc khớp/confidence, trả data overlay hoặc annotated frame theo contract.
- **Đầu ra/file:** `services/webcam/app/`, Core webcam gateway, schema frame/session. Không lưu ảnh camera mặc định nếu không cần cho lịch sử được người dùng chọn.
- **Nghiệm thu:** ảnh sai/trống/quá lớn từ chối, hai người dùng không xem/làm nhiễu phiên nhau, timeout/restart dọn session đúng. Đo latency p50/p95 và FPS trên máy đích trước khi nhận mục tiêu <50 ms.

#### Task 3A.2 — Giao diện tự tập

- **Nguồn:** WebcamStream hiện dùng interval khoảng 333 ms (~3 FPS); không có nghĩa đã đạt 20 FPS, cũng không bảo đảm một request đang chờ.
- **Việc làm:** chuyển component sang stack JSX hiện có hoặc thêm TS có kế hoạch; getUserMedia khi bật, một frame in-flight, bỏ frame cũ, cancel request, canvas/ảnh có tỷ lệ đúng và feedback confidence.
- **Đầu ra/file:** `frontend/src/practice/`, client webcam/session. Cleanup cả interval/request và media tracks khi stop/unmount; source hiện cleanup unmount chủ yếu timer nên cần hoàn thiện.
- **Nghiệm thu:** quyền camera bị từ chối, thiếu camera, đổi device, stop/rời trang/mạng mất/khôi phục; camera thật ngừng hoạt động và không tiếp tục gửi ảnh sau thoát.

#### Task 3A.3 — Cô lập tài nguyên webcam/video

- **Việc làm:** queue/session capacity, semaphore/backpressure, TTL và quota; cân nhắc CPU/service riêng cho webcam, không tải thêm model GPU vào engine không giới hạn.
- **Đầu ra/file:** cấu hình tài nguyên từng service, metrics latency/dropped frames/RAM/VRAM, UI “máy chủ đang bận” và admin health tổng hợp.
- **Nghiệm thu:** ít nhất 2 phiên webcam và một video nền không rò tracker/ảnh, không OOM; vượt capacity được từ chối/giảm tần suất rõ. Đo và chốt giới hạn theo thiết bị thực, không cam kết nhiều model đồng thời trên VRAM 4 GB khi chưa đo.

### 7.5. M3B — Forehand/Backhand từ PicklePal

#### Task 3B.1 — Model, quyền sử dụng và tiền xử lý

- **Thiếu hiện tại:** không thấy `new_pose_classifier.pth` và `pose_landmarker_lite.task` ở `pickle-pal/backend/ml/models/` hoặc `pickle-pal/ml/models/`; MediaPipe chưa cài trong venv engine. Chưa có model thì phần suy luận chưa đủ điều kiện thực hiện, vẫn có thể làm contract/dataset.
- **Việc làm:** lấy đúng model có quyền dùng/checksum/version hoặc huấn luyện lại bằng dữ liệu có quyền; xác minh lớp `[Backhand, Forehand]` và shape weights.
- **Tiền xử lý bắt buộc:** MediaPipe 33 landmarks chọn `[0,2,5,7,8,11,12,13,14,15,16,23,24,25,26,27,28]`, thêm neck trung điểm 11/12, thứ tự 18 điểm × 2 = 36 số, quy đổi 1280×720 và cách làm tròn theo source. COCO-17 của YOLO không thay trực tiếp được.
- **Đầu ra/file:** model manifest, service/adapter classifier, fixture đặc trưng; map crop về tọa độ gốc rồi về không gian huấn luyện, không nhân tọa độ crop như tọa độ toàn ảnh.
- **Nghiệm thu:** tensor đúng/không NaN, CPU/GPU cùng contract, pose thiếu trả Unknown/confidence thấp; load checkpoint đúng nguồn, không chạy file model tùy ý do user upload.

#### Task 3B.2 — Gắn một kết quả vào một contact

- **Việc làm:** chọn frame/window quanh contact và đúng bbox người đánh đã xác nhận, dùng ảnh gốc chưa vẽ overlay; vote/aggregate thành một dự đoán, lưu confidence/source/model/run.
- **Đầu ra/file:** `backend/app/adapters/shot_classifier.py`, điểm nối sau detect contacts trong `backend/app/pipeline.py`, schema kết quả classifier riêng và contact API/UI mở rộng.
- **Không làm:** không nhập toàn bộ MLInferenceService đọc video vào RAM, không đếm 50 frame quanh cú đánh thành 50 cú, không ghi Forehand lên `shot_side` trái/phải.
- **Nghiệm thu:** số contact không tăng vì classifier; đúng người trong video đôi, frame che khuất/pose sai/thiếu model là Unknown; rerun không nhân bản record và vẫn mở contact/report cũ.

#### Task 3B.3 — Kiểm định và mở tính năng

- **Việc làm:** nhãn HLV theo contact/người, tách trận/người/camera giữa train/tune/test; confusion matrix, macro-F1, coverage, precision của dự đoán được chấp nhận và phân tích tay trái/tay phải/occlusion.
- **Đầu ra/file:** dataset manifest, báo cáo validation có version, threshold/Unknown policy và quyết định bật flag.
- **Nghiệm thu:** ngưỡng WBS macro-F1 ≥0.80 là mục tiêu đề xuất cần chốt trên tập giữ riêng; báo cả coverage để không đạt F1 bằng cách bỏ gần hết dữ liệu. Thất bại thì giữ tắt/Unknown, không tự nhận đã tích hợp xong bằng một ảnh demo.

### 7.6. M3C — Chiến thuật, bình luận và highlight

#### Task 3C.1 — Điểm lợi thế tất định

- **Hiện có ở PickleIQ:** positioning metrics/match summary; đó chưa phải engine điểm chiến thuật của repo Chess.
- **Việc làm:** adapter dùng court coordinates đã calibration, player/team identity ổn định và contact thật; rule/weights có phiên bản và giải thích; loại random score, periodic giả cú, ngưỡng pixel cố định và suy team chỉ từ near/far sau đổi sân.
- **Đầu ra/file:** adapter/tactical evaluator trong engine hoặc service export, schema score/reasons/confidence/timebase và version result. Không coi điểm lợi thế là xác suất thắng hay điểm luật chính thức khi chưa kiểm định.
- **Nghiệm thu:** cùng input/config ra cùng score, đổi sân vẫn đúng team, thiếu calibration trả unavailable/null; HLV xem các ví dụ và duyệt cách giải thích/giới hạn.

#### Task 3C.2 — Biểu đồ/thanh lợi thế đồng bộ video

- **Việc làm:** thêm component theo thiết kế Studio, đọc score theo timestamp/frame/run; tên/màu team nhất quán với overlay, có thông tin thiếu dữ liệu và nguồn.
- **Đầu ra/file:** component dưới `frontend/src/studio/`, tactical API adapter và contract cache.
- **Nghiệm thu:** play/pause/seek/skip rally/rate/fullscreen đều đúng mốc; 30/60 fps/VFR đã ánh xạ không trượt thời gian; không đổ dữ liệu cả video dài vào UI nếu có thể chia đoạn.

#### Task 3C.3 — Highlight, lời bình, TTS và xuất file

- **Việc làm:** người dùng chọn hoặc hệ thống đề xuất pha có tiêu chí thật; lưu export request/run/selection, queue bền; dựng video/canvas overlay từ dữ liệu hiện có, sinh lời bình dựa trên sự kiện đã xác nhận, TTS theo ngôn ngữ/cấu hình.
- **Đầu ra/file:** `services/video-export/`, Core export APIs/jobs, UI tạo/theo dõi/tải và admin export queue; file audio/output theo ID riêng, không dùng một `commentary.mp3` dùng chung.
- **Chất lượng:** dùng FPS/timebase thật, timeline map khi cắt ghép, audio trim/mix/volume/codec/cleanup, đóng resource; timeout/cancel/retry/idempotency và hạn mức chi phí rõ.
- **Nghiệm thu:** tải được MP4 phát được với mốc/overlay/âm thanh đúng, request khác không đọc output nhau, mở lại sau restart; thiếu LLM/TTS vẫn có thể xuất clip không lời theo lựa chọn và báo rõ, không báo đã lồng tiếng khi chưa có.

### 7.7. M4 — Tính năng, triển khai và nghiệm thu toàn hệ thống

#### Task 4.1 — Feature flags và capabilities thật

- **Hiện có:** config riêng engine/LLM và danh sách module khai báo trong admin; chưa phải hệ flags 5 repo.
- **Việc làm:** mỗi module có configured/enabled/available/healthy/degraded tách rõ, backend capability API, UI/menu đồng bộ; ai được thay đổi flag và audit. Provider/model/secret kiểm tra readiness, không trả raw key.
- **Đầu ra/file:** config/capabilities Core, health service adapters, admin hệ thống; flag khóa cả API lẫn UI, không chỉ ẩn nút.
- **Nghiệm thu:** tắt từng module hoặc mất provider/model chỉ làm phần đó unavailable, video/report cũ vẫn đọc được; đang chạy job khi flag đổi có chính sách kết thúc/hủy rõ. Chỉ bật rộng sau validation tương ứng.

#### Task 4.2 — Compose, môi trường và vận hành

- **Việc làm:** MySQL volume/backup, Core, engine worker/SQLite/media, webcam/quiz/classifier/export theo profile, frontend/proxy/HTTPS và TURN nếu bật gọi video; secret management, health/readiness, migration job, log correlation và tài nguyên theo service.
- **Đầu ra/file:** `infra/compose*.yml`, Dockerfiles/lockfiles, cấu hình mẫu/proxy/runbook; nguồn frontend build có `/`, `/admin`, `/coach` và route mới fallback đúng, API route không bị SPA che lỗi.
- **Đo:** queue wait/p95 API, seconds per video minute, throughput, disk/quota, RAM/VRAM/OOM, LLM tokens/cost, export duration, webcam latency/dropped frames. Không hiển thị “100% sẵn sàng” chỉ dựa API liveness.
- **Nghiệm thu:** máy/môi trường sạch build và chạy theo hướng dẫn, clean auth import/login đạt (BUG-0024), không mở MySQL/engine private lên public; restart giữ dữ liệu, disk full/provider outage có báo lỗi và cleanup. Restore cả MySQL+SQLite+media+mapping đã được diễn tập, có RPO/RTO mục tiêu được chốt.
- **Mở rộng:** chỉ thêm Redis/Celery hoặc worker nhiều máy sau khi thiết kế lease/claim/idempotency/reconciliation và đo nhu cầu; không chạy nhiều Uvicorn worker với mỗi worker tự khởi tạo runner trên cùng DB như cách mở rộng mặc định.

#### Task 4.3 — Nghiệm thu E2E đầy đủ 5 repo

- **Chuẩn bị:** tài khoản learner A/B, coach được giao/không được giao, admin; clip đơn/đôi/đổi sân/che khuất/khác FPS, fixture thanh toán, TURN, providers và model có manifest.
- **Luồng chính:** learner login → booking/payment → upload tự phân tích → xem contacts/MLP/tactics → coach xem theo quyền/phòng học → duyệt/giao bài/quiz → learner luyện webcam → tạo/tải highlight → reload tất cả kết quả.
- **Luồng lỗi:** B xem A, coach không grant, token hết hạn/khóa/đổi role, retry cùng key, mất response/restart worker, callback lặp/sai, phòng giả, model/provider tắt, camera denied, hết dung lượng, job cancel và export đang dở.
- **Đầu ra:** checklist từng acceptance, kết quả API/UI/migration/benchmark/load/restore, dữ liệu test đã ẩn danh, log/version và video demo dùng được; ghi phần chưa đạt, không chỉ lưu một demo đẹp.
- **Điều kiện hoàn tất:** các chức năng bắt buộc của cả 5 repo chạy thật và có chứng cứ. Tắt module bằng flag là cơ chế giảm cấp, không là bằng chứng đã tích hợp module đó. Không yêu cầu Forehand Dink/Backhand Volley nếu chỉ có classifier hai lớp; mở rộng nhãn đó phải có task/dataset riêng.

## 8. Các việc bổ sung WBS cũ chưa mô tả đủ

Đây là nhóm công việc cần phân rã khi triển khai, **không phải ID task mới đã được cấp**. Gắn vào task phù hợp hoặc cấp `X.<NN>` tiếp theo khi mở hồ sơ, không tạo các task 0.3/admin trùng nhau.

| Nhóm bổ sung | Việc cần chuẩn bị | Gắn với / thời điểm |
| --- | --- | --- |
| Vòng đời tài khoản | Đổi mật khẩu, quên mật khẩu, email/OTP/token riêng người có hạn dùng và chống đoán, gửi email có retry; không tái sử dụng OTP global trong service tham chiếu. Đánh giá đăng xuất có thu hồi token hay chỉ xóa phía client; xử lý phiên theo chính sách. | Task riêng vì ngoài phạm vi ban đầu 0.3; trước phát hành cho người dùng thật. |
| An toàn upload và hạn mức | MIME/probe/filename, giới hạn size/duration/storage/concurrency, rate limit login/reset/upload/LLM, dọn tệp tạm, thông báo vượt giới hạn; policy chống spam/chi phí. | 1.2, 1.3, 4.2; admin quota mở theo API thật. |
| Thông báo nghiệp vụ | Booking đổi/hủy, payment, analysis/report/export xong, bài tập mới; outbox/retry/dedupe và hộp thư thông báo. | 2.2/2.3/2.6 và phần bổ sung được cấp task khi bắt đầu. |
| Xác nhận người chơi | Gắn tài khoản với P1–P4 có người xác nhận; tách team identity khỏi phía sân. | 1.1/1.6/2.6, sau khi xử lý X.23. |
| Tính trung thực kết quả | Phân biệt contact detector với cú chạm xác nhận, score suy luận với điểm chính thức; không suy lỗi NVZ chỉ từ homography nếu thiếu sự kiện/nhãn. Giữ null/confidence/source. | 0.5, 2.6, 3B/3C và cập nhật tài liệu thuyết trình. |
| Export có phiên bản | JSON hiện có là export của PickleIQ; muốn chứng nhận theo chuẩn bên ngoài cần schema/test tương ứng. Signed download, quyền thu hồi, retention, artifact cleanup. | X.24/1.5/3C.3, không coi export JSON là đã có highlight MP4. |
| Data retention/xóa tài khoản | Xác định dữ liệu nào lưu mềm, lịch sử học/giao dịch/audit cần giữ, ai được xóa video/kết quả và ảnh hưởng quyền chia sẻ; review trước thao tác phá hủy. | 0.2/1.6/admin/vận hành; có backup/restore. |
| CI và quản lý phiên bản | Lint/import/contract/test/build theo service, migration smoke, image scan theo quy trình, benchmark khi đổi CV; bản phát hành gắn commit+config+model checksum, không chỉ HEAD cũ khi working tree còn nhiều sửa đổi. | 0.1/0.4/4.2/4.3. |
| Hướng dẫn vận hành/sử dụng | Chạy local/clean install, tạo admin không mật khẩu mặc định, thêm HLV, giới hạn dịch vụ, lỗi thường gặp, backup/restore và quy trình hỗ trợ. | Mỗi mốc cập nhật tài liệu, tổng hợp ở 4.2/4.3. |

## 9. Trang admin sau khi tích hợp đủ

| Mục | Đã có / cần thêm | Dữ liệu và thao tác đích |
| --- | --- | --- |
| Tổng quan | Có Mốc A; cần số liệu Core/service thực. | Người dùng, analysis/jobs/errors, booking/payment, queue/capacity/cost theo khoảng thời gian; phân biệt số lịch sử với số active. |
| Tài khoản và HLV | Có list/role/lock; thêm coach profile/approval/relations. | Duyệt chứng chỉ, cấp/thu hồi role/grant, phân công HLV, lịch sử thay đổi và session revoke; không tự khóa admin cuối. |
| Video và analysis | Có metadata/player/jobs local; thêm Core analysis/run. | Owner/share/booking/run/model, lỗi có phân loại, cancel/retry worker thật, quota, kiểm tra artifact cũ; không xóa dữ liệu hàng loạt mặc định. |
| Nội dung học tập | Chưa. | Course/module/lesson/drill, nháp/xuất bản/lưu trữ, tag metric/topic, quyền học. |
| Quiz | Chưa. | Ngân hàng câu hỏi, duyệt quiz sinh AI, đáp án/giải thích/phiên bản và chất lượng; không sửa lịch sử attempt âm thầm. |
| Lịch/phòng học | Chưa. | Booking, lịch HLV, đổi/hủy có lý do, membership và trạng thái phòng; không xem camera/mic riêng tư mặc định. |
| Thanh toán | Chưa. | Order/attempt/callback ledger, đối soát, lỗi và quy trình hỗ trợ; không chỉnh số tiền PAID bằng form thông thường. |
| Webcam | Chưa. | Session counts/latency/capacity và lỗi; không có quyền tự bật/xem camera học viên. |
| Model/chất lượng | Có model registry engine một phần; thêm manifest/validation cho module mới. | Phiên bản/checksum/license, shadow/validation/promotion có kiểm chứng, không tùy tiện tải/thi hành model từ UI. |
| Chiến thuật/export | Chưa. | Rule/model version, export queue, lỗi audio/renderer/provider, retry/retention/download ACL và chi phí. |
| Cấu hình/audit | Có audit account/jobs và settings LLM; mở rộng service capabilities. | Flags/config không nhạy cảm, cấu hình provider qua kênh an toàn, lịch sử actor/action/target/reason/result/correlation; không trả secret/password hash/token. |

Mở rộng admin cùng lúc hoàn thành từng module 2.x/3.x/4.x; không làm trước các màn CRUD giả rồi tính là đã có LMS.

## 10. Bạn cần chuẩn bị gì?

### 10.1. Quyết định sản phẩm

- Xác nhận default: learner tự upload/phân tích; admin đặt giới hạn, HLV duyệt nhận xét/bài tập. Manual approval upload nếu có chỉ áp dụng theo nhóm/chính sách cụ thể.
- Danh sách chức năng bắt buộc để demo MVP và để gọi là “đủ 5 repo”; mặc định kế hoạch này yêu cầu LMS + video + webcam + classifier + tactics/highlight, không bao gồm các mục sắp ra mắt ngoài pickleball.
- Quy tắc HLV được xem video khi booking hủy/kết thúc; learner có thể thu hồi share thế nào; giới hạn quyền comment/edit/process/delete.
- Chính sách lịch, timezone, gói/giá, thanh toán/hủy/hoàn, retention và hạn mức video/LLM/export.
- HLV hoặc người gắn nhãn để xác nhận người chơi, các pha/cú đánh, nội dung học và chất lượng lời khuyên.

### 10.2. Dữ liệu và tài sản

- Video có quyền sử dụng, clip đơn/đôi/đổi sân/che khuất, nhãn rally/player/contact/Forehand/Backhand; split theo trận/camera và checksum.
- Hai model PicklePal còn thiếu và nguồn/license/checksum; checkpoint YOLO/TrackNet hiện có cũng cần manifest và kiểm chứng phù hợp.
- Khóa học/bài tập/quiz có quyền dùng, tag theo lỗi và cấp độ; bộ fixture account/session/order sạch thay seed rỗng.
- Bộ snapshot dữ liệu hiện tại có thể khôi phục, gồm DB+media+mapping; không đưa dữ liệu cá nhân và file nặng vào Git.

### 10.3. Hạ tầng và dịch vụ

- MySQL development/test tách dữ liệu thật; dung lượng volume và backup; môi trường riêng theo service.
- SMTP, VNPAY sandbox, STUN/TURN, provider LLM/quiz/TTS khi bật module; khóa chỉ đặt phía server và cấu hình mẫu không chứa khóa thật.
- FFmpeg/encoder cho export; domain/HTTPS/reverse proxy nếu đưa ra ngoài localhost, S3/worker chỉ khi chọn topology đó.
- Profile phần cứng đo thực tế. Máy trong tài liệu cũ là RAM 8 GB/GPU 4 GB, chưa được đo lại trong audit này; không chạy toàn bộ stack/model cùng lúc rồi kỳ vọng tài nguyên vô hạn.
- Chưa ấn định thời hạn hay dự toán tiền từ các con số thuyết trình cũ. Sau baseline, ước lượng theo từng task, tải clip, nhân sự và dịch vụ thực tế; không cần mua nâng cấp trước khi có số đo.

## 11. Danh sách việc nên làm ngay, theo thứ tự

1. **Hoàn tất 0.3 hiện có:** audit quyền và dữ liệu cũ/local/S3; hoàn thiện hồ sơ còn thiếu. Phần S3 chưa có môi trường thì ghi thiếu điều kiện, không tự đánh dấu đã đạt.
2. **Nghiệm thu các lỗi lõi đang mở:** X.23, X.25, X.26, X.27 và đối soát BUG-0016 với X.24. Đặc biệt xác nhận P-ID đúng trước khi gán bài cho học viên.
3. **0.1 + 0.4:** chốt cấu trúc trong PickleIQ, license/source manifest, môi trường/lockfile và sửa BUG-0024 để clean install/image không phụ thuộc máy đã cài thủ công.
4. **0.5:** đo baseline sau các sửa lõi, lưu dataset/config/version và ngưỡng chất lượng.
5. **0.2 + phần chuyển Core của 0.3:** dựng MySQL/Alembic, dry-run import account/profile/audit/mapping; chốt danh tính/grants/quan hệ HLV.
6. **1.1 + quyền 1.6 trước khi mở upload:** mapping/idempotency và policy; sau đó 1.2/1.3/1.4/1.5 để đi hết Core → engine → Studio tự động, reload và media an toàn.
7. **2.1 → 2.2 → 2.3 → 2.4/2.5 → 2.6:** nối học tập/lịch/thanh toán/phòng/quiz rồi khép kín giao bài và tiến bộ; bổ sung admin theo module.
8. **3A/3B/3C:** chuẩn bị model/dataset sớm; lần lượt nghiệm thu webcam, classifier và chiến thuật/export trên contract chung.
9. **4.1/4.2/4.3:** các nền móng đã làm từ đầu được hoàn thiện, chạy full E2E/load/restore và phát hành cho nhóm nhỏ trước mở rộng.

Giữ thứ tự trong từng hồ sơ task: ANALYZING → PLAN_READY → IN_PROGRESS → IN_REVIEW → DONE. Có code, có menu, cài thư viện, hoặc có một đoạn demo đều chưa thay thế tiêu chí nghiệm thu.

## 12. Phạm vi rà soát và cách đọc bằng chứng

- Đã đọc hướng dẫn workspace/PickleIQ, mẫu task, TASK_STATUS, BUGS, 0.3, X.29, AuthScreen và các task có phụ thuộc/bug đang dở, X.18/X.24, changelog/decisions; đối chiếu kế hoạch/WBS/công nghệ và hai báo cáo luồng/kỹ thuật trong `D:/pick1/docs/`.
- Đã đối chiếu entrypoint, router/schema/dependency, media/auth/admin, pipeline/contacts/contracts và điều hướng Studio của PickleIQ; nguồn LMS entity/controller/service/signaling/quiz/frontend manifest; webcam backend/component/requirements; PicklePal classifier/inference; Chess evaluator/server/renderer/TTS/requirements và giấy phép tìm thấy.
- Đã đọc Git HEAD/working tree, metadata interpreter/package, kiểm tra tồn tại các path model/baseline/Alembic/Compose và truy vấn đếm SQLite chỉ đọc. Không đọc `.env`/secret, không xuất danh tính/mật khẩu người dùng.
- Không tuyên bố đã đọc mọi binary, video, trọng số, notebook cell hay toàn bộ dòng mã của 5 repo. Phạm vi audit là tài liệu được nêu và các điểm nối triển khai liên quan; khi thực thi từng task phải đọc toàn bộ module/test tương ứng trước code.
- Không chạy lại build/test/GPU/benchmark/S3/VNPAY/TURN trong lần lập kế hoạch này. Bằng chứng kiểm tra cũ chỉ ghi đúng theo hồ sơ, không nâng thành kết quả kiểm tra mới.
