# X.68 — Rà soát mất đường bóng trong 24 pha, chỉ báo cáo

Trạng thái: `DONE` (audit), 2026-12-09. Chỉ báo cáo; chưa sửa sản phẩm.

## Phạm vi được yêu cầu

Người dùng yêu cầu xem lại toàn bộ 24 pha của videopick7, giải thích các đoạn không hiện đường bóng và đề xuất hướng giải quyết; **chưa sửa**. Không đổi mã ứng dụng, bounds, overlays, contacts, báo cáo AI, model hoặc cấu hình; không chạy lại pipeline nhận diện. Chỉ ghi hồ sơ audit và bằng chứng cục bộ theo quy trình repo.

Đã đọc AGENTS, X.39/X.61/X.66 và đường chạy VideoPreview → processingAdapter → overlayDraw, trajectory_display. Đây là audit lõi PickleIQ, không nhập mã/model/dữ liệu repo ngoài, không có đường dẫn pickleball-unified cần ánh xạ. X.67 là task đã có trước lượt này; bảo toàn toàn bộ working tree.

## Kế hoạch kiểm tra

1. Mở DB bằng kết nối SQLite read-only/query_only; ghi fingerprint tất cả video, hash mã runtime/refine và stat video trước/sau. Đọc kết quả cached hiện có, không tạo job hoặc regenerate.
2. Replay đúng renderer hiện tại trên mọi frame của 24 pha, với cache đầy đủ và bounds thật. Đếm riêng đầu bóng, vệt bay, điểm ảnh hợp lệ, dữ liệu thiếu, uncertain, ngắt segment/gap và phần sau cutoff. Không đánh đồng coverage hiển thị với độ chính xác nhận diện.
3. Đối chiếu ảnh nguồn của cả 24 pha tại các đoạn thiếu đáng kể và quanh cutoff; xem thêm chuỗi frame/crop ở các ca tiêu biểu để phân biệt bóng thật bị bỏ, che khuất, bóng chết/trả bóng và dữ liệu Pass2 chưa có.
4. Kiểm tra trình duyệt một số ca cụ thể nếu cần phân biệt cache/toggle/clock với dữ liệu; chỉ đọc/seek/play, không tạo lại AI hoặc phân tích.
5. Báo cáo mức độ theo pha, nguyên nhân có bằng chứng, giới hạn chưa xác minh và thứ tự xử lý đề nghị. Các lỗi phát hiện để OPEN cho lượt sửa được người dùng chỉ đạo sau.

## Tiêu chí

- Có số liệu của đủ 24 pha và mốc cụ thể để người dùng kiểm tra lại.
- Phân biệt thiếu dữ liệu, lọc/vẽ, cutoff và không có đường bóng là đúng sau điểm.
- Không thay đổi sản phẩm; fingerprint/hash trước và sau khớp, ghi rõ giới hạn của audit.

## Phương pháp và bằng chứng đã thu thập

Đọc lại kế hoạch trước thực hiện2026-12-09, PLAN_READY→IN_PROGRESS. Mọi truy vấn vào DB dùng SQLite `mode=ro` và `query_only=ON`; đọc cached refine, không regenerate. Đã replay đúng `buildRallySegments`/`ballFrameBounds`/`drawBall` hiện tại trên **7.093 frame thuộc đủ24pha**, cache nạp đủ12.326entries. Đây là thống kê điều kiện vẽ trên dữ liệu hiện có, không phải benchmark độ chính xác bóng.

Đã xem144ảnh nguồn (6mốc/pha) trong12overview và các chuỗi chi tiết tại gaps/cutoffs của9ca. Không chạy lại TrackNet/YOLO, không sửa dữ liệu, không dùng renderer tự chế để thay thuật toán sản phẩm. Việc lấy ảnh và replay chỉ tạo artifacts trong ignored `data/debug/x68/`.

## Kết quả chính

Không có pha nào hoàn toàn không vẽ được đường bóng. Tất cả24pha có đoạn vẽ được và đoạn thiếu; mức độ khác nhau. Có11pha có ít nhất một khoảng trống ≥1giây, nhưng con số này gồm cả chuẩn bị giao/nhặt bóng, nên không coi11pha đó đều là lỗi nhận diện.

Trong6.021frame được bounds hiện tại cho phép vẽ bóng,1.365frame không có cả đầu bóng lẫn vệt (45,5giây). Phân loại theo frame hiện tại:1.109 không có point hợp lệ (trong đó1.071 không có raw ball,38là dữ liệu nội suy bị loại);234có point nhưng `uncertain` không qua coarse support;22là point coarse rời rạc không thành chuỗi đủ điều kiện. **Không diễn giải45,5giây là toàn bộ thời gian bóng đang bay bị lỗi**: nó còn chứa lúc chưa giao, đã hỏng/nhặt bóng và mất quan sát thật.

