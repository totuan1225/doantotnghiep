# X.51 — Điều tra lệch thời gian giữa pha phân tích và video gốc

Trạng thái: `DONE`, 2026-12-07, cho ca đầu pha2 được báo.

## Phân tích

- Người dùng báo cùng tình huống đã đánh ở 0:30 trong phân tích nhưng tới 0:36 trong video thực. Ảnh có thời lượng 7:23, khoảng 13.288 frame, 24 pha; metadata local khớp `videopick7.mp4` (13.287 frame, 30fps). Đang chờ xác nhận tên clip và nguồn đối chiếu.
- Giao diện dùng stream video gốc, tự tua giữa các khoảng được giữ; backend không tạo file cắt. Cần phân biệt ranh giới pha, thời gian nguồn, thời gian sau bỏ khoảng nghỉ, sai timestamp container và sai seek OpenCV/browser.
- Phạm vi dự kiến: video_io/stream, adapter và player/clock nếu bằng chứng chỉ ra lỗi. Giữ mọi thay đổi sẵn có, không chạy lại CV hoặc dịch chuyển hàng loạt dữ liệu chưa có đối chiếu.
- Không dùng mã/model/dữ liệu từ repo tham chiếu; đây là sửa lõi PickleIQ, không có đường dẫn pickleball-unified cần ánh xạ.

## Kế hoạch

1. Đối chiếu metadata, nguồn stream, timestamp và ảnh frame giải mã tuần tự/seek tại 30/36 giây; kiểm tra API ranh giới và hành vi skip/clock trong trình duyệt.
2. Khi xác định nguyên nhân, ghi bug và chốt sửa tối thiểu trước code; thêm hồi quy cho nguyên nhân thực tế.
3. Kiểm tra test/fixture liên quan, build nếu đổi frontend; kiểm tra nguồn video và phát/tua thực tế, ghi rõ giới hạn nếu thiếu file đối chiếu.

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| Chỉ rõ mốc nguồn của cùng nội dung tại ca người dùng báo | Đối chiếu frame nguồn/browser và nguồn đối chiếu do người dùng xác nhận |
| Phát/tua không làm đồng hồ và ảnh mất đồng bộ | Kiểm tra paused/playing/seek qua pha, clock và fixture liên quan |
| Bản sửa không làm lệch overlay hoặc dữ liệu cũ | Kiểm tra frame overlay/adapter và không sửa dữ liệu không liên quan |

- Chưa cần migration. Nếu cần sửa dữ liệu cũ phải snapshot và giới hạn đúng clip sau khi có bằng chứng.

### Kế hoạch chốt sau ảnh đối chiếu của người dùng

- 2026-12-07: Người dùng gửi Media Player của videopick7, camera11:33:24 tại khoảng35s. Xác nhận lỗi lấy động tác trả bóng/chờ giao làm đầu pha. Audit thêm34–56s cho thấy pha2 thực ở khoảng35–42s, pha3 vẫn có lượt giao mới khoảng51s. Không có căn cứ dịch toàn bộ video6s.
- Nguyên nhân: active_play gom các điểm world còn ở sân thành run, khoảng thiếu điểm dưới3,5s nối động tác trả bóng với pha thật; các ứng viên hand-speed trước giao vì vậy lọt vào contact_events. Không áp dụng heuristic mới cho mọi clip khi chưa có benchmark phân biệt trả bóng/giao bóng.
- Dùng hợp đồng analysis_review đã có để sửa đúng candidate914–1257 trên cửa sổ Pass1 tương ứng sau audit frame sát cú giao, giữ cuối1257 và cutoffs1247. Đây là correction được đối chiếu video, không tuyên bố đã cải thiện detector tự động cho mọi pha.
- Sửa reviewed_spans.py: khi review cắt đầu/đuôi hoặc tách pha, xuất đầy đủ phần nguồn bị loại vào excluded_rallies để nhận xét cache không còn trỏ vào đoạn chờ. Hiện helper chỉ xuất khi xóa toàn candidate. Giữ atomic validation, ID và nhãn human/user_drawn; test prefix/suffix/split/merge/extension/stale và API/readiness.
- Snapshot before.db/staged.db, sửa metadata review trên staging, dựng lại contacts bằng dữ liệu sẵn có và giữ contact_id cho các sự kiện không đổi; dựng lại coaching bằng template local và summary/export, không gọi LLM/CV. Publish đúng clip qua fingerprint + reviewed_labels trong identity_repair.publish. Kiểm tra9clip khác nguyên trạng và overlay/video/profile target giữ nguyên. Rollback cùng helper từ snapshot scoped, không restore toàn DB.
- Nghiệm thu: pha2 bắt đầu sát giao35s với lead-in nhỏ; không còn contact/feedback/heatmap thuộc914..new_start-1;24pha và23pha khác nguyên trạng; API/readiness/heatmap cùng range; browser chọn pha2/seek/2chế độ và /testing;pytest liên quan + node integration/overlay/clock/seek. Không sửa frontend nên không cần build lại nếu fixtures/browser đạt.
- Audit sát frame1044–1071:35.0s/frame1050 còn giữ bóng trước thả và tiếp xúc khoảng1062/35.4s. Chốt đầu1050 để giữ trọn thao tác thả bóng/giao và bỏ cử động ngoài pha trước đó; bản staging34.8s chỉ là bản thử, chưa publish. Dựng bản final riêng, không ghi đè snapshot bản thử.

