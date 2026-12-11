# X.37 — Bỏ bước khoanh người, tự nhận diện và vẽ P1–P4

Trạng thái: `DONE`. Ngày: 2026-12-02.

Nguồn: người dùng yêu cầu lập lại kế hoạch, loại bỏ bước vẽ/xác nhận thủ công, quay về cách sử dụng trước đây và để hệ thống tự vẽ; sau đó yêu cầu thực hiện. Yêu cầu này thay thế việc bắt buộc người dùng khoanh P1–P4 trong luồng Studio của X.23/X.36.

## Phân tích

- Luồng đích: **Tải video → Tìm pha bóng → Tự nhận diện/tracking và vẽ người, bóng → Tổng hợp AI**. Người dùng chọn video, có thể giữ Auto, rồi bấm bắt đầu một lần; không có màn chọn frame, khoanh box, nhập tọa độ, xác nhận danh tính hoặc bấm tiếp để vượt bước đó.
- Hệ thống tự tạo bbox/keypoints từ model, tự gán P1–P4 từ các quan sát đủ rõ. Đây là xử lý video của ứng dụng, không phải agent vẽ tay cho từng lần upload hoặc điền sẵn vài box cố định.
- `PipelineWorkflow.jsx` hiện luôn truyền `confirmPlayers:true`, đặt stage identity và hiển thị năm bước. `media.py` tạo pending/no job. `player_identities.require_confirmation` chặn queue ở pipeline; `processingAdapter.js` và `StudioApp.jsx` đưa cả pending lẫn confirmed-chưa-queue về trang vẽ. Chỉ bỏ component hoặc đổi disabled không khôi phục được luồng.
- `PlayerIdentityTracker` đã có nhánh tự phân bổ danh tính và giữ profile qua window. `confirmed_identity.for_video` ưu tiên hồ sơ đã xác nhận. Có thể tái sử dụng thuật toán hiện có và tự chọn neo đủ rõ, không cần rollback toàn bộ thay đổi X.23/X.32/X.35.
- Bảng `player_identity_confirmations` hiện chỉ có status pending/confirmed và mang nghĩa người dùng xác nhận. Không được ghi box tự phát hiện vào đó rồi coi như người dùng đã duyệt. Hồ sơ tự động cần nguồn/trạng thái riêng.
- Phụ thuộc: X.05 Auto format, X.18 tự chạy tất cả pha, X.23 danh tính ổn định, X.25 ranh giới, X.26 đồng bộ frame, X.27 chống khán giả/trùng ID, X.32/X.35 phục hồi box và tracking ảnh. Giữ các cải tiến này, đặc biệt P4 frame 7370 và giới hạn tắt overlay cuối pha.
- Đây là task lõi PickleIQ, không thay tiến độ tích hợp LMS/5 repo. Mọi đường dẫn trong kế hoạch tính từ `PickleIQ/`, không tạo `pickleball-unified/`; không nhập code/model/dữ liệu từ repo bên cạnh.

## Kế hoạch triển khai

### 1. Khôi phục luồng sử dụng bốn bước

- `frontend/src/studio/PipelineWorkflow.jsx`: bỏ stage/badge identity và phần render PlayerIdentityConfirmation khỏi luồng chính; upload bằng đường tự động, chuyển sang polling Pass 1 theo job backend trả về. Cập nhật nhãn/mô tả đang nói quy trình năm bước và các callback chỉ phục vụ xác nhận.
- `frontend/src/pickleiq/processingAdapter.js`, `frontend/src/studio/StudioApp.jsx`: chuẩn hóa resume tự động; không đưa người dùng về trang vẽ qua needs-identity/resumeStage identity. Reload/retry mở đúng tiến trình hoặc kết quả, không upload lại, không tạo job trùng.
- Auto tiếp tục là lựa chọn hợp lệ ở upload. Đơn/Đôi vẫn có thể chọn nếu người dùng muốn; không phát sinh bước chọn lại hoặc xác nhận sau upload. Công việc nhận diện hiển thị bằng tiến độ trong bước tracking hiện có.
- Component/API vẽ tay có thể giữ nội bộ để đọc hồ sơ cũ và debug; không được xuất hiện như bước bắt buộc hoặc fallback cho người dùng chính. Không thay giao diện `/testing` thành luồng mới.

