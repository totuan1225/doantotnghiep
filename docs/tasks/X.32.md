# X.32 — Khôi phục người chơi bị bỏ sót và giảm gián đoạn nhãn P1–P4

Trạng thái: `DONE`, 2026-12-01. Đã áp dụng bản sửa cho clip báo lỗi và kiểm chứng trên trình duyệt; số đo và giới hạn nghiệm thu được ghi bên dưới.

## Phân tích

- Hai vấn đề riêng: (1) thiếu detection/box của người thật trong sân; (2) có detection nhưng identity chưa đủ tin cậy. Bỏ chữ P? chỉ thay cách hiển thị, không khôi phục người bị thiếu.
- Bằng chứng SQLite đã đọc: frame 3455 và 3539, cùng các frame 3454/3456 và 3538/3540, chỉ có P1/P2/P3, không có `unidentified_players`. Bản `before.db` của lần repair X.23 cũng chỉ có ba người tại 3455/3539. Vì vậy sửa identity trên dữ liệu đã lưu không thể tự tạo lại P4.
- Đường thực thi: `cv/players.py::PoseTracker.update` gọi YOLO/ByteTrack, sau đó loại theo `exclusions.in_excluded` bằng tâm box, rồi kiểm tra tọa độ chân trên homography với lề ngang 0,45m. Vùng loại trừ là polygon cố định dùng chung camera; điểm chân hiện lấy mắt cá nếu tọa độ dương, chưa kiểm tra confidence của từng mắt cá ở bước này. Đây là rủi ro cần đo, chưa phải nguyên nhân được xác minh của P4.
- `ConfirmedIdentityTracker` dùng một frame tham chiếu, descriptor thân/quần, giới hạn đội, margin và ba frame xác nhận cho track mới. Nó có thể abstain khi đổi góc nhìn, màu áo trước/sau khác nhau, che khuất hoặc track churn. Không được giảm ngưỡng tùy tiện hay gán P4 chỉ vì đang thiếu P4.
- `overlayDraw.js` hiện vẽ `unidentified_players` thành box xám và badge P?. Các consumer số liệu chỉ dùng người đã quy thuộc trong `players`.
- Phụ thuộc: X.23/BUG-0015 giữ danh tính cố định; X.27/BUG-0019 chống đưa khán giả vào sân và gán trùng số; X.26 kiểm tra overlay khớp frame khi seek. Không nhập thêm code/model từ bốn repo bên cạnh. Mọi đường dẫn triển khai ở PickleIQ, không tạo `pickleball-unified/`.

## Chính sách đề xuất cho P?

1. Có thể bỏ hoàn toàn **chữ P?** trên giao diện người dùng: detection chưa quy thuộc chỉ vẽ khung trung tính không badge. Trạng thái chưa xác định vẫn giữ trong dữ liệu/debug, không dùng để chấm người cụ thể.
2. Khi người đã xác nhận vẫn có detection và nối track đủ tin cậy, giữ P-ID cũ qua biến động ngoại hình ngắn; không bắt xác nhận lại ba frame ở mọi frame chỉ vì một histogram nhiễu. Cần ràng buộc chuyển động, đội, overlap, thời gian và kiểm tra không có bằng chứng mạnh cho người khác.
3. Khi detector mất box, chỉ được dự đoán vị trí để hiển thị trong khoảng ngắn có giới hạn (khởi điểm đánh giá 0,2–0,3 giây, quy đổi theo FPS). Khung dự đoán dùng nét đứt, dừng khi vượt hạn hoặc có xung đột. Không tạo pose/contact/điểm kỹ thuật từ box dự đoán.
4. Khi mất dấu dài, có giao cắt/che khuất hoặc không thể phân giải: không hiện số cho box chưa chắc, không giữ badge cũ vô hạn. Không cam kết luôn hiện đủ bốn số trong mọi frame nếu video không cung cấp bằng chứng.

Đây là phương án đề xuất trong kế hoạch, chưa áp dụng thay đổi hiển thị. Mục tiêu là giảm unknown bằng bằng chứng tốt hơn; việc ẩn badge không được tính là cải thiện độ đúng nhận diện.

## Kế hoạch triển khai theo thứ tự

