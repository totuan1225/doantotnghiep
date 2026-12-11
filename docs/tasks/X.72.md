# X.72 — Chỉ công bố thống kê có bằng chứng và báo rõ phần chưa xác định

Trạng thái: `DONE` (guard công bố thống kê; không phải xác nhận mọi số liệu đã chuẩn), 2026-12-10. Đã qua IN_REVIEW. Người dùng yêu cầu kết quả phân tích phải chuẩn, sau audit X.71 phát hiện số liệu chưa được xác minh.

## Phân tích và phạm vi

Sửa BUG-0091/0092/0093 trong public summary và UI dùng chung. Không thể tạo số cú/điểm chính xác từ đoạn mất quan sát bằng phép cộng crossing hoặc peak cổ tay. Cần bỏ xác định thắng từ vị trí cuối, không công bố số cú/điểm kỹ năng như số đo đã xác nhận; giữ các dữ kiện thực và tách trạng thái xử lý xong khỏi mức đầy đủ thống kê. Không sửa raw, calibration hoặc ranh giới24pha; BUG-0089 cần hiệu chỉnh riêng nếu không xác nhận được bằng ảnh.

## Kế hoạch trước code

1. Snapshot/fingerprint9clip và refineSHA, dùng X.71 làm baseline. Thêm lớp evidence summary đọc cùng canonical API spans, phase terminal ảnh X.70 và observation-only. Báo coverage/outcome unknown; không tự suy winner khi ball mất. Số cú tổng chỉ xác nhận từ bộ contact chứng thực đầy đủ, không dùng crossing/pose peak thay thế. Có thể trả observed evidence riêng với tên đúng.
2. Dữ liệu chuyển động chỉ tính khi calibration được kiểm đường sân trên nhiều ảnh và pose thật đủ liên tục; nếu chưa đạt trảunknown/lý do. Proxy skill53/59/56 không trở thành điểm kỹ năng. Giữ legacy estimated diagnostics để review, không dùng chúng làm public exact values.
3. Thêm quality contract từng metric và trạng thái partial/review_required; adapter đọc được API cũ nhưng không mặc định cũ thành verified. UI cho biết thiếu gì, số pha thắng được xác định bao nhiêu/24, không dùng12–12 như match score; bỏ gauge kỹ năng chưa được chuẩn hóa. Sửa cả Studio/MatchResultsCard và labels liên quan.
4. Tests có ý nghĩa: predicted/dropout/last-point không xác định winner; measured net fault/side switch; canonical terminal/tail; legacy/current API/exports; missing calibration, partial shot evidence và UI không hồi sinh số từ cache. Live9clips giữ fingerprint/bounds; browser user/testing, build/Node.
5. Cập nhật spec/quality docs/tracking; review diff, không commit/push. Thay đổi read-only summary không migration DB; rollback code, dữ liệu không đổi. Không đánh dấu số chưa có ground truth là chính xác hoặc hứa100% mọi video.

## Tiêu chí nghiệm thu

- videopick8 không còn công bố131cú/190m/56điểm/12–12 như chỉ số đã xác minh khi bằng chứng chưa đủ; hiển thị mức thiếu thật, không đổi thành số giả khác.
- Kết quả winner/cú đo được phải có frame/provenance, terminal/side mapping và loại predicted; total cần coverage đủ, thiếu trảunknown.
- Không chỉ đổi nhãn: loại fallback winner và nguồn synthetic/predicted khỏi đường thống kê công bố; cùng boundaries mới; các chỉ số đủ chứng cứ vẫn hiện.
- Frontend/backend/export thống nhất;9clip raw/pose/identity/refine không đổi, tests/replay đạt. Ground truth chưa đủ được ghi rõ, không tự gán verified.

Điều chỉnh trước code: phát hiện `match_export.py` điền55/50 khi thiếu và coi peak cổ tay là shots, ghi BUG-0094 trước sửa; export phải giữunknown và đánh dấu contact candidate. Không tạo thang kỹ năng mới hoặc nhập số đếm tay chưa được xem nguồn.

## Thực hiện và bằng chứng