### 2. Gỡ đúng chốt chặn backend, xử lý clip đang chờ

- `backend/app/api/media.py`: upload Studio tự động phải queue Pass 1, không tạo pending thủ công mới. Dùng hợp đồng upload/job đang có; tránh gọi lại endpoint queueFirstPass khiến hai job được tạo.
- `backend/app/pipeline.py`, `backend/app/player_identities.py`: tách yêu cầu hồ sơ thủ công khỏi đường phân tích tự động. Giữ kiểm tra quyền, trạng thái job, tham số và an toàn kết quả; không vô hiệu require_confirmation trên mọi đường gọi một cách chung chung.
- Bổ sung thao tác resume tự động theo video ID (route cụ thể chốt khi code): với pending cũ **chưa có job/kết quả**, atomically chuyển khỏi yêu cầu khoanh tay và queue đúng một Pass 1. Có kiểm tra owner, chống yêu cầu đồng thời và idempotency. Khi có kết quả hoặc job hoạt động, trả trạng thái hiện có, không xóa/ghi đè hoặc queue lại.
- Clip đã có hồ sơ confirmed giữ nguyên mapping, kể cả confirmed nhưng chưa có job: dùng hồ sơ đó và tiếp tục tự động, không mở lại trang vẽ. Không xóa hàng loạt bảng xác nhận, media, labels hoặc kết quả cũ.
- Chuyển pending cũ khi người dùng tiếp tục clip qua API có kiểm soát, không queue hàng loạt mọi clip ngay lúc backend khởi động.

### 3. Hệ thống tự chọn neo và tự vẽ người

- Sau khi Pass 1 có pha ứng viên và số người dự kiến, chọn candidate frame trong vùng đang chơi; ưu tiên frame nhìn rõ đủ 2/4 VĐV, thân người đầy đủ, confidence phù hợp, ít che nhau, vị trí chân hợp lệ và không thuộc khán giả/crop cắt thân. Không mặc định frame 0 hoặc lấy bốn detection đầu tiên.
- Kiểm tra candidate bằng chuỗi frame lân cận: quan sát duy nhất từng người, ngoại hình/chuyển động nhất quán, không trùng box hoặc ID. Tận dụng pose/spot-check đã chạy; chỉ inference thêm vùng còn thiếu khi cần, theo cấu hình/phần cứng hiện có.
- Tại neo đầu: đơn P1 phía gần/P2 phía xa; đôi P1–P2 đội gần/P3–P4 đội xa, thứ tự trái/phải chỉ để đặt tên **một lần**. Sau đó ID theo người thật; đổi vị trí, đổi sân, giao bóng hoặc reset ByteTrack không đánh lại số.
- `backend/app/cv/identity.py`, `confirmed_identity.py`, `players.py`, `pass2.py`: dùng profile tự động ổn định thay cho yêu cầu người vẽ. Ưu tiên hồ sơ manual confirmed có sẵn; với clip mới dùng neo tự chọn. Trước khi có neo đầy đủ, dùng nhánh identity tự động hiện có và chỉ quy thuộc khi đủ bằng chứng.
- Nếu chưa tìm đủ người/frame rõ: tiếp tục quét trong các pha sau và phân tích phần quan sát được; không chuyển sang trang yêu cầu khoanh. Không tự mặc định đánh đơn chỉ vì mới thấy hai người, không tạo bốn người/ID cho đủ số. Khi chưa biết thể thức, cho phép năng lực tối đa bốn slot nhưng chỉ tạo từ người thật; số liệu không đủ tin cậy giữ chưa xác định.
- Giữ ROI/continuation và MIL visual_players của X.32/X.35: ưu tiên quan sát thật; khung theo dõi ảnh thể hiện nét đứt, không tạo bộ xương hoặc điểm kỹ thuật giả. Vẫn giới hạn người/bóng theo pha ở hai chế độ phát.

### 4. Lưu hồ sơ tự động và tương thích dữ liệu

