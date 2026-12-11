# Heatmap vị trí VĐV

Heatmap dưới video thay biểu đồ thời lượng pha. Chọn một VĐV và Toàn trận/Pha đang xem; bộ lọc không tua video. Trận đơn chỉ có P1/P2. Khi ngoài pha, chế độ Pha đang xem yêu cầu chọn pha, không giữ số liệu pha trước.

Màu thể hiện thời gian hiện diện theo ô0,5×0,5m; không phải chất lượng kỹ thuật hay vị trí cú đánh. Sân xa luôn ở trên, sân gần ở dưới theo camera. Khoảng lùi ngoài sân2m giữ các vị trí cứu bóng đo được, không ép chúng vào vạch sân.

## Dữ liệu và giới hạn

- Nguồn là `players[].cxy` đo từ chân qua homography trong Pass2 lưu sẵn. Không dùng `visual_players`, `unidentified_players`, khung MIL/predict, ID mơ hồ hoặc tọa độ không hữu hạn. Dữ liệu cũ thiếu trường provenance vẫn dùng được nếu có player ID/cxy đo đã lưu.
- Mỗi frame/player hợp lệ đóng góp1/fps giây; không nội suy qua gap, không đếm trùng frame/pha. Leap giữa hai frame liên tiếp trên12m/s bị loại, confidence nếu có phải≥0,25. Điểm vượt buffer bị loại có reason, không clamp.
- Khoảng tính dùng cùng primitive trim/support/review như `/refined`, từ start đến ball_end được duyệt. Không dùng trajectory_end hoặc player_end. Đây là ước lượng khoảng phân tích, không bảo đảm mọi đoạn bóng chết đã được loại chính xác. Không có refine hợp lệ thì chỉ nhận label human/pass2, không hồi sinh cửa sổ Pass1 thô.
- Coverage = số frame có vị trí hợp lệ / số frame trong các khoảng chọn. Tỉ lệ vùng = thời gian vùng / thời gian có vị trí hợp lệ. Thiếu tracking không đồng nghĩa không đi tới vùng đó; coverage cao cũng không chứng minh calibration/identity chính xác.
- Kitchen/chuyển tiếp/cuối sân dùng `zone_for_court_y`, đối xứng quanh lưới; ngoài biên có mục riêng. Chuyển sân không tự lật heatmap theo team.
- Làm mượt3×3 và nội suy mật độ chỉ phục vụ hiển thị; số liệu/tooltip dùng histogram gốc. Tô màu sau nội suy để có vùng loang mềm với viền xanh lam/cyan, tăng qua xanh lá/vàng tới đỏ. Zero trong suốt. Thang màu chung giữa các VĐV trong cùng phạm vi. Chuột và phím mũi tên trên sân cho biết số giây thật của ô.

## API chỉ đọc

`GET /api/videos/{video_id}/player-heatmap`

Không query là toàn bộ khoảng phân tích. Query tùy chọn `start_frame` và `end_frame` phải có cả hai, số nguyên không âm, đầu≤cuối<frame_count. Khoảng query chỉ cắt giao với các pha được chấp nhận, không thêm frame nghỉ. Kích thước grid cố định, client không thể yêu cầu độ phân giải không giới hạn.

Ownership/JWT do middleware authz hiện có kiểm tra trước endpoint. Không đăng nhập trả401; video không thuộc quyền truy cập trả404; query sai trả422.

Các trường chính:

| Trường | Ý nghĩa |
| --- | --- |
| schemaVersion / sourceRevision | Phiên bản hợp đồng / SHA256 nội dung nguồn |
| status | ready, no_data hoặc processing |
| coordinateSystem / court | Gốc góc trái sân xa, mét; kích thước sân/lưới/kitchen |
| grid | minX/minY, số cột/hàng và binSizeMeters |
| intervals | Các frame interval bao gồm hai đầu, đã gộp giao nhau |
| expectedSeconds | Tổng thời gian các khoảng phân tích trong query |
| players[].bins | Các ô có dữ liệu `[column,row,seconds]`, không có pose/image |
| observedSeconds / coverage | Thời gian vị trí hợp lệ / tỉ lệ bao phủ của từng người |
| zoneSeconds / excludedCounts | Thời gian theo vùng / số mẫu loại theo lý do |

Snapshot SQLite chỉ SELECT, không migration, không phân tích lại model hoặc thay dữ liệu nguồn. Cache hữu hạn8 kết quả theo video/range/schema và hash overlay+labels+metadata+refine JSON; repair dữ liệu làm đổi revision. Không cache JSON pose nặng. Frontend hủy request/kiểm tra generation khi đổi clip/phạm vi, không fetch theo mỗi frame video.

## Kiểm chứng

Xem [X.43](tasks/X.43.md) và bằng chứng local ignored tại data/debug/x43/. Thử nghiệm tổng hợp và kiểm tra UI tách biệt với benchmark độc lập độ chính xác toàn bộ tracking.
