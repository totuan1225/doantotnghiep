# X.76 — Rà cú đánh trên toàn timeline cho mọi video

### 2026-12-21 · IN_PROGRESS · Áp dụng xác nhận theo pha

Đã lưu hai meta theo khoảng và nhãn non_play cho vùng phát sinh sau loại đoạn chuẩn bị. Bản gốc meta lưu tại data/debug/dec21-review/before-dec21-reviews.json. Khôi phục bằng cách đặt lại hai meta từ bản sao và gỡ riêng nhãn mới 4098–4173, không thay các nhãn khác. V3 tìm thêm cú ở frame 582. Pha đầu dùng tổng người xem 9 thay 5 tự động. 113 trong pha cộng 1 ngoài pha. Bảng 23-pha.csv có ánh xạ số cũ sang mới.

Đã chạy npm run build và git diff --check ở hai repo. Sau khi nạp backend, đọc match-summary và refined qua Vite 5174. Node kiểm tra normalizeMatchSummary, normalizePass2ProcessingState, buildRallySegments và loại nhận xét ở 138 s. Đủ 23 khoảng trùng frame, pha 7 mới bắt đầu 4315, tổng 114, TB 5,0. pytest -q cho test_reviewed_spans, test_shot_review, test_metric_evidence và test_match_summary đạt 45/46 trước khi bổ sung guard đối chiếu số đã xác nhận. BUG-0103 tái hiện với mã cũ. Chưa kiểm tra trình duyệt hay đo trên tập nhiều video.

Đọc lại reviewed_spans, readiness, match_summary và processingAdapter của repo frontend riêng. Người xem xác nhận pha đầu 9 cú, đoạn thứ 7 chuẩn bị. Lưu trong meta nhãn Pass 1 theo đúng khoảng frame, sao lưu hai meta trước khi ghi, phục hồi bằng bản sao nếu cần. Dùng analysis_review để loại chuẩn bị, dùng shot_count_reviews thay số tự động theo khoảng, giữ sự kiện gốc và tách cú ngoài pha. Tìm thêm cú bị che sau va chạm bằng bóng đến gần cổ tay và tín hiệu trả bóng phía đối diện. Không áp đặt số của clip cho video khác. Kiểm tra /refined, summary, chế độ phát, số pha, TB, giao diện và trường hợp thiếu nhãn. Tổng còn là ước tính.

### 2026-12-18 · Điều chỉnh Studio theo phản hồi

Đã đọc lại luồng hiển thị. Gỡ bảng phân loại từng cú khỏi VideoAnalysisWorkspace, giữ tổng và trung bình với nhãn đúng mức xác minh. Khi thiếu cú ở một pha, cho xem lại pha đó trực tiếp. Kiểm tra đường hiển thị khi thiếu dữ liệu và khi đã xác minh. Giữ dữ liệu review hiện có.

### 2026-12-18 · Kết quả v2

Tính lại bằng get_match_summary trên overlay cũ ở 30 FPS. Hai phiên bản đều trả 108 ứng viên ở 23/24 pha và 1 cú ngoài pha. Không có cú nào được chọn từ fit ngắn trong clip này. V2 đánh dấu 7 mốc cần rà (904, 1533, 1760, 3628, 6444, 9214, 13767). Đã xem ảnh 5 mốc từng bị loại và pha 7. Studio thêm bộ lọc và đường tua cho pha trống. Chưa có số đo độ chính xác trên tập gán nhãn. git diff --check không báo lỗi khoảng trắng. Đã khởi động lại backend, GET /api/health qua cổng 5174 trả ok sau khi khởi động xong. Chưa chạy bộ test hoặc build giao diện.

### 2026-12-18 · Kế hoạch thuật toán v2 · IN_PROGRESS

Điều chỉnh sau đối chiếu ảnh gốc. Chặn cứng bóng đi trễ hơn 0,2 s làm mất 5 ứng viên có động tác đánh gần mốc (904, 1533, 1760, 9214, 13767). Giữ chúng với cờ ưu tiên rà. Với cuối pha, đọc thêm tối đa 0,2 s chỉ để chứng minh đổi hướng gần tiếp xúc, chặn ở đầu khoảng tiếp theo, không đếm tiếp xúc sau mốc kết thúc. Pha 7 thiếu pose người phía xa bên trái, không suy cú từ bóng nảy.