- Dự kiến thêm bảng `player_identity_profiles` cho hồ sơ tự chọn: video ID, nguồn automatic, phiên bản thuật toán/profile, reference_frame, match_type, players chuẩn hóa, chất lượng và trạng thái collecting/ready/uncertain. Cấu trúc JSON của players tái sử dụng hợp đồng box chuẩn hóa và player_id hiện có; không ghi trạng thái confirmed của người dùng cho hồ sơ máy tạo.
- Migration additive/idempotent trong `backend/app/db.py`; không biến đổi bảng manual confirmation hiện tại. Chốt và ghi DEC khi triển khai hợp đồng, kiểm tra khả năng rollback trên bản sao DB.
- Tracker factory: manual confirmed cũ → auto profile ready → nhánh tự nhận diện khi còn collecting/uncertain. Neo đã đủ rõ được giữ qua reprocess và qua window; không liên tục ghi đè bằng mẫu mơ hồ. Nâng phiên bản/reseed phải có lý do và snapshot, không âm thầm đổi P1–P4.
- `api/player_identities.py`/video detail và adapter phân biệt rõ nguồn automatic/manual, trạng thái đang tìm hồ sơ và trạng thái công việc. Không đưa thuật ngữ DB/model vào thông báo người dùng.
- Rà `results_export.py`, đồng bộ kết quả và `identity_repair.py`: export/import/fingerprint/snapshot mang theo profile tự động khi có, vẫn đọc kết quả cũ thiếu trường/bảng mới. Nếu profile thay đổi làm đổi attribution, rebuild contact/coaching/stats/export trên staging và publish đồng bộ; không sửa riêng chữ trên canvas.
- Endpoint gợi ý format của X.36 có thể giữ tương thích, nhưng luồng chính không chờ gợi ý rồi yêu cầu người dùng chọn lại. Auto format được giải quyết trong pipeline; format đã gắn hồ sơ hợp lệ không bị Pass 1 tự đổi về sau.

### 5. Kiểm chứng và áp dụng

- Trước code đọc lại hồ sơ này, AGENTS và frontend guidelines. Chọn phần triển khai tối thiểu nhưng trọn luồng; ghi lại mọi điều chỉnh nếu audit cho thấy không cần thêm schema hoặc đã có hợp đồng tương đương.
- Test API bằng clip tổng hợp: upload Auto/Đơn/Đôi tự queue, không cần PUT box; pending cũ resume một lần; confirmed cũ không hiện trang vẽ; retry/concurrent request không trùng job; tài khoản khác không tiếp tục được clip.
- Test identity/pose: tự chọn frame, không neo từ khán giả hoặc che khuất, đơn/đôi, chưa đủ người, P3/P4 đổi chỗ, đổi sân, mất dấu, reload/reprocess giữ profile, không tạo metrics từ unknown/MIL. Kiểm tra migration lặp lại, export/import và rollback.
- Browser cả upload mới lẫn clip pending/confirmed-chưa-queue: một lần bấm bắt đầu đi hết bốn bước; không màn khoanh, không nhập tọa độ và không yêu cầu xác nhận danh tính, kể cả fallback/resume. Xác minh `/testing` tương thích.
- Audit video đôi/đơn thật với nhãn người độc lập khi có; hồi quy các mốc X.23/X.32/X.35 theo nguồn còn tồn tại. Nếu clip cũ đã bị người dùng xóa, không phục hồi hoặc tải lại thay họ; dùng clip tham chiếu phù hợp khác và ghi rõ phần chưa kiểm chứng.
- Lệnh dự kiến từ Git root: `backend/.venv/Scripts/python.exe -m pytest backend/app/tests/test_player_identities.py backend/app/cv/tests/test_identity.py backend/app/cv/tests/test_confirmed_identity.py backend/app/cv/tests/test_pose_observations.py backend/app/cv/tests/test_visual_players.py`; bổ sung test profile/export/repair theo thay đổi. `node frontend/verify-pickleiq-integration.mjs`, `node frontend/verify-overlay-draw.mjs`, `npm.cmd run build` và kiểm tra trình duyệt. Đây là lệnh dự kiến, chưa phải kết quả PASS của X.37.

## Tiêu chí nghiệm thu

