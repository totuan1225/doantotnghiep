# Độ tin cậy thống kê trận đấu

2026-12-10 · [X.72](tasks/X.72.md) · [DEC-0033](tracking/DECISIONS.md#dec-0033).

`get_match_summary` là đường public dùng `metric_evidence`, không gọi bảng ước tính legacy `compute_match_summary`. Xử lý video xong chỉ là trạng thái job; không chứng minh tất cả chỉ số đã đủ quan sát. Không dùng LLM để tạo số liệu thiếu.

## Hợp đồng public

- `metric_quality.version=1`, status hiện tại `needs_review`; `shots`, `outcomes`, `distance`, `calibration`, `skill` có status/reason riêng. `null` là chưa xác định, không phải0.
- `total_rallies` là số đoạn đang giữ theo cùng playback/readiness; `processed_rallies` là số đoạn đủcoverage để đọc dữ liệu phân tích. Không bỏ đoạn chưa có overlay khỏi tổng phát hiện. `rally_metrics` giữ cả đoạn thiếu với outcome/shotunknown.
- `duration_seconds` là thời lượng video; `active_duration_seconds` là tổng thời gian đoạn được giữ, không chứng minh mọi frame đều bóng sống. `longest_segment_seconds` là đoạn phát dài nhất; khác số cú đánh.
- Canonical ball bounds dùng `player_heatmap.intervals_for` với cùng active-play/version2/review helpers, đọc toàn context đã xử lý cho source reviews. Không tự tính lại dead frame từ vị trí cuối. Bounds/API/refine không được sửa bởi summary.
- Winner chỉ nhận khi có terminal `image_net_fault_v1` của refiner version2, impact/floor nằm trong cùng khoảng, có centre ảnh quan sát ở cả hai mốc. Roster ban đầu và side votes mỗi pha ánh xạ qua đổi sân; thiếu/hoà side evidence giữunknown. `outcome_evidence` ghi rally/frame/source/winner; `determined_rallies` có thể nhỏ hơn tổng. `team_a.score`/`team_b.score` là **số pha thắng có bằng chứng**, không phải official match score. Tỷ lệ chỉ có nghĩa trong tập đã xác định.
- Phiên bản này chưa có detector đếm đủ cú chạm vợt đã được kiểm chứng. `total_shots`, `avg_shots_per_rally`, `longest_rally_shots` trảnull thay vì lấy crossing hoặc pose wrist peaks làm số thật. `_count_rally_shots` chỉ còn estimate diagnostic, lọc predicted/interp; public không dùng nó. Chưa có ground truth thì không tạo giá trị verified để lấp chỗ trống.
- Calibration kiểm paint cho2baseline,2kitchen,2sideline trên3ảnh nguồn ở đầu/giữa/cuối; cần≥2ảnh đọc được và median support mỗi line≥.60 trong dung sai4px tại1920. Không đủ paint/ngoài ảnh/ma trận lỗi giữunknown; khôngqua gate phải kiểm lại, không suy tất cả trường hợp là calibration sai. Không tự sửa calibration đã lưu.
- Quãng đường chỉ được ước tính khi calibration qua gate, pose có observation_source full_frame/far_roi/player_roi, không ambiguous, cxyfinite, coverage mỗi người≥.85 trong mọi đoạn. Tách chuỗi tại gap>.25s, dùng stride.2s/jitter.08m/cap7.5m/s. Thiếu đoạn thì tổng người đó unknown, không nối thiếu hoặc trình bày partial sum thành tổng. Người đi xa nhất tự chọn, không phải player đang được chọn xem. Paint alignment không phải chứng nhận sai số mét.
- ForwardPressure/Finishing/gauge /100 chưa có thang kỹ năng được validation: publicnull, UI bỏ gauge. Không lấy trung bình hai proxy làm điểm kỹ năng.

## UI và export

Adapter chỉ tin qualityversion1; dữ liệu cũ không có quality không được mặc định verified. Tổng cú/di chuyển unknown hiển thị— cùng nguyên nhân; sốpha nhận diện và thời lượng vẫn hiện. Badge library `ĐÃ XỬ LÝ` nói về pipeline; thẻ kết quả `CHƯA ĐỦ DỮ LIỆU` nói về mức thống kê. UI tỷ lệ ghi rõ số pha xác định, không trình bày như tỷ số trận hoàn chỉnh.

`export-match` version2.1 giữnull/zero, metricQuality/outcomeEvidence/processedRallies; danh sách phần tử cùng canonicalselectedranges. Wrist peaks xuất thành `contactCandidates` với verificationStatusunverified/evidenceSourcewrist_speed_peak; `shots=[]`, `shotCount=null` cho tới khi có nguồn xác nhận đầy đủ. Không điền55/50%,0m hoặc confidence.8 khi thiếu. Existing raw result export/sync vẫn giữ observations để phân tích lại, không biến candidate thành ground truth.

## Giới hạn nghiệm thu

videopick8:24đoạn,2pha có image terminal (2276/13400),22unknown, mỗi đội1pha trong tập xác định; chưa có tỷ số trận thật. Calibration cũ khôngqua paintgate; suggest_corners trả[] nên không áp quad suy đoán, không thay190m bằng số khác chưa kiểm. Số cú tổng và quãng đường thực chưa được đếm/đo đối chứng. X.72 hoàn tất guard công bố/consistency; không đồng nghĩa đã hoàn tất đo chính xác mọi chỉ số. BUG-0089 còn mở cho hiệu chỉnh sân.

Kiểm thử: predicted/missing/ambiguous không tạo kết quả, side-switch, canonicalcontext9clip, null/zero export, old API không hồi sinh số, calibration syntheticaligned/shifted, posecoverage. Có206pytest liên quan,6Node/build và10nhómChrome; sourcefingerprint9clip/refineSHA giữ nguyên. Không dựa vào kiểm thử số học để tuyên bố độ chính xác CV trên mọi video.
