# X.78 — Tích hợp tính tỷ số tự động từ video

**`BLOCKED` · 2026-12-21 · Kế thừa bộ tính điểm của [X.75](X.75.md)**

Người dùng tải video lên và xem điểm của hai đội mà không phải chọn đội thắng từng pha. Khi dữ liệu chưa đủ, bảng điểm cho biết hệ thống tính được đến pha nào và vì sao phải dừng.

**Ưu tiên đầu tiên** là nhận diện người giao bóng và đối chiếu hai lượt giao liên tiếp. Thử trên dữ liệu đã lưu trước khi chạy lại các bước xử lý video tốn thời gian. Triển khai ở backend, dùng TrackNet V2, YOLO Pose, OpenCV và NumPy hiện có. Luồng chính chạy cục bộ, không yêu cầu Gemini hay gửi video ra ngoài.

## 1. Điểm xuất phát

| Dữ liệu trên clip tham chiếu | Ý nghĩa |
| --- | --- |
| 23 pha được giữ lại | Danh sách phát có thể thiếu lượt giao lỗi hoặc pha ngắn. |
| 5 pha có kết quả đã lưu | Đội A có 3 pha, đội B có 2 pha. Còn 18 pha chưa rõ đội thắng. |
| P3 thuộc đội A giao đầu, người xem xác nhận | Chỉ áp dụng cho clip này. Đội A ban đầu ở sân xa, đội B ở sân gần. |
| 1–0 sau pha 1 theo dữ liệu đã lưu | Cần kiểm tra vì đầu pha 2 quan sát thấy đội B giao. Chưa thể chốt tỷ số. |
| Một cú lỗi quanh 01:44 ngoài đoạn phát | Kiểm tra đây là cú kết thúc pha đã có hay một lượt giao riêng để tránh tính hai lần. |

Backend hiện có [bằng chứng từng pha](../../backend/app/rallyanalysis/metric_evidence.py), [tổng hợp kết quả](../../backend/app/rallyanalysis/match_summary.py) và [bộ tính điểm](../../backend/app/rallyanalysis/pickleball_scoring.py). Bộ tính điểm dừng khi chuỗi kết quả bị gián đoạn. Phần cần bổ sung là tìm lại các lượt bị thiếu và kiểm chứng đội thắng bằng dữ liệu ở cả hai phía của khoảng gián đoạn.

## 2. Phạm vi và quy ước tính điểm