Không có frame thiếu overlay trong phần bounds đang cho phép vẽ. Có142frame chưa có Pass2 tại đuôi pha1/8/14/24, đều nằm ngoài ball bounds hiện tại; cần đối chiếu điểm kết thúc trước quyết định có phải khôi phục. Vì lỗi vẫn tái hiện với cache đầy đủ, tải lại trang hoặc tăng độ đậm nét không giải quyết được nguyên nhân dữ liệu/cutoff này. Chưa audit mọi lần request cache trong trình duyệt, nên không khẳng định loại trừ mọi lỗi mạng riêng lẻ.

### Nguyên nhân 1: mất quan sát bóng hoặc chỉ còn điểm không đáng tin

- Pha6:3285–3328 (1:49,50–1:50,93),44frame **không có raw ball**, không có visual observed, trong lúc lượt chơi còn tiếp diễn.
- Pha7:4030–4073 (2:14,33–2:15,77),44frame cũng không có raw ball/visual observed; nguồn có chuyển động đánh tiếp. Việc sửa false cutoff pha7 trước đây không tự khôi phục khoảng detector này.
- Pha8:4892–4924 (2:43,07–2:44,13),33frame chỉ3raw points, không có visual observed; không đủ chuỗi tin cậy.
- Pha17:9868–9910 (5:28,93–5:30,33) là khoảng đang đánh, khác khoảng chuẩn bị giao ở đầu pha; mất đường bóng trong cú near-right và lượt trả phía xa.
- Pha20:11141–11164 (6:11,37–6:12,13),24frame không có raw ball/visual observed. X.66 đã sửa ranh giới và thêm tracking người ở đuôi, nhưng không đồng nghĩa đã nhận ra bóng ở mọi frame.
- Pha23:12466–12520 (6:55,53–6:57,33),55frame có20raw points nhưng không visual observed; point yếu/rời rạc bị chặn.
- Pha1:580–658 (0:19,33–0:21,93),79frame có26raw points,20ballPoint nhưng không visual observed và không chuỗi coarse đủ mạnh để thành đường bay ổn định.

Nguồn cho thấy nhiều ca liên quan sân xa, bóng nhỏ/mờ, qua vùng nền/người/lưới hoặc bay cao. Chưa gắn nhãn tâm bóng/occluded/out-of-frame từng frame, nên không kết luận model phải nhìn thấy được toàn bộ các khoảng này. Những frame bóng ra khỏi ảnh hoặc bị che hoàn toàn không thể tạo quan sát thật chỉ bằng nối đường.

### Nguyên nhân 2: giới hạn đường bóng có thể dừng trước khi lượt chơi hết

**Đã xác nhận rõ ở pha5**: `ball_end_frame=trajectory_end_frame=2717` (1:30,567) nhưng source2710–2790 vẫn có nhiều lượt đánh. Dữ liệu ảnh có bóng2795–2798 đang bay và evt out2800 (1:33,333). Helper hiện tại replay lại đúng `(2513,2906,2717)`: khi không giữ được world point trong sân ở đuôi, nó dùng lần cuối in-court làm ball_end; frontend chặn toàn bộ điểm sau ball_end dù có `ball_visual`. Đây là vấn đề quyết định phạm vi bóng, không chỉ là thiếu màu/vệt trên canvas.

Pha18 (cut10337/5:44,567) và21 (cut11629/6:27,633) cũng có cutoff sớm hơn playback và còn visual points phía sau; source có động tác tiếp diễn quanh cutoff. Xếp **cần audit cú cuối/landing kỹ hơn trước chốt correction**, chưa lấy toàn bộ đuôi đến end_frame làm bóng sống. Pha21 có chuỗi ảnh11630–11636 sau cutoff; pha18 có những visual points không đủ để khẳng định tất cả là bóng thật.

**Không mở rộng đồng loạt các cutoff**: pha13 có bounce ngoài sân7472 và chuỗi bóng nảy tiếp sau7474; nhiều point saucut là bóng đã chết. Pha11 ở6213–6268 là cúi nhặt bóng; pha16 ở9539–9568 cũng có đoạn cúi nhặt, còn9188–9234 là chuẩn bị giao. Các đoạn này không nên được biến thành đường bóng đang thi đấu để tăng coverage.

### Nguyên nhân 3: cơ chế vẽ bảo thủ làm khoảng mất dấu hiện rõ

