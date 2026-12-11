# X.52 — Vòng tròn dưới chân kèm nhãn Player 1–4

Trạng thái: `DONE`, 2026-12-07.

## Phân tích

- Người dùng duyệt ảnh xem thử vòng tròn cyan dạng ellipse trên mặt sân, nhãn Player 1–4 ở dưới; yêu cầu áp dụng vào ứng dụng. Thay khung chữ nhật/khung xương/nhãn trên đầu trong VideoPreview dùng cho giao diện người dùng.
- Mã: frontend/src/overlayDraw.js có drawPlayers dùng chung với VideoPlayer nội bộ; VideoPreview gọi renderer với giới hạn frame và prediction hiện có. Bảo toàn mặc định box/skeleton của /testing bằng tùy chọn riêng cho consumer.
- Dùng ID/box/keypoints/provenance đã có. Vị trí vòng lấy hai mắt cá hợp lệ khi đủ tin cậy, fallback đáy box cho thiếu pose hoặc dự đoán/visual tracking. Không suy thêm ID hoặc tạo pose. Không đổi backend, mô hình, ranh giới pha, overlay lưu sẵn, thống kê hoặc video.
- Đây là task lõi giao diện, không dùng mã/model/dữ liệu từ repo tham chiếu và không có đường dẫn pickleball-unified cần ánh xạ. Working tree có nhiều thay đổi sẵn có; lưu baseline ba file định sửa vào data/debug/x52/ để review riêng.

## Kế hoạch

1. Bổ sung markerStyle=foot-ring vào drawPlayers, mặc định giữ skeleton. Vẽ ellipse cyan có nền rất nhẹ theo kích thước người; nhãn Player N trắng trên pill tối viền cyan dưới vòng. Đảm bảo tọa độ hữu hạn, ID1–4, khớp thiếu/confidence thấp fallback box; unknown không gán nhãn giả; estimated giữ nét đứt/alpha phân biệt, giới hạn frame như cũ.
2. Chọn foot-ring ở VideoPreview; giữ nút ẩn tracking, đường bóng, skip/seek, layout/fullscreen và dữ liệu phân tích.
3. Mở rộng fixture overlay hiện có cho kiểu mới: không box/xương, đúng vị trí/vùng nhãn, fallback/provenance/unknown/frame bounds và mặc định nội bộ. Chạy fixture liên quan và npm.cmd run build.
4. Chrome video thật frame1595 và các pha khác: đủ vòng/nhãn theo dữ liệu, phát/tua/ẩn-hiện/toàn màn hình ở viewport800/1440; kiểm tra default renderer và guard/testing, review diff rồi cập nhật hồ sơ/changelog.

| Tiêu chí nghiệm thu | Kiểm tra |
| --- | --- |
| Consumer chỉ có vòng dưới chân và Player N dưới vòng | Fixture render + ảnh Chrome/video thật |
| Tọa độ không lỗi khi thiếu pose/occlusion, không tạo ID giả | Fixture confidence/box/prediction/unknown, audit ảnh |
| Phát/tua/ẩn tracking/fullscreen giữ đúng frame | Chrome + frame-clock/seek fixture |
| /testing giữ kiểu box/skeleton mặc định | Fixture mặc định + route guard và renderer trong browser |
| Có thể chạy production frontend | npm.cmd run build |

- Không migration hoặc ghi dữ liệu người dùng. Rollback chỉ phần diff frontend của task; baseline tại data/debug/x52/.

## Nhật ký triển khai