- Public `get_match_summary` chuyển sang `metric_evidence`, không gọi legacy estimate. Winner từ vị trí cuối bị bỏ, predicted/interp không tham gia diagnostic crossing; public chỉ nhận image terminalX.70 và measured impact/floor, ánh xạ roster/đổi sân, thiếugiữunknown. Cùng canonical ball bounds/reviews với API/heatmap, đọc full context để không vô hiệu review ngoài source span.
- Số cú tổng/TB/longest-shots trảnull vì pipeline chưa có nguồn racket contact đầy đủ được validation. Không coi646wrist candidates hoặc116/124crossings là đáp án. Skill53/59/56không được phát như điểm kỹ năng; gauge bỏ. Đây là sửa công bố và nguồn suy luận, **chưa hoàn thành detector đếm cú chính xác**.
- Paint gate3ảnh:6line support≥.60; observed-posecoverage≥.85, splitgap.25s trước distance stride/jitter/speedguard. Clip8khôngqua paintgate, cornerautosuggest[]; giữ nguyên calibration/raw thay vì áp quad chưa kiểm. Chưa xác định được quãng đường thực. Các clip khác khôngqua gate được báo cầnkiểmtra, không kết luận mọi calibration đều sai chỉ từ gate bảo thủ.
- Chọn playerdistance theo người đi nhiều nhất có labelước tính; legacy response thiếuquality không được UI hồi sinh số cũ. ProcessingbadgesĐÃXỬLÝ, thẻstatsCHƯAĐỦDỮLIỆU; winnerpartialcócaption2/24vàtỷlệtrong2pha, khôngđiểmtrận.
- Export2.1: null/zero đúng, no55/50/confidence.8 default; `contactCandidates` unverified tách khỏi `shots`/`shotCount`; giữ quality/outcomeEvidence/processedcount. Source031video phát hiện31pha nhưngready22, bug0095đãghi trước sửa: publicgiữ31selected, 9missingunknown; export cùng31sections và processed22.
- Clip8:24selected/24processed,2terminalframe2276/13400 ->mỗiđội1pha trong tập có bằng chứng,22unknown.131/190/56khôngcònđượcphát như metricđãxácminh. Giữ24boundary, raw/pose/identity/hints/contact/coaching/refine hiện có. Không inference lại Pass2/GPU hoặc gọiLLM.
- Verify9clip: fingerprints toànINPUT tablestrước/sau bằngnhau, refineSHAkhôngđổi; publicrallymetrics(a,b,ballend)khớpAPI cả9clip, gồmreviewX.61–X.70. Evidenceignored `data/debug/x72/`: fingerprints,9summary,verified,export,http-verified,browser,workspacepng. Không uploadmedia/DB lênGit.

## Kiểm thử và self-review

-206pytest liênquanPASS: metric_evidence/match_summary/contactdetect,refine,bounds/waiting/readiness/reviews/flight/trajectory/heatmap/phasehints. Ca mới kiểm invalid/predicted/missing khôngtạooutcome,side-switch,posecoverage,paintaligned/shifted/singular,exportnullvszero,selectedvsprepared và malformedcalibrationkhông500. Self-check`python -m app.rallyanalysis.match_summary`PASS. Thay cácfixturecũ monglast-positionwinner sangunknown đúngbugđãsửa, không giữ hành vi sai chỉ để testsxanh.
-6NodefixturesPASS, productionbuildPASS77modules. Adaptercũ khôngquality bịgated,partialoutcome/missingdistancekhônghồi131/190, compositeproxykhôngthànhskill.
-Chrome10nhómPASS: cardquality/unknowns/partial2/24, no131/190/gauge,APIvsexportnull,24tiles,seekpha12đúng6254/30,mobilecardwithinviewport,learnerở/testingbịdenyđúngquyền. Hai lỗi harnessđược sửa: text-transformuppercase làmassertcase-sensitive sai, vàlearnerdenialbody<100ký tự khôngthỏađiềukiệnlength; khôngsửaruntimeauthhoặcUIđểlàmxanhtest.
-Đọcdiff/newmodule/toàntestfile và UI/exporthunks; `git diff --check` sạch. Devbackend khôngtựloadmãmớiđãđượcrestartđúngprocess/cwd/port saukiểmkhôngjobactive;HTTPcuốiphảixácnhậnmãchínhthứccùngCLI. Khôngđổiusers/permissionhoặcdữliệuvideo.

## Phạm vi hoàn tất và việc chưa xác minh

X.72 hoàn tất việc ngăn **công bố sai độ chắc chắn**, đo những gì có bằng chứng, và đồng nhất API/UI/export. Điều này không hoàn tất yêu cầu lớn hơn về số liệu chính xác mọi video: tổng cú thực, quãng đường thực vàwinner22pha chưa có groundtruthđộc lập. Trạng thái kết quả phải ởneeds_review, không được đổi sangverified đểđánh dấuhoànthành. BUG-0089 cònOPENcầnhiệuchỉnh; detectorcontactđủvàđối chứngvideo vẫn làviệccầnlàm, khôngẩn limitation này.

Rollback: khôngmigration/DBpublication. Revert riênghunksX.72 (khônggitresetworkingtreenhiềuthayđổicũ), restartbackend/frontend vàbuild. Sourceobservations/refine trướcgiữnguyên. Khôngcommit/push.

HTTP cuối sau restart mã hoàn chỉnhPASS: clip8nullshots/partial2of24/export2.1/processed24; clip0409export31sections/processed22;9fingerprints khôngđổi. BUG-0091–0095đóngchohànhvisaiđãvá, giới hạnđếm/đo thực vẫnđượcghi rõ trong quality và [hợp đồng](../METRIC_QUALITY.md). Không tuyên bố phần thống kê của clip đã hoàn tất.