| Tiêu chí | Bằng chứng cần có |
| --- | --- |
| Chỉ chọn video và bấm bắt đầu, không vẽ/xác nhận người. | Browser Auto/Đơn/Đôi từ upload đến kết quả, bốn bước. |
| Hệ thống tự vẽ box/pose và gán P1–P4 từ người thật. | Source frames, raw detections, neo tự chọn và overlay, không dùng box điền sẵn để thay detector. |
| Pending/confirmed cũ không đưa lại về trang khoanh. | Resume, reload và retry; không trùng job hoặc mất mapping/kết quả. |
| Danh tính ổn định, không trở lại lỗi thiếu/ngã số đã sửa. | Chuỗi đổi vị trí/đổi sân, người chạy biên, khán giả; đo ID switch và thời gian mất khung trên tập đối chiếu. |
| Không đủ dữ liệu vẫn không bắt người dùng vẽ. | Ca che khuất/thiếu detection: tiếp tục phần phân tích hợp lệ, trạng thái chưa xác định rõ; không gán sai số liệu. |
| Bóng/overlay kết thúc đúng pha, báo cáo đúng provenance. | Hai chế độ phát, source-frame/FPS, MIL expiry, contacts/stats/export và `/testing`. |
| Dữ liệu cũ và công việc đang chạy được bảo toàn. | Migration additive, ownership/idempotency, staging/snapshot/rollback, import cũ. |

## Migration và khôi phục dự kiến

- Snapshot trước thay schema/trạng thái/profile. Không xóa bảng manual hoặc reprocess hàng loạt clip cũ. Chuyển pending chưa chạy theo từng video có kiểm tra fingerprint/job/owner.
- Khôi phục mã/hồ sơ clip từ snapshot có kiểm tra thay đổi mới; không rollback cả DB đè các clip/job khác. Bảng auto thêm mới có thể giữ khi quay lại mã cũ, không cần xóa dữ liệu để rollback giao diện.

## Nhật ký và tự review

### Kết quả nghiệm thu 2026-12-02

- Studio còn bốn bước, upload Auto/Đơn/Đôi queue ngay, không render trang khoanh; các clip cũ pending/confirmed chưa chạy tiếp tục bằng API idempotent, không đổi anchor đã xác nhận. `/testing` giữ giao diện và phân quyền riêng.
- `backend/.venv/Scripts/python.exe -m pytest` từ backend với các module `app/tests/test_auto_player_profiles.py`, `test_identity_repair.py`, `test_player_identities.py`, `app/cv/tests/test_identity.py`, `test_confirmed_identity.py`, `test_match_type_preview.py`, `test_pose_observations.py`, `test_visual_players.py`, `test_pass2_player_keys.py`, `test_ball_filter.py`, `app/rallyanalysis/tests/test_contact_detect.py`, `test_waiting_segments.py`: **133 passed**. Bao gồm Auto/Đơn/Đôi, ownership, 12 yêu cầu concurrent chỉ một job, bảo toàn confirmed, đủ/thiếu/che khuất người, profile ready không tính lại, format đủ bằng chứng, cloud roundtrip/legacy/conflict, migration/fingerprint và publish/rollback.
- `node frontend/verify-pickleiq-integration.mjs`, `node frontend/verify-overlay-draw.mjs`, `npm.cmd run build`, `python -m compileall -q backend/app`, `git diff --check`: PASS. `pyflakes` không có sẵn trong venv; không ghi là đã chạy đạt.
- Browser thật trên server/SQLite bản sao ở 8421/5174: pending và confirmed đều vào bước 2, không surface vẽ, gọi tiếp tục lặp giữ một job, confirmed giữ nguyên. Upload Auto chạy qua bước 2→3→4→results; bản chạy cuối có Pass 1, Pass 2, contacts đều done, auto profile ready frame 180, không có manual confirmation. Report dùng template local trong server thử để tránh gọi LLM ngoài; không tuyên bố đã kiểm tra dịch vụ LLM bên ngoài.
- Đã xem kết quả Chrome tại source frame 180 ở 1440×1100 và 1280×900: video readyState=4, có đủ box/pose P1–P4; `/testing` learner bị chặn đúng, admin vào được. Bằng chứng ở `data/debug/x37/browser-evidence-final.json`, `result-1440.png`, `result-1280.png`, `testing-admin.png`. Font icon web không tải được trong browser headless cô lập; không đổi hệ thống icon trong task này.
- Fixture MP4v đầu tiên chạy CV/report được nhưng Chrome không hỗ trợ codec; đã thay bằng WebM/VP8 360 frame với calibration tương ứng trên DB thử và kiểm tra lại đầy đủ. Clip ngắn bị cắt giữa pha dùng nút fallback serve-gate có sẵn để sang tổng hợp, không yêu cầu vẽ người. BUG-0034/0035 đã VERIFIED/CLOSED sau sửa và chạy lại.
- Live DB đã migration additive, backend mới chạy tại 8420, frontend 5173 đáp ứng 200, route start-automatic có trong OpenAPI. Đối chiếu fingerprint snapshot: **8/8 video cũ nguyên trạng**, live không có profile/job test; không phục hồi clip đã xóa hoặc phân tích lại video người dùng. Đã dừng server/browser thử; giữ server local của ứng dụng hoạt động.
- Giới hạn: tự nhận diện vẫn có thể thiếu/unknown khi bị che hoặc hình quá mờ, không cam kết mọi frame đủ bốn số; nhánh MIL chỉ hiển thị box, không tạo pose/metric. Không có bộ nhãn độc lập toàn trận đơn mới; kiểm tra logic đơn bằng fixture, đôi bằng nguồn video còn tồn tại. Các giới hạn không yêu cầu người dùng khoanh lại.

