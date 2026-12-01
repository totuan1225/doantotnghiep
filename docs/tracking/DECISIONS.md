# Quyết định kỹ thuật

## DEC-0010 — Tách khoảng bóng sống khỏi playback và chỉ nối gap ở lớp vẽ

- Ngày: 2026-12-01. Task: [X.34](../tasks/X.34.md), BUG-0030.
- `skipSegments` điều khiển tự bỏ khoảng nghỉ; `overlaySegments` giới hạn đường bóng trên timeline nguồn trong mọi chế độ phát. Adapter giữ `ballSpans` theo frame inclusive, không làm mất gap khi merge/padding playback. Thiếu metadata không cho vẽ bóng vô hạn. Video đã cắt không nhận overlay theo frame nguồn.
- Chỉ nối giữa hai điểm hợp lệ tối đa 0,20 giây với giới hạn khoảng cách/tốc độ; nét đứt thể hiện ước lượng. Vệt 0,55 giây mờ dần và chỉ giữ một marker, không ngoại suy sau phép đo cuối hoặc vượt mốc kết thúc pha. Các tham số thời gian tính theo fps; hình thức tính theo CSS pixel.
- Không ghi điểm nối vào overlay/cache/DB, không dùng để tính contact/metrics/report. Giữ bộ vẽ debug mặc định và dữ liệu đã lưu; backend không đổi trong X.34. Lý do: tránh biến cải thiện hình thức thành phép đo giả hoặc làm cắt sớm pha bóng khi mất dấu.

## DEC-0009 — Giữ raw pose trước ByteTrack, recovery có giới hạn và dự đoán chỉ để hiển thị

- Ngày: 2026-12-01. Task: [X.32](../tasks/X.32.md), BUG-0028.
- Detector trả raw observations; ByteTrack chỉ gắn local track ID, không được xóa raw box chưa được xác nhận. Mỗi sequence có associator riêng. Dùng nguồn pose đầy đủ với NMS đã có của model; chỉ gộp trùng giữa full-frame và crop.
- Crop sân xa theo homography có phần đệm cho thân người, chỉ chạy khi thiếu quan sát; loại crop chạm mép, người nửa sân gần và duplicate. Không mở lề sân để nhận thêm người. Recovery dữ liệu cũ chỉ bổ sung số quan sát còn thiếu, không ép gán P-ID hay tạo người cho đủ số.
- Neo người dùng là bất biến; mẫu góc nhìn chỉ thêm sau nhiều quan sát rõ và không được thắng một reference gốc đang phân biệt tốt. Continuity có thời hạn và bằng chứng độc lập từ box khi tọa độ chân nhiễu.
- `observation_source`, `detection_confidence`, `identity_source` là metadata bổ sung tương thích payload cũ. Chỉ quan sát được quy thuộc mới vào `players`. UI người dùng có thể ẩn badge uncertainty; debug giữ lại. Box dự đoán chỉ tồn tại ở hàm vẽ, nét đứt tối đa 0,2 giây source time theo FPS, không pose giả, không sửa cache và không tính vào metrics/contact/coaching.
- Repair trên snapshot có thể tái dùng cache raw GPU khi source/cache fingerprint khớp; không tin nhãn ID trong cache. Publish overlay/contact/coaching/confirmation cùng transaction sau review. Source video/ball/world/events và nhãn pha được bảo toàn.

## DEC-0008 — Neo danh tính người thật, tách quan sát chưa xác định và sửa clip theo snapshot

- Ngày: 2026-12-01. Task: [X.23](../tasks/X.23.md), BUG-0015.
- Hồ sơ xác nhận frame/box là nguồn gốc P1–P4. Track ID chỉ hỗ trợ continuity ngắn; số không đánh lại ở serve hoặc đầu window. Nhánh legacy cũng giữ descriptor ban đầu và không cập nhật profile khi ghép mơ hồ. Histogram vùng quần hỗ trợ hai người mặc cùng áo.
- Tracker confirmed giới hạn theo đội đã xác minh, dùng đủ hai đội qua nhiều frame để xác nhận đổi sân; continuity ngắn vẫn giữ người khi phía sân nhiễu sát lưới. Việc một người quay mặt áo tối không đủ để chuyển họ sang đội kia. Không đặt P3 cố định bên trái hay khóa near/far suốt trận.
- Chỉ `players` chứa danh tính có thể quy thuộc. `unidentified_players` giữ box/keypoint/court/track để có thể audit/reidentify lại, không mượn track ID thành player ID. Canvas vẽ trung tính `P?`; contacts/metrics không quy thuộc các quan sát này cho người cụ thể.
- Sửa clip cũ qua CLI offline `repair_player_identity.py`: validate neo, SQLite backup, stage lại identity/contact/coaching/export trên bản sao, kiểm tra fingerprint trước publish và thay bốn bảng kết quả theo video trong một transaction. API PUT xác nhận ban đầu vẫn bất biến, không mở đường đổi mapping khi đã có kết quả. Có `--rollback` và kiểm thử rollback khi transaction lỗi.
- Coaching của lần repair dùng template cục bộ trên số liệu mới, không tái sử dụng prose gán sai người; manifest ghi `coaching_source=local_templates`. Video/ball/world/event và nhãn pha không bị viết lại. Snapshot/crop/export kiểm chứng nằm ở `data/debug/` đã ignore, không đưa vào Git.

