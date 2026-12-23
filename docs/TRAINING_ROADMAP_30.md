# Lộ trình huấn luyện PickleIQ với hơn 30 video

**Mục tiêu bản đầu** là đưa một video mới từ camera cố định vào hệ thống, hiệu chỉnh sân và khai báo trạng thái đầu trận nếu cần, sau đó xem được các pha, đường bóng, người đánh, thời điểm chạm vợt và kết quả có thể đối chiếu. Giữ trạng thái chưa rõ khi thiếu bằng chứng. Tính điểm và nhận xét là hai bước sau cùng.

Lộ trình này dành cho hơn 30 video gốc chưa gắn nhãn, chủ yếu quay liên tục từ camera cố định thấy toàn sân. Các con số bên dưới dùng để dự trù công việc. Sau khi chọn video, làm theo [hướng dẫn Linux NVIDIA](TRAINING_LINUX.md) để cài môi trường, gắn nhãn, train và đánh giá. Xem [kế hoạch kỹ thuật](TRAINING_PLAN.md) để chọn mô hình cho các bước tiếp theo.

## 1. Hai ngày đầu

1. Giữ nguyên video gốc, ghi mã trận, mã tệp, thời lượng, FPS, độ phân giải, sân, góc máy, trận đơn/đôi, video liền mạch hay cắt ghép, quyền sử dụng và tình trạng nhãn. Tìm bản sao trùng, đoạn cắt lại và nhiều góc của cùng trận. Không cần tải tất cả lên dịch vụ bên ngoài.
2. Chọn 3 ảnh ở đầu, giữa và cuối mỗi video. Kiểm tra các đường biên và lưới còn trùng sau hiệu chỉnh. Chỉ dùng lại hiệu chỉnh khi vị trí, zoom và độ phân giải phù hợp. Nếu camera bị xê dịch, tách đoạn ổn định. Ghi đội A/B, người P1–P4, điểm đầu, đội giao, lượt giao và thể thức. Nếu video bắt đầu giữa trận và không rõ điểm, đánh dấu chưa rõ. Giữ nguyên đội và ID khi người chơi đổi sân.
3. Chia theo **trận gốc**, giữ cùng tập cho mọi clip của trận đó. Cân đối sân, góc quay và thể thức. Để riêng một buổi quay mới nếu muốn kiểm tra khả năng áp dụng cho buổi khác. Nếu toàn bộ video từ một sân, nêu rõ giới hạn này.
4. Khóa danh sách trước khi điều chỉnh thuật toán. Với **30 trận độc lập**, ví dụ 20 train, 5 validation, 5 test. Nếu có thêm trận, dùng để bổ sung tình huống thiếu hoặc làm đợt kiểm chứng độc lập. Nếu nhiều tệp cùng trận, chia lại theo số trận thật, không ép đủ 30. Mọi trận đã dùng để chỉnh tham số hay chọn model đều thuộc tập phát triển.

## 2. Đợt thử trên 5 trận

Chọn **3 trận train và 2 trận validation** trong các nhóm trên. Giữ nguyên 5 trận test. Dùng các đoạn liên tục có khoảng nghỉ và pha ngắn để có thể đếm cả pha bị bỏ sót và pha nhận nhầm.

**Buổi đầu tiên** chỉ cần làm một video train. Trong `/testing`, dùng tài khoản quản trị, hiệu chỉnh sân và chạy phân tích trước khi sửa. Lưu kết quả gốc. Duyệt 10 pha liên tiếp, điền kết quả vào bảng, rồi đánh dấu 200–300 tâm bóng trong các đoạn đại diện. Khi đánh dấu bóng, chọn tâm rồi dùng `N` cho vị trí, `H` cho chạm vợt, `B` cho nảy bóng. Dùng phím mũi tên để di chuyển từng frame. Nếu không thấy rõ, giữ trạng thái thiếu thay vì đoán. Tạo dữ liệu train từ nhãn đã được người xem duyệt.

