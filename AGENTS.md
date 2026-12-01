# Quy trình làm việc trong PickleIQ

PickleIQ là repo chính cho ứng dụng phân tích video pickleball. Backend Python 3.12/FastAPI và SQLite quản lý luồng tải video, Pass 1, Pass 2, sự kiện cú đánh và báo cáo. Frontend React/Vite phục vụ người dùng tại `/` và có giao diện gắn nhãn nội bộ tại `/testing`. Các đường dẫn bên dưới tính từ Git root của PickleIQ. [README](README.md) · [Ngữ cảnh codebase](docs/CONTEXT.md) · [Đặc tả Pass 1/2](docs/PASS1_PASS2_SPEC.md)

| Hồ sơ | Mục đích |
| --- | --- |
| [Trạng thái task](docs/tracking/TASK_STATUS.md) | Trạng thái thực hiện, ngày cập nhật, bằng chứng hoặc vướng mắc. |
| [Mẫu hồ sơ task](docs/tasks/_TEMPLATE.md) | Phân tích, kế hoạch, nhật ký triển khai và tự review. Lưu hồ sơ tại `docs/tasks/<TASK-ID>.md`. |
| [Sổ bug](docs/tracking/BUGS.md) | Ca tái hiện, kế hoạch sửa và bằng chứng xác minh từng bug. |
| [Changelog](docs/tracking/CHANGELOG.md) | Một mục cho mỗi task hoàn thành, kèm các bug đã sửa. |
| [Quyết định kỹ thuật](docs/tracking/DECISIONS.md) | Lý do thay đổi thiết kế, hợp đồng, dữ liệu hoặc chọn nguồn bên ngoài. |
| [Hướng dẫn frontend](docs/FRONTEND_GUIDELINES.md) | Quy định cho giao diện người dùng và cách bảo vệ luồng gắn nhãn nội bộ. |

## 1. Vòng đời của task

```text
TODO → ANALYZING → PLAN_READY → IN_PROGRESS → IN_REVIEW → DONE
                                      ↑          │
                                      └── sửa bug ┘
```

Mỗi task có một ID. Giữ ID trong danh sách tích hợp nếu đã có. Với việc ngoài danh sách, dùng `X.<NN>` theo số tiếp theo còn trống trong bảng trạng thái. Nếu thiếu điều kiện để tiếp tục, chuyển sang `BLOCKED` và ghi nguyên nhân, việc còn thiếu và cách gỡ. Ghi `CANCELLED` cùng lý do khi người dùng quyết định hủy task.

1. **`ANALYZING`**. Tạo hồ sơ từ mẫu và cập nhật bảng trạng thái. Với task tích hợp, đọc mục của task, kế hoạch và tài liệu công nghệ trong workspace khi có. Mở mã, test và hợp đồng liên quan. Ghi mục tiêu, phạm vi, đầu vào và đầu ra, tình trạng phụ thuộc và rủi ro. Xác định phần nào của PickleIQ sẽ thay đổi nếu kế hoạch dùng cây thư mục `pickleball-unified/`.
2. **`PLAN_READY`**. Lưu kế hoạch trước khi code. Ghi các bước theo thứ tự, file dự kiến, thay đổi API hoặc dữ liệu nếu có, tiêu chí nghiệm thu và cách kiểm tra từng tiêu chí. Với thay đổi tác động dữ liệu đã lưu hoặc có thể gián đoạn dịch vụ, ghi cách migration và khôi phục phù hợp.
3. **`IN_PROGRESS`**. Trước khi sửa mã, đọc lại hồ sơ và đối chiếu với code hiện tại. Ghi ngày đọc lại và điều chỉnh nếu có. Thực hiện theo thứ tự đã ghi. Khi cần đổi hướng, cập nhật kế hoạch và lý do trước khi tiếp tục. Ghi những thay đổi có ý nghĩa vào nhật ký triển khai.
4. **`IN_REVIEW`**. Đọc toàn bộ diff thuộc task, gồm file mới. Đối chiếu từng tiêu chí nghiệm thu. Kiểm tra đường chạy thực tế, dữ liệu cũ và các trường hợp lỗi liên quan. Ghi lệnh đã chạy, kết quả và bằng chứng trong hồ sơ. Nếu phát hiện bug của task, ghi vào sổ bug và quay về `IN_PROGRESS` để sửa, rồi review lại.
5. **`DONE`**. Chỉ đóng task khi các tiêu chí đã đạt, các kiểm tra cần thiết đã chạy và không còn bug mở thuộc task. Lưu hồ sơ review và bằng chứng, thêm mục changelog, rồi cập nhật dòng trạng thái với ngày và liên kết. Nếu hành vi hoặc hợp đồng đổi, cập nhật tài liệu liên quan cùng thay đổi. Nếu còn trở ngại khiến không thể sửa hoặc xác minh, ghi `BLOCKED` và giữ bug mở.