Đọc lại X.76, stroke_evidence, metric_evidence, shot_review và đường gọi summary. Dữ liệu trước sửa có 108 ứng viên, 1 cú xác nhận ngoài pha, chưa có nhãn shot_event_reviews. BUG-0101. Trong stroke_evidence, ưu tiên bằng chứng sát tiếp xúc, dùng đoạn bay ngắn hai phía khi fit dài mất ổn định, kiểm tra cổ tay tương đối với vai và phân biệt volley nhanh hai bên. Dùng chung VERSION cho cache, summary và snapshot. Không sửa overlay, nhãn hoặc mốc video. Soát frame theo FPS, quan sát thiếu, cửa sổ cuối pha, chống đếm đôi và nguồn thống kê. Nghiệm thu độ chính xác cần đối chiếu nhãn từng cú trên nhiều video. Rollback bằng mã cũ, giữ nguyên các bảng theo phiên bản.

Trạng thái: `IN_PROGRESS`, 2026-12-16.

## Yêu cầu

Với mọi video, thống kê cú đánh không được chỉ quét các rally spans đã chọn. Cần đọc toàn timeline, giữ riêng hoạt động có khả năng nằm ngoài các đoạn rally, không cộng chúng tự động và không gọi số ước tính là số đã xác nhận. Thời gian chuẩn bị, khởi động, nghỉ và đổi sân không được tính là cú đánh thi đấu nếu chưa được xác nhận thuộc rally.

## Phân tích

- Repo triển khai: PickleIQ. Luồng public summary đọc `Pass2 OverlayReader`, gọi `detect_strokes` theo các rally spans; `rally_coverage.audit_rally_coverage` đã tìm crossing hoạt động Pass1 ở ngoài spans nhưng không nối các vùng đó với contact candidates.
- `get_match_summary` hiện chỉ đọc Pass2 tới frame cuối của rally đã chọn. Nếu video còn frame sau đoạn đó, chúng không được đưa vào tìm contact candidate.
- Đầu ra của `trajectory_pose_v1` là estimate, không phải ground truth. Vùng nghi bị bỏ rally chỉ có thể tạo ứng viên cần rà; không được tự thêm rally/cú đánh vì crossing và chuyển động người có thể xảy ra lúc khởi động hoặc nghỉ.
- Giữ nguyên video, Pass1/Pass2, ranh giới đã xuất bản và dữ liệu người dùng. Không đọc `.env` hay gửi clip ra dịch vụ ngoài.

## Kế hoạch

1. Đọc Pass2 overlay từ frame 0 tới frame cuối video trong summary dùng chung, bất kể frame cuối rally đã chọn ở đâu.
2. Sau Pass2 thông thường, tự phát hiện các vùng Pass1 activity chưa phủ và chạy Pass2 bổ sung trong overlay source riêng; không ghi đè Pass2 của rally đã chọn. Thêm endpoint để chạy bù các gap của video cũ, hỗ trợ local và cloud queue.
3. Chạy detector hiện có trên rally spans và các vùng activity đã được Pass2; giữ contact candidates ngoài rally riêng theo vùng, không cộng vào shot total hoặc tạo rally tự động. Ghi rõ vùng nào chưa được Pass2 xử lý.
4. Bổ sung provenance/coverage vào quality summary và export-facing summary; shot count phải ghi rõ là estimate trong spans đã chọn, kèm số vùng ngoài spans cần review. Nếu thiếu coverage, không được trình bày như tổng đã xác nhận.
5. Cập nhật nhãn kết quả trong UI để phân biệt cú nhận diện trong spans với vùng activity chưa rà và cho phép chạy bù gap.
6. Rà diff và báo rõ giới hạn: xác nhận cú vợt chạm bóng vẫn cần review/human labels; không cam kết detector tự động đếm đúng mọi góc quay.

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| Summary đọc hết timeline thay vì dừng ở end frame của rally cuối | Rà đường gọi `read_range` và giới hạn `frame_count` |
| Contact candidates trong coverage gaps được trả riêng và không làm tăng tổng rally/shots; vùng thiếu Pass2 được ghi rõ | Rà cấu trúc dữ liệu và đường tổng hợp |
| Ước tính trong pha được gắn đúng scope/quality; gap không bị gọi là cú đánh thi đấu | Rà summary, adapter, nhãn UI và export consumer |
| Video thường không có vùng ngoài rally không bị đổi ranh giới hoặc cộng event ngoài pha | Rà logic scope và các guard hiện có |

