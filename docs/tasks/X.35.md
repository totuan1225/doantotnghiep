# X.35 — Giữ khung người trong suốt pha bóng, kể cả khi VĐV ra biên sân

Trạng thái: `DONE` sau sửa bổ sung ca P4 frame 7370, 2026-12-02. Bug: [BUG-0031](../tracking/BUGS.md#bug-0031), đã mở lại rồi VERIFIED/CLOSED bằng đúng frame và chuỗi video. Lịch sử v9 và giới hạn pose bên dưới được giữ.

Nguồn: người dùng báo vẫn mất khung phân tích ở một số đoạn sau X.32; yêu cầu chỉ tắt khung khi pha bóng kết thúc, VĐV ra rìa sân vẫn được theo dõi. Ảnh: `vdpick6.mp4`, pha 22/24 khoảng 7:26–7:35, frame hiển thị 13528/15451 (~07:30.93 tại 30 FPS). Phải đối chiếu timestamp/frame nguồn trước audit vì ảnh có nhiều bộ đếm và thời gian player làm tròn.

## Phân tích

- Mục tiêu: VĐV đã xác nhận vẫn có khung đúng người khi đang nhìn thấy trong pha, kể cả vượt sideline/baseline hoặc đi sát khu vực ghế. Ra khỏi đường kẻ sân không đồng nghĩa pha đã kết thúc. Box và bộ xương là hai đầu ra riêng: pose chỉ vẽ các khớp có bằng chứng.
- `backend/app/cv/pose_observations.py::placement` loại theo tâm box trong exclusion polygon và tọa độ chân ngoài x∈[-0,45; COURT_W+0,45], y∈[-1,8; COURT_L+2,2]. `players.py::PoseTracker.update` lọc trước association/identity, nên người đã biết có thể biến mất trước khi continuity có cơ hội giữ lại. Đây là nguy cơ xác định từ mã, chưa chứng minh nguyên nhân của frame trong ảnh.
- X.32 giữ raw detection và phục hồi qua far ROI nhưng ROI vẫn theo vùng sân, không đủ cho mọi tình huống chạy ra biên; dự đoán hiển thị trong `overlayDraw.js` chỉ tối đa 0,2 giây, không thể sửa mất detection dài bằng tăng thời hạn giữ box cũ.
- `VideoPreview.jsx` dùng `skipSegments` để giới hạn người, trong khi `overlaySegments`/`ballFrameBounds` giới hạn bóng riêng. Chế độ toàn video không có `skipSegments`, nên cần kiểm tra cả khả năng vẽ người ngoài pha và dự đoán vượt cuối pha. Padding/merge phục vụ playback không được coi là khoảng bóng sống.
- Phụ thuộc X.23 (ID cố định), X.25 (ranh giới pha), X.26 (đồng bộ frame/cache), X.27 (chống khán giả/trùng ID), X.32 (raw/ROI/provenance), X.34 (tách playback và overlay). Không mở lại BUG-0028 đã đóng vì ca mới chưa có cùng nguyên nhân.
- Đây là cải tiến lõi PickleIQ, không phải task LMS/5 repo. Tất cả đường dẫn dưới đây tính từ `PickleIQ/`; không tạo `pickleball-unified/`. Không nhập code/model/dữ liệu từ repo bên cạnh; dùng cấu hình và trọng số hiện có.

## Kế hoạch

1. **Chốt ca tái hiện và baseline.** Audit toàn pha 22 và đoạn trước/sau, ưu tiên frame 13528 cùng các chuyển tiếp mất/tìm lại từng VĐV. Đối chiếu video nguồn, overlay lưu, API và canvas để biết mất box, mất pose hay chỉ mất badge. Log raw full-frame/ROI, track, foot/confidence, exclusion/court-filter reason, identity, cache revision và ranh giới pha. Chọn thêm ca chạy ngoài biên trái/phải/baseline; gán nhãn độc lập ai là VĐV/khán giả và đoạn còn bóng sống. Không suy kết thúc pha từ mất bóng/người.
2. **Tách điều kiện nhận người mới và tiếp tục người đã biết.** Trong `pose_observations.py`, `players.py` và khi cần `confirmed_identity.py`, giữ candidate ra biên để kiểm tra continuity thay vì loại ngay trước association. Người mới vẫn cần vùng khởi tạo hợp lệ; người đã xác nhận có thể tiếp tục ngoài sân bằng detection thật, chuyển động hợp lý, ngoại hình và ghép một-một. Không dùng track ID đơn độc hoặc gán người gần nhất làm bằng chứng. Kiểm tra vùng exclusion theo camera và trạng thái track; không bỏ polygon hoặc mở rộng lề đồng loạt để nhận cả ghế khán giả. Continuity được gia hạn bằng quan sát thật; không hết hạn chỉ vì VĐV đứng ngoài sân nhiều giây khi vẫn nhìn rõ.
3. **Phục hồi theo vị trí VĐV khi detector thiếu.** Nếu audit cho thấy raw thiếu người, thử ROI động quanh quỹ đạo người đã biết, gồm khoảng ngoài sideline/baseline và đủ đầu/thân. Giới hạn trong ảnh, kiểm tra crop cắt người, đổi tọa độ về ảnh gốc, gộp trùng full/ROI và giữ đúng số người của trận. Mất dấu ngắn dùng prediction có hạn theo giây/FPS với trạng thái rõ; mất dài ưu tiên chạy lại detector/ROI và tái nhận dạng trên quan sát thật. Không kéo box đứng yên vô thời hạn, không tạo bộ xương giả. Chốt hạn/chuyển động bằng baseline, không tăng ngưỡng tùy ý.
4. **Dùng khoảng pha cho khung người ở cả hai chế độ.** Audit `api/annotate.py`, `rallyanalysis/active_play.py`, `processingAdapter.js`, `VideoPreview.jsx`, `overlayDraw.js` và consumer `/testing`. Tách khoảng người đang thi đấu khỏi skip/padding playback; dùng nguồn ranh giới hiện có nếu đúng ngữ nghĩa. Không mặc định `ball_end_frame` là kết thúc pha nếu chỉ là frame cuối detector thấy bóng. Nếu thiếu mốc kết thúc đáng tin cậy, sửa nguồn ranh giới trước và ghi thay đổi hợp đồng trong spec. Box/pose/prediction phải dừng từ frame đầu ngoài khoảng pha, không nối qua gap hoặc pha kế; seek/reload/đổi chế độ không mang khung cũ sang.
5. **Lưu nguồn và giữ số liệu đúng.** Tái sử dụng `observation_source`, confidence và trạng thái identity hiện có; chỉ thêm trường optional khi thiếu, consumer đọc được dữ liệu cũ. Detection thật ngoài đường sân vẫn là quan sát hợp lệ của VĐV; không ép tọa độ vào trong sân. Khung dự đoán chỉ phục vụ hiển thị, nét đứt, không tạo pose/contact/chấm kỹ thuật. Identity chưa chắc giữ box trung tính; không đoán P1–P4 để đủ số. Nếu đổi API/dữ liệu hoặc chính sách exclusion, ghi DEC và cập nhật `docs/PASS1_PASS2_SPEC.md`.
6. **Thử trên staging và xử lý kết quả cũ.** Snapshot dữ liệu/revision và cấu hình của clip. Dry-run pha 22 trước, sau đó rà các khoảng thiếu người còn lại của clip. Đồng bộ đường chạy Pass 2 mới và `pass2.py::reidentify_video_poses`/`backend/repair_player_identity.py` để repair không lọc mất candidate lần nữa. Tạo lại contact/statistics/coaching/export phụ thuộc pose trên staging; không tự gọi LLM ngoài chỉ để kiểm thử. Giữ video/calibration/nhãn tay và dữ liệu bóng không thuộc bản sửa. Nếu phải sửa ranh giới, lưu diff riêng và kiểm tra toàn bộ consumer. Publish đồng bộ sau review, có fingerprint và rollback theo snapshot; frontend vô hiệu cache bằng revision mới.
7. **Review và nghiệm thu thực tế.** So sánh trước/sau trên frame gán nhãn, chạy hồi quy backend/frontend và browser ở cả hai chế độ. Chỉ chuyển DONE khi ca trong ảnh và chuỗi chạy biên có bằng chứng đúng người, đúng thời điểm; ghi rõ điều kiện chưa xác minh.

### File dự kiến

- Backend: `backend/app/cv/{pose_observations,players,confirmed_identity,pass2}.py`; `exclusions.py` chỉ khi audit chứng minh polygon ảnh hưởng; API/rally boundary chỉ khi sai ngữ nghĩa được xác nhận.
- Repair: `backend/repair_player_identity.py`; công cụ audit dựa trên `backend/audit_pose_detection.py`, artifact trong `data/debug/x35/` đã ignore.
- Frontend: `frontend/src/pickleiq/processingAdapter.js`, `frontend/src/pickleiq/components/VideoPreview.jsx`, `frontend/src/overlayDraw.js`; consumer testing nếu dùng chung logic.
- Test: `backend/app/cv/tests/test_pose_observations.py`, `test_confirmed_identity.py`, `backend/app/tests/test_identity_repair.py`, `frontend/verify-overlay-draw.mjs`, `frontend/verify-pickleiq-integration.mjs`.

## Tiêu chí nghiệm thu

| Tiêu chí | Cách kiểm tra |
| --- | --- |
| Frame báo lỗi và chuỗi mất khung được giải thích, sửa tại đúng lớp. | Source frame + trace raw/filter/ID/API/cache, ảnh canvas trước/sau; không chỉ căn cứ số box. |
| VĐV nhìn thấy được vẫn có box khi chạy/đứng ngoài biên trong pha, cả hai bên và sau baseline. | Nhãn độc lập trên chuỗi liên tục, gồm ngoài lề 0,45m và đứng ngoài sân lâu hơn hạn prediction; ca rõ phải dùng box quan sát thật. |
| Không nhầm khán giả, không trùng ID/box, không đổi người khi giao cắt hoặc ra biên rồi trở lại. | Ca X.27 `original1.1.mp4` frame 5653; neo X.23/X.32 và test crossing/reused ID/occlusion, đơn 2 người và đôi 4 người. |
| Khung chỉ tắt theo kết thúc pha, không theo việc chân vượt đường sân hoặc bóng tạm mất dấu. | Frame cuối trong pha và frame đầu ngoài pha, trước/sau serve, lob và ball dropout; đối chiếu video nguồn, không chỉ API. |
| Toàn bộ box/pose/prediction tắt ngoài pha trong hai chế độ. | Phát/seek qua cuối pha, gap, pha kế, chunk boundary; reload và đổi chế độ; kiểm tra không có khung cũ qua ranh giới. |
| Pose/ID/khung ước lượng không làm sai báo cáo. | Fixture predicted/unresolved không phát sinh metric/contact giả; đọc được overlay cũ; kiểm tra report/export sau repair. |
| Không hồi quy ca đã sửa. | X.32 frame 3455/3539; X.34 vệt bóng và cutoff; `/` và `/testing`, fullscreen và tốc độ 0,5x/1x/1,5x. |
| Chất lượng và chi phí có số đo. | Detection recall/precision, mất khung dài nhất và tổng thời gian mất/người trên tập nhãn, ID switch/false confident ID; thời gian/GPU/FPS cùng clip/config trước/sau. Không dùng đủ bốn box làm chứng minh đúng. |

Lệnh dự kiến chạy từ Git root: `backend/.venv/Scripts/python.exe -m pytest backend/app/cv/tests/test_pose_observations.py backend/app/cv/tests/test_confirmed_identity.py backend/app/tests/test_identity_repair.py -q`; bổ sung test module boundary/contact khi sửa phần đó. Chạy `node frontend/verify-overlay-draw.mjs`, `node frontend/verify-pickleiq-integration.mjs` và `npm.cmd run build`. Audit inference dùng GPU nếu môi trường có sẵn, ghi rõ thiếu video/model/GPU nếu gặp; không tuyên bố PASS khi chưa chạy.

## Nhật ký, tự review và kết thúc

- 2026-12-02: Đọc quy trình repo, sổ task/bug, X.27/X.32/X.34, tài liệu tích hợp và mã lọc/ROI/renderer. Đã lập kế hoạch; chưa chạy inference hoặc xác minh dữ liệu tại frame ảnh.
- Chỉ thêm hồ sơ và cập nhật tracking/bug. Không sửa mã ứng dụng, không ghi kết quả phân tích, không commit/push.
- Kiểm tra tài liệu: diff/whitespace, liên kết và đường dẫn file; chưa chạy test triển khai vì chưa sửa mã.
- Mục trên ghi lại lượt lập kế hoạch, trước khi người dùng yêu cầu triển khai. Ngày đọc lại trước code: 2026-12-02.

### Bắt đầu triển khai — 2026-12-02

- Đã đọc lại kế hoạch và quy trình trước code. CUDA và video nguồn có sẵn. Audit raw GPU 8 mốc 13400–13620 đã chạy; frame 13528 có đủ bốn detection thật, dữ liệu lưu có P1/P2/P4 và box trung tính của người áo trắng chưa xác định ID. Không phải mất detection tại riêng mốc này.
- Điều chỉnh: giữ chính sách danh tính X.23; sửa mất quan sát ở biên bằng continuity có ngoại hình/chuyển động, không tự gán P3 cho box xám. Bổ sung `player_end_frame` độc lập `ball_end_frame`: pha 22 ball_end=13501 nhưng heuristic dead=13518 không có event kết thúc xác nhận; không dùng mất bóng để tắt người sớm.
- Snapshot tạo trước mọi ghi kết quả; staging đã được review trước publish. Không thay video nguồn hoặc nhãn rally.

### Mã và hợp đồng đã triển khai

- `PlayerContinuation` kiểm tra tất cả candidate trước bộ lọc sân: seed là VĐV có ID chắc chắn; nối tối đa 0,25 giây giữa hai quan sát, khớp ngoại hình gần nhất và neo của chuỗi, chuyển động/kích thước hợp lý, ghép một-một, từ chối overlap hoặc cạnh tranh gần bằng nhau. Mỗi quan sát thật gia hạn chuỗi, nên đứng ngoài sân lâu không tự làm mất khung. Không dùng ByteTrack ID đơn độc, không gán ID mới qua lớp này.
- `placement(..., continuing=True)` cho người đã được kiểm chứng vượt lề/polygon, vẫn chặn crop cắt thân và homography không hữu hạn. Vùng nhận người mới giữ nguyên để chống khán giả. ROI theo người mất dấu ngắn chỉ thêm detection thật có continuity, đổi về ảnh gốc, chống trùng và giới hạn số người; không tạo pose giả.
- Pass 2 nhận FPS thật; repair dùng cùng admission/ROI và renewal từ quan sát lưu, không tự học từ khung dự đoán. Nguồn full_frame/far_roi/player_roi được giữ. Algorithm `physical-player-v9-border`.
- API `/refined` thêm trường optional `player_end_frame` trong rallies và windows.segments. Nếu có event kết thúc được xác nhận, dừng tại đó; nếu chỉ mất dấu bóng, dùng ranh giới pha đã chấp nhận. Không thay `ball_end_frame`, không sửa refine/labels.
- Adapter tạo `playerSpans` riêng, giữ gap khi merge playback. VideoPreview giới hạn người trong các span ở cả hai chế độ; renderer có `maxFrame`, không dự đoán vượt pha. Dữ liệu cũ thiếu trường mới dùng end_frame. Pose có kp_conf chỉ vẽ khớp đạt 0,35; dữ liệu legacy không có confidence vẫn đọc được.
- [DEC-0011](../tracking/DECISIONS.md#dec-0011) và spec ghi hợp đồng mới. `/testing` giữ chính sách xem dữ liệu/debug, không bị áp chế độ playback của người dùng.

### Dữ liệu và bằng chứng

- Artifact: `data/debug/x35/staging-v9/{before.db,staged.db,manifest.json}`, raw GPU, 5 montage/54 crop kiểm tra người thật, `comparison.json`, `live-audit.json` và browser evidence; tất cả nằm dưới data đã ignore. Không đưa media/model/token vào Git.
- 14.384 frame giữ nguyên; bổ sung **359 quan sát thật**, tổng **54.919 → 55.278**, frame đủ bốn box **12.000 → 12.302**. Trong các khoảng playerSpans đang được chấp nhận có 74 quan sát bổ sung; phần còn lại nằm ngoài khoảng UI hiển thị, không được vẽ trong thời gian nghỉ. Không dùng con số 359 để khẳng định 359 frame bóng sống.
- Toàn bộ box/cxy/kp/kp_conf cũ và ball/world/evt từng frame giữ nguyên; mỗi frame tối đa bốn quan sát, không trùng ID. Trên geometry cũ: 82 unknown được gán lại, 53 ID P2 chuyển unknown, không có đổi ID chắc chắn sang một ID khác. Đây là tác động của nối lại track toàn chuỗi; khung trung tính vẫn còn, không được tính là cải thiện độ phủ nhãn cho các frame đó.
- 2.384 frame chạy inference, 1.955 frame có far ROI, 931 có player ROI; 359 candidate bổ sung qua continuity. Đã xem crop VĐV áo hồng ra trái/phải, áo trắng ra trái và áo xanh ra phải/sau baseline; không thấy khán giả trong các mẫu đã kiểm tra. Ví dụ P1 frame 2040 có cxy x≈-1,4m vẫn giữ box thật từ player ROI. Không xem bộ mẫu này là nhãn chuẩn cho 100% video.
- Publish atomically thành công bằng CLI `repair_player_identity.py ... --output ../data/debug/x35/staging-v9 --publish`; revision **eaae0ce03e39e72f**. Contact tạo lại 522→525, coaching local templates, summary/export từ pose mới; không gọi LLM ngoài. Muốn rollback dùng cùng output và `--rollback`; fingerprint chặn ghi đè thay đổi mới sau publish.
- Live GPU regression: 51 frame `original1.1.mp4` 5610–5660, không nhận khán giả ở frame 5653; 56 frame `vdpick6.mp4` 10800–10855 theo VĐV ra biên. Trung bình sau warmup lần lượt 54,16 và 34,96 ms/frame, cùng model/imgsz 1920/fp16. Không có benchmark trước/sau đồng điều kiện để tuyên bố không tăng chi phí.
- **120 pytest PASS**: pose/continuation ở 15/30/60 FPS, unknown/khán giả/overlap/gap/reset, identity, repair atomic/rollback, rally API/cutoff, contacts, frame metrics, report stats. Fixtures overlay/adapter và build frontend PASS. AST parse sáu module backend PASS. `pyflakes` chưa cài trong venv; không coi lệnh đó là PASS.

### Giới hạn nghiệm thu

- Frame 13528 vẫn có box/pose trung tính cho người áo trắng khi ID chưa chắc; không bịa P3 để đủ nhãn. Đây không phải missing detection.
- Mất quan sát thật quá lâu, che khuất hoặc ngoại hình cạnh tranh vẫn có thể ngắt chuỗi; chỉ có dự đoán hiển thị ngắn, không cam kết mọi frame đều đủ bốn số.
- Mốc kết thúc pha dựa trên event xác nhận hoặc ranh giới accepted. Pha 22 hiện dùng 13658 vì không có terminal event xác nhận ở 13518; xác định lại mọi thời điểm bóng chết bằng nhãn HLV là phần X.25 còn mở, không lặng lẽ cắt sớm theo bóng mất dấu.

### Review cuối và kết thúc — 2026-12-02

- Chrome hồ sơ riêng, viewport 1440×1100: **28 ca frame/chế độ** ở 663/664, 2017/2040, 3455/3539, 5653, 8024, 13480/13528, 13658/13659/13700 và 13861. Nút toàn video thực sự active; hai chế độ cùng ranh giới người. Frame 664 tắt trước hết playback tail 673; 13659/13700 không có box/badge/pose/prediction. P1 ở 2017/2040/8024 ra biên vẫn đúng khung/nhãn. Frame 2040 có ba quan sát thật, không tạo người thứ tư đang bị detector bỏ sót.
- Nút tốc độ thật **0,5×/1×/1,5×**: video tiến và canvas đủ bốn box trong đoạn chọn; fullscreen thật giữ bốn box. Reload đọc đúng revision `eaae0ce03e39e72f`; `/testing` smoke bằng admin có sẵn đạt, không sửa vai trò/tài khoản. `browser-review/evidence.json`, `speed-evidence.json` và PNG chứa bằng chứng.
- Đã review diff backend/renderer/adapter/test và bất biến snapshot. AST sáu module, 120 pytest, hai node fixtures, production build và diff check đạt. Không chạy toàn suite. Graphify graph không có trong checkout. Backend local đã khởi động lại bằng mã cuối; frontend dev vẫn chạy.
- Không commit/push; giữ nguyên file untracked `backend/review_tracking_browser.py` có từ đầu. Hoàn thành X.35 trong phạm vi đã ghi; [changelog](../tracking/CHANGELOG.md#x35). Không đóng thay X.23/X.25 còn giữ các giới hạn identity/ranh giới nêu trên.

### Mở lại: P4 mất ở frame 7370, pha 12

- 2026-12-02: Người dùng gửi ảnh frame 7370 (04:05.66). Đọc lại hướng dẫn, mã và kế hoạch trước sửa. Ca mới nằm trong pha, phải kiểm chứng cả detection và P4 đúng người trên chuỗi, không chỉ thống kê độ phủ.
- Kế hoạch bổ sung: audit raw/full/ROI/filter quanh 7335–7440 và toàn pha 12; xác định detector bỏ sót hay lọc/identity loại. Nếu crop toàn sân xa vẫn bỏ sót, thử ROI nhỏ có bằng chứng vị trí người, gộp chống trùng và kiểm tra trang phục/ID, không kéo khung giả qua đoạn dài. Sửa chung live và repair, thêm regression đúng hình dạng lỗi.
- Stage trên snapshot mới từ v9, kiểm tra chuỗi mất/tìm lại và hồi quy khán giả/pha khác trước publish atomically; tạo lại kết quả phụ thuộc pose. Giữ ball/world/evt/media và rollback. Chỉ đóng lại sau browser đúng frame 7370 và chuỗi quanh nó.
- Audit cập nhật trước code: full-frame, nhiều crop/flip và YOLO11s-Pose vẫn không phát hiện P4 ở 7370. Không tích hợp model mới; file thử nghiệm chỉ trong data đã ignore. Thử MIL của OpenCV trên ảnh thật theo từ 7335 tìm đúng người ở 7370, trong khi optical flow LK bị mất điểm trước đó. Điều chỉnh: thêm box **visual_track** riêng chỉ để hiển thị, kiểm tra ngoại hình/chuyển động, tối đa 2 giây từ detection có ID chắc; không tạo keypoints hoặc đưa box này vào players/metrics/contact. P4 được theo bằng ảnh hiện tại, không đứng yên theo box cũ.
- Repair lần này chỉ bổ sung visual_players vào overlay pha 12 trên snapshot; không sửa pose/ID/bóng nên không tạo lại coaching/contact không liên quan. Kiểm tra bất biến toàn bộ trường cũ và publish/rollback như CLI scoped. Pipeline mới dùng cùng helper cho các video phân tích sau.
- Đã triển khai `cv/visual_players.py`, tích hợp Pass 2 mới và reidentify; `repair_player_display.py` tạo snapshot/stage cho đoạn nguồn. MIL chỉ khởi tạo khi detection có ID bị mất, theo ảnh từng frame liên tiếp; kiểm tra ngoại hình với neo/gần nhất, chuyển động, tuổi tối đa 2 giây, kích thước và va chạm với người khác. Không gán ID cho box unknown và không vẽ trùng. Reacquire bằng detection thay thế khung ảnh; seek/gap nguồn/reset không dùng track cũ.
- `visual_players` là trường overlay optional riêng, có display_source=visual_track, anchor_frame/tracked_frame/expires_frame; không có cxy hoặc pose. UI chỉ vẽ ở đúng frame, trong playerSpans, nét đứt và badge rõ. Không đưa vào `players`, không tạo contact/metric/score/pose giả. [DEC-0012](../tracking/DECISIONS.md#dec-0012).
- Artifact cuối: `data/debug/x35/p4-7370/staging-display-v2/`, revision hiển thị `eb97ed95da168186`, 52 box trong 52 frame đoạn 7300–7796. Đã xem toàn bộ 52 crop; frame 7370 có P4 ở box `[984,133,1025,225]`, đúng người áo xanh; các frame 7360/7375/7480 cũng khôi phục khung. Không tuyên bố đây là 52 pose mới. 7301 thuộc warmup ngoài pha và UI vẫn giới hạn theo playerSpans.
- Publish thành công bằng CLI scoped sau review, có before.db/staged.db và fingerprint/rollback. So sánh toàn bộ 14.384 entry sau khi bỏ trường visual_players cho kết quả bằng trước; videos/contacts/coaching/identity/labels giữ nguyên. Identity revision vẫn là v9 vì không thay ID. Model thử nghiệm YOLO11s không được tích hợp: trọng số chính thức thử tại data/models/pose-recovery, SHA256 `1060bda4a27012060eca246f9b2adeea22eabb045a1e58f8d229be29b7ebc2ba`; nguồn [Ultralytics](https://docs.ultralytics.com/models/yolo11/) / [license](https://github.com/ultralytics/ultralytics/blob/main/LICENSE). Không phân phối trọng số hoặc nhập code/model từ repo bên cạnh; YOLOv8n của pickleball_coach chỉ thử đọc, không áp dụng.
- **127 pytest PASS**, node fixtures overlay/adapter và production build PASS. Test mới kiểm tra hết hạn 15/30/60 FPS, gap, đổi ngoại hình, va chạm, unknown, reacquire và visual payload không sinh skeleton. Browser: 14 ca frame/hai chế độ quanh 7360/7370/7375/7385/7480/7796/7797; P4 và đủ bốn box ở 7370, 7797 không còn khung. Xác minh lại frame 7370 sau chỉnh nét/badge, fullscreen đủ bốn box, reload vẫn có visual P4 và testing smoke đạt. Evidence/PNG tại `p4-7370/browser-review/`.
- Backend local đã khởi động lại bằng mã cuối; không commit/push. Đóng lại ca khung P4 sau bằng chứng trực tiếp. Giới hạn rõ: detector vẫn chưa trả pose ở mốc này, khung MIL là tracking hiển thị; mất dấu quá 2 giây hoặc chất lượng không đạt vẫn dừng, không kéo khung/bịa tư thế vô hạn.
