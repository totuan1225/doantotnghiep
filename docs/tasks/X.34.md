# X.34 — Sửa đường bóng bị đứt, làm rõ vệt bóng và tắt khi hết pha

Trạng thái: `DONE`, 2026-12-01. Đã triển khai và nghiệm thu trên clip thật. Bug: [BUG-0030](../tracking/BUGS.md#bug-0030) đã qua VERIFIED và CLOSED.

## Phân tích

- Phạm vi: đường bóng trên video nguồn ở giao diện người dùng, cả “Chỉ xem pha bóng” và “Toàn bộ video”; kiểm tra hồi quy `/testing` vì dùng chung bộ vẽ. Giữ sửa identity X.32 và các thay đổi đang có trong working tree.
- Đầu vào: overlay Pass 2 theo frame nguồn, fps/kích thước video, refined segments và `ball_end_frame`; đầu ra: vệt bóng đúng thời điểm, không nối sai điểm hoặc qua pha khác.
- Đã đọc hướng dẫn repo/frontend, tài liệu tích hợp/công nghệ workspace, X.25 và mã hiện hành. Đây là cải tiến lõi PickleIQ, không thêm module từ repo khác; các file dưới đây thuộc `PickleIQ/`, không dùng cây `pickleball-unified/`.

### Những điểm đã xác định trong mã

1. `studio/VideoAnalysisWorkspace.jsx` truyền `skipSegments={rallyOnlyMode ? segments : null}`. `VideoPreview.jsx` dùng chính prop này để tìm giới hạn đường bóng; ở chế độ toàn video, `minFrame/maxBallFrame` thành vô hạn. Đây là lỗ hổng giới hạn hiển thị xác định từ mã, cần tái hiện bằng trình duyệt.
2. `overlayDraw.js`: cửa sổ vệt 24 frame, độ cũ 4 frame ở giao diện người dùng; cả sanitizer và bộ vẽ chỉ nối khoảng cách tối đa 4 frame. Ngưỡng cố định theo frame làm thời lượng khác nhau ở 25/30/60 fps, có thể cắt cả đoạn thật khi mất dấu ngắn. Sanitizer chỉ chọn một chain, có thể đổi sang đoạn ngắn mới và làm mất đuôi cũ.
3. `ensureChunks` chỉ tải chunk hiện tại và tiếp theo. Tua thẳng tới đầu chunk khi cache trống không có các điểm ở chunk trước để vẽ đuôi. Cần phân biệt trường hợp này với model không nhận bóng.
4. Bộ vẽ hiện có hai nét đỏ 6/3 px, chấm ở mọi điểm và marker lớn. Thu nhỏ video dễ tạo vệt chấm dày; độ dày chưa tính theo kích thước hiển thị.
5. Backend `active_play.py` đã có `ball_end_frame` riêng với thời điểm kết thúc phát video. Nếu thiếu điểm world thì có nhánh fallback kết thúc bằng end frame; adapter có padding và gộp span. Không được coi mất dấu bóng hoặc world chiếu ra ngoài sân là đủ chứng cứ pha đã chết: bóng có thể đang bay/lob. Cần audit dữ liệu trước khi kết luận mọi lỗi nằm ở frontend.

Chưa xác định frame cụ thể cho báo cáo mới; dùng `vdpick6.mp4` làm clip đầu tiên, tìm và ghi frame thật cho từng nhóm lỗi trước khi triển khai. Không tuyên bố đã xác minh chất lượng detection toàn clip.

## Kế hoạch triển khai

1. **Chốt ca lỗi và baseline.** Chạy trên dữ liệu hiện tại, ghi frame/giây và ảnh nguồn cho ít nhất: mất dấu ngắn, sai/nhảy điểm, tua ở biên chunk, cuối pha có bóng lăn/nhặt bóng. So sánh overlay raw với đường đang vẽ, refined interval, `ball_end_frame` và source fps. Lưu local `data/debug/x34/`, không đưa video/dữ liệu vào Git.
2. **Tách phạm vi overlay khỏi tự bỏ khoảng nghỉ.** Thêm prop riêng như `overlaySegments` cho `VideoPreview`; `skipSegments` chỉ điều khiển playback. Workspace luôn cung cấp khoảng hợp lệ cho đường bóng ở cả hai chế độ. Giữ nguyên giới hạn overlay người chơi hiện có. Kiểm tra các caller `ResultsScreen.jsx` và timeline nguồn/video đã cắt trước khi truyền interval; không áp frame nguồn lên video đã cắt. Dùng interval theo frame gốc để tránh sai số round/floor; quy định rõ end inclusive. Ngoài khoảng bóng sống: clear đường ngay, kể cả khi pause/tua hoặc cache còn điểm cũ. Không gộp mất khoảng nghỉ giữa các rally khi xây phạm vi overlay. Phân biệt chưa tải metadata với danh sách hợp lệ rỗng để không vô tình vẽ không giới hạn.
3. **Khắc phục tải cache và nối có giới hạn.** Tải thêm chunk trước khi cửa sổ vệt vượt biên; giữ cơ chế retry, chặn trùng request và không dùng điểm tương lai. Chuyển thời lượng trail/gap/stale sang giây rồi tính bằng fps. Điểm xuất phát để đo: đuôi khoảng 0,5 giây, nối mất dấu tối đa 0,10–0,15 giây; chốt sau audit, không chỉ tăng ngưỡng toàn cục. Chỉ nối khi có hai đầu quan sát hợp lệ, cùng pha và chuyển động phù hợp; giữ riêng đoạn đo/nối trong cấu trúc hiển thị. Khoảng dài, bước nhảy bất thường hoặc thiếu bằng chứng: ngắt nét. Không ngoại suy kéo bóng sau điểm cuối. Giữ được chỗ đổi hướng thật ở hit/bounce.
4. **Đổi cách vẽ.** Vệt đỏ san hô gọn với đầu rõ, đuôi nhỏ và mờ dần theo tuổi; nét bo tròn, viền tối mảnh để nổi trên sân. Bỏ dãy chấm lớn trên mọi frame, chỉ nhấn vị trí bóng mới nhất. Đoạn nối ước lượng dùng nét đứt/mờ; đoạn quan sát dùng nét liền. Điều chỉnh độ dày theo kích thước video hiển thị để ổn định ở 1280/1440 và fullscreen. Ưu tiên đường gấp khúc được làm mượt nhẹ trong từng đoạn; không dùng spline xuyên hit/bounce hoặc bẻ cong ra khỏi các điểm đo. Giữ tùy chọn debug/event ở `/testing`.
5. **Audit kết thúc pha ở backend nếu còn lỗi sau bước 2.** Đối chiếu `annotate.py`, `active_play.py`, adapter và raw events trên frame thật. Chỉ sửa `ball_end_frame` khi có bằng chứng kết thúc đáng tin cậy, giữ playback tail riêng. Đừng cắt sớm khi model mất bóng, lob hoặc near-net. Nếu raw thiếu điểm trong đoạn dài, ghi riêng lỗi detector và thử lại đúng cửa sổ trên GPU với cấu hình đang có; không che bằng đường nội suy dài. Cập nhật kế hoạch trước khi mở rộng xử lý lại dữ liệu/model.
6. **Review và nghiệm thu.** Thêm fixture tái hiện đã chốt, kiểm tra trình duyệt clip thật, rà toàn bộ diff thuộc X.34 và cập nhật spec/tracking sau khi đạt. Không đóng BUG-0030 chỉ vì hình thức đẹp hơn.

### File dự kiến

- `frontend/src/overlayDraw.js`: chọn/segment điểm, cache và cách vẽ.
- `frontend/src/pickleiq/components/VideoPreview.jsx`: phạm vi bóng độc lập với playback, fps, trạng thái seek/pause.
- `frontend/src/studio/VideoAnalysisWorkspace.jsx`, `frontend/src/pickleiq/ResultsScreen.jsx`: truyền phạm vi đúng timeline.
- `frontend/src/pickleiq/processingAdapter.js`: bảo toàn ranh giới bóng sống nếu audit xác nhận đang mất thông tin khi merge/fallback.
- `frontend/verify-overlay-draw.mjs`, `frontend/verify-pickleiq-integration.mjs`: ca hồi quy có ý nghĩa.
- Có điều kiện: `backend/app/rallyanalysis/active_play.py`, `backend/app/api/annotate.py` và test liên quan khi baseline xác nhận sai thời điểm kết thúc từ API. Không đổi detector hoặc chạy lại toàn clip mặc định.

## Tiêu chí nghiệm thu

| Tiêu chí | Kiểm tra |
| --- | --- |
| Hết khoảng bóng sống thì không còn nét/marker bóng | Fixture end−1/end/end+1 và Chrome ở cả hai chế độ, đang phát và pause; cả trường hợp raw vẫn còn bóng sau pha |
| Không dùng đường của pha trước hoặc điểm tương lai | Tua tiến/lùi, đổi pha/clip, cache nóng/lạnh, response chậm; kiểm tra điểm vẽ luôn <= frame hiện tại |
| Khắc phục khoảng mất ngắn có bằng chứng | Các ca thật đã ghi frame, so trước/sau; fixture 25/30/60 fps, chấp nhận và từ chối theo giới hạn thời gian/chuyển động |
| Không nối qua mất dài/nhảy người/đổi pha | Fixture gap dài, outlier, hit/bounce đổi hướng, lob; đối chiếu ảnh nguồn để không loại đường thật |
| Không mất đuôi do cache ở biên chunk | Seek lạnh tại CHUNK−1/CHUNK/CHUNK+1, retry lỗi tải, bảo đảm lấy chunk trước khi cần |
| Vệt rõ mà không che bóng/người | Ảnh cùng frame trước/sau ở 1280/1440 và fullscreen, kiểm tra live 0.5x/1x/1.5x |
| Không ảnh hưởng pose/identity và luồng nội bộ | Fixture overlay người chơi X.32 vẫn đạt; smoke `/testing` và debug events |

Lệnh dự kiến sau triển khai: `node frontend/verify-overlay-draw.mjs`, `node frontend/verify-pickleiq-integration.mjs`, `npm.cmd run build`. Nếu sửa backend: chạy pytest module active-play/contact/summary liên quan; chọn test thực tế theo diff. Ghi lệnh và kết quả thật, không ghi PASS trước khi chạy.

## Dữ liệu, migration và khôi phục

- Ưu tiên sửa hiển thị; không sửa video nguồn, overlay ball/world, contact, player identity hoặc calibration. Không có migration DB dự kiến cho giai đoạn frontend.
- Nếu cần sửa kết quả lưu: snapshot các bảng liên quan, so sánh staging, chỉ publish đúng clip sau nghiệm thu và có rollback; tái tạo contact/report nếu đầu vào của chúng thực sự đổi. Tài liệu và revision phải nêu rõ thay đổi.
- Không commit/push khi chưa được yêu cầu. Các thay đổi X.32 đang có phải được giữ nguyên.

## Nhật ký và tình trạng xác minh

- 2026-12-01: Đọc lại kế hoạch trước khi triển khai; giữ X.32, bắt đầu audit API/overlay local và tách khoảng bóng sống khỏi auto-skip. Chưa thay dữ liệu gốc.
- Điều chỉnh theo baseline: chọn gap/stale tối đa 0,20 giây (6 frame tại 30 fps), thay dự kiến 0,10–0,15 giây, vì raw có 38 cặp mất 5–6 frame với displacement <130 px; ca 1365→1370 và 1379→1385 được đối chiếu ảnh nguồn. Đây là nối ước lượng nét đứt, không phải khôi phục phép đo. Vệt 0,55 giây; giữ giới hạn tốc độ 65 px/frame quy về 30 fps và bước nhảy 130 px quy về ảnh 1920 để chống nối outlier.

- 2026-12-01: Đọc mã renderer/cache, VideoPreview, các caller, adapter và backend active play; xác định lỗ hổng giới hạn ở chế độ toàn video cùng các ngưỡng cố định theo frame. Ghi kế hoạch và BUG-0030.
- Ghi nhận ở bước lập kế hoạch: chưa sửa mã hoặc chạy test/build; chưa chốt nguyên nhân mọi đoạn mất bóng. Phần thực hiện mới được ghi bên dưới.

## Triển khai và tự review 2026-12-01

- Đã tách `overlaySegments` khỏi `skipSegments` tại VideoPreview và hai caller. Khoảng bóng sống được tra bằng frame nguồn inclusive; metadata chưa có/rỗng không cho vẽ bóng không giới hạn. Player overlay giữ cách giới hạn trước đó, không phụ thuộc thêm vào ball end.
- Adapter bổ sung `ballSpans` giữ từng khoảng nguồn khi playback merge/padding; khoảng nghỉ giữa hai pha không bị biến thành khoảng bóng sống. Sửa `ball_end_frame=null` để fallback end thay vì ép `Number(null)=0` và cắt mất cả pha.
- Cache lấy thêm chunk trước khi cần đuôi, không yêu cầu chunk âm; request pending không trùng và lỗi tải được retry. Cửa sổ vệt/gap/stale đổi theo fps; chỉ đọc điểm <= frame hiện tại, không sửa cache hay ghi tọa độ ước lượng vào DB.
- Vệt người dùng mới: đỏ san hô, nét bo, viền tối, độ dày/opacity giảm về đuôi; chỉ một marker tại điểm mới nhất, kích thước theo CSS pixel. Đoạn mất 1–6 frame ở 30 fps có hai đầu và qua ngưỡng tốc độ/khoảng cách được nối nét đứt. Giữ đường gấp khúc tại hit/bounce để không uốn sai quỹ đạo. `/testing` giữ kiểu debug/event mặc định.
- Không sửa backend, API, model hay dữ liệu phân tích. Audit API xác nhận clip đã có mốc cắt phù hợp ở ca 1933/1934; chưa có bằng chứng buộc thay thuật toán kết thúc pha trong lần này.

### Bằng chứng và lệnh

- Artifact local: `data/debug/x34/` gồm snapshot refined/entries chỉ đọc, ảnh nguồn `source-review.jpg`, renderer comparison và browser review. Không đưa dữ liệu này vào Git.
- Ca mất ngắn: 1365→1370 (124,6 px), 1379→1385 (76,0 px). Bộ vẽ cũ không có nét ở 1370/1385; bộ vẽ mới có đoạn nối nét đứt và một marker. Ca 241→247 tương tự; các con số không phải nhãn ground truth cho toàn clip.
- Ca cuối pha: API pha 4 trả `start=1740`, `end=2134`, `ball_end=1933`. Raw vẫn có ball tại 1934. Renderer cũ ở chế độ toàn video vẽ 18 stroke/10 marker tại 1934; bản mới vẽ 0/0. Tại 1933 vẫn có vệt. 2135 cũng không còn vệt dù cache vẫn có điểm.
- Node comparison dùng bộ vẽ trước sửa lấy từ HEAD cho phần ball (không dùng nó để đổi working tree), cùng overlay nguồn với bản mới. File `renderer-comparison.json` giữ kết quả.
- `node frontend/verify-overlay-draw.mjs` → PASS: các ca mới 25/30/60 fps, gap ngắn/dài, outlier, hit đảo hướng, không đọc tương lai, cache bất biến, stale expiry, source bounds, CSS marker, retry/dedup chunk; các ca player X.32 vẫn đạt.
- `node frontend/verify-pickleiq-integration.mjs` → PASS: thêm ca merge/padding giữ gap, ball end và null fallback.
- `npm.cmd run build` → PASS, 68 module; `git diff --check` → PASS (chỉ có thông báo chuyển LF/CRLF). Repo chưa có script formatter/linter riêng, không thêm dependency.
- Kiểm tra snapshot: toàn bộ 14.384 overlay entry trước/sau bằng nhau, gồm ball/world/player/event. SHA256 canonical JSON: `b9418612963abf2b85e9b2bf6335e5b5c5bdec30eef3659e2e141e3c3d17f43b`.

### Giới hạn và khôi phục

- Khoảng mất dài, điểm nhảy quá ngưỡng hoặc detector không có bằng chứng vẫn để đứt. Đây là cải thiện hiển thị có giới hạn, không cam kết detector nhận bóng ở mọi frame.
- Không chạy lại GPU hoặc LLM vì không đổi phép đo hoặc báo cáo. Không cần migration/rollback dữ liệu; có thể hoàn tác riêng diff frontend của X.34 khi cần, phải giữ phần X.32 có sẵn trong cùng file.
- Chưa commit/push.

### Browser review và kết thúc

- Chrome headless dùng profile riêng local, tài khoản đúng owner; không in hoặc lưu token trong bằng chứng. Trình phát thật đã kiểm tra 28 ca pause/tua: hai chế độ × hai viewport 1440/1280 × bảy mốc gồm tua lùi. 1370/1385 có nét nối + một marker; 1933 vẫn vẽ; 1934 và 2135 không còn nét/marker. Frame 1800 ở biên chunk có vệt; fixture riêng kiểm tra cold seek và retry.
- Phát thật ở 0,5x/1x/1,5x bằng các nút tốc độ của UI, ghi nhận đúng playbackRate và sau mốc 1933 đều 0 nét/marker. Fullscreen thật đạt, canvas nội dung `1440×810` tại `x=0,y=145`, vệt có một marker và độ dày phù hợp. Headless ban đầu từ chối quyền fullscreen; chỉ cấp quyền fullscreen cho origin localhost trong profile kiểm thử riêng rồi kiểm tra lại, không thay quyền trình duyệt cá nhân hoặc mã sản phẩm.
- `/testing` vẫn tải được. Fixture mặc định xác nhận event/debug cũ, fixture player X.32 đạt. API sau reload vẫn giữ revision identity `d63f83510c30cfaf` và bốn người tại frame 3455.
- `data/debug/x34/browser-review/checks.json` ghi 34 kết quả: 28 ca frame/mode/viewport, 3 tốc độ, fullscreen, ghi chú baseline và smoke testing. Đã xem trực tiếp ảnh `all-1440-1385.png`, frame 1934 và `fullscreen.png`; ảnh `before-1385.png`/`before-1934.png` là tái dựng bộ vẽ cũ từ HEAD trên cùng frame/dữ liệu, không phải ảnh chụp trước khi sửa working tree.
- Review diff theo task: renderer/cache, VideoPreview, hai caller, adapter và fixtures; giữ các thay đổi X.32 trong file chung, không sửa pose/identity/backend hoặc publish lại dữ liệu. Không phát hiện bug mở còn thuộc X.34 trong các ca nghiệm thu này.
- Cập nhật [DEC-0010](../tracking/DECISIONS.md#dec-0010), [đặc tả](../PASS1_PASS2_SPEC.md), [changelog](../tracking/CHANGELOG.md). BUG-0030 VERIFIED rồi CLOSED, X.34 DONE ngày 2026-12-01. Tải lại trang đang mở để nhận frontend mới.
