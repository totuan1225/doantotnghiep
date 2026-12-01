# Sổ bug PickleIQ

## BUG-0030 — Đường bóng bị đứt và còn hiển thị sau khi pha kết thúc

- Ngày: 2026-12-01. Mức độ: trung bình, độ đúng overlay. Trạng thái: `CLOSED`, đã qua `VERIFIED` bằng fixture, clip thật và Chrome trước khi đóng. Task: [X.34](../tasks/X.34.md).
- Người dùng báo đường bóng mất từng đoạn, hình thức chưa rõ và có pha kết thúc nhưng đường vẫn hiện. Chưa có frame cụ thể trong báo cáo mới; cần chốt source frame bằng audit clip thật, đầu tiên `vdpick6.mp4`.
- Bằng chứng từ mã: chế độ toàn video truyền `skipSegments=null`, khiến giới hạn đường bóng trong VideoPreview thành vô hạn; renderer/sanitizer chỉ nối gap <=4 frame và vệt cố định 24 frame; cache không tải chunk trước khi seek lạnh tới biên chunk. Đây là các điều kiện lỗi xác định trong mã, chưa phải kết luận mọi khoảng mất đều do frontend.
- Mong đợi: đường chỉ trong khoảng bóng sống ở cả hai chế độ; nối ngắn có bằng chứng, không nối sai/qua pha; đầu rõ, đuôi gọn và mờ dần.
- Kế hoạch: baseline theo frame, tách overlaySegments khỏi auto-skip, sửa cache và thời lượng theo fps, render có phân biệt nối ước lượng, kiểm tra ball_end_frame nếu còn lỗi; nghiệm thu clip thật và fixture biên. Chưa sửa/publish dữ liệu.
- Bản sửa: overlaySegments/ballSpans độc lập playback, cache lấy đuôi chunk trước, vệt 0,55 giây và nối gap có kiểm soát tối đa 0,20 giây theo fps; nét liền/đứt phân biệt quan sát/nối, một marker và đuôi mờ. Ball end null fallback đúng, merge/padding không xóa gap bóng sống.
- Xác minh: raw tại 1934 còn bóng nhưng sau mốc API 1933 không còn nét/marker ở cả hai chế độ; 1370/1385 khắc phục đứt do giới hạn 4 frame. Chrome 28 ca frame/mode/viewport, 3 tốc độ và fullscreen thật đạt, `/testing` smoke đạt; node fixtures + build PASS. Toàn bộ 14.384 overlay entry không đổi. Không cam kết nối mất dấu dài hoặc khắc phục mọi lỗi detector bằng renderer.

## BUG-0029 — Backend reload làm frontend dev npm dừng trên Windows

- Ngày: 2026-12-01. Mức độ: trung bình, môi trường dev. Trạng thái: `OPEN`. Task tiếp theo: [X.33](../tasks/X.33.md); phát hiện khi review X.32.
- Tái hiện đã quan sát: chạy hai server qua concurrently, sửa module Python, log WatchFiles báo reload rồi các tiến trình npm/cmd in `Terminate batch job (Y/N)?`; frontend thoát code 1, cổng 5173 ngừng đáp ứng trong khi backend có thể khởi động lại.
- Chưa kết luận nguyên nhân hệ điều hành; nghi tín hiệu console/process group và shell lồng nhau. Cần trace riêng thay vì sửa tùy tiện workflow deploy trong task tracking.
- Cách làm việc hiện tại: chạy frontend/backend trong phiên riêng, kiểm tra HTTP trước browser. Không sửa script dev trong X.32; cần nghiệm thu vòng reload/stop trong X.33.

## BUG-0028 — Thiếu box người thật trong sân tại pha 7 của vdpick6.mp4

- Ngày: 2026-12-01. Mức độ: cao với độ đầy đủ tracking và số liệu người chơi. Trạng thái: `CLOSED`, đã qua `VERIFIED` bằng GPU/source frames, dataset và browser trước khi đóng. Task: [X.32](../tasks/X.32.md), liên quan X.23/X.27.
- Tái hiện: ảnh người dùng ở frame 3455 (1:55.17) và 3539 (1:57.95) vẫn thấy người sân xa bên phải nhưng thiếu box/nhãn. SQLite hiện tại và snapshot trước repair đều chỉ lưu P1/P2/P3, không có unidentified detection ở hai mốc này; các frame sát hai mốc cũng thiếu.
- Mong đợi: người trong sân có box/ID đúng khi đủ bằng chứng; không thêm người giả, không nhận khán giả để lấp đủ bốn người.
- Nguyên nhân chưa xác minh: cần raw detector/ByteTrack/filter trace để phân biệt detector bỏ sót, polygon exclusion hoặc court/ankle filter loại nhầm. Không đủ dữ liệu để quy toàn bộ cho ngưỡng identity.
- Audit CUDA 2026-12-01: raw predict 1920/conf 0,25 tại 3455 chỉ có 3 người hợp lệ; hạ conf 0,10 vẫn không thấy P4. Tại 3539 raw predict có đủ 4 người, P4 confidence 0,827 nhưng overlay cũ chỉ có 3. Đã đọc callback tracking trong bản Ultralytics cài local: khi đã có track, callback giữ `result[idx]` theo danh sách track xác nhận, làm mất raw detection chưa được nối. Bản sửa sẽ chạy predict và nối ByteTrack riêng, giữ raw detection chưa xác nhận; thêm far-ROI recovery cho trường hợp raw detector thiếu.
- Kế hoạch: audit đúng frame, sửa lớp làm mất người, thử ROI sân xa khi cần, nối lại identity gốc, xử lý lại pose và các kết quả phụ thuộc trên staging. P? là trạng thái uncertainty riêng; có thể bỏ chữ trên UI nhưng không xem đó là sửa detection. Chưa thay mã/kết quả.
- Bản sửa đã áp dụng 2026-12-01: raw predict + ByteTrack riêng giữ detection mới, far ROI có đệm đầu/thân và chống crop nửa người/duplicate; giữ margin sân, kiểm tra confidence mắt cá và continuity có bằng chứng box độc lập. Bản staging v8 đã được publish theo snapshot. Frame 3455/3539 đều có box/ID P4 áo xanh, không dùng box dự đoán để nghiệm thu.
- Review: 115 test liên quan PASS, fixtures/build PASS, Chrome canvas ở 3455/3539/1390 đủ P1–P4 và không P?; reload đúng revision `d63f83510c30cfaf`. Pha 7 có P4 159→333/370 frame; toàn clip đủ bốn box 7.319→12.000/14.384 frame. Giữ ball/world/events và geometry source, tạo lại 522 contact và coaching local; có backup/rollback. Không suy độ phủ thành cam kết 100% nhận diện đúng trên mọi frame chưa có nhãn độc lập.

## BUG-0027 — Hai fixture coaching chưa khớp hành vi bảo đảm độ phủ player của X.28

- Ngày: 2026-12-01. Mức độ: thấp, xác minh hồi quy. Trạng thái: `OPEN`. Phát hiện khi kiểm tra [X.23](../tasks/X.23.md); hành vi liên quan [X.28](../tasks/X.28.md).
- Tái hiện: chạy `pytest backend/app/rallyanalysis/tests/test_coaching.py -q`; hai ca `test_build_report_degrades_gracefully_when_llm_fn_returns_empty` và `test_build_report_warns_when_llm_drops_all_real_flagged_candidates` chờ `tips=[]`, nhưng code hiện có tạo một template gắn ứng viên hợp lệ khi LLM bỏ hết. Các hàm này không dùng tracker; `coaching.py` không được sửa trong X.23 lần này.
- Mong đợi: xác định và kiểm tra đúng hợp đồng phân biệt ứng viên lỗi/praise/filler, độ phủ X.28 và log cảnh báo. Kế hoạch xử lý: đối chiếu X.28 trước khi cập nhật fixture hoặc điều kiện eligibility, không thay hành vi coaching chỉ để làm xanh test danh tính.
- Kết quả kiểm tra mở rộng: 152 passed, 2 failed; lỗi đã tồn tại trong phần coaching ngoài phạm vi thay đổi danh tính. Không coi bộ kiểm thử mở rộng là PASS.

## BUG-0026 — Khoảng chờ giao bóng 1:13–1:19 bị giữ thành pha phân tích