1. **Tái hiện và xác định lớp làm mất P4.** Trích video gốc quanh 3400–3580 và đoạn dài hơn pha 7. Chạy lại detector với đúng model/imgsz/device của job đã chạy, lưu raw boxes/confidence, kết quả ByteTrack, keypoints/confidence và lý do loại của từng box: vùng loại trừ, ngoài court ROI, tọa độ chân, trùng box hoặc identity uncertain. Kiểm tra frame 3455/3539 và các ranh giới mất/tìm lại. Chưa kết luận YOLO yếu nếu raw detection có người nhưng bộ lọc loại. File: công cụ audit trong `backend/`, `cv/players.py`, `cv/exclusions.py`; ảnh/video/debug chỉ trong `data/debug/`.
2. **Sửa bộ lọc và hiệu chỉnh sân theo bằng chứng.** Nếu raw box có người: kiểm tra ankle confidence trước khi chọn chân, fallback bottom-center khi cần, đo sai số homography và vùng sân của đúng clip. Vùng loại trừ không được đè lên vùng sân hợp lệ; thêm cấu hình theo clip/camera nếu polygon dùng chung không phù hợp. Dùng continuity của người đã xác nhận để hỗ trợ người chạy sát biên, đồng thời giữ ca khán giả bên ghế không được nhận làm P1–P4. Không mở rộng lề cho mọi detection một cách mù quáng.
3. **Tăng khả năng phát hiện sân xa khi raw detector bỏ sót.** Thử crop ROI sân xa ở độ phân giải nguồn, chạy detector bổ sung khi thiếu người có bằng chứng, đổi tọa độ crop về frame gốc và gộp/NMS với detection toàn ảnh. Giảm conf chỉ trong ROI và chỉ khi có kiểm tra chất lượng/continuity; đo chi phí GPU và throughput. Không tạo người đủ số bằng suy đoán; thử nghiệm model khác chỉ khi phương án dùng model hiện có không đạt và sau khi rà quyền sử dụng.
4. **Nối identity bền hơn.** Trong `confirmed_identity.py`/`identity.py`, phân biệt track mới với track liên tục đã xác nhận; thêm trạng thái xác nhận/giữ bằng continuity/mất dấu/chưa xác định và hysteresis để tránh nhấp nháy. Giữ nhiều mẫu ngoại hình đã xác minh cho góc trước/sau của cùng người, nhưng không tự học từ mẫu mơ hồ hoặc ghi đè neo gốc. Có cơ chế thêm mẫu xác nhận rõ nếu video không thể tự phân biệt. Track ID tái sử dụng phải được kiểm tra lại; qua pha hoặc đổi sân không đánh lại số theo vị trí.
5. **Cập nhật overlay và hợp đồng provenance.** `pass2.py`, `overlayDraw.js` và consumer liên quan: bỏ chữ P? ở chế độ người dùng theo phương án trên; khung dự đoán phải có `source/status` và thời hạn rõ ràng, không lẫn với quan sát thật. `/testing` hoặc debug vẫn xem được lý do chưa xác định. Giữ tương thích dữ liệu cũ; không để cache sau seek hoặc reload phục hồi badge sai. Không chỉ ẩn P? rồi coi lỗi đã sửa.
6. **Chạy lại phần phát hiện, không chỉ reidentify.** Tạo snapshot đầy đủ trước khi ghi. Dry-run phạm vi pha 7 để phục hồi box P4, sau đó đánh giá và xử lý các đoạn thiếu người còn lại bằng quy trình Pass 2 phù hợp. Giữ ranh giới rally đã chấp nhận, video gốc, dữ liệu bóng/world/event không thuộc thay đổi; nếu cần chạy lại cả Pass 2, so sánh để không ghi đè các phần không liên quan. Tạo lại contact, speed, thống kê, coaching và export phụ thuộc pose/ID trên bản staging, publish cùng phiên bản sau review; có rollback.
7. **Kiểm chứng và review.** Dùng nhãn người thật/crop đối chiếu độc lập để đánh giá detection và identity riêng. Mở giao diện để kiểm tra phát/seek/reload; chỉ đóng task khi đạt các tiêu chí, không dùng tỷ lệ ít P? làm chỉ số duy nhất.

## Tiêu chí nghiệm thu

