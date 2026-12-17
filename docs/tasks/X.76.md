# X.76 — Rà cú đánh trên toàn timeline cho mọi video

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