- Ngày: 2026-11-30. Mức độ: cao với độ đúng cắt pha. Trạng thái: `CLOSED`, đã qua `VERIFIED` bằng clip thực, API, tests và Chrome trước khi đóng. Task: [X.25](../tasks/X.25.md), bổ sung ranh giới/pha giả bên cạnh BUG-0017.
- Tái hiện: clip 515 giây `90ab745f4a46448e8b777a815a262de1`, kết quả có segment frame 2197–2357 (73.23–78.57 giây), người chơi còn đi về vị trí/chờ giao bóng.
- Bằng chứng: đã xem montage video gốc 70–92 giây ở `data/debug/x25-start-review/source-70-92.jpg`. Record refine có mean_p_live=0.5197, serve_gate_score=0.5484; dữ liệu không có crossing quan sát được trong segment, chỉ bounce/hit ở phía far. Pha kế tiếp 79.73–88.83 giây có 4 crossing. Cả clip hiện có 25 segment.
- Nguyên nhân sơ bộ: record qua ngưỡng classifier/serve gate nhưng active-play chỉ thấy một run bóng trong sân và giữ nguyên; chưa có bước loại segment có bằng chứng live yếu và bóng chỉ ở một nửa sân. World/điểm nội suy không đủ chứng minh pha đã bắt đầu.
- Kế hoạch: bộ xác minh dùng chung cho ranh giới tự động, chỉ loại trường hợp có đủ điểm quan sát một phía, điểm live yếu và không có crossing/serve-fault có bằng chứng; dữ liệu thiếu/pose-only giữ fallback. Đồng bộ API/refined, readiness và frontend fallback để không hồi sinh vùng đã bị loại; giữ vùng người dùng vẽ/nhãn tay. Kiểm tra tất cả segment clip báo lỗi, clip tham chiếu khác, test hồi quy và API/UI.
- Bản sửa: helper dùng chung lọc candidate live yếu bằng quan sát thật; API/readiness nhất quán và giữ ID ordinal của các pha còn lại. API thêm `excluded_rallies` ở mức segment, kể cả một record có cả đoạn chờ lẫn pha hợp lệ. Studio/ResultsScreen ẩn riêng feedback thuộc vùng bị loại; loader không fallback vào vùng xác định non-play. Không sửa nhãn/media/refine/report đã lưu hoặc tự gọi LLM.
- Xác minh/review 2026-11-30: **32 pytest passed**, adapter fixtures PASS, build PASS. Đối chiếu 9 clip chỉ loại đúng frame 2197–2357 của clip báo lỗi (**25 → 24**), các ranh giới khác và 8 clip còn lại không đổi. Chrome trên bản backend cuối: 24 nút pha, 7 nhận xét (ẩn tip cũ 78.03 giây, có thông báo), nút pha kế tiếp seek 79.753 giây, chọn mốc AI seek hợp lệ; `/testing` mở được và đọc chung API trả 24 segment. Bằng chứng local tại `data/debug/x25-start-review/`; hồ sơ X.25 ghi lệnh và giới hạn kiểm chứng. BUG-0017 vẫn chưa đóng.

## BUG-0025 — Pass 2 gọi cửa sổ xử lý là pha bóng, gây nhầm số lượng kết quả

- Ngày: 2026-11-30. Mức độ: thấp, gây hiểu nhầm UI. Trạng thái: `OPEN`. Luồng liên quan được tạo ở [X.18](../tasks/X.18.md); cần hồ sơ sửa UI riêng khi triển khai, lần này chỉ giải thích và ghi nhận.
- Tái hiện: clip dài khoảng 515 giây, màn hình Pass 2 ghi 5 pha nhưng kết quả ghi 25 pha.
- Bằng chứng đọc dữ liệu đã lưu: có 5 Pass 1 windows, 19 refine records, sau active-play trimming có 25 segment. Năm window lần lượt chứa 2/9/5/8/1 segment. Không chạy lại CV hoặc sửa dữ liệu phân tích.
- Nguyên nhân: `Pass2Step` ở `frontend/src/studio/PipelineWorkflow.jsx` đếm `sections` (window) và gắn nhãn Pha; `buildRallySegments`/workspace hiển thị các refined segments con và cũng gọi Pha.
- Mong đợi: UI phân biệt khoảng xử lý và đoạn/pha được nhận diện sau lọc; không hứa mỗi segment đã là một rally đúng nhãn chuẩn.
- Kế hoạch sửa khi triển khai: ghi rõ số khoảng tracking và số pha sau lọc, giữ được quan hệ window → segments, kiểm tra ca 5 → 25 và ca một window nhiều segment. Không thay thuật toán cắt chỉ để ép hai số bằng nhau.

## BUG-0024 — Recipe Docker CUDA chưa khai báo dependency của auth và LLM mới

- Ngày: 2026-11-30. Mức độ: cao đối với triển khai image mới. Trạng thái: `OPEN`. Phát hiện khi rà soát [X.30](../tasks/X.30.md); phần xử lý thuộc 0.4/4.2 trong kế hoạch tích hợp.
- Bằng chứng tĩnh: `Dockerfile` chỉ cài `backend/requirements_cuda.txt`; manifest này chưa có PyJWT, pwdlib/Argon2 và openai, trong khi `main.py` nạp auth/admin, `security.py` import jwt/pwdlib và lớp LLM mới dùng openai. `requirements.txt` đã có các thư viện đó nhưng không được Dockerfile này cài.
- Tái hiện cần thực hiện: build image clean theo Dockerfile, kiểm tra import/startup auth và gọi health/login. Chưa build image trong task rà soát nên chưa ghi nhận kết quả chạy lỗi thực tế; venv local có package không chứng minh image có package.
- Mong đợi: recipe cài đầy đủ dependency trực tiếp, khóa phiên bản tương thích, image clean khởi động và đăng nhập được.
- Kế hoạch sửa: đồng bộ dependency dùng chung giữa manifest local/CUDA, kiểm tra các import mới và build/smoke image trong task 0.4/4.2; giữ dữ liệu/volume và có rollback image trước. Không sửa code/manifest ở X.30.

## BUG-0023 — Admin đăng nhập tại trang gốc vẫn vào giao diện người dùng

- Task: [X.29](../tasks/X.29.md). Ngày: 2026-11-30. Mức độ: vừa. Trạng thái: `CLOSED` sau `VERIFIED` bằng Chrome.
- Tái hiện: đăng nhập tài khoản ADMIN ở `/` hoặc mở lại `/` với phiên admin hợp lệ; ảnh người dùng cho thấy Studio, có nút Quản trị nhưng không tự mở dashboard.
- Nguyên nhân: AppRoot chọn mode từ URL; cả login và khôi phục phiên chỉ gọi setUser, không điều hướng theo role. Mong đợi: admin vào `/admin` khi xác thực ở trang gốc, learner ở `/`, deep link `/testing` và `/admin` vẫn hoạt động.
- Kế hoạch: dùng chung callback chấp nhận phiên để replace URL gốc thành `/admin` với ADMIN; cho phép admin chủ động bấm Về ứng dụng trong cùng phiên. Kiểm tra build và luồng login/khôi phục/deep link trên Chrome bằng DB tạm.
- Bản sửa: AppRoot dùng acceptSession cho cả login và `/auth/me`; ADMIN tại URL gốc được chuyển `/admin` trước khi mount Studio. Không thay dữ liệu/API.
- Xác minh: `npm.cmd run build` PASS; Chrome headless trên DB tạm PASS 7 luồng: admin login ở `/`, khôi phục session ở `/`, deep link `/testing`, deep link `/admin`, chủ động quay về Studio, learner ở `/`, non-admin bị từ chối `/admin`; không có lỗi runtime.

## BUG-0022 — Chuyển sang admin làm tháo giao diện phân tích đang mở

- Task: [X.29](../tasks/X.29.md). Ngày: 2026-11-30. Mức độ: vừa. Trạng thái: `CLOSED` (đã qua `VERIFIED` với Chrome).
- Tái hiện qua review: AppRoot trả về AdminApp sớm khi mode=admin; React unmount Studio và làm mất trạng thái màn hình đang mở khi quay lại. Mong đợi: giữ phiên làm việc Studio khi chuyển giữa các khu vực trong cùng trang.
- Kế hoạch sửa: render admin cùng cây giao diện, giữ Studio/testing đã được mở dưới wrapper display:none; không khởi tạo Studio khi mở trực tiếp `/admin`.
- Bản sửa và xác minh: AppRoot theo dõi workspaceVisited và giữ nguyên cây Studio/testing đã mở. Chrome CDP xác nhận cùng DOM node Studio sau khi mở Quản trị và history.back; build đạt.

## BUG-0021 — Danh sách video admin lỗi SQL khi phân trang

