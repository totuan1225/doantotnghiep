# X.75 — Tính tỉ số từ kết thúc rally và luật pickleball

Nguồn yêu cầu: người dùng muốn hệ thống phân tích video, nhận diện đội thắng từng rally, áp dụng luật pickleball và tính tỉ số trận.

## Phương án tích hợp Gemini API · 2026-12-15

**Mục tiêu** — Khi người dùng bật phân tích video bằng Gemini, PickleIQ tự rà các tình huống thiếu bằng chứng sau Pass 2, xác định bên thắng từng pha và tính điểm theo luật của ván. Với video đã xử lý, dùng lại kết quả hiện có và đọc thêm đoạn cần thiết từ video gốc.

### 1. Thử trên 30 giây đầu trước khi triển khai toàn trận

- Dùng `videopick8.mp4` từ 0 đến 30 giây. Đánh dấu độc lập thời điểm chuẩn bị, giao bóng, trả giao, bóng chết và lượt giao kế tiếp. Mở rộng đoạn nếu chưa thấy lượt giao sau. Phân biệt trả bóng giữa hai pha với giao bóng thi đấu.
- Kiểm tra lại suy luận cũ về P2. Khoảng 12–13 giây bóng đi từ sân xa sang sân gần trước cú chạm P2 ở giây 13,4. Có khả năng P2 trả giao. Gỡ cách tự chọn đội giao theo cú chạm đầu được ghi nhận khi triển khai.
- Thử model `gemini-3.8-flash` qua Gemini API. Gửi đoạn gốc có âm thanh nếu có. Với bóng nhanh, bổ sung chuỗi khung hình sát cú chạm và điểm rơi ở tốc độ gốc, kèm thời gian. Đối chiếu từng kết luận với hình ảnh. Chỉ mở rộng khi nhận đúng đội giao, đội thắng và chỉ ra được tình huống quyết định trên mẫu có nhãn rõ.
- Tài liệu tham chiếu [Gemini 3.8 Flash](https://ai.google.dev/gemini-api/docs/models/gemini-3.8-flash) và [xử lý video](https://ai.google.dev/gemini-api/docs/video-understanding).

### 2. Nối API vào backend

| Vị trí trong PickleIQ | Việc dự kiến |
| --- | --- |
| `.env.example`, `backend/app/config.py` | Khai báo tên biến `GEMINI_API_KEY`, `GEMINI_VIDEO_MODEL`, cờ bật và hạn mức theo video. Khóa thật chỉ lưu ở máy chủ, loại khỏi log và phản hồi. |
| `backend/app/rallyanalysis/gemini_video.py` (mới) | Trích đoạn cục bộ, gửi trực tiếp đến Google, kiểm tra JSON, quy đổi thời gian về video gốc và dọn tệp tạm. |
| `backend/app/api/rally_analysis.py`, `backend/app/jobs.py` | Đề xuất `POST /api/rally-analysis/{video_id}/score-analysis` cho clip cũ. Kiểm tra quyền truy cập và trả mã tác vụ. Clip mới dùng cùng tác vụ sau khi có dữ liệu Pass 2 và biên pha. |
| `backend/app/db.py` | Đề xuất bảng bổ sung lưu bằng chứng theo video, khoảng frame, phiên bản phân tích, model và prompt. Chống chạy trùng, tái sử dụng kết quả hợp lệ, xóa theo video. |
| `match_summary.py`, `pickleball_scoring.py`, luồng export | Tính điểm tập trung ở backend. GET `match-summary` chỉ đọc dữ liệu sẵn có và tổng hợp, tránh phát sinh phí khi tải lại trang. |
| `frontend/src/api.js`, `processingAdapter.js`, `PickleballScoreCalculator.jsx` | Hiển thị phạm vi video sẽ gửi cho Google khi bật, tiến độ, điểm đến pha đã tính và nút xem đoạn cần xác minh. Cho phép sửa luật và trạng thái đầu rồi tính lại từ dữ liệu đã lưu. |

### 3. Rà toàn bộ thời gian và kiểm tra kết quả

1. Duyệt từ đầu đến cuối bản gốc, gồm 24 pha đã chọn, 8 khoảng nghi vấn và các đoạn còn lại. Tìm riêng các lượt giao lỗi rất ngắn, kể cả khi bóng chưa qua lưới. Gộp các cửa sổ gửi trùng thời gian và giữ mã từng pha để tránh cộng hai lần.
2. Ưu tiên gửi các pha thiếu kết quả, đoạn nghi bị cắt và các khoảng có dấu hiệu giao bóng. Nếu bóng vẫn đang bay, mở rộng đến lúc bóng chết hoặc chạm giới hạn. Tách lượt giao tiếp theo thành sự kiện riêng. Đánh dấu đoạn thiếu hình hoặc còn nghi vấn.
3. Mỗi sự kiện cần có loại tình huống (thi đấu, giao lỗi, trả bóng lúc nghỉ, đánh lại, chưa rõ), thời gian giao và kết thúc, bên giao, bên thắng, lý do, mốc bằng chứng, điểm đọc hoặc nghe được nếu có. Cho phép giá trị chưa rõ. Đối chiếu vị trí gần/xa với danh tính VĐV tại đúng thời điểm đổi sân.
4. Loại kết quả sai cấu trúc, thời gian ngoài đoạn hoặc trùng pha. Đối chiếu với đường bóng, điểm nảy, lượt giao kế tiếp và lời gọi điểm. Khi nguồn mâu thuẫn, giữ đoạn cần xem lại. Độ tự tin do model tự báo chỉ hỗ trợ ưu tiên rà soát.
5. Dùng luật và trạng thái đầu có bằng chứng hoặc do người dùng xác nhận. Với side-out đánh đôi, theo dõi cả lượt giao 1/2. Khi có pha chưa rõ, giữ điểm đến mốc chắc chắn gần nhất. Tiếp tục phân tích các pha sau và dùng mốc bảng điểm đáng tin cậy để đối chiếu. Chỉ chốt kết quả ván khi xác nhận đủ diễn biến và điểm kết thúc ván.

### 4. Chi phí, lỗi và nghiệm thu

- Đo thời gian, số lần gọi, token và chi phí thực tế của mẫu đầu. Ước tính chi phí theo tổng thời lượng các đoạn cần gửi trước khi chạy toàn trận. Đặt giới hạn gọi lại khi quá thời gian, gặp lỗi 429 hoặc 5xx. Khi thiếu khóa, hết hạn mức hoặc mất mạng, lưu tiến độ và hiển thị phần đã phân tích được.
- So sánh với mốc ban đầu 4/24 pha có đề xuất. Báo riêng số pha đúng, sai, chưa rõ, pha bị bỏ sót, điểm từng lượt và tỉ số cuối so với người xem. Thử thêm video khác có đổi sân, giao lỗi, che bóng và clip bắt đầu giữa ván. Một ví dụ đúng chỉ đủ để chuyển sang đánh giá rộng hơn.
- Kiểm tra tải lại trang, chạy lại, đổi luật, hủy tác vụ và xóa video. Đối chiếu cùng tỉ số giữa Studio, API và file xuất. Khi cần khôi phục, tắt tích hợp và đọc lại dữ liệu phân tích gốc.

## Phân tích

- Repo triển khai: PickleIQ. Mã liên quan: `backend/app/rallyanalysis/metric_evidence.py`, `rally_coverage.py`, `pickleball_scoring.py`, `match_summary.py`; xử lý biên rally ở `backend/app/refine/`; luồng hiển thị ở `frontend/src/studio/components/PickleballScoreCalculator.jsx` và adapter/API summary.
- Dữ liệu mục tiêu: video `videopick8.mp4` (`a761e6f3e5554606b9d21cd27276f63f`), 24 rally được báo cáo, khoảng 4 kết quả đang có bằng chứng. Cú chạm đầu được gắn với P2/Đội B nhưng đây mới là gợi ý lượt giao, không phải kết quả thắng rally.
- Hiện trạng kỹ thuật: outcome detector chỉ kết luận khi có bằng chứng terminal như lỗi lưới, bóng nảy ngoài hoặc nảy hai lần đã được quan sát và chiếu lên sân hiệu chỉnh. Các rally thiếu terminal bị `unknown`; side-out scorer dừng cập nhật sau kết quả chưa biết. Một số span có thể kết thúc trước khi bóng chết; coverage audit hiện chỉ cảnh báo vùng hoạt động ngoài span.
- Phạm vi: tìm và khắc phục span bị cắt; mở rộng nhận diện kết thúc rally từ chuỗi bóng/người chơi; suy ra đội thắng có nguồn và độ tin cậy; nhận dạng/thiết lập luật và trạng thái điểm/lượt giao đầu; tính side-out/rally scoring ở backend; truyền kết quả và độ phủ tới giao diện/API/export. Không tự gán điểm cho pha chưa rõ.
- Rủi ro: bóng nhỏ/mất dấu, che khuất và góc camera; nhiều luật giải trí; clip có thể bắt đầu giữa ván; đổi người giao trong đôi; Pass 1 có thể bỏ sót rally. Dùng vị trí người chơi hoặc người giao tiếp theo như tín hiệu phụ, không làm bằng chứng đơn lẻ cho điểm.

### Kế hoạch xử lý BUG-0097

1. Nạp SDK Gemini bằng một hàm dùng chung và kiểm tra trước khi tạo job/ghi usage; nếu thiếu, trả lỗi cấu hình có đường dẫn cài đặt rõ ràng.
2. Bổ sung preflight cho lệnh `npm run dev` để xác nhận `.venv` đúng là interpreter của backend và có thể import `google.genai`.
3. Hiển thị hướng dẫn sửa lỗi `sdk_missing` trong Studio. Không xóa job lỗi/usage lịch sử và không gọi Gemini trong lúc xác minh local.
4. Kiểm tra import/preflight, API từ chối trước khi ghi usage khi thiếu SDK, và build UI.

### Kế hoạch xử lý BUG-0098

1. Xác nhận API lỗi được phân loại bằng HTTP status của Google Gen AI SDK (`APIError.code`), không suy đoán nguyên nhân chỉ từ thời lượng job.
2. Cấu hình timeout riêng, có giới hạn cho request và xử lý remote file; cập nhật tiến độ theo các giai đoạn có thể quan sát.
3. Chỉ ghi loại exception, status code và trạng thái provider đã lọc vào log/job; không ghi key, header hay nội dung video.
4. Chạy kiểm tra phân loại timeout/429/5xx bằng exception giả lập và build UI; không gửi lại video để tránh trừ hạn mức lần nữa.

### Điều chỉnh giao diện theo yêu cầu người dùng · 2026-12-16

- Trong vùng kết quả điểm, chỉ giữ bảng số pha thắng Đội A/Đội B và tỷ lệ đã xác định. Bỏ bộ điều khiển tính điểm thủ công và khối gửi video Gemini khỏi màn hình Studio chính; giữ mã backend và kết quả đã lưu để có thể dùng lại khi hoàn thiện tính điểm tự động.
- Bảng này vẫn là số pha thắng có bằng chứng, không phải tỉ số pickleball chính thức.

## Kế hoạch

1. Lập bản đồ timeline nguồn của video mục tiêu: đối chiếu 0–30 giây đầu, 24 selected spans, Pass 1/Pass 2, terminal events và 8 coverage candidates đã báo cáo; tạo bảng nhãn người review cho kết thúc rally, đội thắng, đội giao kế tiếp và trường hợp chưa thể xác định.
2. Sửa xử lý biên: đọc đủ ngữ cảnh sau span đến khi có terminal/đợt giao bóng tiếp theo hoặc hết giới hạn an toàn; không nhập hai rally liền nhau. Ghi rõ khi video kết thúc giữa rally.
3. Mở rộng terminal evidence theo chuỗi thời gian: bóng ra/đụng lưới/nảy lần hai, cú chạm cuối và hướng bóng, chuyển trạng thái bóng chết, cùng serve đầu rally kế tiếp. Mỗi kết luận có frame nguồn, loại bằng chứng, confidence và cách bác bỏ; tín hiệu yếu giữ `unknown`.
4. Tính luật ở backend: side-out doubles/singles và rally scoring; khởi tạo từ bảng điểm/lời gọi nếu nhận được, nếu không thì suy luận lượt giao đầu khi dấu hiệu đủ mạnh và yêu cầu chọn luật/trạng thái đầu nếu clip không bắt đầu ván. Giữ trạng thái server 1/2 cho đôi.
5. Đồng bộ `pickleball_score`, coverage, trạng thái `partial/verified` và lý do chưa đủ dữ liệu qua summary/API/export. UI giữ gọn: tỉ số chính thức chỉ xuất hiện khi đầy đủ winner, trạng thái đầu và coverage; partial phải tách khỏi tổng pha thắng.
6. Review diff, chạy test scoring/terminal/bounds và regression cho nhiều video tham chiếu; build frontend và kiểm tra UI. Đo precision/recall outcome theo bảng nhãn, không chỉ số lượng outcome tăng.

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| Biên pha chứa kết thúc rally hoặc được đánh dấu `truncated`; không ghép rally kế | Đối chiếu timeline video, spans, overlay và bảng nhãn mục 1 |
| Đội thắng có bằng chứng có thể truy về frame và tín hiệu; không dùng proxy đơn lẻ | Test terminal theo loại sự kiện và review các unknown/candidate của video mục tiêu |
| Side-out và rally scoring cập nhật điểm, đội giao và server number đúng | Unit tests cho singles/doubles, server 1/2, side-out, điểm khởi đầu và unknown |
| Tỉ số cuối không công bố khi còn rally/gap hoặc trạng thái đầu chưa biết | Test quality gate summary/API/export và UI partial/verified |
| Cải thiện trên video mục tiêu mà không tạo false winners ở video regression | Báo precision/recall, lỗi còn lại và coverage trên bộ clip tham chiếu |

- Migration dự kiến bổ sung bảng bằng chứng và cấu hình tính điểm theo video. Dữ liệu cũ có thể thiếu bản ghi, khi đó dùng kết quả phân tích cục bộ. Chốt schema khi hoàn thành thử nghiệm mẫu.
- 2026-12-14: ANALYZING → PLAN_READY. Chưa sửa mã; chờ người dùng đọc và duyệt kế hoạch.

## Nhật ký triển khai

- 2026-12-15 · PLAN_READY → IN_PROGRESS theo yêu cầu triển khai. Đã bổ sung cấu hình Gemini backend-only; SDK Gemini; job nền pilot 30 giây/full video; cache kết quả và log token; giới hạn mặc định 3 yêu cầu/24 giờ/tài khoản và 30 yêu cầu/24 giờ/project; endpoint đọc/gửi/duyệt kết quả; lưu cấu hình luật và điểm đầu ở backend; dùng người thắng được người dùng xác nhận trong bộ tính side-out/rally hiện có. UI yêu cầu đồng ý gửi video, mở pilot trước full, hiển thị token và cho xác nhận/sửa đội thắng.
- Quyết định triển khai: [DEC-0008](../tracking/DECISIONS.md#dec-0008).
- 2026-12-15 · Sửa BUG-0097: SDK được kiểm tra trong interpreter backend trước khi ghi usage/tạo job; `dev.ps1` kiểm tra import từ `backend/.venv`; UI chỉ cách khởi động đúng khi gặp job lỗi cũ `sdk_missing`. Cú pháp Python, import SDK và frontend build PASS. Chưa gọi provider; giữ nguyên job lỗi và usage log hiện có.
- 2026-12-15 · Sửa BUG-0098: full video trước đó dừng sau 298,4 giây với `provider_error`, không có token đầu ra. Chưa thể truy hồi exception gốc. Thêm timeout SDK 15 phút và timeout xử lý file 15 phút; phân loại `.code`/timeout/auth/quota/HTTP lỗi; log chỉ loại exception + status đã lọc; cập nhật tiến độ theo các giai đoạn xử lý. Kiểm tra Python, phân loại lỗi giả lập và build frontend PASS. Không gửi lại video.
- 2026-12-16 · Rút gọn vùng điểm số theo yêu cầu: Studio chỉ render bảng số pha thắng Đội A/Đội B và tỷ lệ; gỡ bộ tính điểm thủ công và khối Gemini khỏi màn hình này. Phân biệt số pha thắng có bằng chứng với tỉ số trận đấu được giữ trong nhãn phía trên.
- Đoạn video ngoài máy chỉ được gửi sau thao tác rõ ràng trong UI. Chưa gọi Gemini từ phiên làm việc này, chưa gửi `videopick8.mp4` ra Google và chưa kiểm chứng chất lượng dự đoán vì cần người vận hành cấu hình `GEMINI_API_KEY`/bật `GEMINI_VIDEO_ENABLED` và đồng ý gửi clip.
- Phần chưa triển khai từ kế hoạch: mở rộng/fix thuật toán biên rally và terminal evidence của CV; audit nhãn độc lập đủ 24 pha + 8 coverage gap; regression trên video đổi sân/giao lỗi/che bóng. Match export đã nhận score/settings từ summary, nhưng chưa được chạy kiểm chứng. Không tuyên bố đã giải quyết triệt để lỗi phân đoạn hay độ chính xác winner.
- Trạng thái: BLOCKED cho xác minh end-to-end, chờ cấu hình khóa Gemini trên backend và review pilot trước khi gửi full video. Xóa video sẽ xóa cache/kết quả/review/settings của video; log usage được giữ để không thể né giới hạn bằng cách xóa video.

## Tự review và bằng chứng

- Diff đã được rà thủ công theo auth middleware video-owner, key chỉ nằm trong backend config, GET không gọi model, giới hạn 24 giờ, xóa Google Files API object trong `finally`, xóa dữ liệu theo video và kết quả AI mặc định chỉ là candidate.
- Chưa chạy test/build; chưa có live provider key để kiểm tra upload, usage token, retry/cancel, export và kết quả video có nhãn.
- Không đạt tiêu chí “triệt để” cho boundary/terminal/coverage, export và độ chính xác. Giữ task BLOCKED cho tới khi live pilot và regression được thực hiện.

## Kết thúc

- BLOCKED · 2026-12-15. Code tích hợp Gemini và lưu scoring settings/outcome reviews đã được thêm; thiếu API key/live pilot và còn phần CV boundary/terminal + export/regression của phạm vi X.75.

### 2026-12-21 · Tỷ số từ đầu clip
- BUG-0104. Đối chiếu kết quả đã duyệt theo ID pha hiện hành trong backend/app/rallyanalysis/match_summary.py. Tính theo luật đã lưu đến trước pha chưa rõ hoặc vùng có thể bỏ sót, giữ riêng thống kê pha thắng.
- Giao diện tách tại ../doadoantotngh2/src/studio/VideoAnalysisWorkspace.jsx. Hiện mốc tạm tính, lý do dừng và điểm từng đội. Kiểm tra bằng test tính điểm, build và summary clip 23 pha. Không gọi dịch vụ ngoài.

### Kết quả triển khai và tự rà 21/12
- Đã sửa BUG-0104. Backend dùng xác nhận theo ID pha hiện hành, tách tổng số pha có kết quả khỏi mốc tính điểm liên tục. Dừng ở vùng chơi chưa có kết quả, bỏ qua vùng nghỉ đã duyệt. Thư viện chỉ hiển thị điểm khi đủ chuỗi. Không đổi cài đặt của các clip khác.
- Kiểm tra bằng pytest app/rallyanalysis/tests/test_pickleball_scoring.py (4 passed), npm.cmd run build (77 modules), git diff --check cho mã đã sửa. Backend 8420 trả 200, Vite 5174 phục vụ mã mới. Chưa kiểm tra trực quan trong trình duyệt.
- Summary 23 pha có 5 pha xác định, A 3 và B 2. Từ 0–0, A giao lượt hai, sau pha 1 tạm tính A dẫn 1–0 theo xác nhận đã lưu. Cần rà chuyển lượt trước pha 2 vì đội gần sân giao tiếp. Còn 18 kết quả và đoạn ngoài pha cần đối chiếu để chốt toàn clip. X.75 tiếp tục mở.

### 2026-12-21 · Kế hoạch tính tỷ số tự động

- [X.78 · Kế hoạch tích hợp sáu module](X.78.md) mô tả dữ liệu đầu vào, thứ tự triển khai, xử lý mâu thuẫn và tiêu chí đo trên nhiều clip. Ưu tiên nhận diện giao bóng và đối chiếu lượt kế tiếp trên dữ liệu Pass 1/2.
- Phạm vi lượt này chỉ gồm tài liệu. Kiểm tra liên kết, đường dẫn mã hiện có và định dạng. X.75 vẫn đang triển khai.
