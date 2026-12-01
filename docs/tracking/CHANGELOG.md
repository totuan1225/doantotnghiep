# Changelog PickleIQ

Mỗi mục có ngày, ID task, thay đổi, kết quả kiểm tra và liên kết hồ sơ. Thêm mục mới nhất ở đầu. Ghi ID các bug đã sửa nếu có.

## X.34 — Đường bóng gọn hơn, nối gap ngắn và tắt đúng cuối pha

2026-12-01 · [Hồ sơ X.34](../tasks/X.34.md) · BUG-0030 CLOSED · [DEC-0010](DECISIONS.md#dec-0010).

- Tách giới hạn bóng sống khỏi auto-skip, giữ gap qua merge/padding, áp dụng ở cả toàn video và chỉ xem pha. Sửa null ball end và tải đuôi qua biên chunk.
- Vệt đỏ san hô 0,55 giây, đầu rõ/đuôi mờ, một marker; nối ngắn có giới hạn bằng nét đứt, tham số theo fps và độ dày theo CSS pixel. Giữ debug và player overlay.
- `node frontend/verify-overlay-draw.mjs`, `node frontend/verify-pickleiq-integration.mjs`, `npm.cmd run build`, `git diff --check` PASS. Chrome clip thật: 28 ca pause/tua × chế độ/viewport, 3 tốc độ, fullscreen và `/testing` đạt; frame 1934 không còn vệt, 1370/1385 có nối. Giữ nguyên 14.384 overlay entry, không chạy lại model hoặc thay báo cáo.

## X.32 — Khôi phục P4 và bỏ badge P? ở giao diện người dùng

2026-12-01 · [Hồ sơ X.32](../tasks/X.32.md) · BUG-0028 CLOSED · [DEC-0009](DECISIONS.md#dec-0009).

- Giữ raw pose trước ByteTrack; bổ sung crop sân xa có kiểm tra calibration/truncation/NMS và confidence chân. Identity có continuity dựa trên box, hồ sơ gốc bất biến và mẫu góc nhìn đã xác minh.
- Giao diện người dùng giữ khung trung tính cho uncertainty, không hiện badge P?; dự đoán ngắn có nét đứt chỉ ở lớp hiển thị, không tạo pose/metrics giả. Debug vẫn đọc được trạng thái.
- Đã áp dụng v8 cho `vdpick6.mp4`: 3455/3539 đủ P1–P4; đủ bốn box 7.319→12.000 trên 14.384 frame, P4 pha 7 159→333/370 frame. Bảo toàn source geometry/ball/world/events và nhãn pha; tạo lại contact/coaching/summary/export theo snapshot, có rollback.
- 115 pytest PASS, overlay/adapter fixtures PASS, frontend build PASS; kiểm chứng CUDA và Chrome seek/reload, canvas đủ số tại mốc bắt buộc và không P?. GPU steady khoảng 69,92ms khi cần crop, 32,53ms khi đủ người toàn ảnh. Không commit/push trong lượt triển khai này.
- Lỗi dev server reload ngoài phạm vi được ghi BUG-0029 / X.33, có cách chạy server riêng để tiếp tục kiểm chứng.

## X.31 — Git history mới và repo cá nhân

2026-12-01 · [Hồ sơ X.31](../tasks/X.31.md).

- Tạo lịch sử mới từ working tree PickleIQ và push `main` lên `totuan1225/doantotnghiep`; không force push. Git metadata cũ được giữ local trong `data/backups/`.
- Ignore secrets, database/video/export/ảnh debug/model/installer/dependencies/cache và output shell rỗng; giữ mã frontend/backend, tài liệu và 12 script backend. README có lệnh cài đặt và giữ nguồn gốc upstream.
- Dockerfile không COPY trọng số ngoài Git; thêm `.dockerignore`. Staged scan không phát hiện secret theo mẫu hoặc payload local bị loại; frontend build PASS. Chưa build lại Docker/GPU trong task Git.
- GitHub đã nhận initial commit `b1cb04e`; commit bàn giao bổ sung hồ sơ và dọn file rỗng. Dữ liệu người dùng không được đưa lên GitHub.

## X.23 — đang triển khai

2026-12-01 · Xác nhận P1–P4 trước khi phân tích (tiếp tục BUG-0015).

- Thêm bảng `player_identity_confirmations` (pending/confirmed, frame gốc, box chuẩn hóa) và API `GET/PUT /videos/{id}/player-identities` + `GET .../frame`; owner-only, idempotent, từ chối khi job đang chạy hoặc clip đã có kết quả.
- Upload Studio gửi `confirm_players` và **không queue Pass 1**; `require_confirmation` chặn `start_processing`, `_build_do_pass2*`, `process-single-rally`, `process-selection(s)` trước mọi side effect.
- `ConfirmedIdentityTracker` (mới) dùng frame/box xác nhận làm profile bất biến, hai vùng ngoại hình, continuity ngắn có kiểm tra; khi overlap/hoà/thiếu bằng chứng thì để trống số thay vì đoán. Pass 2 và `reidentify_stored_pass2` dùng tracker này và ghi `unidentified_players`.
- Studio có bước 2 mới "Xác Nhận P1–P4" (vẽ/kéo trên frame, nhập toạ độ bằng bàn phím, đổi khung xoá vùng); resume clip `pending` quay lại đúng bước; bước tải video buộc chọn Đơn/Đôi.
- **Chưa kiểm thử**: phiên hiện tại chặn Bash nên chưa chạy `pytest`/`npm run build`/verify fixtures. Cần chạy `pytest app/tests/test_player_identities.py app/cv/tests/test_confirmed_identity.py -q`, `node frontend/verify-pickleiq-integration.mjs`, `npm run build` trước khi chuyển `IN_REVIEW`.
- [Hồ sơ X.23](../tasks/X.23.md)

## X.29

2026-11-30 · Trang quản trị PickleIQ Mốc A tại `/admin`.

- Bổ sung sửa BUG-0023: tài khoản ADMIN đăng nhập hoặc khôi phục phiên ở `/` tự vào `/admin`; learner vẫn vào Studio. Build và Chrome kiểm tra 7 luồng điều hướng/deep link đạt, không lỗi runtime.

- Thêm tổng quan, tìm/lọc/phân trang tài khoản và video, khóa/mở/đổi role, theo dõi và hủy/thử lại tác vụ, nhật ký quản trị, trạng thái máy chủ và module chưa tích hợp. Route/API chỉ dành cho ADMIN; Studio có liên kết Quản trị, deep link/reload và history hoạt động.
- Thêm bảng audit và phiên bản phiên đăng nhập để thu hồi token khi đổi quyền/trạng thái; backup SQLite tự động trước migration, giữ ID/owner/media. Dữ liệu thật trước/sau có đủ 12 video, có backup `.pre-admin-*`.
- Theo yêu cầu bổ sung, tạo admin local riêng với mật khẩu ngẫu nhiên băm Argon2, backup `.pre-admin-account-*` và audit `account.bootstrap`; HTTP thật xác nhận login/me/overview, giữ đủ 12 video. Thông tin đăng nhập chỉ cung cấp cho người dùng, không lưu trong tài liệu/mã nguồn.
- `npm.cmd run build` đạt; `pytest app/tests/test_admin.py app/tests/test_auth.py -q` đạt 14 tests. Chrome headless dùng DB/video tổng hợp xác nhận login/deep link/reload, cập nhật role/audit, phát video, chặn non-admin, trạng thái module/cloud, bố cục 1280/1440 và bảo toàn Studio khi quay lại từ admin.
- Sửa/đóng BUG-0021 (SQL phân trang join) và BUG-0022 (unmount Studio khi chuyển sang admin). Mốc LMS/webcam/classifier/chiến thuật-highlight sẽ theo các task tích hợp phụ thuộc, chưa có CRUD giả. Không chạy lại pipeline CV/GPU nặng.
- [Hồ sơ và bằng chứng X.29](../tasks/X.29.md) · [Quyết định DEC-0006](DECISIONS.md#dec-0006--quản-trị-theo-module-và-thu-hồi-phiên-khi-đổi-quyền).

## X.28

2026-11-27 · Bảo đảm mốc nhận xét AI có đại diện cho người chơi có ứng viên hợp lệ.

- Thêm `_ensure_player_tip_coverage()` trong [coaching.py](../../backend/app/rallyanalysis/coaching.py): dành một mốc cho mỗi người chơi có ứng viên lỗi vượt ngưỡng; nếu model bỏ hết ứng viên của một người, dùng template góp ý theo category đã có. Các mốc còn lại theo thứ hạng, tối đa 8 và không trùng giây.
- Tạo lại báo cáo live `original1.1.mp4` (`b24a034c36b5437090a2e7f1b274df89`) qua `deepseek-v4.1-flash`: 8 tips gồm P1=3, P2=2, P3=2, P4=1; GET xác nhận kết quả đã lưu và có đủ tổng kết 4 người. `py_compile` thành công; không chạy automated test theo hướng dẫn cấp phiên.
- Sửa và đóng [BUG-0020](BUGS.md#bug-0020).
- [Hồ sơ và review X.28](../tasks/X.28.md)

## X.21

2026-11-26 · Sửa lỗi không phát được video nặng non-faststart (`original1.mp4`) và tối ưu streaming / hydration.

- Bổ sung [mp4_faststart.py](../../backend/app/cv/mp4_faststart.py) dời atom `moov` lên trước `mdat` (`stco`/`co64`) hoàn toàn bằng Python không re-encode; nối vào `upload_video` tại [media.py](../../backend/app/api/media.py) và chạy dời an toàn cho 4 clip nhàn rỗi (`0409fe48`, `1119421f`, `3c717a3f`, `8608e934`).
- Chuẩn hóa endpoint `/videos/{video_id}/stream` ([media.py](../../backend/app/api/media.py)): hỗ trợ `HEAD`, `_parse_byte_range` chuẩn `bytes=-N` & `416`, `Cache-Control: no-transform`, và generator bất đồng bộ `_CHUNK = 256 KB` kiểm tra `request.is_disconnected()`.
- Thêm `OverlayReader` vào [overlays.py](../../backend/app/cv/overlays.py) và truyền dùng chung qua [readiness.py](../../backend/app/rallyanalysis/readiness.py), [report_stats.py](../../backend/app/rallyanalysis/report_stats.py) (`10.86s -> 2.13s`), [match_summary.py](../../backend/app/rallyanalysis/match_summary.py) và [annotate.py](../../backend/app/api/annotate.py); tách `getReportStats` chạy nền trong [StudioApp.jsx](../../frontend/src/studio/StudioApp.jsx).
- Bổ sung `onError`, `onPlaying`, trạng thái đệm và nút **Thử tải lại video** trong [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx) và [pickleiq.css](../../frontend/src/pickleiq/pickleiq.css).
- Sửa và đóng [BUG-0013](BUGS.md#bug-0013). Kiểm thử [test_mp4_faststart.py](../../backend/app/cv/tests/test_mp4_faststart.py) (`6/6`), `readiness`/`report_stats`/`match_summary` self-check, `test_match_summary.py` (`8/8`), `test_llm_client.py` (`7/7`), `verify-overlay-draw.mjs`, `verify-pickleiq-integration.mjs`, `npm run build` (`1.21s`) và phát live `original1.mp4` trên Chrome headless (`readyState=4`, `HEAD 200`, `206`, frame `98 -> 173` kèm overlay) đều đạt.
- [Hồ sơ và kết quả review X.21](../tasks/X.21.md)

## X.20

2026-11-26 · Chuyển trang Tổng quan thành Trang Cá Nhân và dồn toàn bộ phân tích trận đấu vào Phòng Video AI.

- Thêm bảng `user_profile` ([db.py](../../backend/app/db.py#L269-L279)) và endpoint `GET/PUT /api/profile` ([settings.py](../../backend/app/api/settings.py#L31-L82)), nối qua [api.js](../../frontend/src/api.js#L161-L166) và `durationSeconds` ở [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js#L413-L421).
- Chuyển [OverviewDashboard.jsx](../../frontend/src/studio/OverviewDashboard.jsx) và mục sidebar ở [StudioApp.jsx](../../frontend/src/studio/StudioApp.jsx) thành **Trang cá nhân** (hồ sơ VĐV sửa & lưu SQLite, 4 KPI tổng hợp sự nghiệp/video, lịch sử trận đấu, bỏ nút tải video khỏi Trang cá nhân & topbar).
- Chuyển toàn bộ khối phân tích chuyên sâu (**Diễn biến thời lượng pha**, **Phân bổ vùng đánh bóng**, **Bản đồ sân & cự ly từng VĐV**) cùng thẻ **Tổng kết huấn luyện AI từng VĐV** sang [VideoAnalysisWorkspace.jsx](../../frontend/src/studio/VideoAnalysisWorkspace.jsx#L848-L1095).
- Kiểm thử `test_llm_client.py` (`7/7`), `test_match_summary.py` (`8/8`), `verify-overlay-draw.mjs`, `verify-pickleiq-integration.mjs`, `npm run build` (`60 modules`, `1.12s`) và HTTP live `/api/profile` đều đạt.
- [Hồ sơ và kết quả review X.20](../tasks/X.20.md)

## X.19

2026-11-26 · Khắc phục lỗi bỏ sót Player 4 trong nhận xét coaching (`_cap_categories_fairly`).

- Bổ sung `_cap_categories_fairly` trong [coaching.py](../../backend/app/rallyanalysis/coaching.py#L889-L940) chia lượt công bằng theo từng `player_id` khi cắt `category_cap`, tránh tình trạng 3 VĐV đầu chiếm hết suất một hạng mục áp đảo (`transition`) và làm rớt VĐV thứ 4 dù CV tracking đã nhận diện đầy đủ; đồng thời nhắc model OpenAI phủ đủ tất cả `player_label` hiện diện.
- Thêm test hồi quy `test_category_cap_preserves_fair_player_coverage_when_dominant_category_caps` vào [test_coaching.py](../../backend/app/rallyanalysis/tests/test_coaching.py#L1501-L1519).
- Sửa và đóng [BUG-0012](BUGS.md#bug-0012). Kiểm thử `test_coaching.py` (`98/98`), `test_llm_client.py` (`7/7`), `test_match_summary.py` (`8/8`) và tạo lại báo cáo live trên clip `44940d65` qua `deepseek-v4.1-flash` xác nhận đủ cả 4 VĐV (`Player 1..4`) trong `tips` và `general_feedback`.
- [Hồ sơ và kết quả review X.19](../tasks/X.19.md)

## X.18

2026-11-26 · Bỏ bước duyệt pha thủ công, tự động đưa toàn bộ pha Pass 1 sang Pass 2 Tracking.

- Rút gọn quy trình tại [PipelineWorkflow.jsx](../../frontend/src/studio/PipelineWorkflow.jsx) & [studio.css](../../frontend/src/studio/studio.css) thành 4 bước (`Tải Video` → `Tìm Pha Bóng` → `Tracking Chi Tiết` → `Tổng Hợp AI`), bỏ `ReviewStep` thủ công, thêm `proceedToPass2` tự động đẩy toàn bộ `retainedRallies` sang `submitRallySelections` ngay khi Pass 1 hoàn tất, đồng thời hiển thị chip tiến độ từng pha trong `Pass2Step`.
- Cập nhật [StudioApp.jsx](../../frontend/src/studio/StudioApp.jsx), [OverviewDashboard.jsx](../../frontend/src/studio/OverviewDashboard.jsx) và [ClipsLibrary.jsx](../../frontend/src/studio/ClipsLibrary.jsx) để clip trạng thái `needs-review` (đã có Pass 1) bấm vào là tự chạy thẳng Pass 2 Tracking luôn.
- Kiểm thử `verify-overlay-draw.mjs`, `verify-pickleiq-integration.mjs`, `npm run build` (`60 modules`, `3.90s`) và HTTP live trên Vite đều đạt.
- [Hồ sơ và kết quả review X.18](../tasks/X.18.md)

## X.17

2026-11-26 · Hiển thị danh sách đầy đủ các pha & thanh timeline trực quan ở Bước 3 Duyệt pha.

- Thiết kế lại `ReviewStep` trong [PipelineWorkflow.jsx](../../frontend/src/studio/PipelineWorkflow.jsx) và [studio.css](../../frontend/src/studio/studio.css): bổ sung bản đồ thanh timeline toàn bộ các pha dưới video theo màu trạng thái (`ĐÃ GIỮ`, `CHỜ DUYỆT`, `BỎ QUA`, pha vẽ tay), HUD mốc pha đang xem, nút **Phát Pha X** tự dừng cuối pha, cột danh sách đầy đủ `Pha 1..N` (giờ, thời lượng, frame, toggle `✓ Giữ`/`✕ Bỏ` từng thẻ, `Giữ hết`/`Đặt lại`), và hộp `Bổ sung pha bị sót bằng tay` thu gọn không che danh sách.
- Kiểm thử `verify-overlay-draw.mjs`, `verify-pickleiq-integration.mjs`, `npm run build` (`60 modules`, `1.19s`) và HTTP `200` trên Vite (`PipelineWorkflow.jsx`, `studio.css`) đều đạt.
- [Hồ sơ và kết quả review X.17](../tasks/X.17.md)

## X.16

2026-11-26 · Làm rõ badge đánh số player (`P1–P4`) trên lớp overlay video.

- Nâng cấp `drawPlayers` với `drawPlayerBadge` trong [overlayDraw.js](../../frontend/src/overlayDraw.js): co giãn cỡ chữ theo độ rộng canvas (`22 * scale`, tương đương `33px` đậm `800` trên `1920x1080`), nền tối `rgba(10, 14, 22, 0.94)` bo góc `roundRect` với viền màu đội (`#58a6ff` / `#ff9248`) và chữ `#ffffff` căn giữa phía trên hộp VĐV kèm kẹp mép an toàn.
- Cập nhật kiểm tra kích thước canvas trong [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx) và fixture trong [verify-overlay-draw.mjs](../../frontend/verify-overlay-draw.mjs).
- Kiểm thử `verify-overlay-draw.mjs`, `verify-pickleiq-integration.mjs`, `npm run build` (`60 modules`, `1.39s`) và HTTP `200` trên `src/overlayDraw.js` đều đạt.
- [Hồ sơ và kết quả review X.16](../tasks/X.16.md)

## X.15

2026-11-26 · Tích hợp AI chuẩn OpenAI Chat Completions và xây dựng Trang Cài đặt Cấu hình (URL, API Key, Model).

- Bổ sung SDK `openai` (`openai==3.59.0` trong `.venv`, khai báo `openai>=1.50.0` ở [requirements.txt](../../backend/requirements.txt)), mở rộng [config.py](../../backend/app/config.py) & [.env.example](../../.env.example), tạo bảng SQLite `llm_settings` trong [db.py](../../backend/app/db.py).
- Xây dựng module [llm_client.py](../../backend/app/llm_client.py) hỗ trợ chuẩn OpenAI `/v1/chat/completions` (`https://api.pgsgrove.com/v1`, `deepseek-v4.1-flash` và danh sách model cấu hình), chuẩn hóa URL, che API Key (`mask_api_key`), bóc `<think>` / fenced JSON, auto-retry khi gateway từ chối `response_format` hoặc `image_url`, và vòng lặp `tool_calls`.
- Tạo router [settings.py](../../backend/app/api/settings.py) gắn vào [main.py](../../backend/app/main.py) (`GET/PUT /api/llm/settings`, `DELETE /api/llm/settings/key`, `POST /api/llm/settings/test`, `POST /api/llm/models/discover`); nâng cấp [coaching.py](../../backend/app/rallyanalysis/coaching.py), [rally_analysis.py](../../backend/app/api/rally_analysis.py) (`model`, `strict`), [reporter.py](../../backend/app/analysis/reporter.py) và [chat.py](../../backend/app/api/chat.py).
- Tạo trang [SettingsPage.jsx](../../frontend/src/studio/SettingsPage.jsx) (form URL/Key/Model, preset PGSGrove/OpenAI/Ollama, khung Dán nhanh từ `.env`, Test kết nối, tải `/models`), tích hợp vào [StudioApp.jsx](../../frontend/src/studio/StudioApp.jsx), [api.js](../../frontend/src/api.js), [studio.css](../../frontend/src/studio/studio.css), và thêm cụm chọn model + **"Tạo lại AI"** vào [VideoAnalysisWorkspace.jsx](../../frontend/src/studio/VideoAnalysisWorkspace.jsx) & [OverviewDashboard.jsx](../../frontend/src/studio/OverviewDashboard.jsx).
- Sửa và đóng [BUG-0011](BUGS.md#bug-0011). Kiểm thử `compileall`, [test_llm_client.py](../../backend/app/rallyanalysis/tests/test_llm_client.py) (`7/7`), [test_match_summary.py](../../backend/app/rallyanalysis/tests/test_match_summary.py) (`8/8`), [test_coaching.py](../../backend/app/rallyanalysis/tests/test_coaching.py) (`97/97`), `verify-pickleiq-integration.mjs`, `verify-overlay-draw.mjs`, Vite `npm run build` (`60 modules`, `1.03s`) và HTTP live (`8420`/`5173`) đều đạt.
- [Hồ sơ và kết quả review X.15](../tasks/X.15.md) · [DEC-0005](DECISIONS.md#dec-0005)

## X.14

2026-11-25 · Thiết lập Google Stitch MCP và chuyển giao diện chính sang PickleIQ Studio.

- Cấu hình `stitch` MCP toàn cục ngoài Git (`C:\Users\Tuan\.gemini\config\mcp_config.json`) bằng `agy.exe mcp add`, kết nối thành công tới project Stitch `1309400391315724966` (*Nền Tảng Phân Tích Thể Thao*).
- Xây dựng giao diện mới trong `frontend/src/studio/` ([StudioApp.jsx](../../frontend/src/studio/StudioApp.jsx), [OverviewDashboard.jsx](../../frontend/src/studio/OverviewDashboard.jsx), [VideoAnalysisWorkspace.jsx](../../frontend/src/studio/VideoAnalysisWorkspace.jsx), [ClipsLibrary.jsx](../../frontend/src/studio/ClipsLibrary.jsx), [PipelineWorkflow.jsx](../../frontend/src/studio/PipelineWorkflow.jsx), [studioStats.js](../../frontend/src/studio/studioStats.js), [studio.css](../../frontend/src/studio/studio.css)) áp dụng hệ màu/bố cục Stitch (`#0f131c` + `#ccff80` + `#4cd7f6`) và đấu nối hoàn chỉnh vào dữ liệu thật (`listPastClips`, `match-summary`, `report-stats`, `coaching-report`, `overlays`, `user_notes`, upload 5 bước).
- Chuyển [AppRoot.jsx](../../frontend/src/AppRoot.jsx) từ `PickleIQApp` sang `StudioApp` (bảo toàn `/testing`), mở rộng nhẹ [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx) và [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js), thêm font tại [index.html](../../frontend/index.html) và [main.jsx](../../frontend/src/main.jsx).
- Kiểm thử `verify-pickleiq-integration.mjs`, `verify-overlay-draw.mjs`, Vite `npm run build` (`1.00s`) và kiểm tra HTTP `200` các module trên `localhost:5173` đều đạt.
- [Hồ sơ và kết quả review X.14](../tasks/X.14.md) · [DEC-0004](DECISIONS.md#dec-0004)

## X.13

2026-11-25 · Thiết kế bảng kết quả trận đấu và bỏ phân tích player ở cột trái màn hình Results.

- Loại bỏ khối phân tích từng người chơi (`GeneralFeedback`: `PLAYER X Key Takeaways`) khỏi cột trái của [ResultsScreen.jsx](../../frontend/src/pickleiq/ResultsScreen.jsx), thay bằng thẻ tổng kết trận đấu [MatchResultsCard.jsx](../../frontend/src/pickleiq/components/MatchResultsCard.jsx) theo bố cục mẫu `KẾT QUẢ TRẬN ĐẤU` hài hòa trên giao diện tối PickleIQ.
- Tạo module backend [match_summary.py](../../backend/app/rallyanalysis/match_summary.py) và endpoint `GET /api/rally-analysis/{video_id}/match-summary` tại [rally_analysis.py](../../backend/app/api/rally_analysis.py) tổng hợp tỉ số hai đội (`Đội A` sân xa / `Đội B` sân gần), tổng pha bóng, tổng cú đánh, trung bình cú/pha, pha dài nhất, thời lượng trận đấu, quãng đường di chuyển VĐV chính (`m`), `Forward Pressure (%)` và `Finishing Ability (%)` từ dữ liệu Pass 2 thật (thoái lui về `null` / `—` khi clip thiếu track bóng).
- Cập nhật [api.js](../../frontend/src/api.js), [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js) (`formatMatchDurationVi`, `normalizeMatchSummary`), [pickleiq.css](../../frontend/src/pickleiq/pickleiq.css) và bổ sung test tại [verify-pickleiq-integration.mjs](../../frontend/verify-pickleiq-integration.mjs).
- Kiểm thử backend (`py_compile`, `match_summary`, `report_stats`, `48` ca hồi quy `rallyanalysis`), API thực tế (`5aaab11b`, `502c4bf9`, `1119421f`) và frontend (`verify-pickleiq-integration.mjs`, `verify-overlay-draw.mjs`, `npm run build`) đều đạt.
- [Hồ sơ và kết quả review X.13](../tasks/X.13.md) · [DEC-0003](DECISIONS.md#dec-0003)

## X.12

2026-11-25 · Lọc đường bóng vẽ lung tung và sửa kẹt tua/phát tại một số pha bóng.

- Khắc phục tình trạng đường bóng đỏ vẽ nhảy chéo sân qua người chơi khi TrackNet bắt nhầm và lỗi bấm vào một số pha bóng rồi bấm Play không xem được.
- Cập nhật [overlayDraw.js](../../frontend/src/overlayDraw.js): bổ sung `sanitizeBallTrail` gom điểm thành chuỗi liên tục hợp lệ (`dist <= 130 * scale`, `dist / df <= 65 * scale`, bỏ qua nhiễu 1 frame xen giữa) và bật `sanitizeTrail: true` trên [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx) (giữ nguyên mặc định cho `/testing`).
- Cập nhật [pass2.py](../../backend/app/cv/pass2.py): siết `_has_continuous_ball_neighbor` (`max_step_px = 65.0`, `max_jump_px = 130.0`).
- Cập nhật [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js), [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx) và [ResultsScreen.jsx](../../frontend/src/pickleiq/ResultsScreen.jsx): thêm `SEGMENT_BOUNDARY_EPS_S = 0.08`, bù `+0.02s` khi seek vào đầu pha, debounce skip `350ms`, không auto-skip khi `paused`/`seeking`, và hỗ trợ seek chờ `loadedmetadata`.
- Sửa và đóng [BUG-0009](BUGS.md#bug-0009), [BUG-0010](BUGS.md#bug-0010). Kiểm thử `verify-overlay-draw.mjs`, `verify-pickleiq-integration.mjs`, `npm run build` và `pass2.py` đều đạt.
- [Hồ sơ và kết quả review X.12](../tasks/X.12.md)

## X.11

2026-11-25 · Ngừng vẽ đường bóng và gọt đuôi pha ngay khi pha bóng bị hỏng.

- Khắc phục tình trạng vẫn vẽ đường bóng đỏ và giữ đoạn nhặt bóng cuối pha sau khi bóng nảy 2 nhịp, nảy ra ngoài biên, chạm lưới lăn chậm hoặc bay khỏi sân.
- Cập nhật [active_play.py](../../backend/app/rallyanalysis/active_play.py): bổ sung phát hiện thời điểm hỏng bóng (`_confirmed_net_crossings`, `find_rally_dead_frame` với các luật `double_bounce`, `bounce_out` loại trừ pha cứu bóng cuối sân, `dead_roll` theo phối cảnh gần/xa và `out_of_court_exit`), hàm `trim_active_play_spans_with_ball_end` trả `(start, end, ball_end)` và gọt đuôi pha về `min(b, dead_frame + 0.35s)` trong khi giữ nguyên `trim_active_play_spans`.
- Cập nhật [annotate.py](../../backend/app/api/annotate.py): trả `ball_end_frame` trên từng đoạn của `GET /api/videos/{id}/refined`.
- Cập nhật [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js), [overlayDraw.js](../../frontend/src/overlayDraw.js) và [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx): truyền `ballEndSeconds` và dừng vẽ đường bóng ngay khi vượt `ballEndSeconds` hoặc khi vệt bóng cũ quá `4` frame (`maxFrame`, `maxStaleFrames`), giữ nguyên mặc định cho `/testing`.
- Sửa và đóng bug [BUG-0008](BUGS.md#bug-0008). Kiểm thử backend (`active_play` 9 ca, `readiness`, `test_frame_metrics` 28 ca, DB tests 15 ca), frontend (`verify-pickleiq-integration.mjs`, `verify-overlay-draw.mjs`, `npm run build`), và làm mới API thực tế cho `5aaab11b` & `502c4bf9` đều đạt 100%.
- [Hồ sơ và kết quả review X.11](../tasks/X.11.md)

## X.10

2026-11-25 · Loại bỏ trùng mốc thời gian nhận xét và hiển thị rõ các đoạn được chọn phân tích.

- Khắc phục tình trạng nút mốc nhận xét trên `ResultsScreen` bị trùng giây hiển thị (`0:05`, `1:42`) và không hiển thị trực quan những đoạn nào của video đã được chọn để phân tích.
- Cập nhật [active_play.py](../../backend/app/rallyanalysis/active_play.py): lọc nhiễu tracklet bóng đứng yên cô lập làm cầu nối khoảng chết và loại đoạn con không qua lưới, giúp Pha 5 trên `vid pcik2.mp4` gọt đúng từ `[3028..3306]` (`100.93s–110.20s`).
- Cập nhật [coaching.py](../../backend/app/rallyanalysis/coaching.py): gộp cặp cảnh báo `team_spacing` đối xứng giữa 2 đồng đội, dàn đều các pha cùng độ ưu tiên qua nhiều `rally_id`, và ngăn trùng lặp giây hiển thị `M:SS` ở cả `select_tip_candidates` và `build_report`.
- Nâng cấp [ResultsScreen.jsx](../../frontend/src/pickleiq/ResultsScreen.jsx), [RallyTimeline.jsx](../../frontend/src/pickleiq/components/RallyTimeline.jsx), [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx), [TimestampFeedback.jsx](../../frontend/src/pickleiq/components/TimestampFeedback.jsx), [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js) và [pickleiq.css](../../frontend/src/pickleiq/pickleiq.css): bổ sung thanh timeline các đoạn được phân tích với con trỏ phát trực tiếp và chấm mốc nhận xét, chip bấm tua từng pha (`Pha 1..8 · M:SS–M:SS`), nhãn `Pha #` trên từng nút feedback và kẹp điểm tua vào trong pha bóng.
- Sửa và đóng bug [BUG-0007](BUGS.md#bug-0007). Kiểm thử backend (`active_play`, `test_frame_metrics`, `test_coaching` mới & trọng tâm, `test_readiness`/`test_rally_source_default`/`test_debug_timeline`), frontend (`verify-pickleiq-integration.mjs`, `verify-overlay-draw.mjs`, `npm run build`) và làm mới API trên `5aaab11b` & `502c4bf9` đều đạt (8/8 mốc không trùng).
- [Hồ sơ và kết quả review X.10](../tasks/X.10.md)

## X.09

2026-11-25 · Chỉ phân tích và hiển thị tracking trong pha bóng đang diễn ra (Active-Play Trimming).

- Khắc phục tình trạng vẫn phân tích, chấm lỗi và vẽ khung xương khi vận động viên đứng ngoài sân chờ giao bóng hoặc đi bộ nhặt bóng sau khi pha bóng kết thúc.
- Thêm module [active_play.py](../../backend/app/rallyanalysis/active_play.py) (`trim_active_play_spans`) gọt các pha bóng đã qua `refine` sát về khoảng thời gian bóng thực sự trong sân và tách khoảng chết $\ge 3.5$s (fallback giữ nguyên nếu thiếu điểm `world`).
- Nối `trim_active_play_spans` vào [annotate.py](../../backend/app/api/annotate.py) (`GET /videos/{id}/refined`) và [readiness.py](../../backend/app/rallyanalysis/readiness.py) (`human > pass2 > refined > pass1`), giúp `contact_detect` và `coaching` chỉ phân tích trong pha bóng thực tế.
- Cập nhật [frame_metrics.py](../../backend/app/rallyanalysis/frame_metrics.py) (gate `partner_depth_stagger_m` theo `established`), [coaching.py](../../backend/app/rallyanalysis/coaching.py) (loại bỏ đoạn đứng chờ trước cú serve ở đầu pha), và [pass2.py](../../backend/app/cv/pass2.py) (lọc nhiễu TrackNet cô lập 1 frame).
- Cập nhật [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js), [overlayDraw.js](../../frontend/src/overlayDraw.js), và [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx): dùng trực tiếp `refinedSegments` không đệm lề, ẩn hoàn toàn khung xương/bóng khi ở ngoài active rally và tự động nhảy qua thời gian chết trên `rAF` / `onPlay`, bảo toàn `/testing`.
- Sửa và đóng bug [BUG-0006](BUGS.md#bug-0006). Kiểm thử backend (`active_play`, `readiness`, `test_frame_metrics` 28 ca, `coaching`, `test_readiness`/`test_rally_source_default`/`test_debug_timeline` 15 ca), kiểm thử frontend (`verify-pickleiq-integration.mjs`, `verify-overlay-draw.mjs`, `npm run build`) và làm mới báo cáo qua API thực tế cho `5aaab11b` và `502c4bf9` đều đạt 100%.
- [Hồ sơ và kết quả review X.09](../tasks/X.09.md) · [DEC-0002](DECISIONS.md#dec-0002)

## X.08

2026-11-20 · Tích hợp mô hình AI TrackNetV2 và vẽ đường quỹ đạo bay của bóng.

- Khắc phục tình trạng "vẫn chưa nhận diện được đường đi của bóng", bóng bị mất dấu khi di chuyển nhanh hoặc bay gần người chơi.
- Tải và cài đặt trọng số mạng nơ-ron TrackNetV2 (`data/models/tracknet_v2.pt`, 45.4MB), kích hoạt pipeline tracking bóng bằng deep learning thay vì thuật toán cổ điển 3-frame differencing.
- Cập nhật [pass2.py](../../backend/app/cv/pass2.py): bảo toàn các vị trí bóng do TrackNet phát hiện có độ tin cậy cao ($\ge 0.60$) khi lọc cung RANSAC, tránh loại bỏ nhầm các điểm xoáy thực tế.
- Cập nhật [overlayDraw.js](../../frontend/src/overlayDraw.js): nâng cấp `drawBall` vẽ dải ribbon phát sáng mềm (glowing trajectory ribbon) cùng đường line trung tâm liên kết các vị trí bóng liên tiếp, mang lại hiệu ứng quỹ đạo bay mượt mà và trực quan như truyền hình trực tiếp.
- Sửa và đóng bug [BUG-0005](BUGS.md#bug-0005). Kiểm thử tự động `verify-overlay-draw.mjs` và `verify-pickleiq-integration.mjs` đạt 100% pass.
- [Hồ sơ và kết quả review X.08](../tasks/X.08.md)

## X.07

2026-11-20 · Bảo toàn khung cử động và overlay khi phóng to video toàn màn hình.

- Khắc phục lỗi khi phóng to video (fullscreen) làm mất toàn bộ khung cử động người chơi (bounding box, skeleton) và vệt bóng.
- Cập nhật [VideoPreview.jsx](../../frontend/src/pickleiq/components/VideoPreview.jsx): bọc toàn màn hình cho phần tử cha `<figure>` (thay vì chỉ phóng to một mình thẻ `<video>`); thêm `controlsList="nofullscreen"` trên video; bổ sung nút phóng to chuyên dụng `⛶` / thu nhỏ `✕` và hỗ trợ nhấp đúp để bật/tắt toàn màn hình.
- Cập nhật [pickleiq.css](../../frontend/src/pickleiq/pickleiq.css): bổ sung định dạng toàn màn hình `.pickleiq-video-preview:fullscreen` giữ cho canvas overlay luôn căn chỉnh khớp 100% với khung video được thu phóng theo tỷ lệ.
- Sửa và đóng bug [BUG-0004](BUGS.md#bug-0004). Kiểm thử tích hợp và build Vite thành công.
- [Hồ sơ và kết quả review X.07](../tasks/X.07.md)


## X.06

2026-11-20 · Cơ chế Fallback cho Pass 2 khi Serve-Gate từ chối toàn bộ ứng viên rally.

- Xử lý tình trạng bế tắc "NO USABLE RALLIES REMAINED" khi bộ lọc tự động `serve_gate` loại bỏ tất cả các ứng viên rally ở các video quay giữa trận hoặc góc quay che khuất bóng.
- Cập nhật [ProcessingError.jsx](../../frontend/src/pickleiq/components/ProcessingError.jsx) hỗ trợ thuộc tính `onAction`, `actionLabel`.
- Cập nhật [Pass2Screen.jsx](../../frontend/src/pickleiq/Pass2Screen.jsx) bổ sung xử lý fallback `handleUseCandidateRallies` cùng nút bấm "Tiếp tục phân tích với các pha bóng đã chọn", cho phép người dùng vượt qua màn hình lỗi và chuyển sang phân tích cầu thủ dựa trên dữ liệu Pass 2 đã trích xuất.
- Cập nhật [processingAdapter.js](../../frontend/src/pickleiq/processingAdapter.js) trong `loadClipResults` dự phòng lấy `sections` khi `keptSections` rỗng để phục vụ hiển thị kết quả và phát lại các pha bóng.
- Sửa và đóng bug [BUG-0003](BUGS.md#bug-0003). Xác minh kiểm thử `verify-pickleiq-integration.mjs`, `verify-overlay-draw.mjs` và build frontend Vite thành công 100%.
- [Hồ sơ và kết quả review X.06](../tasks/X.06.md)


## X.05

2026-11-20 · Tự động nhận diện thể thức trận đấu (đơn 2 người vs đôi 4 người).

- Bổ sung tùy chọn thể thức `auto` (Tự động) làm mặc định tại màn hình tải video lên và API backend (`api/media.py`).
- Triển khai thuật toán suy luận thể thức `_auto_detect_match_type` trong `cv/pass1.py`: dựa trên thống kê số người chơi thực tế trên sân qua các mốc spot-check bằng YOLO Pose để tự động phân loại `doubles` (4 người) hoặc `singles` (2 người).
- Tự động cập nhật DB trước khi Pass 2 và Coaching chạy, đồng thời tự động sửa lỗi khi người dùng chọn nhầm `singles` cho trận đấu 4 người.
- Xác minh thuật toán đơn/đôi qua unit test và kiểm tra hồi quy tích hợp frontend chạy đạt.
- [Hồ sơ và kết quả review X.05](../tasks/X.05.md)

## X.04

2026-11-19 · Lọc người ngoài sân và bổ sung gợi ý coaching dự phòng.

- Cập nhật ma trận hiệu chỉnh homography góc sân chuẩn cho camera thi đấu vào `data/app.db`.
- Thu hẹp biên sân trong `cv/players.py` và lọc bỏ triệt để khán giả ngoài sân trong `cv/pass2.py` (chỉ ghi nhận người chơi có slot thi đấu chính thức `o.slot is not None`).
- Bổ sung bộ sinh mẹo kỹ thuật và nhận xét tổng quan dự phòng (Rule-based Fallback) trong `coaching.py` khi LLM không khả dụng hoặc trả về rỗng, đảm bảo UI luôn hiển thị đầy đủ nhận xét và mẹo theo mốc thời gian.
- Đã tái tạo thành công báo cáo phân tích cho video `8608e9341d8e414c880ea4233354f9bd`, trả về đầy đủ 8 mẹo kỹ thuật theo mốc video, đầy đủ 4 người chơi thi đấu đánh đôi (Player 1, Player 2, Player 3, Player 4) và nhận xét tổng quan cho từng người chơi.
- [Hồ sơ và kết quả review X.04](../tasks/X.04.md)

## X.03

2026-11-19 · Khôi phục bảng tip_feedback và xử lý lỗi tạo báo cáo coaching.

- Bổ sung định nghĩa `CREATE TABLE IF NOT EXISTS tip_feedback` vào `SCHEMA` và `VIDEO_SCOPED_TABLES` trong `backend/app/db.py`, chạy cập nhật cơ sở dữ liệu SQLite `data/app.db`.
- Thêm xử lý lỗi phòng thủ `try...except` trong `_tip_feedback_history()` tại `backend/app/rallyanalysis/coaching.py` để việc đọc lịch sử feedback không làm dừng tiến trình tạo báo cáo phân tích.
- Sửa và đóng bug [BUG-0002](BUGS.md#bug-0002). Đã xác minh API tạo và lấy báo cáo coaching hoạt động bình thường, trả về HTTP 200 OK.
- [Hồ sơ và kết quả review X.03](../tasks/X.03.md)

## X.02

2026-11-19 · Đồng bộ test tua video với hợp đồng của adapter.

- Cập nhật assertion trong `frontend/verify-pickleiq-integration.mjs` cho phù hợp với hợp đồng của `resolveFeedbackSeekSeconds` (lùi 1.0 giây có chủ đích so với mốc hiển thị để người dùng quan sát diễn biến trước chạm bóng).
- Bổ sung assertion kiểm tra mốc hiển thị sự kiện gốc (`sourceTimestampSeconds === 12.4`) và ca kiểm thử biên sát đầu clip (`timestamp_s = 0.5` được chặn dưới tại `0s`).
- Sửa và đóng bug [BUG-0001](BUGS.md#bug-0001). Toàn bộ test tích hợp (`verify-pickleiq-integration.mjs`), test overlay (`verify-overlay-draw.mjs`) và build frontend (`npm run build`) đều thành công.
- [Hồ sơ và kết quả review X.02](../tasks/X.02.md)

## X.01

2026-11-19 · Thiết lập quy trình agent cho PickleIQ.

- Đặt hướng dẫn agent trong Git root của PickleIQ. Thêm mẫu hồ sơ task và các sổ theo dõi trạng thái, bug và quyết định kỹ thuật.
- Kiểm tra liên kết, lệnh và nội dung hướng dẫn frontend đã di chuyển. Script xác minh overlay chạy đạt. Ghi nhận lỗi có sẵn trong script xác minh tích hợp. [BUG-0001](BUGS.md#bug-0001)
- [Hồ sơ và kết quả review X.01](../tasks/X.01.md)