Renderer chỉ nối trong cùng segment và tối đa6frame (0,20giây tại30fps); đuôi dài14frame (~0,45giây). Dữ liệu `uncertain` cần3detection đủ mạnh trong lịch sử ngắn để qua coarse support; vị trí fit/kalman không được nâng thành quan sát thật. Khi mất lâu, vệt cũ hết tuổi và biến mất; các point rời rạc có thể chỉ hiện marker mà không có đường nối. Đây là lý do dễ cảm thấy đường bóng bật/tắt, nhưng không có cơ sở để bỏ hết guard hoặc nối xuyên khoảng1–2giây.

## Bảng rà soát đủ24pha

Tỷ lệ vệt là sốframe có ít nhất một đoạn line trên **ball bounds đang cho phép**, gồm cả vệt mờ lưu lại; không phải tỷ lệ nhận diện đúng hay thời gian bóng sống. “Khoảng trống” chỉ tính những run ≥10frame; việc không có run trong bảng không có nghĩa mọi frame đều hoàn hảo.

| Pha | Có vệt trong bounds | Nhận định từ mẫu nguồn và dữ liệu |
| --- | ---: | --- |
| 1 | 50,4% | Mất dài0:19,33–0:21,93 khi còn chơi; raw/visual yếu. Đuôi thiếu59overlayframes cần đối chiếu riêng. |
| 2 | 82,3% | Khoảng ngắn0:39,13–0:39,73; thiếu điểm tin cậy, chưa phải mất toàn pha. |
| 3 | 70,7% | Gap dài nhất0:53,33–0:54,33 nằm quanh chuẩn bị/giao; cần tách thời gian chưa bay khi đánh giá. |
| 4 | 84,2% | Gap đầu1:06,00–1:06,53 quanh chuẩn bị giao; các đoạn sau tương đối tốt. |
| 5 | 77,1% | **Cutoff1:30,567 đã xác nhận sớm**; phần trăm trong bounds che mất vấn đề đuôi1:31–1:33. |
| 6 | 62,8% | Mất dữ liệu bóng1:49,50–1:50,93; thêm gap ngắn trước landing đã giữ đúng115,8s. |
| 7 | 75,7% | Mất bóng2:14,33–2:15,77; cutoff cũ đã sửa nhưng lỗ detector còn. |
| 8 | 74,9% | Mất2:43,07–2:44,13; chỉ vài raw points. Đuôi34frame chưa cóoverlay nằm sau ballcut. |
| 9 | 71,3% | Gap3:00,27–3:01,37 gần cuối; mẫu có động tác cúi/nhặt, không quy toàn bộ thành thiếu bóng bay. |
| 10 | 82,7% | Gap đầu3:05,57–3:06,60 quanh vào vị trí/chờ giao. |
| 11 | 60,5% | Gap dài3:27,10–3:28,93 là nhặt bóng; còn đoạn nghỉ trong range, không phục hồi giả thành flight. |
| 12 | 73,0% | Gap đầu3:34,57–3:35,23 quanh chuẩn bị giao; cutoff cuối đã review. |
| 13 | 88,2% | Vệt khá liên tục; source có bounce out7472, không dùng point nảy saucut để kết luận còn chơi. |
| 14 | 82,3% | Các gap lớn nhất~0,43s; có17frame thiếuoverlay ởđuôi saucut. |
| 15 | 87,9% | Không có khoảng trống cảhead/vệt ≥10frame; vẫn có mất ngắn/marker đơn. |
| 16 | 77,8% | Gap5:06,27–5:07,80 là chuẩn bị giao;5:17,97–5:18,93 có nhặt bóng. Không coi cảhai là bóng bay mất. |
| 17 | 55,1% | Đầu pha có chuẩn bị, nhưng **5:28,93–5:30,33 là mất trong lúc đang đánh**. |
| 18 | 78,6% | Phải kiểm cutoff5:44,567 và cú cuối; tỷ lệ khá cao chỉ tính98frame đếncut, bỏ219frame đuôi. |
| 19 | 68,5% | Gap5:57,90–5:58,57 chủ yếu sau điểm/đi vị trí trong mẫu nguồn. |
| 20 | 74,2% | Bounds mới đúng nhưng vẫn thiếu bóng6:11,37–6:12,13; nhận diện người không bảo đảm nhận ra bóng. |
| 21 | 88,5% | Kiểm cutoff6:27,633; có điểm ảnh saucut và động tác near-right. Chưa chốt landing/correction. |
| 22 | 92,8% | Tương đối tốt nhất trong mẫu; không khoảngtrống ≥10frame trong bounds. |
| 23 | 61,5% | Mất6:55,53–6:57,33 khi far/near còn đánh; điểm raw rời rạc, uncertain. |
| 24 | 88,4% | Vệt trong bounds khá tốt;32frame cuối thiếuoverlay saucut, cuốiclip cần xét bóng ra khỏi ảnh. |