## DEC-0007 — Xác minh live yếu bằng quan sát thật, giữ định danh pha đã lưu

- Ngày: 2026-11-30. Task: [X.25](../tasks/X.25.md), BUG-0026.
- Dùng bộ kiểm tra chung trong `rallyanalysis/active_play.py` cho API refined và readiness. Chỉ loại candidate tự động có điểm live dưới 0.60 và đủ quan sát bóng một phía không chứng minh được rally/serve hỏng; thiếu tracking hoặc điểm live không rõ thì bảo toàn kết quả. Không dùng điểm nội suy làm bằng chứng crossing.
- `GET /api/videos/{id}/refined` thêm `excluded_rallies` theo frame nguồn, gồm reason `no_live_play_evidence`. Frontend giữ fps của clip, bỏ riêng feedback trong vùng này khỏi danh sách và thao tác seek. Báo cáo lưu, overlay, Pass 1 và media không đổi; không tự sinh lại nhận xét LLM.
- Readiness phân biệt không có refine hợp lệ (`None`, cho phép fallback cũ) với refine đã xác định toàn bộ là non-play (`[]`, không fallback vào window chờ). Giữ ordinal ID `_sN` trước khi lọc để contact/report không trỏ nhầm pha. Nhãn human và lựa chọn user_drawn vẫn được ưu tiên theo hợp đồng hiện hành.

## DEC-0006 — Quản trị theo module và thu hồi phiên khi đổi quyền

- Bổ sung theo phản hồi BUG-0023: ADMIN xác thực tại trang gốc được chuyển mặc định đến `/admin` (cả đăng nhập mới và khôi phục phiên). Deep link `/testing` giữ nguyên; admin có thể chủ động quay về Studio qua nút Về ứng dụng trong phiên đang mở.

- Ngày: 2026-11-30. Task: [X.29](../tasks/X.29.md).
- Route `/admin` và API `/api/admin` dùng chung session/backend PickleIQ; mọi API quản trị kiểm tra role ADMIN. Frontend giữ Studio/testing đã mở khi điều hướng bằng history, direct link được phục vụ cả dev và bản build.
- Triển khai Mốc A bằng dữ liệu thực: tài khoản, video, jobs, nhật ký và trạng thái hệ thống. Module LMS/webcam/classifier/chiến thuật-highlight hiển thị chưa tích hợp cho tới khi task phụ thuộc hoàn tất; không tạo CRUD giả.
- Thêm `users.auth_version` và claim JWT `ver`; tăng version khi đổi role/trạng thái, kiểm tra ở cả middleware/dependency. Token cũ không có claim được xem như version 0 để giữ phiên hợp lệ trong lần nâng cấp đầu. Khóa rồi mở tài khoản không khôi phục token trước đó.
- Migration chỉ cộng thêm schema, tạo bản sao SQLite `.pre-admin-*` trước khi nâng cấp DB có users cũ; không đổi ID/owner/media. Account update và audit commit cùng transaction; không cung cấp thao tác xóa dữ liệu trên admin ở mốc này.
- Retry chỉ áp dụng Pass 1/Pass 2 đã lỗi/hủy và video không có job active, dùng pipeline hiện có; cancel là yêu cầu hợp tác tới JobRunner hiện tại. RUN_PROCESSING=0 trả lỗi rõ ràng vì chưa có hợp đồng điều khiển worker cloud từ xa. Giữ cơ chế tự upload/phân tích hiện có; chưa thêm approval/quota vào pipeline.

## DEC-0001 — Lưu quy trình và hồ sơ thực hiện trong PickleIQ

- Ngày 2026-11-19. Người dùng chọn PickleIQ làm codebase chính.
- Đặt hướng dẫn chính và sổ theo dõi trong Git root của PickleIQ để dùng được khi làm việc từ workspace hoặc mở riêng repo. Hướng dẫn ở workspace dẫn vào PickleIQ và tới tài liệu tích hợp chung.
- Giữ mã task tích hợp khi triển khai. Cập nhật trạng thái trong `TASK_STATUS.md` để hồ sơ PickleIQ đi cùng lịch sử của repo.
- [Hồ sơ X.01](../tasks/X.01.md)