## Nhật ký triển khai

- 2026-12-16 · `PLAN_READY` → `IN_PROGRESS` theo yêu cầu người dùng. Kế hoạch áp dụng chung mọi video; không sửa riêng timestamp của videopick8.
- 2026-12-16 · Điều chỉnh theo yêu cầu “làm” chạy Pass 2 cho các vùng cần rà: dùng overlay source riêng `pass2_coverage` để giữ nguyên overlay đã có; tự quét gap sau Pass 2 thường và cung cấp thao tác chạy bù cho clip cũ. Hỗ trợ yêu cầu đẩy job qua worker khi `RUN_PROCESSING=0`.
- Đã đổi summary đọc Pass2 tới frame cuối video, chạy contact-candidate detector ở các activity gaps chỉ khi gap có Pass2 observations, trả candidates riêng theo gap và đánh dấu rõ vùng chưa được Pass2 xử lý. Candidates ngoài rally không cộng vào rally count hoặc shot total.
- `metric_quality.shots` ghi scope `selected_rally_spans`, số vùng activity chưa gán và số contact candidates chưa tính. Studio và MatchResultsCard gọi đây là cú đánh ước tính, kèm vùng coverage cần rà; export mang theo `rallyCoverage`.
- 2026-12-16 ? Ch?y Pass2 b? th?c t? cho video `videopick8.mp4` (video_id `a761e6f3e5554606b9d21cd27276f63f`), job `656dc5c90c8944d09a66045f76f965a0`: ho?n t?t 8/8 v?ng activity ngo?i rally spans. Summary sau ch?y ghi nh?n coverage `processed` cho c? 8 v?ng; 2 contact candidates ???c t?m th?y ? 2 v?ng. Kh?ng t? c?ng v?o t?ng c? ??nh. S3 export b?o thi?u `S3_VIDEO_BUCKET` nh?ng l?i kh?ng ch?n local job/k?t qu? SQLite.
- 2026-12-16 · Theo xác nhận của người dùng và rà lại video: lưu 8 nhãn vùng (7 `non_play`, 1 `play` do lỗi). Cú lỗi được xác nhận tại frame 3144; summary tăng từ 108 lên 109 cú, giữ 24 pha và TB 4.5 cú/pha. Summary quality vân ghi shot count là estimate.
- ???ng ch?y chung: Pass2 th?ng th??ng t? x?p job Pass2 coverage ri?ng sau khi ph?t hi?n gap; clip c? c? endpoint/n?t ch?y b?. `pass2_coverage` l? overlay source ri?ng ?? gi? nguy?n Pass2 c?a rally. Summary v? UI ??c coverage ?? hi?n th? tr?ng th?i/candidates.
- 2026-12-16 · Chạy Pass2 bù thực tế cho video `videopick8.mp4` (video_id `a761e6f3e5554606b9d21cd27276f63f`), job `656dc5c90c8944d09a66045f76f965a0`: hoàn tất 8/8 vùng activity ngoài rally spans. Summary sau chạy ghi nhận coverage `processed` cho cả 8 vùng; 2 contact candidates được tìm thấy ở 2 vùng. Không tự cộng vào tổng cú đánh. S3 export báo thiếu `S3_VIDEO_BUCKET` nhưng lỗi không chặn local job/kết quả SQLite.
- Đường chạy chung: Pass2 thông thường tự xếp job Pass2 coverage riêng sau khi phát hiện gap; clip cũ có endpoint/nút chạy bù. `pass2_coverage` là overlay source riêng để giữ nguyên Pass2 của rally. Summary và UI đọc coverage để hiển thị trạng thái/candidates.

## Bug