- 2026-12-07: ANALYZING → PLAN_READY sau đọc AGENTS, FRONTEND_GUIDELINES, renderer/caller/fixtures và ảnh được duyệt. Kế hoạch lưu trước code.
- 2026-12-07: Đọc lại kế hoạch và đối chiếu renderer/caller trước code; PLAN_READY → IN_PROGRESS. Tái sử dụng pill hiện có với placement dưới chân, không thêm component hoặc dependency.
- Bổ sung markerStyle=foot-ring và pill capsule dưới vòng trong overlayDraw; VideoPreview chọn kiểu mới. Ring cyan/nền8%, kích thước theo box/perspective, dùng hai ankle khi hợp lệ; unknown xám không nhãn, estimated giữ nét đứt/alpha. Default skeleton/box của nội bộ giữ nguyên. Cập nhật FRONTEND_GUIDELINES cho hợp đồng hiển thị.
- Fixture overlay mở rộng xác minh geometry, label placement, provenance/fallback, unknown/out-of-range ID, frame limits và data immutability; fixture cũ kiểm tra kiểu mặc định vẫn đạt. 4nodefixtures overlay/integration/clock/seek và npm.cmd run build PASS; overlayfixture/build chạy lại sau hoàn thiện pill capsule PASS.
- Chrome11nhóm đạt: các frame1595/1605/1062, default renderer, toggle, fullscreen,800px,playing,toàn video/ngoài pha vàguard/testing. Đọc diff riêng với baseline bafile, kiểm tra ảnh thật ở1440/800/fullscreen. Chuyển IN_REVIEW để chốt chứng cứ, không phát hiện bug runtime mới.

## Bug

- Chưa phát hiện bug mới.

## Tự review và bằng chứng

- `node frontend/verify-overlay-draw.mjs`, `node frontend/verify-pickleiq-integration.mjs`, `node frontend/verify-video-frame-clock.mjs`, `node frontend/verify-playback-seek.mjs`: PASS.
- `npm.cmd run build`: PASS; không có script lint/formatter trong frontend/package.json, dùng build/fixtures vàgit diff --check cho phần sửa.
- Browser: frame1605 hiện4vòng/4nhãn Player1–4;frame1595 hiện Player1/2 và vòng xám cho detection chưa rõ danh tính, không bịa nhãn cho VĐV sân xa thiếu dữ liệu;frame1062 có3nhãn rõ. Đây là dữ liệu có sẵn, không phải thay đổi nhận diện/model. Default renderer trong browser vẫn4box/51đoạn xương/P1–P4.
- Fullscreen vàviewport800 đều ring/label đúng vị trí dưới chân, không box/skeleton trong consumer. Nút tracking bỏ/tạo lại canvas;phát vàtua cập nhật frame,ngoài pha không vẽ. Guard /testing của learner giữ nguyên; không vượt quyền để mở công cụ nội bộ.
- Ảnh vàlog ignored: data/debug/x52/{frame-1595.png,frame-1605.png,frame-1062.png,fullscreen.png,narrow.png,browser.json}. Phần vòng/nhãn là Canvas từ data thật, không dùng ảnh AI làm lớp phủ. Fonts ngoài không tải trong profile headless nên icon hiện chữ; không sửa UI ngoài phạm vi.
- Lượt browser ban đầu seek đúng biên timestamp có thể nhận frame compositor trước1frame; script cuối seek vào trong frame nguồn, giữ clock app. Fullscreen được kiểm tra bằng thao tác click CDP sau focus, vì lời gọi JS ban đầu bị browser từ chối thiếu kích hoạt; không sửa code app để vượt chính sách trình duyệt.

## Kết thúc

- 2026-12-07: IN_REVIEW → DONE, đủ tiêu chí hiển thị/geometry/interaction/default renderer/build. Không có bug mới của task còn mở.
- [Changelog X.52](../tracking/CHANGELOG.md#x52--vòng-tròn-dưới-chân-và-nhãn-player-14). Frontend dev đang phục vụ bản mới; người dùng tải lại trang để thấy.
- Không chạy lại CV hoặc thay dữ liệu; giới hạn nhận diện gốc vẫn còn ở các frame thiếu/mơ hồ. Phạm vi sửa chỉ trình bày marker, không cam kết đủ4nhãn trong frame chưa nhận diện đủ4người.