## Nhật ký triển khai

- 2026-12-07: Sửa reviewed_spans tính phần nguồn bị bỏ bởi trim/split/merge, không tính khoảng gap không thuộc nguồn; validation atomic và IDs giữ nguyên. Thêm hồi quy prefix914–1049/đầu1050, một frame bị bỏ, API/readiness đồng thuận và extension không tự loại frame.
- Staging final:24pha, chỉ start pha2 đổi914→1050, end1257/cutoff1247 giữ nguyên;23pha khác và ID không đổi. Contacts428→421,6ứng viên trong914–1049 bị loại; adaptive threshold tính lại riêng pha2 nên có thêm/bớt ứng viên trong pha,420contact_id không đổi được giữ. Overlay/profile/video/refine gốc và9clip khác không đổi. Coaching/summary/export dựng lại từ dữ liệu thật với template local, không gọi LLM hoặc CV.
- 64pytest nhómreview/waiting/heatmap/publish và39pytest contact/readiness/bounds/summary PASS;15testreview chạy lại sau chốt frame1050 PASS.5nodefixtures integration/overlay/clock/seek/heatmap PASS. Đã đọc toàn helper/test mới và kiểm tra bản staging; chuyển IN_REVIEW trước publish/browser bản cuối.

- 2026-12-07: Đọc lại kế hoạch chốt, reviewed_spans/annotate/readiness/identity_repair trước code; dùng correction scoped cho ca đã audit và sửa phần loại feedback bị bỏ sót. PLAN_READY → IN_PROGRESS, không đổi thuật toán tự động trên clip khác.

- 2026-12-07: Đọc AGENTS, X.26, frontend guidelines và các đường chạy hiện tại. Working tree có nhiều thay đổi sẵn có; bảo toàn. OpenCV probe/seek báo đúng 30fps, frame 900=30s và1080=36s; điều này chưa chứng minh ảnh được giải mã trùng video ngoài.

## Bug