- [BUG-0099](../tracking/BUGS.md#bug-0099) — Shot count chỉ kiểm đếm trong selected rally spans; activity bên ngoài chưa được nối vào review candidates.

## Tự review và bằng chứng

- Đã đọc lại diff cho summary, detector, export và hai cách hiển thị; `git diff --check` sạch ngoài cảnh báo line-ending CRLF/LF sẵn có.
- Chưa chạy test/build theo chỉ dẫn phiên làm việc.
- Giới hạn còn lại: activity gap chỉ là vùng cần rà, không tự kết luận đó là rally; người dùng cần xác nhận các contact candidates để loại khởi động/nghỉ và xác nhận rally bị bỏ. Detector contact hiện tại vẫn là estimate, không phải nhãn ground truth.

## Kết thúc

- `IN_PROGRESS` · pipeline và thao tác chạy bù Pass2 đã triển khai. BUG-0099 còn mở cho bước phân loại gap/cú chạm; shot total vẫn là estimate trong các rally spans đã chọn.

## Phạm vi bổ sung — kiểm chứng cú đánh, 2026-12-18

Yêu cầu người dùng: rà lại để chốt số cú đánh của `videopick8.mp4`, đồng thời giảm nguy cơ lặp lại sai số ở các video phân tích sau.

### Kế hoạch bổ sung

1. Tái lập danh sách sự kiện `trajectory_pose_v1` đang tạo 108 ứng viên trong 24 rally, kèm frame, thời gian và đặc trưng detector; không nhầm với 646 dòng lịch sử `contact_events`.
2. Đối chiếu từng ứng viên bằng chuỗi frame quanh thời điểm đó; đánh nhãn `confirmed`, `false_positive` hoặc `uncertain`. Rà cả khoảng giữa sự kiện trong toàn bộ rally để tìm cú bị bỏ sót. Chỉ dùng số `confirmed` làm ground truth sau khi đủ bằng chứng; giữ riêng cú lỗi frame 3144 đã được người dùng xác nhận.
3. So sánh lỗi có nhãn với đặc trưng detector. Chỉ sửa logic dùng chung nếu có quy tắc phân biệt được bằng chứng và không làm mất các cú đã xác nhận; không thêm timestamp ngoại lệ cho riêng clip.
4. Giữ số tự động là `estimate` nếu còn ứng viên chưa phân xử hoặc khoảng video chưa rà. Ghi rõ độ bao phủ và số chờ rà; không công bố là tổng chính xác khi chưa có ground truth.
5. Cập nhật hồ sơ X.76 với số nhãn, kết quả theo pha, thay đổi tổng và các giới hạn còn lại. Bảo toàn trạng thái làm việc có sẵn trong repo.

### Tiêu chí nghiệm thu bổ sung

- Có bảng đối chiếu cho đủ 108 ứng viên cùng kết luận/bằng chứng; phần rally được rà liên tục để phát hiện sự kiện bị bỏ sót.
- Mọi chỉnh sửa detector là quy tắc tổng quát, không phụ thuộc tên file hoặc frame của clip này.
- Nếu chưa phân xử hết ứng viên/coverage, giao diện và API vẫn gọi số là ước tính, không đánh dấu đã xác nhận.
- Không ghi số chính xác vào dữ liệu sản xuất nếu chưa đủ bằng chứng hình ảnh.

### Tiến độ audit mới — 2026-12-18

- Tái lập public summary từ DB/overlay: 24 rally, 108 `trajectory_pose_v1` events, cộng riêng 1 shot đã được người dùng xác nhận ở frame 3144 ngoài rally. API hiện trả tổng 109 với `metric_quality.shots.status=estimated`; đây không phải 109 shot đã xác minh.
- Rà mở rộng 27 mốc từng bị nghi ngờ/chưa rõ bằng 15 frame liên tiếp (30 FPS) quanh mỗi candidate. Một số mốc trước đây bị xếp “có thể sai” cho thấy động tác đánh ở các frame sát cạnh; một số mốc khác là tư thế chờ/di chuyển. Kết quả từ ảnh chuỗi chỉ dùng để sàng lọc, chưa được ghi thành nhãn ground truth hay cộng/trừ khỏi DB.
- Không tìm thấy ngưỡng `evidence_score` an toàn: candidate có chuyển động giống cú đánh và candidate không thấy tiếp xúc có điểm chồng lấn. Tăng ngưỡng đơn thuần sẽ loại cả cú có chuyển động đánh rõ. Vì vậy chưa đổi detector hay đặt ngoại lệ theo frame.
- Để chốt tổng và cải thiện các video sau, cần luồng rà event-level cho mọi video: xác nhận candidate, loại false positive, thêm cú detector bỏ sót và chỉ đánh dấu tổng verified khi người rà hoàn tất toàn bộ pha/coverage. Phần kiểm tra 81 candidate còn lại và scan liên tục tìm cú bị bỏ sót vẫn chưa đủ bằng chứng để hoàn tất ground truth cho clip này.

### Phạm vi backend mới — 2026-12-18

Người dùng yêu cầu làm backend trước, chưa sửa giao diện.

- Đã thêm `shot_event_reviews` và `shot_review_completions`; các bảng này được xóa cùng video qua `VIDEO_SCOPED_TABLES`.
- `GET /api/rally-analysis/{video_id}/shot-review` trả các candidate của rally/gap, nhãn đã lưu, snapshot fingerprint và trạng thái hoàn tất.
- `PUT /api/rally-analysis/{video_id}/shot-review` lưu `confirmed`/`rejected`, cho phép thêm event theo frame, và chỉ nhận `timeline_complete=true` khi mọi candidate đã phân xử và mọi activity gap đã có review.
- Fingerprint được tạo từ phiên bản detector, danh sách event, rally spans và coverage gaps; thay đổi các nguồn này làm review cũ không còn được áp dụng.
- Match summary kèm `shot_review`; `total_shots` và `metric_quality.shots.status=verified` chỉ được đưa ra khi hoàn tất rà soát candidate + gap + toàn timeline. Trước điều kiện đó vẫn là estimate.
- Chưa có giao diện cho API này. Chưa gán nhãn hay thay đổi con số của `videopick8.mp4`; các event cũ còn phải được người dùng rà soát.
- Chưa chạy test trong phiên này; task giữ `IN_PROGRESS` cho đến khi xác minh API và luồng lỗi.

### 2026-12-18 · Kế hoạch giao diện, IN_PROGRESS

Đã đọc lại X.76 và đối chiếu API với repo độc lập ../doadoantotngh2. Nối src/api.js, processingAdapter, VideoAnalysisWorkspace và MatchResultsCard. Mở chi tiết theo yêu cầu, phân loại vùng trước khi duyệt cú, tua video gốc, lưu theo lô và tải lại tổng. Phân biệt tổng chưa biết, ước tính và đã xác minh. Rà đường lưu, trường hợp snapshot cũ, nhãn vùng đã cộng, chuyển clip và giá trị 0. Giữ nguyên /testing và dữ liệu cũ.

Đã thêm ShotReview trong Studio, lọc theo tiến độ, tua theo FPS, lưu nhãn và bổ sung theo frame. Với vùng có tổng thủ công cũ, giữ tổng vùng và loại ứng viên của vùng khỏi phần cộng thêm. API chưa hỗ trợ xóa cú bổ sung đã lưu. Đã rà mã và diff, chưa chạy build hay xác minh trình duyệt/API, BUG-0100 còn mở.

### 2026-12-21 · Hoàn thiện xóa cú bổ sung & test BUG-0100

- Bổ sung `removals` trong `ShotReviewIn` (`PUT /api/rally-analysis/{video_id}/shot-review`) chỉ cho phép xóa các sự kiện `verdict='added'` (trả `422` nếu xóa candidate tự động).
- Cập nhật `ShotReview.jsx` thêm nút `Xóa` / `Hoàn tác` cho cú đã bổ sung thủ công và gửi `removals` cùng `saveShotReview`.
- Thêm `backend/app/rallyanalysis/tests/test_shot_review.py`: `2 passed` (với `--basetemp=d:\pick1\.pytest_tmp -p no:cacheprovider`) kiểm tra confirm/reject/add/remove, chặn hoàn tất khi còn candidate/gap chưa rà (`409`), chặn stale snapshot (`409`), và `attach_to_summary` chuyển `verified`.
- Frontend `doadoantotngh2`: `npm.cmd run build` PASS (`77 modules`, `2.21s`). `BUG-0100` chuyển `VERIFIED`; `X.76` giữ `IN_PROGRESS` do `BUG-0101` (thuật toán đếm tự động & gán nhãn toàn clip) vẫn mở.
