# X.54 — Thu nhỏ chữ Player dưới chân

Trạng thái: `DONE`, 2026-12-07, gồm yêu cầu giảm thêm lần hai.

## Phân tích

- Người dùng muốn chữ Player nhỏ hơn một chút từ ảnh frame2144. Renderer canvas trong frontend/src/overlayDraw.js dùng drawPlayerBadge, nhãn dưới chân có below=true; badge mặc định nội bộ dùng below=false.
- Thu font vàpadding capsule15% riêng nhãn dưới chân. Giữ vòng tròn/anchor/ID vànhãn mặc định nội bộ. Không sửa backend/data/timeline. Đây là chỉnh hiển thị lõi, không dùng repo tham chiếu hoặc đường dẫn pickleball-unified.

## Kế hoạch

1. Dùng hệ số0,85 sau clampfont riêng below=true; giảm padding cùng tỉ lệ để nhãn gọn. Snapshot file trước sửa tại data/debug/x54/.
2. Chạy fixture overlay có sẵn vàbuild; xem Chrome frame2144 để xác nhận chữ nhỏ, vẫn đọc được. Review diff vàghi kết quả.

| Tiêu chí nghiệm thu | Kiểm tra |
| --- | --- |
| Font vàcapsule Player nhỏ hơn khoảng15% | Source diff/Chrome |
| Vòng tròn vàdefault nội bộ giữ nguyên | Diff/fixture overlay |
| Frontend build được | npm.cmd run build |

- Không migration. Rollback phần diff file; bảo toàn thay đổi có sẵn. Không thêmtest mới cho chỉnh kích thước đơn giản.

## Nhật ký triển khai

- Người dùng yêu cầu giảm thêm sau bản0,85. Kế hoạch bổ sung: đổi riêng badgeScale dưới chân0,85→0,72 (nhỏ thêm khoảng15%, còn72% cỡ ban đầu),padding giảm theo;giữvòng/gap/ID/default nội bộ. Chạy fixture/build có sẵn vàxem lại frame2144;không thêmtest mới cho chỉnh1hằng số.
- Đọc lại kế hoạch vàhelper trước code, lưu baseline tạidata/debug/x54-smaller/, chuyển IN_PROGRESS.
- Bản tiếp theo chỉđổi1hằng số0,85→0,72;fixture overlay vàbuild PASS,review diff đạt. Chuyển IN_REVIEW,xem ảnh/fonterender thực tế.
- Nghiệm thu lần hai:Chrome frame2144 cófontPlayer1/2/3/4=20/22/18/18px (trước24/26/21/21px);default nội bộ33px giữ nguyên. Đãxemảnh thực tế tại data/debug/x54-smaller/smaller-labels.png, chữ vàcapsule nhỏ hơn,vòng/anchor không đổi. Fixture overlay/build/diffcheck PASS;IN_REVIEW→DONE. Tổng cỡ nhãn còn72% bản gốc,nhỏ thêm khoảng15% so bản0,85.

- 2026-12-07: ANALYZING → PLAN_READY, đọc AGENTS vàrenderer/kế hoạchX.52; lưu kế hoạch trước code.
- Đọc lại kế hoạch vàdrawPlayerBadge trước sửa; chuyển IN_PROGRESS, dùng hệ số sau clampđể nhãn xa ở mức font tối thiểu cũng nhỏ đi.
- Thêm badgeScale=0,85 riêng below=true, áp dụngfont/padding/capsule. Không đổi vòng/anchor/gap/ID hoặc default nội bộ. Fixture overlay có sẵn vànpm.cmd run build PASS; đọc diff chỉ4dòng helper thay đổi, chuyển IN_REVIEW để xem ảnh thực tế.

## Bug

- Chưa phát hiện bug mới.

## Tự review và bằng chứng

- `node frontend/verify-overlay-draw.mjs` và`npm.cmd run build`: PASS. Diff so baseline chỉthêm badgeScale vàđổi3phép tínhfont/padding;vòng/anchor vàdefault nội bộ không đổi. git diff --check PASS.
- Chrome frame2144: fontPlayer1/2/3/4 hiện24/26/21/21px theo perspective;default nội bộ vẫn33px trong canvas1920px. Đã xemảnhvideo thực,nhãn nhỏ vàgọn hơn,vẫn đọc được. Logảnh ignored data/debug/x54/{browser.json,smaller-labels.png,video-labels.png}. Lượtprobe đầu thiếu num nênkhông ghi P1,truy xuất lại đúng payloadvàfontdefault33px đãxác minh;không sửaapp vì lỗi harness.
- Không thêmtest mới cho chỉnhfont;fixture cũ vàbuild đủ xác minh thay đổi nhỏ. Không phát hiện bug mới.

## Kết thúc

- 2026-12-07: IN_REVIEW → DONE, [Changelog X.54](../tracking/CHANGELOG.md#x54--thu-nhỏ-chữ-player-dưới-chân). Frontend dev đang phục vụ bản mới;không đổi dữ liệu hoặc cần migration.