Hồ sơ task lưu kế hoạch và bằng chứng. Bảng trạng thái là nơi tra cứu tiến độ. Dùng ngày ISO `YYYY-MM-DD` và giữ các mục lịch sử, kể cả bug đã đóng và quyết định đã được thay thế.

## 2. Ghi bug và sửa ngay

- Ghi vào [sổ bug](docs/tracking/BUGS.md) ngay khi phát hiện, trước khi sửa. Cấp ID `BUG-NNNN` theo số tiếp theo và liên kết hồ sơ task. Ghi mức độ ảnh hưởng, ngày, file hoặc luồng lỗi, cách tái hiện, kết quả thực tế, kết quả mong đợi và kế hoạch sửa.
- Dùng trạng thái `OPEN → IN_PROGRESS → VERIFIED → CLOSED`. Với bug thuộc phạm vi task, sửa ngay trong task đó, kể cả lỗi nhỏ. Ghi nguyên nhân và bản sửa. Chạy lại ca tái hiện và kiểm tra hồi quy liên quan. Chỉ chuyển sang `VERIFIED` khi có bằng chứng, rồi đóng bug sau khi review bản sửa.
- Nếu phát hiện lỗi có sẵn ở luồng ngoài phạm vi đang làm, ghi bug và liên kết task xử lý. Nếu lỗi đó khiến tiêu chí nghiệm thu của task hiện tại không đạt, xử lý trước khi đóng task hoặc ghi `BLOCKED` nếu chưa thể tiếp tục.
- Dẫn mã bug đã sửa trong hồ sơ và changelog của task. Khi ghi bằng chứng, dùng dữ liệu kiểm thử phù hợp và bỏ thông tin cá nhân, bí mật hoặc dữ liệu người dùng.

## 3. Các điểm cần giữ khi sửa PickleIQ

- Pass 1 tạo ranh giới rally ứng viên. Với luồng chọn rally, dùng các khoảng người dùng duyệt hoặc vẽ theo hợp đồng hiện có. Pass 2 phân tích pose và bóng trong các khoảng được giao. Kiểm tra các nguồn label và overlay khi sửa luồng này, kể cả sự khác nhau giữa luồng tự động và luồng chọn rally.
- Khi sửa xử lý video, kiểm tra đơn vị frame và giây, mốc thời gian, quy ước tọa độ hiệu chỉnh sân và danh tính người chơi trong trận đơn hoặc đôi. Với phép đo thiếu hoặc nội suy, giữ nguồn và trạng thái của dữ liệu để báo cáo phân biệt quan sát với ước lượng.
- Giữ hợp đồng video, job, overlay, contact và báo cáo nhất quán giữa backend và frontend. Khi sửa lưu trữ hoặc job, kiểm tra khả năng đọc kết quả cũ, thử lại yêu cầu và tiếp tục sau gián đoạn nếu luồng hỗ trợ. Lấy endpoint và trường dữ liệu từ router và API adapter hiện tại.
- Khi sửa giao diện người dùng, áp dụng hướng dẫn frontend và kiểm tra ảnh hưởng tới cả `/` và `/testing` nếu sửa hạ tầng dùng chung. Khi sửa lời khuyên, dùng kết quả đo từ pipeline và kiểm tra luồng xem video, số liệu khi dịch vụ tạo lời khuyên thiếu cấu hình. [Hướng dẫn frontend](docs/FRONTEND_GUIDELINES.md)
- Dùng cấu hình và hồ sơ phần cứng đang có. Tránh đưa `.env`, dữ liệu người dùng, clip cục bộ, file xuất và trọng số tải về vào Git. Dùng [cấu hình mẫu](.env.example) cho tên biến, [hồ sơ phần cứng](docs/HW_PROFILES.md) cho thiết bị và [hướng dẫn Graphify](CLAUDE.md) khi công cụ và đồ thị có sẵn.