- Task: [X.29](../tasks/X.29.md). Ngày: 2026-11-30. Mức độ: vừa. Trạng thái: `CLOSED` (đã qua `VERIFIED` với API tests và Chrome).
- Tái hiện: chạy `pytest app/tests/test_admin.py`, ca `test_lists_filters_pagination_details_and_no_private_columns`; gọi `GET /api/admin/videos` với admin.
- Thực tế: SQLite báo `ambiguous column name: id` do join users/videos và ORDER BY id không có tên bảng. Mong đợi: HTTP 200 và danh sách phân trang.
- Kế hoạch sửa: định danh bảng cho ORDER BY của các query join; chạy lại cả bộ admin/auth trước khi đóng.
- Bản sửa và xác minh: query join định danh alias bảng hoặc bọc thành subquery có tên cột duy nhất. Bộ admin/auth 14 tests đạt; Chrome mở danh sách video và phát video đạt.

Ghi mỗi bug thành một mục `BUG-NNNN` ngay khi phát hiện. Giữ các mục đã đóng để tra cứu và liên kết với hồ sơ task.

```markdown
## BUG-NNNN — Tên bug

- Ngày phát hiện, mức độ ảnh hưởng và trạng thái
- Task liên quan và luồng hoặc file xảy ra lỗi
- Bước tái hiện, kết quả thực tế và kết quả mong đợi
- Nguyên nhân nếu đã xác định và kế hoạch sửa
- Bản sửa và kết quả kiểm tra hồi quy
- Ngày xác minh và đóng
```

## BUG-0020

Nhận xét AI không có mốc nào cho một người chơi dù người đó có ứng viên lỗi hợp lệ trong shortlist.

- Phát hiện ngày 2026-11-27 từ `original1.1.mp4` (`b24a034c36b5437090a2e7f1b274df89`). Mức độ ảnh hưởng: trung bình. Trạng thái: `CLOSED` (2026-11-27).
- Task liên quan: [X.28](../tasks/X.28.md). File: [coaching.py](../../backend/app/rallyanalysis/coaching.py).
- Tái hiện: `/coaching-debug` trả về 15 ứng viên đã chọn, gồm P4=2; báo cáo đã lưu có 8 timestamp tips nhưng P4=0. Phần `general_feedback` có đủ 4 người.
- Nguyên nhân: model được phép tự bỏ ứng viên và hướng dẫn độ phủ chỉ là chỉ dẫn prompt. Hậu xử lý chấp nhận thiếu độ phủ, dù còn ứng viên lỗi đủ điều kiện.
- Bản sửa: `_ensure_player_tip_coverage()` ưu tiên một ứng viên lỗi cho mỗi người chơi đủ điều kiện; nếu model bỏ các ứng viên đó, dùng template category hiện có, rồi lấp các vị trí còn lại theo thứ hạng, trong giới hạn 8 tips và không trùng giây.
- Xác minh: báo cáo live của `original1.1.mp4` tạo lại thành công, có 8 mốc (P1=3, P2=2, P3=2, P4=1); GET xác nhận lưu đủ P1–P4 và 8 giây khác nhau. `py_compile` thành công.
- Đóng ngày 2026-11-27 trong task [X.28](../tasks/X.28.md).

## BUG-0001

Script xác minh tích hợp frontend kỳ vọng mốc tua cũ.