- Ưu tiên đánh đôi theo luật chỉ đội giao bóng mới ghi điểm (side-out). Giữ riêng chế độ đánh đơn và tính điểm mỗi pha (rally scoring). Không áp dụng suy luận đổi lượt của đánh đôi cho hai chế độ này.
- Tính từ đầu clip theo yêu cầu. Nếu clip bắt đầu giữa ván, ghi rõ mốc 0–0 là quy ước tính trong clip. Khi chưa biết người giao đang ở lượt một hay hai, giữ cả hai khả năng. Chỉ mặc định lượt hai khi xác định được đầu ván hoặc có cấu hình đã xác nhận.
- Gắn điểm với danh tính đội A/B xuyên suốt video. Khi đổi sân, cập nhật phía sân của từng đội. Khi hai VĐV cùng đội đổi ô giao, giữ nguyên danh tính từng người.
- Tách ba thông tin gồm đội thắng pha, đội được cộng điểm và đội giao tiếp. Tham chiếu [USA Pickleball 2026, mục 5 về vị trí và thứ tự giao bóng](https://usapickleball.org/docs/rules/USAP-Official-Rulebook.pdf?court=2026#page=17).

## 3. Luồng tích hợp đề xuất

```text
Video gốc
  → Pass 1 quét toàn bộ thời lượng và lưu các vùng hoạt động
  → Pass 2 theo dõi bóng, tư thế, danh tính VĐV và hình học sân
  → Pass 3 tổng hợp điểm ở backend
      1. Lập danh sách lượt thi đấu theo thời gian gốc
      2. Nhận diện giao bóng và sự kiện kết thúc từng lượt
      3. Đối chiếu giao bóng giữa các lượt liên tiếp
      4. Tổng hợp bằng chứng và đánh dấu mâu thuẫn
      5. Áp dụng luật, kiểm tra lại chuỗi điểm
  → API tổng hợp trận → Bảng điểm
```

Pass 3 là bước đề xuất. Với clip cũ, đọc lại dữ liệu đã lưu và chỉ trích thêm khung hình tại các khoảng thiếu bằng chứng. Với clip mới, tự chạy sau Pass 2. Giữ nguyên danh sách đoạn phát khi bổ sung lượt tính điểm ngắn.

### Sáu module trong `backend/app/rallyanalysis/`

| Module dự kiến | Dữ liệu và cách xử lý | Đầu ra cần kiểm tra |
| --- | --- | --- |
| `serve_detector.py` | Đối chiếu chân với đường cuối sân, chuyển động cổ tay, vị trí bóng trước và sau tiếp xúc, hướng bóng và đội hình nhận giao. Loại động tác chuẩn bị, nhặt hoặc chuyền bóng. | Khung hình giao, VĐV, đội, ô trái/phải theo hướng nhìn của người giao, bằng chứng và mức tin cậy. |
| `serve_transition.py` | So sánh người giao, đội và ô ở hai lượt liền nhau. Kiểm tra tính liên tục của video và danh tính trước khi suy luận. | Các kết quả pha trước phù hợp với lượt giao tiếp theo, kèm lý do loại trừ. |
| `rally_end_detector.py` | Đọc thêm 2–4 giây sau mốc cắt, mở rộng nếu bóng còn trong cuộc. Tìm cú cuối, bóng không qua lưới, nảy hai lần, ra ngoài ngay lần nảy đầu hoặc giao lỗi. | Sự kiện kết thúc, đội liên quan, khung hình và nguồn quan sát. Bóng sát vạch, bị che hoặc lỗi vùng cấm vô-lê thiếu bằng chứng được giữ ở trạng thái chưa rõ. |
| `scoring_timeline.py` | Rà từ đầu đến cuối video, kể cả ngoài danh sách phát. Tách pha gộp, nối đoạn bị cắt, loại khởi động, nghỉ, chuyền bóng và đổi sân. Giữ lượt giao lỗi. | Chuỗi lượt có mốc khung hình gốc, liên kết pha phát nếu có, khoảng chưa rõ và chuyển sân. Mỗi lượt chỉ xuất hiện một lần. |
| `outcome_resolver.py` | Đối chiếu sự kiện cuối pha, lượt giao kế tiếp và xác nhận đã lưu. Phân biệt bằng chứng quan sát với suy luận. | Đội thắng hoặc chưa rõ, nguồn, lý do mâu thuẫn và khoảng cần phân tích bổ sung. |
| `pickleball_scoring.py` (nâng cấp) | Cập nhật điểm A/B, đội giao, người giao, lượt giao và ô giao theo luật đã chọn. Giữ các khả năng còn hợp lệ khi thiếu dữ liệu. | Điểm sau mỗi lượt, mốc tính chắc chắn gần nhất, trạng thái và lý do dừng. |

## 4. Kiểm tra quyền giao bóng

Các ví dụ dưới đây giả định đánh đôi side-out, hai lượt thực sự liên tiếp, không có đánh lại, gián đoạn hình ảnh hay nhầm danh tính.

| Quan sát | Kết quả phù hợp | Thay đổi điểm |
| --- | --- | --- |
| P3 giao bên phải rồi P3 giao bên trái | A thắng khi đang giao | A cộng 1 |
| P3 giao lượt một rồi P4 cùng đội giao lượt hai | B thắng pha, A giữ quyền giao | Giữ nguyên |
| P4 giao lượt hai rồi P2 đội B giao | B thắng pha và nhận quyền giao | Giữ nguyên |
| P2 giao bên phải rồi P2 giao bên trái | B thắng khi đang giao | B cộng 1 |

**Ca cần giải quyết đầu tiên** là khoảng từ pha 1 sang pha 2. Xem lại cú cuối của pha 1, toàn bộ khoảng nghỉ và cú giao tiếp theo. Kiểm tra lần lượt khả năng nhận nhầm người giao, bỏ sót một lượt hoặc gán sai kết quả pha 1. Nếu các nguồn vẫn mâu thuẫn, giữ nguyên xác nhận gốc để truy vết và dừng công bố điểm tại mốc trước mâu thuẫn.

Khi một pha chưa rõ, thử cả hai đội thắng trên từng trạng thái hợp lệ. Loại các trạng thái trái với quan sát độc lập ở những lượt sau và gộp trạng thái trùng nhau. Nếu nhiều tỷ số vẫn khả thi, chỉ hiện điểm đến mốc đã xác định. Khi video bị cắt và chưa biết số lượt bị mất, đánh dấu đứt chuỗi. Với pha cuối clip, dùng bằng chứng kết thúc hoặc bảng điểm đọc được vì không còn lượt giao tiếp theo.

## 5. API, lưu trữ và giao diện

- Tiếp tục dùng `GET /api/rally-analysis/{video_id}/match-summary` trong [router hiện tại](../../backend/app/api/rally_analysis.py). Giữ `team_a.score` và `team_b.score` cho số pha thắng. Dùng `pickleball_score.team_a` và `pickleball_score.team_b` cho điểm theo luật.
- Giữ `status`, `through_rally`, `stop_reason` và `coverage_complete`. Đề xuất bổ sung mốc khung hình đã tính, số lượt tính điểm, lý do mâu thuẫn và phiên bản thuật toán. Một lượt ngoài đoạn phát có thể không có số pha tương ứng.
- Lưu bằng chứng theo video, phiên bản dữ liệu đầu vào và mốc khung hình. Chạy lại cùng dữ liệu không tạo thêm lượt. Khi danh sách pha thay đổi, kiểm tra lại liên kết với xác nhận cũ. Không ghi đè xác nhận thủ công bằng kết quả suy luận.
- Ưu tiên bổ sung trường tùy chọn. Nếu cần bảng mới, tạo riêng, giữ dữ liệu cũ và cho phép quay về bộ tính hiện tại bằng cách tắt Pass 3. Kiểm tra đọc clip cũ, chạy lại sau gián đoạn và thay đổi cấu hình luật.
- Frontend tách riêng tại `../doadoantotngh2/src/` tính từ Git root PickleIQ. Sau khi backend đạt yêu cầu, cập nhật `pickleiq/processingAdapter.js`, `studio/VideoAnalysisWorkspace.jsx` và `studio/VideoCard.jsx`. Hiện tỷ số cuối clip, tỷ số tạm tính kèm mốc, hoặc dấu gạch khi chưa tính được. Giữ số 0 khi có bằng chứng. Không yêu cầu người xem nhập từng pha.

## 6. Thứ tự triển khai và nghiệm thu

| Bước | Hạng mục | Bằng chứng cần có trước khi chuyển bước |
| --- | --- | --- |
| 1 | Nhận diện giao bóng | Bảng thời gian, đội, người và ô giao cho từng lượt. Kiểm tra riêng P3 đầu clip và lúc đổi sân. |
| 2 | Suy luận từ lượt kế tiếp | Báo cáo thử nghiệm từng cặp lượt, nêu số pha khôi phục được trong 18 pha chưa rõ. Chưa đưa suy luận vào điểm công bố. |
| 3 | Phân tích cuối pha | Đối chiếu bóng ra ngoài, không qua lưới, nảy hai lần, mất dấu và pha cuối. |
| 4 | Rà toàn bộ video | Kiểm tra đoạn 01:44, pha chuẩn bị từng bị nhận nhầm và các khoảng giữa pha. Xác nhận không đếm trùng. |
| 5 | Hợp nhất bằng chứng | Liệt kê các trường hợp đồng thuận, mâu thuẫn, thiếu bằng chứng và kết quả sau khi rà lại. |
| 6 | Tính điểm theo luật | So từng lượt với bảng điểm đối chứng. Kiểm tra đổi giao, đổi sân, đầu clip giữa ván, đánh lại, chuỗi bị đứt. |
| 7 | Kiểm thử nhiều video | Đánh giá riêng trên video chưa dùng để điều chỉnh thuật toán, có góc quay, ánh sáng và đội hình khác nhau. |
| 8 | Giao diện | Kiểm tra ba trạng thái điểm, clip cũ, thư viện và màn hình phân tích. |

### Mục tiêu đo lường đề xuất

Đây là ngưỡng thử nghiệm, chưa phải kết quả đã đạt. Lập bộ đối chứng bằng cách xem toàn bộ video gốc, ghi từng lượt giao, người giao, kết quả và điểm sau lượt. Không lấy danh sách pha do chính thuật toán cắt làm mẫu số.

| Chỉ số | Cách đo | Mục tiêu |
| --- | --- | --- |
| Nhận diện người giao | Số lượt đúng người giao chia tổng lượt giao trong bộ đối chứng | ≥ 95% |
| Độ phủ kết quả pha | Số pha có kết luận khớp mốc thời gian chia tổng pha thi đấu thực tế | ≥ 95% |
| Độ chính xác đội thắng | Số kết luận đúng chia tổng kết luận đã công bố, kể cả kết luận trên pha nhận nhầm | ≥ 98% |
| Tỷ số cuối clip | Báo riêng tỷ lệ clip có kết quả và tỷ lệ đúng cả hai đội trong nhóm đã công bố | Đối chiếu từng clip và truy ngược lượt sai đầu tiên |

Chạy lại [kiểm thử luật tính điểm](../../backend/app/rallyanalysis/tests/test_pickleball_scoring.py) và bổ sung ca hồi quy cho từng lỗi đã tìm thấy. Báo cáo thêm thời gian xử lý bổ sung, số khung hình phải đọc lại và số lần phải chạy lại Pass 2. Chỉ coi tỷ số toàn trận là xác định khi có đủ mốc đầu và cuối trận cùng chuỗi điểm hợp lệ.

## Nhật ký triển khai
- 2026-12-21 · Đọc lại kế hoạch và mã. Tích hợp tại bước tổng hợp sau Pass 2 để video cũ dùng được ngay. Dùng các khung đo sẵn, quét vùng bổ sung và lưu bằng chứng trong kết quả tổng hợp theo phiên bản. Chặn điểm ở đoạn thiếu dữ liệu hoặc mâu thuẫn. Kiểm tra trên nhiều clip local và kiểm thử hồi quy trước khi cập nhật giao diện.
- 2026-12-21 · Tích hợp sáu module tại bước tạo match-summary, dùng dữ liệu đo Pass 2 và pass2_coverage, đối chiếu vùng Pass 1. Bổ sung serve, outcome_sources, score_after và score_conflict trong rally_metrics. Phiên bản serve_sequence_v1 trả thêm through_frame, through_turn, barriers, outside_turns, inferred. Không migration. Dữ liệu được tính lại theo yêu cầu. Giữ đường cũ cho đánh đơn, rally scoring và trường hợp thiếu hiệu chuẩn.
- Giao diện có phần thu gọn cho từng pha và nút xem thời điểm bị vướng. Thẻ thư viện ẩn tỷ số suy luận. Không thay đổi số cú đánh hay cắt lại đoạn phát.

### Tự rà và kết quả kiểm tra 2026-12-21

- Đã chạy trên 7 clip có độ dài khác nhau. Số pha có kết quả lần lượt 11/23, 3/8, 0/14, 0/15, 4/24, 8/25, 5/31. Một clip chạy đường cũ. Sáu clip ngoài clip chính đều chưa đủ bằng chứng giao đầu. Không clip nào cho tỷ số cuối có thể kiểm chứng.
- Clip chính nhận diện người giao 17/23 pha. Đội A thắng các pha 2, 4, 14, 21. Đội B thắng các pha 5, 8, 9, 10, 11, 15, 22 theo giả thuyết hiện tại. Có 5 kết quả từ sự kiện cuối và 6 kết quả từ đổi lượt. Giữ lại cả hai nguồn trái ngược ở pha 1. Dấu hiệu giao ngoài pha ở khung 3105 được ghép với vùng quanh 01:44, chưa có bằng chứng đủ rõ để cộng điểm.
- Đã sửa BUG-0105. Chạy pytest cho test_pass3.py, test_pickleball_scoring.py, test_match_summary.py, test_metric_evidence.py. Đạt 34/35, gồm 9/9 ca Pass 3. Lỗi có sẵn BUG-0103 về quãng đường còn mở. Frontend npm.cmd run build đạt 77 module. Đã gọi hàm route match-summary và kiểm tra JSON, backend trả 200 cho OpenAPI và Vite cung cấp mã mới. Chưa kiểm tra tương tác bằng trình duyệt.
- BLOCKED ở bước nghiệm thu. Cần bộ nhãn đối chứng độc lập cho từng lượt và tỷ số thật. Các vùng thiếu theo dõi còn chặn chuỗi, chưa tự chạy lại mô hình ở vùng mất dữ liệu, chưa tách hết pha bị gộp và chưa phân xử được lỗi sát vạch hoặc lỗi vô-lê trong bếp. Chưa đạt độ phủ mục tiêu. Không công bố tỷ số cuối khi còn mâu thuẫn.

### Đối chiếu ngày 2026-12-22

Người xem xác nhận P3 giao rồi đánh vào lưới ở pha 1. Đã cập nhật đúng một kết quả đã duyệt của clip tham chiếu sang đội B, khớp với P2 giao ở pha 2. Giữ luật side-out và mốc 0–0–2. Hàm tổng hợp trả 0–0 sau hai pha, dừng tại pha 3 (00:45.40), có kết quả cho 12/23 pha gồm A 4 và B 8. Kết quả pha 2 còn là suy luận. Chưa đủ đối chứng cho toàn clip.

### Đối chiếu pha 3 ngày 2026-12-22

Người xem xác nhận P1 giao, P4 đánh ra ngoài. Đã lưu đội B thắng pha 3 trong bảng đánh giá hiện có. Nguồn là xác nhận trực tiếp của người xem, dù bộ tổng hợp hiện gắn nhãn chung human_reviewed_gemini_candidate cho bảng này. Backend nhận diện P1 giao ở khung 1357. Kết quả tạm tính A 0–1 B sau pha 5, dừng ở khung 3105 (01:43.50). Có kết quả 13/23 pha, A 4 và B 9.