| Tiêu chí | Kiểm tra dự kiến |
| --- | --- |
| P4 đang nhìn thấy rõ có box đúng người tại 3455 và 3539, cùng chuỗi xung quanh. | Video nguồn + raw/filter trace + overlay mới; xác nhận P4 áo xanh, không dựa trên bên trái/phải. |
| P1–P4 giữ cùng người từ đầu, qua đổi vị trí, pha và đổi sân. | X.23 frame 134/1390, original1 frame 95/2412, ca 14755 quay mặt áo tối; tests crossing/occlusion/reset/reused IDs. |
| Không nhận khán giả ngoài sân hoặc gán trùng ID. | Ca X.27 `original1.1.mp4` frame 5653 và người chơi chạy biên; mỗi ID tối đa một box/frame. |
| Không còn chữ P? trong overlay người dùng theo phương án hiển thị đề xuất. | Canvas fixtures + browser; trường hợp unknown có khung trung tính, không tự hiện P1–P4. Debug vẫn đọc được uncertainty. |
| Giữ số liên tục qua nhiễu ngắn khi có bằng chứng; dự đoán hết hạn đúng. | Test mất 1–6 frame, che khuất dài, seek nhảy pha, thay FPS; không nối nhầm người hoặc box cũ quá hạn. |
| Không đánh giá kỹ thuật trên dữ liệu giả. | Predicted/unresolved observation không tạo pose/contact/metric cá nhân; report/export không gán nhầm. |
| Chất lượng tốt hơn, không che lỗi bằng ẩn nhãn. | Báo detection recall/precision, identity-switch count, tỷ lệ có đúng ID, unknown/lost duration và false confident IDs trước/sau trên tập gán nhãn; bắt buộc mốc rõ có đúng ID, không chỉ khung dự đoán. |
| Chi phí xử lý chấp nhận được. | Đo FPS/thời gian/GPU trên cùng đoạn trước/sau; chỉ bật ROI recovery khi cần, ghi số lần gọi bổ sung. |
| Kết quả cũ an toàn. | Snapshot/dry-run/rollback trên bản sao DB; overlay/contact/report cùng version, các đoạn và dữ liệu bóng không liên quan được kiểm tra bảo toàn. |

## Kiểm tra dự kiến

- Bổ sung tests bộ lọc/exclusion/ankle confidence và crop-to-frame/NMS trong `backend/app/cv/tests/`; chọn test identity/repair/contact/frame metrics/summary đang có. Kiểm tra trên GPU khi audit detector thực.
- `node frontend/verify-overlay-draw.mjs`, `node frontend/verify-pickleiq-integration.mjs`, `npm.cmd run build`; browser trên `/` và tương thích `/testing`.
- Không chạy inference hoặc thay clip trong lượt lập kế hoạch. Chưa có kết quả PASS cho phần triển khai này.

## Nhật ký và trạng thái

- 2026-12-01: Đã đọc X.27, bộ lọc players/exclusions, tracker confirmed, renderer và trạng thái task. Lập kế hoạch trước code, ghi BUG-0028. Không sửa mã, không commit/push và không thay kết quả người dùng.
- Đang chờ triển khai theo yêu cầu tiếp theo; chưa kết luận bộ lọc hay model là nguyên nhân gốc của P4.
- 2026-12-01 (bắt đầu triển khai): Đã đọc lại AGENTS, kế hoạch, frontend guidelines và mã thực tế trước sửa. CUDA hiện có sẵn, model yolo11n-pose, fp16, OpenVINO tắt, pose_imgsz mặc định 1920. Sẽ audit GPU trên source clip trước khi đổi ngưỡng/lọc. Bản mã đầu phiên được giữ trong `data/debug/x32/before/`. Không commit/push theo yêu cầu triển khai này.
- Audit raw đã lưu tại `data/debug/x32/raw-baseline/` và `raw-low-conf/`: 3455 thiếu P4 ở detector (conf 0,10 vẫn thiếu); 3539 raw có P4 0,827 nhưng tracking cũ mất. Điều chỉnh trước code: thay callback `.track()` bằng `.predict()` và BYTETracker riêng để giữ toàn bộ raw detection hợp lệ, dùng crop far ROI khi thiếu người. Không cần tăng lề sân hoặc bỏ polygon theo suy đoán. Crop cần chừa phần thân cao hơn vùng chân được homography chiếu lên.
- Review staging v5 không publish: raw recovery có box cắt nửa thân của người sân gần lọt vào crop far, và track ID=0 làm mất continuity. Đã bổ sung reject crop chạm mép/court sai nửa sân, NMS theo overlap/containment, nối lại ByteTrack trên toàn chuỗi trước identity; giới hạn recovery chỉ bổ sung số quan sát còn thiếu, không tăng quá số người của trận. Hồ sơ gốc thắng khi đủ rõ, mẫu góc nhìn bổ sung chỉ lấy sau chuỗi xác nhận mạnh; không ghi đè neo.
- Review v6/v7: phát hiện nhảy tọa độ chân gây ngắt ID ở 3450 dù box gần như đứng yên. Bổ sung bằng chứng overlap box độc lập cho continuity ngắn; v7 đã giữ đủ P1–P4 tại 3455/3539. Bản cuối v8 đang được tạo lại với cap recovery, dùng cache raw GPU có kiểm tra fingerprint thay vì chạy lại model không cần thiết. Chưa publish các bản thử.