| Việc cần hoàn thành | Khối lượng dự trù | Cách dùng |
| --- | --- | --- |
| Đánh dấu khoảng chơi | Khoảng 10 pha liên tiếp mỗi trận, tổng khoảng 50 pha | Ghi mốc chạm giao và bóng chết, giữ khoảng nghỉ, pha giao lỗi và tình huống nhặt bóng. |
| Đánh dấu bóng | 200–300 frame nhìn rõ bóng mỗi trận, tổng 1.000–1.500 điểm | Chọn một số chuỗi ngắn liên tiếp ở cả hai nửa sân. Thêm đoạn giao, nảy, tốc độ cao, chạm lưới và mất dấu. |
| Xác nhận sự kiện | Duyệt mọi chạm vợt trong các đoạn đã chọn, kể cả cú bị bỏ sót | Ghi frame, P1–P4 theo người thực, đội, trạng thái thấy rõ, loại cú nếu chắc chắn và kết quả từng pha. |
| Kiểm tra chất lượng | Duyệt lại khoảng 10% số pha | Hai người đối chiếu hoặc tự duyệt lượt hai. Đo bất đồng về mốc chạm và ID trước khi nhân rộng. |

**Ước lượng công gắn nhãn.** Bấm giờ cho 100 điểm bóng và 10 pha được duyệt đầy đủ. Nếu mất 15 phút cho 100 điểm, 6.000 điểm sẽ cần khoảng 15 giờ riêng phần bóng. Cộng riêng thời gian xem video, duyệt pha, kiểm tra chéo và sửa lỗi. Thay ví dụ bằng tốc độ của nhóm.

Trong bảng Excel, dùng trang Trận để đặt tập cho mỗi mã trận, Video để ghi từng tệp và lượng nhãn, Pha để lưu kết quả đối chứng, Đánh giá để so sánh các lần chạy. Nhãn theo frame vẫn nằm trong công cụ gắn nhãn của dự án. Bảng không đồng bộ tự động với SQLite.

## 3. Thứ tự triển khai

| Đợt | Việc thực hiện trong PickleIQ | Điều kiện để đi tiếp |
| --- | --- | --- |
| A · Đo bản gốc | Chạy Pass 1, Pass 2 với xử lý bóng bật. Lưu phiên bản tham số, dữ liệu và kết quả. So sánh bóng trước và sau lọc, xem nhầm người và gộp pha. | Có số đo ban đầu trên validation. Nếu mất bóng do bộ lọc dù model đã thấy đúng, xử lý bộ lọc trước. |
| B · Bóng | So sánh cách cổ điển, TrackNetV2 gốc và bản fine-tune. Xuất bằng `export_tracknet_dataset.py` với danh sách train và validation tường minh. `finetune_tracknet.py` cần checkpoint đầu vào. | Kiểm tra sai số tâm bóng, tỷ lệ mất dấu, báo nhầm và tốc độ trên cùng đoạn. Xem riêng sân xa và gần. Không chọn phiên bản chỉ vì loss thấp. |
| C · Người và pha | Giữ YOLO Pose và ByteTrack. Kiểm tra đổi ID khi che nhau, đổi sân. Dùng nhãn pha `human`, cửa sổ Pass 1 và overlay `pass2` để thử refine nếu cần. | Đo số lần đổi ID, F1 pha ở IoU 0,5, sai số đầu/cuối bằng giây và các pha bị bỏ qua ngoài cửa sổ Pass 1. |
| D · Model sự kiện | Tạo bộ xuất chuỗi pose, vận tốc cổ tay, chuyển động bóng, khoảng cách bóng tới người, độ tin cậy và cờ thiếu dữ liệu. Dùng các cú đã xác nhận và các lần vung vợt hụt làm ví dụ. Thử một bộ phân loại đơn giản trước, rồi GRU hoặc TCN nếu có đủ mẫu. | Ghép một-một sự kiện đúng người trong sai số đã chốt, ví dụ ±0,1 giây. Báo cáo precision, recall, F1 và sai số đếm cú mỗi pha. |
| E · Kỹ thuật và điểm | Tách thuận/trái tay khỏi loại kỹ thuật như giao, volley, dink. Chỉ train nhóm có nhãn đủ ở nhiều trận. Xác định đội thắng bằng bằng chứng và cho phép duyệt. Đưa chuỗi kết quả vào bộ luật tính điểm sẵn có. | Báo cáo macro-F1 và số mẫu từng lớp, tỷ lệ pha xác định được đội thắng, độ chính xác trong các pha đó, tỷ số và quyền giao sau mỗi pha. |
| F · Tích hợp | Khóa cấu hình, chạy nguyên video mới, giữ timeline, độ tin cậy và bằng chứng cho báo cáo. Chỉ đưa số liệu đã kiểm tra vào nhận xét. | Đánh giá một lần trên tập test, báo cáo từng trận, thời gian xử lý và lỗi điển hình. Đo riêng kết quả tự động trước khi người dùng sửa. |

