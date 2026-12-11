# X.53 — Tách hai lượt giao đang bị gộp trong PHA 3 videopick7

Trạng thái: `DONE`, 2026-12-07. Đã publish vàkiểm tra hai pha tách riêng trên browser.

## Phân tích

- Người dùng báo tile PHA3 dài28,4s,0:51–1:20 chứa hai pha; ảnh frame2004/66,8s đang là cú giao mới.
- SQLite/readiness xác nhận chỉ có một span1543–2394 (51,43–79,8s), ID89cff8642e79451598fa2822cdc90ba3_s1. Đây là một span từ backend, không phải hai span bị frontend gộp do overlap.
- Pass1 đã gom cửa sổ864–5070; refiner giữ record914–2906. active_play chia record thành các run theo điểm bóng world nằm trong sân; khoảng chứa PHA3 không bị tách vì gap điểm lớn nhất chỉ79frame/2,63s (1907→1986), nhỏ hơn DEAD_GAP_SPLIT_S=3,5. Trong lúc đã nghỉ/nhặt-trả bóng vẫn còn world/ball observations, nên chuỗi dữ liệu cầu nối qua khoảng nghỉ.
- Trong span không có terminal event đủ bằng chứng kết thúc theo policy hiện tại; các evt chủ yếu hit/bounce in. Trimmer giữ cùng run và không tạo ranh giới khi lượt giao mới xuất hiện ở giữa run. Threshold tránh cắt pha thật khi mất bóng nhưng chưa phân biệt được đoạn trả bóng giữa hai điểm.
- Contact sheet gốc50–80s: đang đánh52–58s, đã nghỉ/nhặt-trả60–64s, lượt giao tiếp theo khoảng66s, rồi đánh tiếp70–76s. Chưa chốt frame cuối/đầu mới ở mức từng frame.
- X.51 chỉ sửa đầuPHA2, đã bảo toàn23range khác; PHA3 vẫn là kết quả tự động cũ. X.52 chỉ đổi renderer vòng dưới chân. Không thay backend/data/model trong lượt điều tra này.
- Mã liên quan: backend/app/rallyanalysis/active_play.py,reviewed_spans.py,api/annotate.py,readiness.py vàfrontend/src/pickleiq/processingAdapter.js. Không dùng repo tham chiếu/mã/model/dữ liệu ngoài; không có ánh xạ pickleball-unified.

## Kế hoạch sửa dự kiến

1. Audit sát đoạn58–67s vàcuối76–80s để chốt frame cuối pha trước/đầu cú giao mới/cutoff thật. Snapshot trước khi sửa vàxác nhận không có job đang hoạt động.
2. Dùng analysis_review hiện có để tách source1543–2394 thành hai đoạn không chồng, loại đoạn nhặt/trả/chờ giữa hai điểm. Append edit vào metadata cửa sổ, giữ correction914→1050 củaX.51. Không hạ ngưỡng3,5s chung chỉ để khớp clip này hoặc coi mất bóng là kết thúc.
3. Dựng lại contacts/coaching local/summary/export trên staging, giữID sự kiện không đổi vàsiblings không liên quan. Kiểm tra API/readiness/heatmap/feedback cùng dùng khoảng mới; sốtile dự kiến24→25 nếu chỉ tách span này làm hai.
4. Kiểm tra reviewed split/stale/ID+adapter merge fixtures, API/readiness vàChrome chọn/phát qua hai pha,25tile/loại thời gian nghỉ;fingerprint/publish scoped córollback và9clip khác nguyên trạng. Người dùng đã yêu cầu triển khai ở lượt tiếp theo.

| Tiêu chí nghiệm thu bản sửa | Bằng chứng dự kiến |
| --- | --- |
| Hai lượt giao là hai pha vàbỏ khoảng nghỉ giữa | Source-frame audit +API/Chrome |
| CorrectionPHA2 vàrange khác giữ nguyên | Snapshot/range comparison |
| Contacts/feedback/heatmap không lấy khoảng nghỉ | Staging +tests/API |
| Không ảnh hưởng dữ liệu clip khác hoặc identity/overlay | Fingerprint vàpublish scoped |

- Không migration. Rollback metadata review vàderived data của đúng clip từ snapshot, không thay toàn DB.

## Nhật ký triển khai