## DEC-0002 — Gọt pha bóng theo vùng bóng sống trong sân & gate `partner_depth_stagger_m` sau cú thứ 5

- Ngày 2026-11-25. Liên quan task [X.09](../tasks/X.09.md) và bug [BUG-0006](BUGS.md#bug-0006).
- **Quyết định**:
  1. Giữ nguyên ngưỡng `refine/features.py` và `refine/serve_gate.py`, không xóa dữ liệu raw Pass 1/Pass 2 trong bảng `overlays` để giao diện gỡ lỗi nội bộ `/testing` (`VideoPlayer.jsx`) vẫn xem được toàn bộ ngữ cảnh thô.
  2. Thực hiện gọt sát pha bóng sau bước `verdict == "rally"` bằng module dùng chung `rallyanalysis/active_play.py` (`trim_active_play_spans`), giữ lại các khoảng mà bóng `world` thực sự nằm trong sân (`[-0.5, COURT_W+0.5] x [0, COURT_L]`) kèm lead-in `0.6s` và tail `0.5s`, đồng thời tách đoạn nếu có khoảng chết $\ge 3.5$s (fallback giữ nguyên khoảng gốc nếu có $< 5$ điểm `world`).
  3. Trong `readiness._get_rallies`, ưu tiên `human > pass2 > refined > pass1` (vẫn bảo toàn fallback `pass1` khi `zeroKept` cho X.06 và bảo toàn các khoảng `user_drawn`).
  4. Trong `frame_metrics.positioning_frame_values`, gate `partner_depth_stagger_m` theo `established` (chỉ chấm sau cú đánh thứ 5) giống `kitchen_distance_m` và `transition_zone_occupancy`, tránh báo lỗi sai đội hình nhận giao bóng đứng trước-sau.
  5. Ở giao diện người dùng (`VideoPreview.jsx`, `processingAdapter.js`, `overlayDraw.js`), sử dụng trực tiếp `refinedSegments` không cộng thêm đệm `±0.75s` và ẩn hoàn toàn overlay ngoài active rally (`staleLookback: 4`, `minFrame`).
- **Lý do & ảnh hưởng**:
  - Sửa đổi ngưỡng trực tiếp trong `refine/features.py` qua thử nghiệm trước đó làm từ chối nhầm các pha rally thật dài (`W6` trên `vid pcik2.mp4` và `6399..7146` trên `original.mp4`). Tách gọt thành lớp post-verdict đảm bảo an toàn và có hiệu lực ngay lập tức trên các clip đã chạy Pass 2 trước đó mà không phải xử lý lại CV nặng.

## DEC-0003 — Tính toán bảng Kết quả trận đấu từ dữ liệu Pass 2 hiện có không chạy lại CV/LLM

- Ngày 2026-11-25. Liên quan task [X.13](../tasks/X.13.md).
- **Quyết định**:
  1. Thay vì nhồi số liệu cứng hay chạy thêm job AI nặng, bảng `KẾT QUẢ TRẬN ĐẤU` tổng hợp trực tiếp khi có yêu cầu đọc (`GET /api/rally-analysis/{video_id}/match-summary`) từ các pha đang hoạt động (`readiness.get_analyzable_rallies`), quỹ đạo bóng `world`/`evt` và tọa độ sân `cxy` trong `overlays`, cùng `contact_events`.
  2. Quy ước đội trùng với màu khung người chơi trên video: `Đội A` (`far`, nhấn cam `#f0883e`) và `Đội B` (`near`, nhấn xanh lá `#3fa34d`), chấm điểm theo số pha thắng (`1` điểm/pha thắng; để `null` / `—` nếu không xác định được kết quả pha nào thay vì bịa tỉ số).
  3. Đếm cú đánh ưu tiên `_confirmed_net_crossings` đã chống rung `0.35s` (+1 nếu có `hit` sau lần qua lưới cuối) và chỉ gom cụm `contact_events` (`0.45s`) khi pha bóng hoàn toàn thiếu `world` track (tránh đếm trùng nhiều đỉnh cổ tay của cả 4 VĐV trên 1 cú đánh).
  4. Quãng đường VĐV chính lấy mẫu mỗi `0.20s` (lọc bước `< 0.08m` và bước nhảy tracking `> 7.5 m/s`); `Forward Pressure` đo tỷ lệ thời gian VĐV chiếm gần bếp (`<= 1.2m`) hoặc di chuyển tiến lên lưới (`>= 0.35 m/s`); `Finishing Ability` kết hợp tỷ lệ pha dứt điểm thắng (`winner_*`) và tỷ lệ chuyển hóa thành công khi đội thắng đã áp sát vùng bếp cuối pha (`<= 1.5m` trong `2.0s` cuối).
- **Lý do & ảnh hưởng**:
  - Giúp toàn bộ các clip cũ trong `Past Clips` hiển thị ngay bảng kết quả thật khi người dùng mở lại mà không cần reprocess, đồng thời giữ nguyên tắc thoái lui trung thực của PickleIQ trên các clip thiếu hiệu chỉnh sân hoặc thiếu dữ liệu bóng.

## DEC-0004 — Cách ly giao diện Studio mới (Stitch) khỏi công cụ nội bộ `/testing` và lưu khóa MCP ngoài Git

- Ngày 2026-11-25. Liên quan task [X.14](../tasks/X.14.md).
- **Quyết định**:
  1. Lưu khóa API Google Stitch (`X-Goog-Api-Key`) duy nhất trong cấu hình toàn cục `C:\Users\Tuan\.gemini\config\mcp_config.json` qua `agy.exe mcp add`, tuyệt đối không tạo `.agents/mcp_config.json` chứa secret trong repo Git.
  2. Triển khai giao diện mới từ Stitch dưới `frontend/src/studio/` với CSS thuần tự đóng gói theo lớp `.studio-root` (tải font Google + Material Symbols ở `index.html`, không thêm gói Tailwind CDN phụ thuộc mạng lúc build), thay thế `PickleIQApp` ở [AppRoot.jsx](../../frontend/src/AppRoot.jsx) nhưng tái sử dụng trực tiếp [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js) và [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx).
  3. Bảo toàn 100% route và kiểu dáng của công cụ nội bộ `/testing`.
- **Lý do & ảnh hưởng**:
  - Đảm bảo không rò rỉ khóa API khi commit, không trùng/vỡ CSS ở `/testing`, mọi sửa lỗi tracking (`X.09`–`X.12`) và bảng kết quả (`X.13`) tự động có hiệu lực trên giao diện Studio mới, đồng thời dễ dàng chỉnh sửa từng thẻ/màn hình theo phản hồi tiếp theo của người dùng.

## DEC-0005 — Lớp gọi AI chuẩn OpenAI (`llm_client.py`) và lưu cấu hình runtime trong SQLite `llm_settings`

- Ngày 2026-11-26. Liên quan task [X.15](../tasks/X.15.md) và bug [BUG-0011](BUGS.md#bug-0011).
- **Quyết định**:
  1. Chuẩn hóa mọi cuộc gọi AI qua [llm_client.py](../../backend/app/llm_client.py) dùng SDK chính thức `openai>=1.50.0` (`/v1/chat/completions`, `tools`/`tool_calls`) làm chuẩn mặc định khi `OPENAI_API_KEY` hiện diện (`provider="auto"`), hỗ trợ đầy đủ `https://api.pgsgrove.com/v1` và các model `deepseek-v4.1-flash`, `deepseek-v4.1-flash-1017`, `mimo-v2.6-flash`, `deepseek-v4-flash-0731`, `glm-5.3-flash`, đồng thời giữ nguyên nhánh `anthropic` cho tương thích ngược.
  2. Lưu cấu hình từ Trang Cài đặt AI vào bảng đơn dòng SQLite `llm_settings` (`id=1`) trong [db.py](../../backend/app/db.py) theo thứ tự ưu tiên: `DB llm_settings` → `.env` (`config.py`) → mặc định (`https://api.pgsgrove.com/v1`, `deepseek-v4.1-flash`, `vi`). Endpoint HTTP chỉ trả khóa đã che (`pgsk_••••xxxx`), không bao giờ trả khóa gốc về trình duyệt và giữ nguyên khóa đang lưu nếu người dùng cập nhật form với ô API Key để trống.
  3. Mặc định `OPENAI_VISION_ENABLED=false` cho các model text `-flash`, tự động thử lại bỏ ảnh (`text-only`) hoặc bỏ `response_format={"type": "json_object"}` khi gateway trả HTTP 400/422, và tách thẻ `<think>...</think>` / markdown fence trước khi parse JSON.
  4. Tách `allow_fallback=False` ở `coaching.build_report()` khỏi luồng API nút **"Tạo lại AI"** (`strict=true` trên `POST /api/rally-analysis/{video_id}/coaching-report`) để lỗi thiếu/sai key báo thẳng về UI thay vì âm thầm ghi đè report cũ bằng nhận xét mẫu tĩnh.
- **Lý do & ảnh hưởng**:
  - Người dùng đổi Base URL, API Key và Model trực tiếp trên web mà không phải sửa `.env` hay khởi động lại server; toàn bộ 3 điểm AI (`coaching.py`, `reporter.py`, `chat.py`) chuyển dùng cùng cấu hình; vẫn bảo toàn toàn bộ unit test `SYSTEM` và mock Anthropic cũ.