## 4. Kiểm tra trước khi đóng task

Chọn lệnh theo phần sửa và chạy từ Git root của PickleIQ. Với tài liệu, kiểm tra diff, liên kết và các lệnh được dẫn. Với thay đổi API/CV, chọn test trong `backend/app/` theo module, thêm ca hồi quy khi test có sẵn chưa bắt được lỗi, và đo lại trên clip tham chiếu phù hợp nếu đổi hành vi phân tích. Dùng GPU khi tiêu chí yêu cầu xác minh trên thiết bị đó.

| Khi nào | Lệnh hoặc kiểm tra |
| --- | --- |
| Backend cần kiểm tra tên chưa định nghĩa | `.\backend\.venv\Scripts\python.exe -m pyflakes backend/app` |
| Backend cần chạy test theo module | Từ `backend/`, chạy `.\.venv\Scripts\python.exe -m pytest app/rallyanalysis/tests/test_contact_detect.py` khi môi trường có pytest. Thay đường dẫn test theo module cần kiểm tra. |
| Thay đổi adapter luồng phân tích | `node frontend/verify-pickleiq-integration.mjs` |
| Thay đổi vẽ overlay | `node frontend/verify-overlay-draw.mjs` |
| Thay đổi frontend | `npm run build`. Với thay đổi giao diện, mở luồng liên quan và kiểm tra tương tác, trạng thái lỗi và bố cục. |
| Cần chạy local để xác minh luồng | Dùng `npm run dev:backend` và `npm run dev:frontend` nếu cần chạy riêng từng server. `npm run dev` dùng `dev.ps1` để giải phóng cổng 8420 và 5173 trước khi chạy. Kiểm tra các tiến trình đang giữ cổng trước khi dùng script đó. |

Ghi lệnh và kết quả thực tế. Khi thiếu GPU, model, video hoặc dịch vụ cần cho nghiệm thu, ghi phần đã xác minh và điều kiện còn thiếu để hoàn tất phần kiểm tra đó.

## 5. Tham khảo repo khác trước khi code

Trong workspace đầy đủ, có thể đọc chọn lọc bốn repo song song với PickleIQ để lập kế hoạch.

| Repo tham chiếu | Phần có thể đối chiếu |
| --- | --- |
| `ai-enhanced-pickleball-learning-platform` | Nghiệp vụ LMS, frontend, lịch học, quiz và hợp đồng ứng dụng. |
| `pickleball_coach` | Webcam, xử lý từng frame và phản hồi tư thế. |
| `pickle-pal` | Mô hình và dữ liệu nhận diện cú thuận tay hoặc trái tay. |
| `pickleball-ai-coach` | Phân tích chiến thuật, highlight và bình luận. |

- Đọc mã và tài liệu liên quan trong giai đoạn phân tích. Ghi repo, file, phiên bản nếu xác định được, phần dự kiến áp dụng và cách kiểm chứng trong hồ sơ task. Triển khai vào PickleIQ.
- Trước khi đưa mã, model hoặc dữ liệu tham chiếu vào PickleIQ, kiểm tra nguồn, giấy phép và quyền sử dụng theo mục đích. Ghi thông tin đó và giữ thông báo bản quyền cần thiết. Khi chưa rõ quyền sử dụng, chỉ tham khảo cách tiếp cận cho đến khi làm rõ. Kiểm chứng chất lượng bằng dữ liệu phù hợp với PickleIQ trước khi dùng số đo để nghiệm thu.

## 6. Changelog, quyết định và Git

- Ghi changelog theo thứ tự mới nhất trước. Mỗi mục có ngày, ID task, thay đổi kiểm chứng được, lệnh và kết quả kiểm tra, mã bug đã sửa nếu có, và liên kết hồ sơ.
- Ghi một mục `DEC-NNNN` khi chốt thay đổi quan trọng về thiết kế, API, dữ liệu hoặc việc đưa thành phần từ repo khác vào PickleIQ. Ghi lý do, ảnh hưởng và liên kết task.
- Chạy Git trong PickleIQ, bảo toàn thay đổi có sẵn trong working tree. Kiểm tra danh sách file trước khi stage. Chỉ commit hoặc push khi người dùng yêu cầu.