## Hướng giải quyết đề nghị, chưa thực hiện

1. **Ưu tiên sửa chính sách cutoff**, bắt đầu bằng ca5 đã có bằng chứng: không coi lần cuối world còn trong sân hoặc lúc bóng bay qua biên là điểm đã kết thúc. Dùng ảnh/terminal/landing và bằng chứng còn lượt trả. Audit riêng18/21; giữ việc tắt bóng sau điểm thật như pha13. Không kéo mọi ball_end đến playback_end.
2. **Phục hồi quan sát ở các khoảng đang chơi** của1/6/7/8/17/20/23 bằng xử lý ảnh theo vùng sân xa và tìm lại sau mất dấu, thử trên snapshot với cấu hình/model hiện có trước. Chỉ giữ tọađộ có ảnh xác nhận, không sửa P1–P4 hoặc bounds để che thiếu detection. Nếu vẫn thất bại, tạo tập gắn nhãn nhỏ có visible/occluded/out-of-frame để đánh giá TrackNet/fine-tune; chưa hứa tăngrecall với phần bóng không nhìn thấy.
3. **Đánh giá guard vẽ bằng GT**: point thật bị đánh uncertain thì cải thiện nguồn/chứng cứ hoặc guard có kiểmchứng. Có thể nối ước lượng ngắn được đánh dấu riêng, nhưng không tăng gap từ0,2 lên1–2giây toàn cục; tránh vẽ xuyên người/lưới hoặc nối nhầm bóng sau điểm.
4. **Nghiệm thu trên cả24pha**: so cùng frame trước/sau, tỷ lệ bỏ sót và falsepositive trên ảnh đã gắn nhãn, thời gian hiện vệt trong lúc bóng thật đang chơi, đúng cutoff, seek/play ở nhiều tốc độ/fullscreen; giữ raw metrics, IDs, các pha/clip khác và có rollback. Không dùng phần trăm vệt tăng làm chứng minh accuracy tăng.

## Giới hạn và trạng thái lỗi

Chưa gắn nhãn từng frame của toànclip, chưa xác định mọi pixel bóng thật hoặc mọi frame bóng ra khỏi ảnh. Các nguồn lớp ảnh và điểm raw có thể có falsepositive; cần GT khi đánh giá model. Chưa xác minh tất cả điều kiện mạng/cache của browser, nhưng replay đầy đủ dữ liệu đã tái hiện lỗi nên đây không chỉ là trạng thái nút bật/tắt.

BUG-0081 (mất quan sát/vệt khi đang chơi) và BUG-0082 (ballcut pha5 sớm) giữ **OPEN**, phục vụ lượt sửa được chỉ đạo sau. X.68 chỉ nghiệm thu việc audit và báo cáo theo yêu cầu người dùng; không thực hiện các hướng giải quyết ở trên.

## Review và kết thúc audit

- `collect.py` mở DB read-only, replay cached API và thu baseline:24pha/12.326entries/8video. `node data/debug/x68/replay.mjs` replay toàn bộ7.093frame bằng mã frontend thật; `source_review.py` tạo144ảnh, đã xem đủ12overview; `detail_sources.py` cùngảnh X.66 đối chiếu các ca thiếu/cutoff tiêu biểu. Không chạy test/build hoặc model vì không thay mã sản phẩm.
- `collect.py --verify` xác nhận **8/8video fingerprints,232hash mã runtime/refine và stat nguồn giữ nguyên**. Tệp `verification.json` ghi `runtime_or_result_mutations=false`. Không đổi `.env`, job, label, overlay, IDs, contact, report hoặc bất kỳ cutoff nào.
- Evidence ignored `data/debug/x68/`:baseline/api/entries/video/replay/states/source-manifest/cutoffs/verification JSON, cácscript chỉaudit vàảnh nguồn. Đãreview mẫu đúng/sai: không coi nhặtbóng pha11/16 hoặc bóngnảy chết saucut pha13 là lỗi phải nối lại.
- Đã đối chiếu số liệu và phạm vi với yêu cầu “đừng sửa vội”. Task hoàn tất phần audit2026-12-09; BUG-0081/0082 vẫnOPEN cóchủđích, không được ghi như đãsửa. [Changelog](../tracking/CHANGELOG.md#x68--báo-cáo-mất-đường-bóng-của-24-pha-chưa-sửa).