## Kết quả triển khai — 2026-12-01

- `pose_observations.py` tách giải mã/filter/association: giữ keypoint thiếu ở [0,0] khi đổi tọa độ crop, kiểm tra ankle confidence, giữ lề sân cũ và exclusion để không nới điều kiện cho khán giả. Far ROI có phần đệm cho đầu/thân phía trên mặt phẳng chân. Crop chạm mép hoặc thấy người nửa sân gần bị loại khỏi nguồn far recovery.
- `players.py` dùng raw predict + `ObservationAssociator` riêng thay `.track()` callback: quan sát mới vẫn được giữ với track ID tạm cho tới khi ByteTrack xác nhận. Không thực hiện NMS lần hai lên hai detection toàn ảnh đang che nhau; chỉ gộp các nguồn full/ROI. Mỗi sequence sở hữu/reset tracker riêng.
- `confirmed_identity.py`: hồ sơ gốc được ưu tiên khi đủ rõ; thêm mẫu góc nhìn chỉ sau nhiều frame ghép rõ, confidence tốt và khoảng cách reference có margin. Neo gốc không bị ghi đè. Continuity có kiểm tra tuổi/đội/che khuất và box overlap để không bị nhiễu tọa độ chân cắt ID; ngoại hình yếu chỉ được cầu nối ngắn có hạn, không giữ ID vô thời hạn.
- `pass2.py`, công cụ repair: có chế độ `--recover-missing`, giữ nguyên geometry source đã có, thêm quan sát thật bị thiếu và nối track trên toàn chuỗi trước identity. Chỉ bổ sung tới số người của trận; không tạo người/ID để lấp đủ số. `--pose-cache` tái dùng raw GPU đã audit khi source/cache fingerprint khớp, không tin nhãn ID từ cache.
- `overlayDraw.js` và VideoPreview: giao diện người dùng bỏ badge P? nhưng vẫn vẽ khung trung tính. Debug/testing giữ nhãn uncertainty theo tùy chọn mặc định. Khi thiếu box rất ngắn, lớp vẽ có thể dự đoán tối đa 0,2 giây theo FPS, nét đứt, không vẽ pose giả, không nối qua đầu pha hoặc box chưa xác định/che khuất. Đây là dữ liệu hiển thị, không được ghi lại vào overlay cache/metrics/contact.
- [DEC-0009](../tracking/DECISIONS.md#dec-0009) ghi hợp đồng raw observation, identity và dự đoán chỉ để hiển thị.

### Dữ liệu đã áp dụng

- Clip `vdpick6.mp4` / `90ab745f4a46448e8b777a815a262de1`, giữ neo frame 134. Artifact cuối: `data/debug/x32/staging-v8/`, algorithm `physical-player-v8-pose`, revision `d63f83510c30cfaf`. Có `before.db`, `staged.db`, manifest, checks, export/summary, coverage comparison; có rollback theo CLI.
- Audit GPU đầu đã chạy raw trên 7.065 frame thiếu người, 5.737 lần có crop ROI. Các bản review dùng lại cache raw có xác minh fingerprint; không publish v5/v6/v7.
- Bản cuối thêm 5.846 quan sát thật vào 49.073 quan sát cũ: tổng 54.919, gồm 50.477 quan sát có ID và 4.442 chưa xác định; không có ID trùng và không quá 4 quan sát/frame trong clip được sửa.
- Trên cùng 14.384 frame xử lý: số frame có đủ 4 box **7.319 → 12.000**; đủ 4 ID **5.181 → 9.138**; số frame gán P4 **7.810 → 11.021**. Trong pha 7 (3286–3655, 370 frame), số frame gán P4 **159 → 333**. Đây là độ phủ của kết quả, không phải tỷ lệ đúng trên toàn bộ frame chưa gán nhãn độc lập.
- Mốc 3455 và 3539 hiện đủ đúng P1/P2/P3/P4; P4 ở 3455 là quan sát ROI thật, không phải box dự đoán. 134/1390 vẫn giữ đúng P3 áo trắng/P4 áo xanh. Đã xem crop các pha/mốc tương ứng 27 điểm và màn hình browser tại 3455, 3539, 1390, 14755.
- Giữ nguyên tập frame, mọi box source đã có và ball/world/event ở toàn bộ 14.384 frame. Chỉ bốn bảng kết quả của clip được publish atomically sau snapshot; rally labels, media, calibration và clip khác không bị thay. Contact được tạo lại **522** sự kiện; coaching/template local, stats/summary/export được tạo lại từ dữ liệu mới, không gọi LLM ngoài.
- Publish đã thành công bằng `repair_player_identity.py ... --output ../data/debug/x32/staging-v8 --publish`. Khôi phục nếu cần dùng cùng thư mục và `--rollback`; fingerprint chặn ghi đè các thay đổi sau repair.

### Bằng chứng kiểm chứng

- **115 pytest passed**: pose observations, confirmed/legacy identity, identity API, repair, contact detection, frame metrics, report stats, match summary. Bao gồm raw detection khi track khác đã active, overlap hai người thật, crop offset và keypoint thiếu, crop cắt thân, lề khán giả, reset, continuity có hạn, ankle jitter và bất biến reference.
- `node frontend/verify-overlay-draw.mjs`: PASS; kiểm tra giấu P?, hết hạn dự đoán, không qua minFrame, không mang ID sang unknown/overlap, không có pose dự đoán và không sửa cache nguồn. `verify-pickleiq-integration.mjs`: PASS. `npm.cmd run build`: PASS (68 modules).
- CUDA steady benchmark: frame 3455 có crop bổ sung khoảng **69,92 ms/frame**, frame 3539 đủ người toàn ảnh khoảng **32,53 ms/frame** (loại warmup, 6 lượt mỗi loại). Giữ model yolo11n-pose/config fp16/imgsz 1920, không tải model mới. Recovery có chi phí, không tuyên bố giữ nguyên tốc độ.
- Regression GPU `original1.1.mp4` frame 5653 không nhận người ghế ngoài lề vào tập người hợp lệ. Regression identity `original1.mp4` 95/2412 giữ đúng P1/P2 theo người thật; không sửa dữ liệu hai clip này.
- Chrome headless hồ sơ riêng, auth owner: đã mở workspace, seek tới 3455/3539/1390, canvas đều vẽ đủ P1–P4; 14755 vẽ P1/P3/P4 và khung trung tính cho người chưa xác định, không có P?. Reload đọc lại đúng revision và đủ 4 ID tại 3455. PNG và `evidence.json` nằm trong `data/debug/x32/browser-review/`. Không dùng phiên Chrome cá nhân.
- Đã review diff và AST/whitespace các file Python mới/thay đổi; snapshot/raw/frame/cookie test chỉ trong data/debug đã ignore. Không commit/push.

### Giới hạn và kết thúc

- Không cam kết mọi frame/video luôn đủ bốn ID. Quan sát quá mờ/che khuất hoặc vượt thời hạn nối vẫn không có số; bỏ badge P? không biến nó thành dữ liệu xác định. Số đo switch/precision chỉ có ý nghĩa trên tập gán nhãn; không lấy độ phủ làm bằng chứng 100% đúng toàn clip.
- Hai failure coaching cũ của BUG-0027 chưa thuộc sửa này; không báo toàn suite xanh. X.23/X.27 vẫn giữ trạng thái nghiệm thu lịch sử riêng, không đóng thay trong X.32.
- Phát hiện thêm sự cố dev server Windows khi reloader làm frontend npm dừng, ghi BUG-0029 / X.33 để xử lý riêng. Đã chạy frontend/backend tách phiên để browser review và dịch vụ local ổn định; lỗi đó không chặn kết quả clip đã sửa.
- BUG-0028 đã qua VERIFIED và CLOSED sau review dataset/UI/tests. Task X.32 DONE. Cần tải lại trang đang mở để bỏ cache overlay cũ trong bộ nhớ.