- [BUG-0061](../tracking/BUGS.md#bug-0061--nội-dung-pha-phân-tích-được-báo-sớm-hơn-video-thực-khoảng-6-giây), `CLOSED` cho ca đã audit.

## Tự review và bằng chứng

- Chrome headless/CDP trên API local: clip đúng videopick7.mp4,24pha,7:23. Tại8.52/30/36/120/240/400giây, cả hai chế độ phát có currentTime và HUD nguồn đúng mốc yêu cầu. Ảnh raw từ video ở8.52/30/36giây giữa hai chế độ giống từng pixel; ảnh browser cùng nội dung với OpenCV, chỉ khác sai số màu JPEG/decoder trung bình khoảng2.6/255. OpenCV seek và giải mã tuần tự tại255/900/1080 giống từng pixel.
- Camera ghi11:33:18 tại30s và11:33:24 tại36s. Contact sheet30–37s cho thấy chuẩn bị trước35s, giao bóng khoảng35–36s. UI đánh dấu PHA2 từ khoảng30s tới42s; contact_events có ứng viên từframe925/30.833s và nhiều mốc trước giao thực. Chưa có bằng chứng dịch timestamp nguồn6s; có bằng chứng ranh giới pha chứa đoạn chuẩn bị.
- Phát thực từ34s ở cả hai chế độ:47frame mỗi ca; mediaTime/currentTime sai khác tối đa0.032s ngoài seek. Auto-skip qua cuối pha2 tới pha3 chuyển tới mốc nguồn51–52s; currentTime có thể dẫn mediaTime trong seek, renderer có guard sẵn. Không suy sai số transient lúc seek thành offset cố định.
- Bằng chứng ignored: data/debug/x51/{browser.json,pixel-comparison.json,playback.json,refined.json,start-sheet.jpg,workspace.png}, ảnh raw vàảnh OpenCV. Không ghi thông tin đăng nhập.
- Người dùng xác nhận đã đối chiếu sau phân tích và mới kiểm tra một pha; chưa phân biệt câu hỏi cụ thể ranh giới pha sớm với hình/đồng hồ lệch. Đã gửi câu hỏi kèm hai kết quả tái kiểm tra để tránh sửa nhầm vấn đề. Chưa có bản sửa runtime hoặc sửa dữ liệu.

## Kết thúc

- 2026-12-07: IN_REVIEW → DONE sau publish và nghiệm thu live. [Changelog X.51](../tracking/CHANGELOG.md#x51--loại-đoạn-trả-bóng-trước-giao-khỏi-pha2-videopick7).
- Đã publish bản final qua fingerprint trong transaction, metadata review cùng contacts/coaching. API/frame timeline đầu1050/35s, cuối1257/41.9s, ball/player cutoff1247.136frame/4,53s trả bóng/chờ trước giao bị bỏ; không dịch timestamp nguồn.24playback segments giữ nguyên số lượng;23range khác nguyên trạng. Snapshot rollback scoped: data/debug/x51/repair-final/{before.db,staged.db,manifest.json}; khi rollback dùng identity_repair.publish(...,expected=staged_fingerprint,reviewed_labels=True), không thay toàn DB.
- 11nhóm browser PASS trên server bản cuối: API/adapter loại feedback31s nhưng giữ35,2s, heatmap truy vấn914–1257 chỉ dùng1050–1247; clickPHA2 seek35,02s/HUD0:35/overlay1050;paused30/35/36s ở hai chế độ,30s ngoài pha;play từ30s nhảy35,456s;pha3 giữ51,453s;/testing giữ guard learner (không truy cập công cụ nội bộ). Ảnh rally2-after.png và final-browser.json lưu ignored. Fonts ngoài không tải được trong Chrome headless nên ảnh có icon dạng chữ, không đổi CSS/UI để sửa vấn đề ngoài phạm vi.
- Browser lần đầu phát hiện server chưa nạp helper mới (range dữ liệu đã đúng nhưng thiếu prefix trong excluded); đã khởi động lại server khi0job hoạt động, chạy backend/frontend riêng theo hướng dẫn repo và kiểm tra lại bản cuối PASS. Các lần smoke /testing ban đầu dùng điều kiện chờ điều hướng không đúng/không tính guard learner; sửa script bằng chứng rồi chạy lại, không sửa app để vượt guard.
- Fingerprint target sau restart bằng staged;9clip khác nguyên trạng;overlay/reference/video và refine JSON giữ nguyên.103pytest/5nodefixtures PASS;15testreview chạy lại sau chốt1050 PASS;diffcheck/UTF8/review toàn helper và tests đạt. Không sửa frontend runtime nên không build lại.
- Giới hạn: correction theo video cho pha đã được người dùng báo và agent đối chiếu.23pha còn lại chưa được audit đầu/cuối từng frame; thuật toán tự động vẫn có thể gộp trả bóng/chờ giao ở ca khác. Không tuyên bố đã sửa hoàn toàn phân biệt serve/return tự động hoặc mọi ứng viên pose là tiếp xúc bóng thật. Coaching cập nhật bằng template local, không gọi dịch vụ AI bên ngoài.