- Phát hiện ngày 2026-11-19 khi thử lệnh trong hồ sơ X.01. Trạng thái `CLOSED` (đóng ngày 2026-11-19). Lỗi làm dừng script xác minh tích hợp. [Task xử lý X.02](../tasks/X.02.md)
- Tái hiện từ Git root của PickleIQ bằng `node frontend/verify-pickleiq-integration.mjs`. Assertion ở dòng 57 kỳ vọng `12.4` giây và nhận `11.4` giây. [Assertion](../../frontend/verify-pickleiq-integration.mjs#L57)
- Nguyên nhân: Adapter có chủ đích tua sớm `SEEK_BUFFER_S = 1.0` giây (`Math.max(0, seconds - 1.0)`) để người dùng quan sát diễn biến trước thời điểm tiếp xúc/phản hồi, trong khi nhãn hiển thị vẫn giữ `sourceTimestampSeconds = 12.4`. Assertion trong test fixture viết trước đây so sánh nhầm giá trị trả về của `resolveFeedbackSeekSeconds` với mốc thời gian sự kiện thay vì mốc tua đệm. [Logic tua video](../../frontend/src/pickleiq/processingAdapter.js#L490)
- Bản sửa: Cập nhật assertion tại `frontend/verify-pickleiq-integration.mjs` kiểm tra rõ `sourceTimestampSeconds === 12.4` và `resolveFeedbackSeekSeconds === 11.4`; thêm test case biên kiểm tra mốc đầu clip `timestamp_s = 0.5` -> kết quả tua bằng `0`.
- Kết quả kiểm tra xác minh:
  - `node frontend/verify-pickleiq-integration.mjs` -> Pass (exit code 0).
  - `node frontend/verify-overlay-draw.mjs` -> Pass (exit code 0).
  - `npm --prefix frontend run build` -> Pass (exit code 0).
- Xác minh và đóng: 2026-11-19 trong task X.02.

## BUG-0002

Thiếu bảng tip_feedback gây lỗi 500 khi tạo coaching report.

- Phát hiện ngày 2026-11-19 khi người dùng phân tích video `8608e9341d8e414c880ea4233354f9bd`. Trạng thái `CLOSED` (đóng ngày 2026-11-19). [Task xử lý X.03](../tasks/X.03.md)
- Tái hiện: Gọi `POST /api/rally-analysis/{video_id}/coaching-report`. Backend ném `sqlite3.OperationalError: no such table: tip_feedback` tại `backend/app/rallyanalysis/coaching.py:1837`.
- Nguyên nhân: Bảng `tip_feedback` bị thiếu trong `SCHEMA` ở [backend/app/db.py](../../backend/app/db.py).
- Bản sửa: Bổ sung định nghĩa `CREATE TABLE IF NOT EXISTS tip_feedback` vào `SCHEMA` và `VIDEO_SCOPED_TABLES` trong `backend/app/db.py`; thêm xử lý lỗi phòng thủ `try...except` trong `_tip_feedback_history()` tại `backend/app/rallyanalysis/coaching.py`; chạy `db.init_db()` tạo bảng và khởi động lại backend.
- Kết quả kiểm tra:
  - Bảng `tip_feedback` đã được tạo đầy đủ trong `data/app.db`.
  - Gọi lại `POST /api/rally-analysis/8608e9341d8e414c880ea4233354f9bd/coaching-report` và `GET` đều thành công (HTTP 200 OK), trả về báo cáo phân tích đầy đủ.
- Xác minh và đóng: 2026-11-19 trong task X.03.

## BUG-0003

Pass 2 rơi vào trạng thái bế tắc "NO USABLE RALLIES REMAINED" khi bộ lọc tự động từ chối toàn bộ ứng viên rally.

- Phát hiện ngày 2026-11-20 khi người dùng phân tích video `502c4bf90ce74db69859fc87b5814ecc` (`vid pcik2.mp4`). Trạng thái `CLOSED` (đóng ngày 2026-11-20). [Task xử lý X.06](../tasks/X.06.md)
- Tái hiện: Video có 6 ứng viên rally từ Pass 1, người dùng xác nhận duyệt sang Pass 2. Khi `refine` chạy, 4 ứng viên bị loại vì `< 2.5s` (`too_short`), 2 ứng viên bị loại bởi `serve_gate` do thiếu bóng bay qua lưới có hướng ngay sau cú đánh phát (`no_serve`). Kết quả `keptSections.length === 0`, kích hoạt màn hình lỗi với duy nhất 2 lựa chọn "Retry Pass 2" và "Return home", làm người dùng bị mắc kẹt không thể tiếp tục vào bước phân tích cầu thủ dù Pass 2 đã track đầy đủ 4 người chơi và có 394 cú đánh.
- Nguyên nhân: `Pass2Screen.jsx` không cung cấp cơ chế fallback tiếp tục bằng các pha bóng đã chọn từ Pass 1 khi `zeroKept` xảy ra; `loadClipResults` không dự phòng `sections` khi `keptSections` rỗng.
- Kế hoạch sửa:
  - Cập nhật `ProcessingError.jsx` hỗ trợ `onAction`, `actionLabel`.
  - Cập nhật `Pass2Screen.jsx` thêm hàm fallback `handleUseCandidateRallies` và nút "Tiếp tục phân tích các pha bóng đã chọn".
  - Cập nhật `processingAdapter.js` khôi phục `keptSections` từ `sections` trong `loadClipResults`.
  - Bổ sung test kiểm thực và build frontend.
- Xác minh và đóng: 2026-11-20 trong task X.06.

## BUG-0004

Phóng to video (fullscreen) làm mất khung cử động (tracking overlay) do trình duyệt chỉ phóng to thẻ `<video>` thay vì container bọc cả `<canvas>`.

- Phát hiện ngày 2026-11-20 khi người dùng xem lại kết quả video đã phân tích và bấm phóng to video. Trạng thái `CLOSED` (đóng ngày 2026-11-20). [Task xử lý X.07](../tasks/X.07.md)
- Tái hiện: Tại màn hình xem video phân tích (`ResultsScreen`), bấm nút phóng to mặc định của thẻ `<video>` trên thanh điều khiển. Toàn bộ bounding box của cầu thủ, khung xương dáng người và vệt bóng biến mất; chỉ còn lại video trần.
- Nguyên nhân: Thẻ `<video>` trong `VideoPreview.jsx` chưa ẩn nút fullscreen (`controlsList="nofullscreen"`). Trình duyệt khi bấm nút này chỉ đưa một mình phần tử `<video>` lên fullscreen top-layer, bỏ lại `<canvas>` ở DOM bên dưới.
- Kế hoạch sửa:
  - Cập nhật `VideoPreview.jsx` bọc fullscreen cho phần tử cha `<figure>` (chứa cả `<video>` và `<canvas>`).
  - Thêm `controlsList="nofullscreen"` trên thẻ `<video>`.
  - Thêm nút phóng to/thu nhỏ toàn màn hình `⛶` / `✕` tùy chỉnh nằm cùng khối điều khiển overlay.
  - Lắng nghe sự kiện `fullscreenchange` tự động nâng cấp sang wrapper nếu trình duyệt nhận lệnh fullscreen trực tiếp trên `<video>`.
  - Bổ sung định dạng CSS cho `.pickleiq-video-preview:fullscreen` và `.pickleiq-video-controls-overlay`.

## BUG-0005

Thiếu trọng số TrackNetV2 và đường vẽ quỹ đạo rời rạc khiến không hiển thị quỹ đạo bay của bóng.

- Phát hiện ngày 2026-11-20 khi người dùng xem lại video phân tích `502c4bf90ce74db69859fc87b5814ecc` tại mốc 0:03. Trạng thái `CLOSED` (đóng ngày 2026-11-20). [Task xử lý X.08](../tasks/X.08.md)
- Tái hiện: Khi phát lại video, bóng pickleball di chuyển trên sân không có đường nét bay theo bóng (chỉ có các đốm mờ rời rạc xuất hiện ngắt quãng và mất hút khi bóng đến gần người chơi).
- Nguyên nhân:
  1. Trọng số mô hình TrackNetV2 (`data/models/tracknet_v2.pt`) chưa được cài đặt trong repo, khiến backend buộc phải fallback về bộ dò chuyển động cổ điển 3-frame differencing (`MotionBallDetector`), tỷ lệ phát hiện $<4.3\%$ frame.
  2. Tại Pass 2 `pass2.py`, thuật toán RANSAC arc fitting (`refine_track`) vô tình xóa bỏ các frame bóng dự đoán bởi TrackNet có độ tin cậy cao khi quỹ đạo thực tế hơi lệch so với đường parabol lý tưởng.
  3. Frontend `overlayDraw.js` (`drawBall`) chỉ vẽ các chấm tròn rời rạc (`g.arc`), không có nét vẽ đường đi (stroke trajectory ribbon) liên kết các vị trí bóng.
- Bản sửa:
  1. Tải và cài đặt mô hình deep learning TrackNetV2 chính thức (45.4MB) vào `data/models/tracknet_v2.pt`.
  2. Cập nhật `backend/app/cv/pass2.py`: giữ nguyên các điểm nhận diện của TrackNet khi độ tin cậy $\ge 0.60$.
  3. Nâng cấp `frontend/src/overlayDraw.js`: vẽ dải phát sáng (glowing trajectory ribbon + core line) kết nối các tọa độ bóng liên tiếp.
- Kết quả kiểm tra:
  - `node frontend/verify-overlay-draw.mjs` -> Pass.
  - `node frontend/verify-pickleiq-integration.mjs` -> Pass.
  - `app.cv.tests.test_ball_filter` -> Pass.
  - Số frame nhận diện bóng tăng từ 216 frames lên 1,731 frames, hiển thị đường bay rõ nét.
- Xác minh và đóng: 2026-11-20 trong task X.08.

## BUG-0006

Phân tích và vẽ tracking cả khi vận động viên đứng ngoài sân chờ đợi hoặc đi lại giữa các pha bóng.

- Phát hiện ngày 2026-11-25 khi người dùng xem lại video phân tích `vid pcik2.mp4` (`5aaab11bf2824804b7bd3f3dee0a7776`). Mức độ ảnh hưởng: cao. Trạng thái: `CLOSED` (đóng ngày 2026-11-25).
- Task liên quan: [X.09](../tasks/X.09.md). Luồng liên quan: `api/annotate.py`, `rallyanalysis/active_play.py`, `rallyanalysis/readiness.py`, `rallyanalysis/frame_metrics.py`, `rallyanalysis/coaching.py`, `cv/pass2.py`, `pickleiq/processingAdapter.js`, `pickleiq/components/VideoPreview.jsx`, `overlayDraw.js`.
- Tái hiện:
  1. Mở kết quả phân tích của `vid pcik2.mp4`: các pha bóng thô Pass 1 (ví dụ `[0..396]`, `[732..1380]`, `[3894..4428]`) bao gồm cả thời gian trước giao bóng và thời gian đi bộ sau bóng chết.
  2. Coaching report tạo tip tại `t=2.10s`, `101.57s`, `117.63s`, `132.77s` trong thời gian chờ / trước giao bóng.
  3. Khi phát lại video trên `VideoPreview.jsx`, `buildRallySegments` bỏ qua `refinedSegments` và cộng thêm `±0.75s` padding; `drawPlayers` vẫn vẽ khung xương cả trong dead-time và lưu ảnh ma tới 90 frame.
- Nguyên nhân:
  1. Backend `readiness._get_rallies` đọc `human > pass2 > pass1`, bỏ qua các mốc đã refine (`data/refine/<id>.json`) và chưa gọt khoảng trước khi bóng thực sự vào sân / sau khi bóng rời sân.
  2. `GET /videos/{id}/refined` trả trực tiếp mốc `refine` thô mà chưa gọt theo `world` ball trong sân, đồng thời frontend `buildRallySegments` không đọc `refinedSegments`.
  3. `frame_metrics.positioning_frame_values` không gate `partner_depth_stagger_m` theo `established`, gây cờ sai `team_spacing` trong đội hình nhận giao bóng; `coaching._build_vectors_meta` chỉ loại cửa sổ swing của cú serve chứ chưa loại đoạn đứng chờ trước serve.
  4. `pass2.py` giữ mọi điểm TrackNet `conf >= 0.60` bị RANSAC loại kể cả nhiễu cô lập 1 frame lúc bóng chết; `VideoPreview.jsx` không ẩn overlay khi ở ngoài active segment.
- Bản sửa:
  1. Tạo `backend/app/rallyanalysis/active_play.py` (`trim_active_play_spans`) cắt sát vùng bóng trong sân (`[-0.5, COURT_W+0.5] x [0, COURT_L]`), tách các pha có khoảng chết $\ge 3.5$s, giữ fallback an toàn khi `< 5` điểm `world`.
  2. Nối `trim_active_play_spans` vào `api/annotate.py` (`GET /videos/{id}/refined`) và `rallyanalysis/readiness.py` (`human > pass2 > refined > pass1`, giữ nguyên fallback `zeroKept` và `user_drawn`).
  3. Gate `partner_depth_stagger_m` theo `established` trong `frame_metrics.py`; mở rộng loại trừ vùng đứng chờ trước cú serve trong `coaching.py`.
  4. Lọc bỏ điểm TrackNet đơn lẻ không có lân cận liên tục trong `cv/pass2.py`.
  5. Cập nhật `processingAdapter.js` (`buildRallySegments` dùng `refinedSegments` không cộng pad, thêm `findActiveRallySegment`), `overlayDraw.js` (`minFrame`, `maxLookback`), và `VideoPreview.jsx` (chỉ vẽ overlay khi nằm trong active rally, tua nhảy ngay trên `requestAnimationFrame` và `onPlay`).
- Kết quả kiểm tra hồi quy:
  - `active_play`, `readiness`, `test_frame_metrics` (28 ca), `coaching` và DB tests (`test_readiness` 8 ca, `test_rally_source_default` 2 ca, `test_debug_timeline` 5 ca) đều Pass.
  - `node frontend/verify-pickleiq-integration.mjs`, `node frontend/verify-overlay-draw.mjs`, `npm run build` đều Pass.
  - API thực tế cho `5aaab11b` (`vid pcik2.mp4`): 8 pha bóng tinh gọn, `contact_events` giảm từ 395 xuống 293 (0 contact ngoài pha bóng), 8/8 tips đều nằm gọn trong active rally. Cho `502c4bf9`: 394 -> 303 contacts (0 ngoài pha bóng), 8/8 tips hợp lệ.
- Xác minh và đóng: 2026-11-25 trong task X.09.

## BUG-0007

Trùng lặp mốc thời gian hiển thị trong danh sách nhận xét và màn hình kết quả không hiển thị các đoạn video đã chọn để phân tích.

- Phát hiện ngày 2026-11-25 khi người dùng kiểm tra màn hình kết quả (`ResultsScreen`) của `vid pcik2.mp4` (`5aaab11bf2824804b7bd3f3dee0a7776`). Mức độ ảnh hưởng: trung bình–cao. Trạng thái: `CLOSED` (đóng ngày 2026-11-25).
- Task liên quan: [X.10](../tasks/X.10.md). Luồng liên quan: `rallyanalysis/active_play.py`, `rallyanalysis/coaching.py`, `pickleiq/processingAdapter.js`, `pickleiq/components/VideoPreview.jsx`, `pickleiq/components/RallyTimeline.jsx`, `pickleiq/components/TimestampFeedback.jsx`, `pickleiq/ResultsScreen.jsx`, `pickleiq/pickleiq.css`.
- Tái hiện:
  1. Trên `ResultsScreen` của `5aaab11bf2824804b7bd3f3dee0a7776`, hàng nút mốc nhận xét hiển thị `PLAYER 1 0:05`, `PLAYER 2 0:05`, `PLAYER 3 1:42`, `PLAYER 4 1:42` và dồn các tip vào chỉ 3 pha đầu thay vì phân bố qua các pha.
  2. Dưới trình phát `<video>`, chỉ có dòng chữ `Rally-only playback — dead time between rallies is skipped`, không có timeline các đoạn phân tích hay danh sách từng pha bóng khiến người dùng không biết những đoạn nào thực sự được chọn.
- Nguyên nhân:
  1. `active_play.py`: 2 frame nhiễu bóng đứng yên trên vạch biên (`f=2994..2995` trong Pha 5) làm cầu nối khiến không tách được đoạn bóng lăn trước giao bóng (`2869..2921`), kéo theo lỗi `team_spacing` trước khi giao bóng tại `t=101.57s` (`1:42`) phát sinh đồng thời cho cả hai đồng đội `Player 3` và `Player 4`.
  2. `coaching.py`: `select_tip_candidates` chưa gộp cặp `team_spacing` đối xứng cùng thời điểm, chưa chặn trùng theo giây hiển thị làm tròn (`M:SS`), và việc gom ứng viên theo `player_id` trước khi xếp đồng-`salience` khiến 8 tips dồn hết vào các pha đầu.
  3. `ResultsScreen.jsx`: chưa render `RallyTimeline`, chip chọn từng pha bóng, con trỏ phát hiện tại hay nhãn `Pha #` trên từng mốc nhận xét.
- Bản sửa:
  1. Cập nhật [active_play.py](../../backend/app/rallyanalysis/active_play.py): lọc tracklet blip đứng yên cô lập (`< 4` điểm và dịch chuyển `< 1.5m`) và loại đoạn con 0 lần qua lưới khi cửa sổ có nhánh qua lưới hợp lệ.
  2. Cập nhật [coaching.py](../../backend/app/rallyanalysis/coaching.py): thêm `_displayed_second`, `_dedup_symmetric_team_spacing`, `_spread_salience_ties_across_rallies` và khóa trùng `M:SS` trong `select_tip_candidates` + `build_report`.
  3. Nâng cấp [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js), [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx), [RallyTimeline.jsx](../../frontend/src/pickleiq/components/RallyTimeline.jsx), [TimestampFeedback.jsx](../../frontend/src/pickleiq/components/TimestampFeedback.jsx), [ResultsScreen.jsx](../../frontend/src/pickleiq/ResultsScreen.jsx) và [pickleiq.css](../../frontend/src/pickleiq/pickleiq.css) để hiển thị thanh đoạn phân tích, con trỏ phát, chấm mốc nhận xét, chip `Pha # · M:SS–M:SS` và badge `Pha #` trên từng mốc feedback.
- Kết quả kiểm tra hồi quy:
  - `active_play` (5 ca), `test_frame_metrics` (28 ca), targeted `test_coaching` (17/17 + 3/3 LLM tests), `test_readiness`/`test_rally_source_default`/`test_debug_timeline` (15 ca) đều Pass.
  - `node frontend/verify-pickleiq-integration.mjs`, `node frontend/verify-overlay-draw.mjs`, `npm run build` đều Pass.
  - API thực tế cho `5aaab11b` (`276` contacts) và `502c4bf9` (`286` contacts): cả 2 clip đều có Pha 5 gọt gọn `[3028..3306]`, 8/8 tips có mốc `M:SS` duy nhất hoàn toàn và phân bổ đều qua 7/8 pha bóng; guard `1119421f` giữ nguyên 2 pha.
- Xác minh và đóng: 2026-11-25 trong task X.10.

## BUG-0008

Đường bóng và phần đuôi nhặt bóng vẫn hiển thị sau khi pha bóng đã hỏng (bóng nảy 2 nhịp, ra ngoài biên hoặc chết bóng chạm lưới).

- Phát hiện ngày 2026-11-25 từ yêu cầu trực tiếp của người dùng ("khi pha bóng bị hỏng thì không cần hiện đường bóng nữa"). Mức độ ảnh hưởng: trung bình–cao. Trạng thái: `CLOSED` (đóng ngày 2026-11-25).
- Task liên quan: [X.11](../tasks/X.11.md). Luồng liên quan: `rallyanalysis/active_play.py`, `api/annotate.py`, `pickleiq/processingAdapter.js`, `overlayDraw.js`, `pickleiq/components/VideoPreview.jsx`.
- Tái hiện: Sau khi bóng nảy 2 lần (Pha 1, Pha 5), nảy ra ngoài sân (Pha 2, Pha 4, Pha 7), rơi lăn chậm (Pha 3, Pha 8) hoặc bay khỏi sân (Pha 6), người dùng vẫn thấy dải đường bóng đỏ vẽ theo trái bóng chết và khoảng đệm `+0.5s` kéo dài thêm `1–5s` cuối pha.
- Nguyên nhân:
  1. `active_play.py` chưa xác định frame kết thúc bóng sống (`dead_frame` / `ball_end_frame`), khiến cả phần sau khi điểm đã hỏng vẫn nằm trong `[start_frame, end_frame]`.
  2. `annotate.py` không trả `ball_end_frame`, còn `overlayDraw.js` (`drawBall`) luôn nối lịch sử tới 24 frame và không dừng khi vượt ngưỡng `maxFrame` / `maxStaleFrames`.
- Bản sửa:
  1. Bổ sung phát hiện thời điểm hỏng bóng (`double_bounce`, `bounce_out`, `dead_roll`, `out_of_court_exit`) và xuất `ball_end_frame` qua `trim_active_play_spans_with_ball_end` ở [active_play.py](../../backend/app/rallyanalysis/active_play.py) và [annotate.py](../../backend/app/api/annotate.py), đồng thời gọt đuôi pha về `min(b, dead_frame + 0.35s)`.
  2. Truyền `ballEndSeconds` qua [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js) vào [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx) và giới hạn `drawBall` (`maxFrame`, `maxStaleFrames = 4`) trong [overlayDraw.js](../../frontend/src/overlayDraw.js), giữ nguyên hành vi mặc định cho `/testing`.
- Kết quả kiểm tra hồi quy:
  - `active_play` (9 ca self-check), `readiness`, `test_frame_metrics` (28 ca), `test_readiness`/`test_rally_source_default`/`test_debug_timeline` (15 ca) đều Pass.
  - `node verify-pickleiq-integration.mjs`, `node verify-overlay-draw.mjs`, `npm run build` đều Pass.
  - Kiểm tra API thực tế trên `5aaab11b` (`226` contacts, 8/8 tips duy nhất qua Pha `1..8`) và `502c4bf9` (`240` contacts, 8/8 tips duy nhất qua Pha `1..5, 7, 8`) cho `ball_end_frame = [245, 1138, 1593, 2519, 3198, 3661, 4282, 5296]`, guard `1119421f` không đổi.
- Xác minh và đóng: 2026-11-25 trong task X.11.

## BUG-0009

Đường bóng vẽ các nét đỏ nhảy chéo sân phi lý khi TrackNet bắt nhầm giày, vai người chơi hoặc phông nền.

- Phát hiện ngày 2026-11-25 qua ảnh chụp màn hình `ResultsScreen` của `vid pcik2.mp4` (`5aaab11bf2824804b7bd3f3dee0a7776`) tại `2:45`. Mức độ ảnh hưởng: cao. Trạng thái: `CLOSED` (đóng ngày 2026-11-25).
- Task liên quan: [X.12](../tasks/X.12.md). Luồng liên quan: `frontend/src/overlayDraw.js`, `frontend/src/pickleiq/components/VideoPreview.jsx`, `backend/app/cv/pass2.py`.
- Tái hiện: Tại Pha 8 (`2:45`, `f=4951..4963`), các chấm bóng TrackNet chưa có `world` nhảy `141–354px` chỉ trong 3–4 frame khiến `drawBall` nối các đoạn thẳng đỏ chéo giữa giày/vai người chơi.
- Nguyên nhân: `pass2._has_continuous_ball_neighbor` dùng ngưỡng quá rộng (`max_step_px = 150.0` bất kể `gap`) và `overlayDraw.drawBall` nối mọi cặp điểm cách nhau $\le 4$ frame bất chấp vận tốc/khoảng nhảy.
- Bản sửa: Thêm `sanitizeBallTrail` theo chuỗi liên tục trong [overlayDraw.js](../../frontend/src/overlayDraw.js) và bật `sanitizeTrail: true` tại [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx); siết `_has_continuous_ball_neighbor` (`max_step_px = 65.0`, `max_jump_px = 130.0`) trong [pass2.py](../../backend/app/cv/pass2.py).
- Kết quả kiểm tra hồi quy: `verify-overlay-draw.mjs` (bao gồm 3 case mới cho mẫu `4951..4966` & outlier 1 frame), `npm run build`, và `_has_continuous_ball_neighbor` Pass; mô phỏng toàn clip `5aaab11b` còn `0` bước nhảy lỗi.
- Xác minh và đóng: 2026-11-25 trong task X.12.

## BUG-0010

Một số đoạn phân tích (ví dụ Pha 3, 5, 6, 7, 8) khi bấm chọn và nhấn nút phát (Play) thì video bị kẹt không xem được.

- Phát hiện ngày 2026-11-25 từ phản hồi người dùng trên `ResultsScreen`. Mức độ ảnh hưởng: cao. Trạng thái: `CLOSED` (đóng ngày 2026-11-25).
- Task liên quan: [X.12](../tasks/X.12.md). Luồng liên quan: `frontend/src/pickleiq/processingAdapter.js`, `frontend/src/pickleiq/components/VideoPreview.jsx`, `frontend/src/pickleiq/ResultsScreen.jsx`.
- Tái hiện: Bấm chọn các chip pha bóng có `start_frame` không chia hết cho `30` (ví dụ `1517/30 = 50.5666...s`), trình duyệt lượng tử hóa `video.currentTime` thấp hơn `startSeconds` vài mili-giây khiến video bị khóa seek tại chỗ khi bấm Play.
- Nguyên nhân: `findActiveRallySegment` và `resolveRallySkipTarget` không có ngưỡng dung sai `eps`, còn `VideoPreview` (`onPlay`/`onTimeUpdate`/`rAF`) lập tức seek lại đúng `startSeconds` ở tốc độ 60fps mà không debounce hay bỏ qua lúc `video.seeking` / `video.paused`.
- Bản sửa: Thêm `SEGMENT_BOUNDARY_EPS_S = 0.08` vào `findActiveRallySegment` / `resolveRallySkipTarget` ([processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js)), gom xử lý skip an toàn (`applyRallySkip`, debounce `350ms`, bù `+0.02s` vào bên trong đoạn, xử lý Play ở cuối video) tại [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx), và cập nhật `seekVideo`/`seekToRally`/`selectFeedback`/`activeSegmentIndex` tại [ResultsScreen.jsx](../../frontend/src/pickleiq/ResultsScreen.jsx).
- Kết quả kiểm tra hồi quy: `node verify-pickleiq-integration.mjs` (gồm các case lượng tử hóa quanh `95.1333s`) và `npm run build` Pass.
- Xác minh và đóng: 2026-11-25 trong task X.12.

## BUG-0011

`build_report()` tự chèn nhận xét mẫu tĩnh ngay cả khi `llm_fn` cố ý trả rỗng khiến unit test `test_build_report_degrades_gracefully_when_llm_fn_returns_empty` bị FAIL.

- Phát hiện ngày 2026-11-26 khi chạy baseline kiểm thử cho task `X.15`. Mức độ ảnh hưởng: trung bình. Trạng thái: `CLOSED` (đóng ngày 2026-11-26).
- Task liên quan: [X.15](../tasks/X.15.md). Luồng liên quan: `backend/app/rallyanalysis/coaching.py` (`build_report`, `generate_coaching_report`), `backend/app/rallyanalysis/tests/test_coaching.py`.
- Tái hiện: Chạy `.\.venv\Scripts\python.exe -m app.rallyanalysis.tests.test_coaching`. Ca `test_build_report_degrades_gracefully_when_llm_fn_returns_empty` (`llm_fn=lambda shots: {}`) nhận `report.tips` khác `[]` và báo `FAIL`.
- Nguyên nhân: Hai khối `if not tip_text` / `if not general_raw` gọi `_generate_fallback_tips` và `_generate_fallback_general` được đặt cứng bên trong `build_report()`, làm vi phạm hợp đồng ban đầu ("trả rỗng không bịa tip khi LLM/mock bỏ qua hoặc trả `{}`").
- Bản sửa: Thêm tham số `allow_fallback: bool = False` trong `coaching.build_report()` (mặc định `False` để giữ đúng hợp đồng `build_report`), còn `generate_coaching_report(..., strict: bool = False)` chỉ bật `allow_fallback = not strict` khi chạy luồng nền chưa gắn API Key và ném `LLMCallError` khi `strict=True` (nút **Tạo lại AI** trên giao diện).
- Kết quả kiểm tra hồi quy: Toàn bộ `97/97` ca trong [test_coaching.py](../../backend/app/rallyanalysis/tests/test_coaching.py) (gồm `test_build_report_degrades_gracefully_when_llm_fn_returns_empty`, `test_build_report_warns_when_llm_drops_all_real_flagged_candidates` và 4 ca Anthropic) cùng `7/7` ca [test_llm_client.py](../../backend/app/rallyanalysis/tests/test_llm_client.py) đều Pass.
- Xác minh và đóng: 2026-11-26 trong task X.15.

## BUG-0012

`select_tip_candidates()` cắt ngưỡng `category_cap` trước khi chia công bằng theo người chơi làm rơi toàn bộ mốc của `Player 4` dù YOLO Pose đã track đầy đủ.

- Phát hiện ngày 2026-11-26 từ phản hồi người dùng trên `vd3 oick.mp4` (`44940d65`). Mức độ ảnh hưởng: cao. Trạng thái: `CLOSED` (đóng ngày 2026-11-26).
- Task liên quan: [X.19](../tasks/X.19.md). File: [coaching.py](../../backend/app/rallyanalysis/coaching.py).
- Tái hiện: Clip đôi `44940d65` track đủ 4 VĐV (`P1: 14`, `P2: 20`, `P3: 27`, `P4: 19` mốc), nhưng `coaching-debug` chỉ chọn `{'Player 1': 4, 'Player 2': 4, 'Player 3': 3}` (`Player 4 = 0`).
- Nguyên nhân: `select_tip_candidates` chạy cắt `category_cap = 8` tuần tự trên danh sách gộp 48 mốc `transition` đồng salience `1.5`, khiến P1–P3 lấy hết cả 8 suất trước khi tới lượt chia quota từng `player_id`.
- Bản sửa: Thay vòng cắt tuần tự bằng `_cap_categories_fairly()` ưu tiên mỗi VĐV có mặt ít nhất 1 suất rồi điền phần còn lại theo salience kết hợp chia vòng tròn khi đồng điểm; cập nhật prompt phủ đủ `player_label`.
- Kết quả kiểm tra hồi quy: `test_coaching.py` **98/98 passed** (có test hồi quy mới); tái kiểm tra live `44940d65` qua `deepseek-v4.1-flash` trả về đủ `Player 1..Player 4` ở cả `tips` và `general_feedback`.
- Xác minh và đóng: 2026-11-26 trong task X.19.

## BUG-0013

Video nặng (`original1.mp4`, `786 MB`) bị kẹt đứng tại `FRAME: 28` (`00:00.92`) với màn hình đen và mất overlay tracking dù pipeline phân tích đã hoàn tất.

- Phát hiện ngày 2026-11-26 từ báo cáo người dùng khi mở `original1.mp4` (`0409fe48648542ffb6b98e0b11cfd34f`) ở phòng Phân tích Video AI. Mức độ ảnh hưởng: cao. Trạng thái: `CLOSED` (đóng ngày 2026-11-26).
- Task liên quan: [X.21](../tasks/X.21.md). File: [mp4_faststart.py](../../backend/app/cv/mp4_faststart.py), [media.py](../../backend/app/api/media.py), [overlays.py](../../backend/app/cv/overlays.py), [readiness.py](../../backend/app/rallyanalysis/readiness.py), [report_stats.py](../../backend/app/rallyanalysis/report_stats.py), [match_summary.py](../../backend/app/rallyanalysis/match_summary.py), [annotate.py](../../backend/app/api/annotate.py), [StudioApp.jsx](../../frontend/src/studio/StudioApp.jsx), [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx).
- Tái hiện: Mở `original1.mp4`, video hiển thị thời lượng `10:19`, giữ trạng thái Pause/Playing tại `00:00.92` (`FRAME: 28`), màn hình đen `#060910` và không vẽ khung `P1–P4`; log server ghi nhận 9–13 request `206 Partial Content` dồn dập cùng hàng loạt request `/refined`, `/match-summary`, `/report-stats` chạy đồng thời.
- Nguyên nhân:
  1. `original1.mp4` (cùng 3 file `original.mp4` khác) có atom `moov` nằm ở cuối file (`785.85 MB`), khiến trình duyệt phải mở `bytes=0-` rồi hủy kết nối để nhảy xuống cuối file đọc `moov` và quay lại đầu file; trong khi `media.py` đọc sync `_CHUNK = 1 MB` không kiểm tra disconnect, thiếu `HEAD` và sai suffix range `bytes=-N`.
  2. Với clip 31 pha bóng, `readiness.py`, `report_stats.py`, `match_summary.py` và `annotate.py` gọi `overlays.read_range` lặp lại (~200 lần mở DB/parse chunk JSON), ngốn `10.86s` cho `report-stats` và tới ~28s hydration trên backend 1 process làm nghẽn luồng Range streaming.
  3. `VideoPreview.jsx` không bắt `onError`/`onStalled` nên khi luồng/seek bị gián đoạn UI vẫn bật nút Pause trên màn hình đen.
- Bản sửa: Thêm [mp4_faststart.py](../../backend/app/cv/mp4_faststart.py) dời `moov` lên đầu file lúc upload và cho các file nhàn rỗi; chuẩn hóa `GET/HEAD /stream` bất đồng bộ ngắt ngay khi client hủy; thêm `OverlayReader` cache chunk một lần cho thống kê/readiness; tách `getReportStats` khỏi đường găng hydration trong `StudioApp.jsx`; thêm `onError`/`onPlaying`/`Thử tải lại video` trên `VideoPreview.jsx`.
- Kết quả kiểm tra hồi quy: `test_mp4_faststart.py` (`6/6`), `test_match_summary.py` (`8/8`), `test_llm_client.py` (`7/7`), `verify-overlay-draw.mjs`, `verify-pickleiq-integration.mjs`, `npm run build` (`60 modules`, `1.21s`), và kiểm tra Chrome E2E live trên `original1.mp4` phát thông suốt từ frame `98 -> 173` với đầy đủ overlay (`cvNonZero=38022`).
- Xác minh và đóng: 2026-11-26 trong task X.21.

## BUG-0014

Khi 2 đội đổi sân giữa trận (near ↔ far), P1–P2 bị đổi thành P3–P4 thay vì giữ nguyên số hiệu gắn với người thật.

- Phát hiện ngày 2026-11-26 từ phản hồi người dùng trên `original1.mp4` (`0409fe48`) tại PHA 15 (frame 10050). Mức độ ảnh hưởng: cao. Trạng thái: `CLOSED` (đóng ngày 2026-11-26).
- Task liên quan: [X.22](../tasks/X.22.md). File: [identity.py](../../backend/app/cv/identity.py), [pass2.py](../../backend/app/cv/pass2.py), [overlayDraw.js](../../frontend/src/overlayDraw.js), [match_summary.py](../../backend/app/rallyanalysis/match_summary.py).
- Tái hiện: `original1.mp4` R01–R14 near=P1,P2 far=P3,P4; R15–R31 sau đổi sân near hiển thị P3,P4 (đúng ra phải vẫn là P3,P4 nhưng team='near') nhưng trước fix P1,P2 bị gán cho sân gần sau đổi. Tương tự `vd3 oick.mp4` đổi sân giữa cửa sổ liên tục.
- Nguyên nhân: `identity.py` chỉ dùng appearance HS histogram để phát hiện đổi sân nhưng thiếu V+Lab → white vs black jerseys không phân biệt được; không có cơ chế phát hiện đổi sân giữa cửa sổ liên tục (`mid-window switch`); `assign_numbers_at_serve` ghi đè số khi chỉ thấy 1 phần đội; EMA appearance bị nhiễu khi VĐV đi ngang qua lưới.
- Bản sửa: Nâng cấp `_Appearance` thêm V histogram + CIE Lab mean + dominant colour; thêm `_probe_orientation()` multi-frame + `MID_SWITCH_FRAMES=15` guard cho đổi sân giữa cửa sổ; thêm `EMA_PAUSE_MARGIN` + `EMA_LOCK_SAMPLES` + `MAX_EMA_APP_DIST` chống nhiễu profile; sửa `assign_numbers_at_serve` đánh số từng đội độc lập; thêm `team_group` persistent trên `PlayerObs` + `overlayDraw.js` giữ màu box theo team group; thêm `reidentify_stored_pass2()` cập nhật overlay đã lưu; thêm `switched_sides` trong match_summary.
- Kết quả kiểm tra: `test_identity.py` 15/15 passed (5 test mới), `test_match_summary.py` 9/9 passed, `verify-overlay-draw.mjs` passed, `npm run build` passed. Re-ID live: `original1.mp4` R01–R14 near=1,2/far=3,4; R15–R31 near=3,4/far=1,2 ✓. `vd3 oick.mp4` R01–R05 near=1,2/far=3,4; R06–R15 near=3,4/far=1,2 ✓.
- Xác minh và đóng: 2026-11-26 trong task X.22.

## BUG-0016

Mở Phòng Phân tích Video AI làm toàn bộ nội dung biến mất do React ném `ReferenceError: video is not defined`.

- Phát hiện ngày 2026-11-27 từ ảnh màn hình người dùng tại `localhost:5173`. Mức độ ảnh hưởng: cao. Trạng thái: `VERIFIED`.
- Task liên quan: [X.24](../tasks/X.24.md). File: [VideoAnalysisWorkspace.jsx](../../frontend/src/studio/VideoAnalysisWorkspace.jsx).
- Tái hiện: Mở một clip đã phân tích rồi vào màn hình xem video phân tích. Khi render nút xuất JSON, JSX đọc `video?.id` trong khi component chỉ nhận `videoId`.
- Nguyên nhân: Biến `video` không được khai báo trong component; optional chaining không ngăn `ReferenceError`.
- Bản sửa: Dùng prop `videoId` nhất quán để điều kiện render, URL export và tên file tải xuống.
- Xác minh: Kiểm tra tĩnh các tham chiếu tại nút xuất JSON; cần xác nhận lại trên giao diện đang chạy để đóng bug.

## BUG-0015

Cùng 1 vận động viên bị nhảy số hiệu (P1↔P2 hoặc P3↔P4) giữa các pha bóng.

- Phát hiện ngày 2026-11-26 từ phản hồi người dùng trên `original1.mp4` (`0409fe48`). Mức độ ảnh hưởng: trung bình–cao. Trạng thái: `IN_PROGRESS`.
- Task liên quan: [X.23](../tasks/X.23.md). File: [identity.py](../../backend/app/cv/identity.py).
- Tái hiện: `original1.mp4` PHA 1 (frame 28) P1 trái / P2 phải → PHA 4 (frame 2412) P2 trái / P1 phải. Hai người cùng đội sân gần mặc áo tối tương tự → appearance matching trả `ambiguous=True` → chọn may rủi giữa các cửa sổ.
- Tái hiện lại ngày 2026-11-27: người dùng xác nhận chính người bên trái ở frame đầu (ảnh hiện tại tại frame 95) bị đổi số thành P2 khoảng `1:20`/frame `2412`; yêu cầu là giữ P1 tới hết đoạn phân tích, không phụ thuộc người đó di chuyển vị trí.
- Nguyên nhân: (1) `identity.py` không dùng ByteTrack `track_id` → mất continuity trong cửa sổ; (2) `new_window()` xóa sạch `court_xy` → mất tín hiệu vị trí qua ranh giới cửa sổ; (3) chỉ dùng torso histogram → không phân biệt được 2 người cùng áo; (4) EMA drift tích lũy khi gán sai.
- Bản sửa đề xuất: 4 tầng — Track-ID anchoring, Position prior, Shorts/skin histogram, Baseline freeze. Chi tiết tại [X.23](../tasks/X.23.md).
- 2026-12-01: Người dùng yêu cầu xác nhận cố định P1–P4 trước khi bắt đầu clip. Đã lưu kế hoạch trước code trong X.23: dừng queue trước xác nhận, lưu frame/box theo video, giữ profile gốc và số xuyên cửa sổ/phân tích lại, không gán số khi chưa đủ bằng chứng. Chưa coi việc neo track ID tạm thời là sửa xong danh tính vật lý.
- 2026-12-01 (tiếp): Đã code đường xác nhận + `ConfirmedIdentityTracker` và UI bước 2 trong Studio. Chưa chạy test/build nên trạng thái vẫn `IN_PROGRESS`; tiêu chí đóng bug là `original1.mp4` giữ đúng P1/P2 từ frame 95 tới hết clip trên overlay tạo lại, kèm test tracker swap/occlusion/window.
- 2026-12-01 (ca mới, chỉ lập kế hoạch): Người dùng báo `vdpick6.mp4` pha 1–2 sân xa trái=P3/phải=P4, sang pha 3 cùng người bị đổi số. SQLite chỉ đọc xác nhận frame 134 trái=P3 (`track_id=28`)/phải=P4 (`7`), frame 1390 trái=P4 (`22`)/phải=P3 (`12`), tất cả `id_ambiguous=False`; clip chưa có hồ sơ xác nhận nên dùng tracker legacy. Chưa xác định frame sai đầu tiên hoặc nguyên nhân duy nhất. Đã bổ sung kế hoạch audit người thật, giữ neo xuyên pha, chặn ghép sai/EMA drift, xử lý dữ liệu cũ và đồng bộ report/export tại [X.23](../tasks/X.23.md). Chưa sửa code hoặc thay kết quả người dùng; bug tiếp tục mở.
- 2026-12-01 (triển khai): Audit xác định frame 1256 đã gán áo xanh/P4 thành P3 ngay sau ranh giới window; frame 1265 áo trắng vẫn P3 nhưng tới 1270 thành P4. Bản staging v3 sửa đúng pha 3 nhưng audit cuối clip phát hiện frame 14755 gán P2 áo mặt trước tối thành P4 do nhánh confirmed so với mọi người mà chưa kiểm tra đội. Giữ nguyên live, bổ sung kiểm tra orientation bằng đủ hai đội nhiều frame và giới hạn matching theo đội đã xác minh trước khi tạo bản staging v4.
- 2026-12-01 (review/publish): Đã publish v4 cho clip `vdpick6.mp4` trong một transaction sau snapshot: 14.384 frame, 45.281/49.073 quan sát có ID (92,27%), 3.792 chưa xác định (7,73%), 0 ID trùng trong frame. Frame 134/1390 giữ P3 áo trắng, P4 áo xanh; frame 14755 không còn gán P2 sang P4. Contact tạo lại 446 sự kiện; coaching được tạo lại bằng template cục bộ. 103 test liên quan, fixtures và build PASS; server khởi động lại và API live xác minh đúng revision `30ef2cfe58197925`. Giữ bug `IN_PROGRESS` cho nghiệm thu toàn bộ các ca lịch sử, không suy từ các mẫu thành cam kết 0 switch trong mọi frame/video.

## BUG-0017

Một số đoạn video phân tích kết thúc khi pha bóng vẫn đang diễn ra hoặc bị chọn ranh giới quá ngắn.

- Phát hiện ngày 2026-11-27 từ phản hồi người dùng và ảnh màn hình `original1.mp4` (`0409fe48`). Mức độ ảnh hưởng: cao. Trạng thái: `IN_PROGRESS`.
- Task liên quan: [X.25](../tasks/X.25.md). File: [active_play.py](../../backend/app/rallyanalysis/active_play.py), [annotate.py](../../backend/app/api/annotate.py).
- Tái hiện: Pha 3 có Pass 1 `1938–2058`, nhưng `refined_end_frame=2086`; API chặn lại ở 2058. Khung hình gốc 2058–2086 cho thấy hai bên vẫn đang đánh bóng. Pha 21 cũng có ball track kết thúc tại `13322` nhưng không có dead-ball event; trimmer trước đó chỉ giữ tới `13337`.
- Nguyên nhân: `/refined` giới hạn refined end về raw Pass 1 end; đồng thời trimmer lấy điểm cuối quan sát bóng làm cuối pha khi detector mất dấu.
- Bản sửa: Giữ `refined_end_frame` sau raw Pass 1 end trong API; khi không có dead-ball, span cuối kéo tới refined end, còn `ball_end_frame` vẫn dừng ở quan sát cuối.
- Rà soát các ví dụ bổ sung: Pha 20 có bounce ngoài sân được ghi nhận ở `12634`, nên đoạn ngắn kết thúc tại đó có bằng chứng bóng chết; cú đánh `12660` xuất hiện sau bounce. Pha 27 dài khoảng 2.6 giây, chỉ có một serve/crossing và frame gốc từ 9:14–9:18 chưa cho thấy lượt trả bóng tiếp theo. Pha 28 dài khoảng 9.5 giây, không thấy cắt sớm rõ ràng.
- Xác minh: Sau khi khởi động lại backend, gọi trực tiếp `/refined` trả pha 3 `1973–2086` (trước đây `1973–2058`) và pha 21 `13044–13425` (trước đây `13044–13407`); `ball_end_frame` vẫn là frame quan sát cuối. API xác nhận đúng hai đoạn có ranh giới refined muộn hơn được giữ lại. Cần người dùng tải lại UI và xác nhận cảm nhận playback; chưa chạy test hồi quy.


## BUG-0018

Khi tua sang pha kế tiếp, tracking của frame đích có thể chồng lên frame video cũ, làm khung phân tích trông tách khỏi người chơi.

- Phát hiện ngày 2026-11-27 từ ảnh người dùng khi chuyển sang pha 2 (`FRAME 736`, khoảng `0:25`). Mức độ ảnh hưởng: trung bình. Trạng thái: `IN_PROGRESS`.
- Task liên quan: [X.26](../tasks/X.26.md). File: [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx).
- Tái hiện: Trong Phòng Phân tích Video AI, chuyển sang pha khác. Ảnh cho thấy banner buffering và tracking trông không khớp với người chơi trong video.
- Nguyên nhân: Overlay renderer đọc `video.currentTime` ngay sau khi bắt đầu seek; browser có thể vẫn hiển thị frame cũ trong khi canvas đã vẽ detections của frame đích.
- Bản sửa: `onSeeked` xóa cờ buffering nếu `readyState >= 2`; canvas được xóa và không vẽ khi video đang seek, chưa có frame hiện tại hoặc buffering.
- Xác minh: Cần kiểm tra trên trình duyệt bằng cách tua tới các pha có khoảng cách xa và quan sát banner/video sau `seeked`.

## BUG-0019

A spectator outside the right sideline is detected as a player and shares P2 with an on-court detection.

- Reported 2026-11-27 from original1.1.mp4, frame 5653. Severity: medium. Status: IN_PROGRESS.
- Task: X.27. Evidence: saved overlay has two P2 detections; the outside box projects to court x=6.84m while the old acceptance margin extended to court width +1.0m. The duplicate occurs because appearance matching can reuse a slot already assigned by the track-ID anchor in the same frame.
- Fix in progress: reduce sideline tolerance to 0.45m and exclude already-claimed identity slots from same-frame appearance matching. Applied the court filter to the saved overlay for this video (312 outside boxes removed); frame 5653 now has one P1 and one P2. Verify browser playback after reload.