- Triển khai 2026-12-02: bỏ stage/render vẽ tay ở Studio, upload automatic_players và resume needs-start; giữ API manual/testing. Thêm schema/profile tự động, bootstrap từ Pass 1, factory ưu tiên confirmed cũ, pin format khi ready; export/import/repair/fingerprint và rollback tương thích. [DEC-0014](../tracking/DECISIONS.md#dec-0014).
- Đã snapshot live DB `data/debug/x37/before.db` trước migration; chỉ thêm bảng, không reprocess video người dùng. Audit GPU trên DB sao chép original1.1 tự chọn frame 180, đủ bốn VĐV, ba frame kiểm chứng, confidence nhỏ nhất 0,822; đã xem `data/debug/x37/automatic-anchor.png`, đúng người/sân, không khán giả. Clip vdpick6 đã bị xóa trước task nên không phục hồi/chạy lại mốc 7370.
- Review phát hiện BUG-0034 (profile import thiếu metadata gây ghi dở) và browser thật phát hiện BUG-0035 (Pass 2 gọi `_key` chưa định nghĩa). Đã ghi bug trước sửa, thêm regression và chạy lại real pipeline trên bản sao DB; đã xác minh cuối như trên.
- Điều chỉnh ma trận kiểm tra: dùng API cho cả Auto/Đơn/Đôi; browser chạy CV thật cho Auto và kiểm tra chuyển tiếp/idempotency của pending/confirmed cũ. Không chạy ba bản phân tích trùng nguồn chỉ khác tùy chọn. Prose LLM trong server kiểm thử dùng template local; orchestration CV/jobs/contacts/report và frontend thật.

### Lịch sử lập kế hoạch (trước khi người dùng yêu cầu thực hiện)

- Bắt đầu triển khai 2026-12-02: đọc lại kế hoạch/AGENTS/frontend guidelines và mã thực tế trước sửa. Chọn cờ upload automatic_players riêng để không đổi hành vi client manual/testing cũ. Pending cũ được chuyển bằng hồ sơ automatic collecting có kiểm soát; giữ bản ghi pending lịch sử, guard nhận diện việc đã chuyển, không xóa manual confirmed. Bảng auto mới không dùng trạng thái confirmed của người dùng.
- Neo tự động được tìm trước Pass 2 từ candidate Pass 1 trong các pha, kiểm tra lại bằng ba frame liên tiếp; không đủ rõ dùng tracker tự động hiện có, không mở trang khoanh. Snapshot SQLite trước áp schema/dữ liệu local; không queue lại video người dùng để kiểm thử.

- 2026-12-02: Đã đọc mã upload/stage/resume, guard pipeline, schema confirmation, tracker factory/identity và export; đối chiếu X.23/X.36 cùng kế hoạch tích hợp. Xác định cần đổi cả luồng UI và hợp đồng backend, không chỉ ẩn trang.
- Chỉ tạo hồ sơ X.37 và cập nhật sổ trạng thái. Không sửa mã ứng dụng, schema hoặc dữ liệu video; không chạy inference/job, không commit/push.
- Kiểm tra diff/liên kết/đường dẫn của kế hoạch tại thời điểm đó, giữ PLAN_READY; đã được thay bằng triển khai phía trên.
