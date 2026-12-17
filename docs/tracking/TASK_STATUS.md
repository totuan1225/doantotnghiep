
# Trạng thái task

Đây là nơi cập nhật trạng thái thực hiện. Danh sách task tích hợp trong workspace giữ phạm vi và tiêu chí nghiệm thu. Một task chưa có dòng theo dõi được xem là `TODO`.

Đọc [kế hoạch triển khai đầy đủ 5 repo và hiện trạng đối chiếu ngày 2026-11-30](../KE_HOACH_TICH_HOP_DAY_DU_5_REPO.md) để phân biệt cải tiến lõi `X.*` với các task WBS tích hợp. Số task DONE trong bảng này không phải phần trăm hoàn thành tích hợp 5 repo.

| Mã | Task | Trạng thái | Ngày cập nhật | Bằng chứng hoặc vướng mắc |
| --- | --- | --- | --- | --- |
| X.77 | Tách frontend thành Git repository riêng | `DONE` | 2026-12-17 | [Hồ sơ X.77](../tasks/X.77.md) · Submodule trỏ tới `474b3ff` trên `doadoantotngh2/main` |
| X.76 | Rà cú đánh trên toàn timeline cho mọi video | `IN_PROGRESS` | 2026-12-16 | [Hồ sơ X.76](../tasks/X.76.md) · Pass2 scan gaps, lưu 8 review nhãn cho videopick8; cú thứ 109 đã cộng vào estimate (24 pha); còn làm UI review flow cho clip kh?c |
| X.73 | Khôi phục thống kê đo từ ảnh sau guard làm trống bảng | `IN_PROGRESS` | 2026-12-10 | [Hồ sơ X.73](../tasks/X.73.md) · Localpaintfitđãquaholdout; measurement/contactsourceaudit, khôngkhôiphụcsốcũbằngfallback |
| X.72 | Sửa công bố thống kê thiếu bằng chứng sau phân tích | `DONE` (guard) | 2026-12-10 | [Hồ sơ X.72](../tasks/X.72.md) · BUG-0091–0095CLOSED;206tests/6fixtures/build/10Chrome/HTTPPASS;9sourcegiữnguyên;clipstatsvẫnneeds_review,chưaxácnhậntổngcú/quãngđườngthực |
| X.71 | Audit độ tin cậy các chỉ số kết quả trận videopick8 | `DONE` (audit) | 2026-12-10 | [Hồ sơ X.71](../tasks/X.71.md) · Screenshot khớp data/công thức;131/190/12–12 là ước tính,56làproxy;BUG-0091–0093OPEN;DB/refine không đổi |
| X.70 | Sửa false rally, dead tail và gộp pha bằng logic dùng chung | `DONE` | 2026-12-10 | [Hồ sơ X.70](../tasks/X.70.md) · BUG-0085–0088 CLOSED;199tests/6Node/29Chrome PASS; clip24pha đã publish,8clip khác/raw/pose/ID giữ nguyên |
| X.69 | Sửa mất đường bóng và cutoff theo audit24pha | `DONE` | 2026-12-09 | [Hồ sơ X.69](../tasks/X.69.md) · Publish175điểm; replay24pha;182tests/6fixtures/38nhóm browserPASS;7clip khác giữ nguyên;BUG-0081–0084CLOSED |
| X.68 | Rà soát mất đường bóng của 24 pha, chưa sửa | `DONE` (audit) | 2026-12-09 | [Hồ sơ X.68](../tasks/X.68.md) · Replay7093frame/24pha;144ảnh+chuỗichi tiết;8fingerprints/232hash giữ nguyên;BUG-0081/0082OPEN theo yêu cầu chưa sửa |
| X.67 | Bỏ nút Phân tích mới và chọn video trùng trên topbar | `DONE` | 2026-12-09 | [Hồ sơ X.67](../tasks/X.67.md) · Bỏ 2 nút trùng trong StudioApp topbar, giữ subheader VideoAnalysisWorkspace; 6 Node fixtures/build/HTTP :5173 PASS |
| X.66 | Sửa đầu trả bóng và cuối cắt sớm của pha 20 | `DONE` | 2026-12-09 | [Hồ sơ X.66](../tasks/X.66.md) · Publish11050–11177/44frameGPU;24pha/23siblings giữ nguyên;92pytest/5fixtures/15nhómChromePASS;BUG-0077–0080 CLOSED |
| X.65 | Loại đoạn nghỉ bị nhận thành pha 8 | `DONE` | 2026-12-09 | [Hồ sơ X.65](../tasks/X.65.md) · BUG-0076 CLOSED;publish24pha/352contacts/8tips;54pytest/5fixtures/8nhómChrome PASS;raw/IDs và7clip khác giữ nguyên |
| X.64 | Giữ đuôi bóng cuối pha6 đến1:55,8 | `DONE` | 2026-12-08 | [Hồ sơ X.64](../tasks/X.64.md) · Publish end3474;25pha/365contacts giữ nguyên;68pytest/5fixtures/drawaudit/11nhómChrome PASS;BUG-0074/0075 CLOSED |
| X.63 | Chỉ kiểm tra pha6 bị kết thúc sớm | `DONE` (audit) | 2026-12-08 | [Hồ sơ X.63](../tasks/X.63.md) · Xácnhậnhụtđuôibóng~0,87s;BUG-0074OPENcho lượt sửa riêng;8fingerprints/code/refine/sourcebấtbiến |
| X.62 | Loại đoạn chuyền bóng bị nhận thành pha16 | `DONE` | 2026-12-08 | [Hồ sơ X.62](../tasks/X.62.md) · BUG-0073CLOSED;publish25pha,loại8434–8623;54pytest/5fixtures/8nhómChromePASS;raw/IDsv15/7clip khác giữ nguyên |
| X.61 | Sửa mất đường bóng và vệt sau điểm | `DONE` | 2026-12-08 | [Hồ sơ X.61](../tasks/X.61.md) · BUG-0071/0072CLOSEDchoPha7;publish3834–4158,head70→148;91pytest/build/6fixtures/Chrome8frame4rates/fullscreenPASS;gapdetectorrộngtheoX.39 |
| X.60 | Cắt đuôi pha13 sau khi bóng chết | `DONE` | 2026-12-08 | [Hồ sơ X.60](../tasks/X.60.md) · BUG-0070 CLOSED; publishend6584/3:39,467;87pytest/6fixtures/9nhómChrome PASS;25range/IDsv15/7clip khác giữ nguyên |
| X.59 | Gom chọn pha và nhận xét theo P1–P4, bỏ scrubber riêng | `DONE` | 2026-12-08 | [Hồ sơ X.59](../tasks/X.59.md) · BUG-0069 CLOSED; build/6fixtures/16nhómChrome/initialTip PASS;26pha/8tips,fullscreen/testing và8clip giữ nguyên |
| X.58 | Tách pha24 vàsửa đườngbóngđầu pha | `DONE` | 2026-12-07 | [Hồ sơ X.58](../tasks/X.58.md) · BUG-0067/0068 CLOSED;26pha/publish,73pytest/5fixtures/6renderercases/14nhómChrome PASS;giữoverlay/IDv15/9clipkhác |
| X.57 | Giữ từng cá nhân P3/P4 qua đổi sân | `DONE` | 2026-12-07 | [Hồ sơ X.57](../tasks/X.57.md) · BUG-0065/0066 CLOSED;v15publish/live90body:86đúng/4unknown/0đảo,76+115tests/6frameChrome PASS;25ranges/9clipgiữnguyên |
| X.56 | Giữ danh tính P1/P2 khi đổi sân ởvideopick7 | `DONE` | 2026-12-07 | [Hồ sơ X.56](../tasks/X.56.md) · BUG-0063/0064 CLOSED;v14publish/review12.282frame,25ranges/9clipgiữnguyên;46+108+27pytest/5fixtures/4frameChrome PASS |
| X.55 | Rút gọn nhãn dưới chân thành P1–P4 | `DONE` | 2026-12-07 | [Hồ sơ X.55](../tasks/X.55.md) · Fixture/build/Chrome frame2144 PASS,font/vòng giữ nguyên |
| X.54 | Thu nhỏ chữ Player dưới chân | `DONE` | 2026-12-07 | [Hồ sơ X.54](../tasks/X.54.md) · Giảm tiếp:font/padding còn72% bản gốc;fixture/build/Chrome frame2144 PASS |
| X.53 | Tách hai lượt giao đang gộp ởPHA3 videopick7 | `DONE` | 2026-12-07 | [Hồ sơ X.53](../tasks/X.53.md) · BUG-0062 CLOSED;published25pha,57pytest/5fixtures/9nhómChrome PASS;giữPHA2 và23range khác |
| X.52 | Vòng tròn dưới chân và nhãn Player 1–4 | `DONE` | 2026-12-07 | [Hồ sơ X.52](../tasks/X.52.md) · 4fixtures/build/11nhómChrome PASS; consumer foot-ring, default nội bộ giữ nguyên |
| X.51 | Sửa đầu pha nhận nhầm trả bóng/chờ giao | `DONE` | 2026-12-07 | [Hồ sơ X.51](../tasks/X.51.md) · BUG-0061 CLOSED cho pha2:đầu35s/publish+derived đồng bộ;103pytest/5fixtures/11nhóm browser PASS;23pha khác chưa audit |
| X.01 | Thiết lập quy trình agent cho PickleIQ | `DONE` | 2026-11-19 | [Hồ sơ X.01](../tasks/X.01.md) · [Changelog](CHANGELOG.md#x01) |
| X.02 | Đồng bộ test tua video với hợp đồng của adapter | `DONE` | 2026-11-19 | [Hồ sơ X.02](../tasks/X.02.md) · [Changelog](CHANGELOG.md#x02) · [BUG-0001](BUGS.md#bug-0001) |
| X.03 | Khôi phục bảng tip_feedback và xử lý lỗi tạo báo cáo coaching | `DONE` | 2026-11-19 | [Hồ sơ X.03](../tasks/X.03.md) · [Changelog](CHANGELOG.md#x03) · [BUG-0002](BUGS.md#bug-0002) |
| X.04 | Lọc người ngoài sân và bổ sung gợi ý coaching dự phòng | `DONE` | 2026-11-19 | [Hồ sơ X.04](../tasks/X.04.md) · [Changelog](CHANGELOG.md#x04) |
| X.05 | Tự động nhận diện thể thức trận đấu (đơn 2 người vs đôi 4 người) | `DONE` | 2026-11-20 | [Hồ sơ X.05](../tasks/X.05.md) · [Changelog](CHANGELOG.md#x05) |
| X.06 | Cơ chế Fallback cho Pass 2 khi Serve-Gate từ chối toàn bộ ứng viên | `DONE` | 2026-11-20 | [Hồ sơ X.06](../tasks/X.06.md) · [Changelog](CHANGELOG.md#x06) · [BUG-0003](BUGS.md#bug-0003) |
| X.07 | Bảo toàn khung cử động và overlay khi phóng to video toàn màn hình | `DONE` | 2026-11-20 | [Hồ sơ X.07](../tasks/X.07.md) · [Changelog](CHANGELOG.md#x07) · [BUG-0004](BUGS.md#bug-0004) |
| X.08 | Tích hợp mô hình AI TrackNetV2 và vẽ đường quỹ đạo bay của bóng | `DONE` | 2026-11-20 | [Hồ sơ X.08](../tasks/X.08.md) · [Changelog](CHANGELOG.md#x08) · [BUG-0005](BUGS.md#bug-0005) |
| X.09 | Chỉ phân tích và hiển thị tracking trong pha bóng đang diễn ra | `DONE` | 2026-11-25 | [Hồ sơ X.09](../tasks/X.09.md) · [Changelog](CHANGELOG.md#x09) · [BUG-0006](BUGS.md#bug-0006) |
| X.10 | Loại bỏ trùng mốc nhận xét và hiển thị rõ các đoạn được chọn phân tích | `DONE` | 2026-11-25 | [Hồ sơ X.10](../tasks/X.10.md) · [Changelog](CHANGELOG.md#x10) · [BUG-0007](BUGS.md#bug-0007) |
| X.11 | Ngừng vẽ đường bóng và gọt đuôi pha ngay khi pha bóng bị hỏng | `DONE` | 2026-11-25 | [Hồ sơ X.11](../tasks/X.11.md) · [Changelog](CHANGELOG.md#x11) · [BUG-0008](BUGS.md#bug-0008) |
| X.12 | Lọc đường bóng vẽ lung tung và sửa kẹt tua/phát tại một số pha bóng | `DONE` | 2026-11-25 | [Hồ sơ X.12](../tasks/X.12.md) · [Changelog](CHANGELOG.md#x12) · [BUG-0009](BUGS.md#bug-0009) · [BUG-0010](BUGS.md#bug-0010) |
| X.13 | Thiết kế bảng kết quả trận đấu và bỏ phân tích player ở cột trái | `DONE` | 2026-11-25 | [Hồ sơ X.13](../tasks/X.13.md) · [Changelog](CHANGELOG.md#x13) · [DEC-0003](DECISIONS.md#dec-0003) |
| X.14 | Thiết lập Stitch MCP và chuyển giao diện chính sang PickleIQ Studio | `DONE` | 2026-11-25 | [Hồ sơ X.14](../tasks/X.14.md) · [Changelog](CHANGELOG.md#x14) · [DEC-0004](DECISIONS.md#dec-0004) |
| X.15 | Tích hợp AI chuẩn OpenAI và Trang Cài đặt Cấu hình (URL, API Key, Model) | `DONE` | 2026-11-26 | [Hồ sơ X.15](../tasks/X.15.md) · [Changelog](CHANGELOG.md#x15) · [DEC-0005](DECISIONS.md#dec-0005) · [BUG-0011](BUGS.md#bug-0011) |
| X.16 | Làm rõ badge đánh số player (`P1–P4`) trên lớp overlay video | `DONE` | 2026-11-26 | [Hồ sơ X.16](../tasks/X.16.md) · [Changelog](CHANGELOG.md#x16) |
| X.17 | Hiển thị danh sách đầy đủ các pha & thanh timeline trực quan ở Bước 3 Duyệt pha | `DONE` | 2026-11-26 | [Hồ sơ X.17](../tasks/X.17.md) · [Changelog](CHANGELOG.md#x17) |
| X.18 | Bỏ bước duyệt pha thủ công, tự động chạy Pass 2 cho mọi pha Pass 1 tìm thấy | `DONE` | 2026-11-26 | [Hồ sơ X.18](../tasks/X.18.md) · [Changelog](CHANGELOG.md#x18) |
| X.19 | Khắc phục bỏ sót Player 4 trong nhận xét coaching do `category_cap` tuần tự | `DONE` | 2026-11-26 | [Hồ sơ X.19](../tasks/X.19.md) · [Changelog](CHANGELOG.md#x19) · [BUG-0012](BUGS.md#bug-0012) |
| X.20 | Chuyển trang Tổng quan thành Trang Cá Nhân và dồn phân tích vào Video AI | `DONE` | 2026-11-26 | [Hồ sơ X.20](../tasks/X.20.md) · [Changelog](CHANGELOG.md#x20) |
| X.21 | Sửa lỗi không phát được video nặng non-faststart (`original1.mp4`) và tối ưu streaming | `DONE` | 2026-11-26 | [Hồ sơ X.21](../tasks/X.21.md) · [Changelog](CHANGELOG.md#x21) · [BUG-0013](BUGS.md#bug-0013) |

| X.22 | Giữ cố định danh tính VĐV qua đổi sân (court end switch) — near↔far | `DONE` | 2026-11-26 | [Hồ sơ X.22](../tasks/X.22.md) · [Changelog](CHANGELOG.md#x22) · [BUG-0014](BUGS.md#bug-0014) |
| X.23 | Cố định danh tính vận động viên vật lý xuyên suốt video, không đổi P1–P4 khi đổi vị trí | `IN_REVIEW` | 2026-12-01 | [Hồ sơ X.23](../tasks/X.23.md) · Đã áp dụng v4 cho `vdpick6.mp4`: 14.384 frame, neo frame 134, rebuild contacts/coaching, API live đạt. 103 test liên quan + fixtures/build PASS. Còn audit người thật đầy đủ clip hồi quy và browser tương tác; BUG-0015 giữ mở, BUG-0027 là test coaching cũ |
| X.24 | Xuất dữ liệu kết quả trận đấu ra file JSON chuẩn giải đấu (Match Summary JSON Export) | `DONE` | 2026-11-27 | [Hồ sơ X.24](../tasks/X.24.md) · [tran_dau_mau_export.json](../../tran_dau_mau_export.json) |
| X.25 | Ngăn cắt sai pha bóng khi mất dấu bóng hoặc đang chờ giao | `IN_PROGRESS` | 2026-12-03 | [Hồ sơ X.25](../tasks/X.25.md) · BUG-0043 CLOSED: đuôi pha 5/10 đã sửa và publish, 90 tests/Chrome/live; giữ 25 pha và correction BUG-0041, 8 clip khác nguyên trạng; BUG-0017 lịch sử còn chờ nghiệm thu |
| X.26 | Đồng bộ tracking với frame video khi tua tới pha mới | `IN_PROGRESS` | 2026-11-27 | [Hồ sơ X.26](../tasks/X.26.md) · [BUG-0018](BUGS.md#bug-0018) |
| X.27 | Loại người ngoài sân khỏi tracking và ngăn gán trùng P1–P4 | `IN_PROGRESS` | 2026-11-27 | [Hồ sơ X.27](../tasks/X.27.md) · [BUG-0019](BUGS.md#bug-0019) |
| X.28 | Bảo đảm mốc nhận xét AI có đại diện cho mọi người chơi có ứng viên hợp lệ | `DONE` | 2026-11-27 | [Hồ sơ X.28](../tasks/X.28.md) · [Changelog](CHANGELOG.md#x28) · [BUG-0020](BUGS.md#bug-0020) |
| 0.3 | Đăng ký, đăng nhập và phân quyền người dùng | `IN_PROGRESS` | 2026-11-30 | [Hồ sơ 0.3](../tasks/0.3.md) · API đã kiểm tra; khôi phục 12 video từ owner legacy và cập nhật topbar; còn xác nhận stream trình duyệt/S3 |
| X.29 | Trang quản trị PickleIQ · Mốc A | `DONE` | 2026-11-30 | [Hồ sơ X.29](../tasks/X.29.md) · [Changelog](CHANGELOG.md#x29) · Đã sửa BUG-0023, build/Chrome xác nhận admin tự vào /admin sau login/khôi phục phiên |
| X.30 | Rà soát hiện trạng và lập lại kế hoạch tích hợp đầy đủ 5 repo | `PLAN_READY` | 2026-11-30 | [Hồ sơ X.30](../tasks/X.30.md) · [Kế hoạch chi tiết](../KE_HOACH_TICH_HOP_DAY_DU_5_REPO.md) · Đã đối chiếu 29 task WBS, code và DB chỉ đọc; chưa triển khai module |
| X.31 | Tạo Git history mới và đưa PickleIQ lên repo cá nhân | `DONE` | 2026-12-01 | [Hồ sơ X.31](../tasks/X.31.md) · GitHub đã nhận main tại totuan1225/doantotnghiep; Git cũ backup local; dữ liệu/model/secrets được ignore; build PASS |
| X.32 | Khôi phục người chơi bị bỏ sót và giảm gián đoạn nhãn P1–P4 | `DONE` | 2026-12-01 | [Hồ sơ X.32](../tasks/X.32.md) · BUG-0028 CLOSED; v8 đã áp dụng, browser 3455/3539 đủ P1–P4, bỏ badge P?; 115 tests + fixtures/build PASS; đủ 4 box 7.319→12.000 frame |
| X.33 | Tách ảnh hưởng reload backend khỏi frontend dev trên Windows | `TODO` | 2026-12-01 | [Hồ sơ X.33](../tasks/X.33.md) · BUG-0029; đã có cách chạy server riêng, chưa đổi dev.ps1 |
| X.34 | Sửa đường bóng bị đứt, làm rõ vệt bóng và tắt khi hết pha | `DONE` | 2026-12-01 | [Hồ sơ X.34](../tasks/X.34.md) · BUG-0030 CLOSED; hai chế độ, gap/fps/cache và nét mới; fixtures/build PASS; Chrome 28 ca + 3 tốc độ/fullscreen/testing, dữ liệu gốc giữ nguyên |
| X.35 | Giữ khung người suốt pha bóng kể cả khi VĐV ra biên sân | `DONE` | 2026-12-02 | [Hồ sơ X.35](../tasks/X.35.md) · BUG-0031 đã mở lại và sửa P4 frame 7370: MIL hiển thị riêng, publish 52 visual box, không tạo pose giả; 127 test + fixtures/build, Chrome exact frame/hai chế độ/fullscreen/reload đạt |
| X.36 | Cho phép upload Auto trong luồng xác nhận P1–P4 | `DONE` | 2026-12-02 | [Hồ sơ X.36](../tasks/X.36.md) · BUG-0032/0033 CLOSED; Auto upload pending + gợi ý format, giữ immutable; 53 test + fixtures/build, browser upload thật và phản hồi muộn đạt |
| X.37 | Bỏ bước khoanh người, tự nhận diện và vẽ P1–P4 | `DONE` | 2026-12-02 | [Hồ sơ X.37](../tasks/X.37.md) · Bốn bước, tự lưu neo và resume idempotent; 133 pytest, fixtures/build và GPU/browser đạt; BUG-0034/0035 CLOSED, 8/8 clip cũ nguyên trạng |
| X.38 | Loại người ngoài trận và ổn định khung P4 | `DONE` | 2026-12-02 | [Hồ sơ X.38](../tasks/X.38.md) · Published 90f394cd0ae06ebc, hai khoảng không còn gap P4; 151 tests/GPU/42 ca Chrome đạt, 8 clip khác nguyên trạng; BUG-0036–0039 CLOSED |
| X.39 | Thiết kế lại đường bóng, sửa quỹ đạo sai và đồng bộ hình ảnh | `IN_REVIEW` | 2026-12-03 | [Hồ sơ X.39](../tasks/X.39.md) · BUG-0046 VERIFIED/published: +199 điểm ảnh, V2 ROI sân xa và search độc lập, không đổi raw/P1–P4/25 pha; 116 pytest/node/build/Chrome staging/live đạt. Vệt liền vàng và dead cutoff giữ nguyên; benchmark GT độc lập toàn clip còn thiếu |
| X.40 | Thanh tua và bảng chọn pha mở/đóng trong fullscreen | `DONE` | 2026-12-03 | [Hồ sơ X.40](../tasks/X.40.md) · Controls/seek/panel dùng chung trong figure, auto-hide và scrub an toàn; 4 node fixtures/build và 21 nhóm Chrome đạt, 800/1440/touch/cancel/clip/default-preview đã kiểm tra; BUG-0047–0050 CLOSED |
| X.41 | Thu gọn danh sách pha ở màn hình thường | `DONE` | 2026-12-03 | [Hồ sơ X.41](../tasks/X.41.md) · Một hàng, mở/đóng lưới cuộn riêng; build/seek fixture và 10 nhóm Chrome đạt, 800/1440/fullscreen/đổi clip; BUG-0051 CLOSED |
| X.42 | Bố cục phân tích phủ rộng trang | `DONE` | 2026-12-03 | [Hồ sơ X.42](../tasks/X.42.md) · Root consumer fluid, lề20px/video linh hoạt/stats300–360px; build/4fixtures và Chrome5viewport/tương tác PASS; BUG-0052/0053 CLOSED |
| X.43 | Thay biểu đồ thời lượng bằng heatmap vị trí VĐV | `DONE` | 2026-12-04 | [Hồ sơ X.43](../tasks/X.43.md) · Heatmap dữ liệu thật/P1–P4/phạm vi/coverage;62pytest/5fixtures/build và23nhóm Chrome PASS, live200/source giữ nguyên; BUG-0054 CLOSED |
| X.44 | Màu heatmap theo ảnh mẫu | `DONE` | 2026-12-04 | [Hồ sơ X.44](../tasks/X.44.md) · Xanh–cyan–lục–vàng–đỏ/loang mềm, raw và thang chung giữ nguyên; fixture/build/diff và7nhóm Chrome PASS |
| X.45 | Gom KPI vào kết quả và thu nhỏ video | `DONE` | 2026-12-04 | [Hồ sơ X.45](../tasks/X.45.md) · KPI2×2 trong kết quả, video thường cap960px/fullscreen giữ nguyên; build/3fixtures và11nhóm Chrome PASS; BUG-0055 CLOSED |
| X.46 | Căn cùng trục các khối phân tích | `DONE` | 2026-12-04 | [Hồ sơ X.46](../tasks/X.46.md) ·3hàng cùng grid/gutter, feedback2×2/HUD không chồng; build/2fixtures và14nhóm Chrome PASS; BUG-0056/0057 CLOSED |
| X.47 | Đưa tổng kết AI lên dưới vùng đánh bóng | `DONE` | 2026-12-04 | [Hồ sơ X.47](../tasks/X.47.md) · Tổng kết trong card vùng, bỏ khoảng trống/khối riêng; build/fixture và8nhóm Chrome PASS; BUG-0058 CLOSED |
| X.48 | Bỏ khoảng trống dưới bộ chọn pha | `DONE` | 2026-12-04 | [Hồ sơ X.48](../tasks/X.48.md) · Hai stack chung, heatmap cách selector16px; build/2fixtures và9nhóm Chrome PASS; BUG-0059 CLOSED |
| X.49 | Cập nhật tài liệu luồng hoạt động | `DONE` | 2026-12-04 | [Hồ sơ X.49](../tasks/X.49.md) · Sửa file workspace docs/luồng, API/field và giới hạn;5JSON/24links/5anchors PASS, chỉ docs; BUG-0060 CLOSED |
| X.50 | Giải thích chức năng và đường đi dữ liệu | `DONE` | 2026-12-04 | [Hồ sơ X.50](../tasks/X.50.md) · Mục1.10: bảng12chức năng, sơ đồ nhánh và nguồn dữ liệu UI; JSON/link/anchor/diff PASS, phần API giữ nguyên |

| X.74 | Viết lại luồng hoạt động trong tài liệu workspace | `DONE` | 2026-12-14 | [Hồ sơ X.74](../tasks/X.74.md) · Sơ đồ text, bảng bốn bước, nhánh lỗi/xem lại và quality contract; 27 links/code fences PASS |
| X.75 | Tính tỉ số từ kết thúc rally và luật pickleball | `BLOCKED` | 2026-12-15 | [Hồ sơ X.75](../tasks/X.75.md) · Sửa BUG-0097/0098: SDK preflight, timeout/classification và tiến độ Gemini; chờ lượt provider xác nhận timeout mới. Còn boundary/terminal CV, audit nhãn, export và regression |