- 2026-12-07: Đọc lại kế hoạch,AGENTS,reviewed_spans/tests,publication guard vàstaging X.51 trước triển khai. PLAN_READY → IN_PROGRESS theo yêu cầu mới. Audit ảnh sát58–67s và75–80s để khóa endpoints trước staging; giữ code renderer vòng tròn vàmọi thay đổi có sẵn.
- Audit thêm mỗi0,2–0,5s: hai bên đã dừng pha đầu vàquay nhặt bóng trước59,4s;đầu cú giao tiếp giữ thao tác chuẩn bị tại66s,người giao vung/thả66,5–67s. Sau76,1s cácVĐV thả thế/đi nhặt bóng. Chốt correction có nguồn:1543–1776 (ball/player1764) và1980–2295 (ball/player2283), giữ phần đệm cuối0,4s vàđầu giao mới. Loại1777–1979 và2296–2394. Đây là endpoints đã review bằng ảnh, không tuyên bố GT tiếp xúc bóng được gắn nhãn từng frame.
- Thêm test tích hợp review cùng cửa sổ: giữ sửaPHA2, splitPHA3, ID sibling/child vàexclusion đúng hai khoảng bị bỏ; dữ liệu cũ khác giữ nguyên. Sau đó staging/publish dùng nguyên helper đã có, không thêm heuristic tự động hoặc hardcode clip vào thuật toán.
- Staging đạt25pha:1543–1776 và1980–2295 thay source1543–2394;23span khác vàcorrectionPHA2 giữ nguyên. Heatmap chỉ lấy1543–1764 và1980–2283. Contacts421→397,loại15ứng viên nằm trong khoảng nghỉ/nhặt cuối;adaptive threshold trong hai pha mới làm thay đổi thêm các ứng viên,không gọi chúng là GT cú đánh.396contact_id được giữ,17trong đó chuyển đúng sangrally_id child mới. Contacts ngoài source cũ nguyên trạng.
- Snapshot/fingerprint của9clip khác,overlay/reference vàrefine file không đổi. Coaching local templates/summary/export đã dựng lại,không gọi CV hoặcLLM.57pytest review/readiness/heatmap/publication PASS và5nodefixtures PASS. Đọc test vàbản dữ liệu staging, chuyển IN_REVIEW trước publish vàbrowser.

- 2026-12-07: ANALYZING → PLAN_READY sau đối chiếu stored ranges, recordrefine,events/gap và16ảnh source50–80s. Không sửa runtime hoặc dữ liệu.

## Bug

- [BUG-0062](../tracking/BUGS.md#bug-0062--pha3-videopick7-gộp-hai-lượt-giao-thành-một-đoạn), CLOSED sau VERIFIED.

## Tự review và bằng chứng

- Kiểm tra chỉ đọc trảspan[(1543,2394,2379)]; gap lớn nhất79frame; codeDEAD_GAP_SPLIT_S=3,5. Ảnh gốc data/debug/x53/phase3-context.jpg,summary.json ignored.
- Lệnh Python đọc SQLite/overlay vàtrích frame bằngOpenCV. Không chạy lại CV/LLM/test/build vì chưa có bản sửa; không tuyên bố đã tách pha.
- Bằng chứng triển khai cuối:57pytest review/readiness/heatmap/publication PASS;5fixtures node integration/overlay/seek/clock/heatmap PASS. Không đổi frontend runtime nên không build lại. Test mới bảo vệ split cùng cửa sổ với correctionPHA2 vàsibling/child IDs;đãreview diff test vàdữ liệu staging. Không có mã clip/frame nào được thêm vào thuật toán tự động.
- Publish qua identity_repair.publish(...,reviewed_labels=True) trong transaction có source/staged fingerprints vàrefine hash guard. Live target bằng staged fingerprint,9clip khác nguyên trạng;originalvideo/overlay/reference giữ nguyên. Đồng thời cập nhật review vàcontacts/coaching, giữ cảcorrectionPHA2. Rollback: data/debug/x53/repair/before.db với expected=staged_fingerprint,reviewed_labels=True;không restore toànDB.
- Chrome9nhóm PASS trên bản live:25tiles/25buildersegments,clickPHA3 seek51,453333s vàPHA4 seek66,019999s,oldPHA4 nayPHA5 seek83,7867s;khôngmarker/pha tại62s và78s;play qua59,2s tựskip66,16554s/PHA4;PHA2 giữ35,02s;API reload giữ hai ranges. Heatmap intervals1543–1764/1980–2283;adapter bỏ cachedtips62/78s nhưng giữ56/70s;report mới không có tip trong khoảng bị loại. Ảnh split-live.png vàbrowser.json ởdata/debug/x53/ignored. Ring/nhãnX.52 vẫn hiện; fonts ngoài không tải trongprofile test nên icon dạng chữ,không đổiCSS.
- git diff --check từGitroot đạt. Không có bug mới thuộc bản sửa còn mở. Các endpoints làcorrection review theo ảnh thực tế,không phải benchmark nhận diện serve/return tự động cho mọi pha.

## Kết thúc

- 2026-12-07: IN_REVIEW → DONE sau publish vàbrowserlive. [Changelog X.53](../tracking/CHANGELOG.md#x53--tách-hai-lượt-giao-trong-pha3-videopick7).
- PHA3 mới0:51–0:59/7,8s vàPHA4 mới1:06–1:17/10,5s;clip24→25pha.136frame đầuPHA2 đãsửa và23span khác giữ nguyên;danh sách phía sau đánh sốtăng1. Nhận xét/thống kê dùng dữ liệu mới,coaching template localkhông gọi dịch vụAI ngoài. Người dùng tải lại trang để lấy25pha.