## 4. Khi nào mở rộng lên toàn bộ video?

Sau đợt thử, chọn thêm từng nhóm khoảng 5 trận train theo lỗi gặp trên validation. Ví dụ, nếu chủ yếu mất dấu ở sân xa, thêm chuỗi sân xa từ nhiều trận. Xem lại đường cong chất lượng sau mỗi đợt. Với 20 trận train và 300 điểm bóng mỗi trận, ngân sách minh họa là **6.000 điểm train**. Dự trù nhãn validation và test riêng. Nếu kết quả đứng yên, kiểm tra độ nhất quán của nhãn, độ phân giải và bước lọc trước khi gắn thêm hàng nghìn điểm.

Để chấm khả năng phân tích **toàn trận**, cần duyệt toàn bộ khoảng chơi, cú đánh và kết quả từng pha trên các trận được chọn để chấm tiêu chí đó. Có thể lấy mẫu đoạn để đo riêng độ chính xác đường bóng. Chỉ báo cáo thống kê theo đoạn nếu chưa duyệt toàn trận.

### Các điểm dễ làm sai kết quả

- [Pass 2](../backend/app/cv/pass2.py) ưu tiên điểm sửa tay và track ngoài. Chạy dự đoán trên bản sạch, dùng nhãn tách riêng để chấm. Khi lưu nhãn pha, tránh để cơ chế tự điều chỉnh chung học từ tập test.
- Nếu mới duyệt 10 pha trong video dài, chỉ dùng phần đã duyệt để học trạng thái chơi/nghỉ. Có thể xuất đoạn liên tục đã duyệt thành clip riêng, giữ mã trận gốc và ghi độ lệch frame. [train_gate.py](../backend/scripts/train_gate.py) coi frame ngoài các khoảng có nhãn là nghỉ, kể cả pha chưa được duyệt.
- [Refine](../backend/app/refine/train.py) chia theo ID clip. Dùng `holdout_clips` để loại tập test. Nếu một trận có nhiều clip, cần gom clip hoặc hỗ trợ chia theo mã trận trước khi dùng kết quả validation. Khi so sánh phiên bản, dùng đúng cùng danh sách trận, vì chia ngẫu nhiên nội bộ có thể khác danh sách đã khóa.
- [API duyệt cú đánh](../backend/app/api/rally_analysis.py) hỗ trợ xác nhận, loại và thêm sự kiện. Cần bổ sung nhãn người đánh hoặc kỹ thuật còn thiếu cho bộ train mới. BounceGRU hiện chưa điều khiển Pass 2.
- [Bộ luật tính điểm](../backend/app/rallyanalysis/pickleball_scoring.py) cần biết trạng thái đầu, thứ tự pha và quyền giao. Lưu cả kết quả chưa xác định. Không quy số pha thắng thành tỉ số trận.

## 5. Sản phẩm cần bàn giao

Một lần tải video cho ra báo cáo, mốc phát lại, danh sách pha, người đánh, các quan sát có độ tin cậy và tỉ số trong phạm vi xác minh được. Kèm danh sách chia tập, quy ước nhãn, trọng số và cấu hình có phiên bản, bảng so sánh với kết quả cũ, giới hạn theo góc quay và các ca thất bại.

Nếu đề tài cần **một model do nhóm tự train**, ưu tiên model sự kiện ở đợt D để học thời điểm chạm vợt và ai đánh từ chuỗi bóng và pose. Đầu vào của model này là đặc trưng đã trích xuất. Phương án một mạng duy nhất nhận video thô cần thêm nhãn đồng bộ và hạ tầng train đa nhiệm, xem mục 6 của [hướng dẫn kỹ thuật](TRAINING_PLAN.md).
