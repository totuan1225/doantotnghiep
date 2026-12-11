# X.55 — Rút gọn nhãn dưới chân thành P1–P4

Trạng thái: `DONE`, 2026-12-07.

## Phân tích

- Người dùng yêu cầu đổi Player1–4 thành P1–P4. Chỉ thay text trong drawPlayerFootRing của frontend/src/overlayDraw.js; giữ font/padding0,72,vòng/anchor/provenance/ID. Không đổi backend/data hoặc default nội bộ.
- Task lõi giao diện, không dùng repo tham chiếu hoặc đường dẫn pickleball-unified.

## Kế hoạch

1. Đổi template nhãn vàfallback P?,cập nhật expected của fixture có sẵn vàFRONTEND_GUIDELINES.
2. Chạy fixture overlay/build, kiểm tra Chrome frame2144 vàreview diff trước DONE. Không thêmtest mới cho đổi nhãn.

| Tiêu chí | Kiểm tra |
| --- | --- |
| Consumer hiển thị P1–P4 ở dưới chân | Fixture vàChrome |
| Cỡ chữ/vòng/ID giữ nguyên | Diff/fixture |
| Frontend build thành công | npm.cmd run build |

- Không migration. Rollback phần diff text. Bảo toàn thay đổi sẵn có.

## Nhật ký triển khai

- 2026-12-07: ANALYZING → PLAN_READY sau đối chiếu renderer/fixture vàhướng dẫn frontend. Lưu kế hoạch trước code.
- Đọc lại kế hoạch vàhelper trước code;PLAN_READY→IN_PROGRESS. Baseline ignored tạidata/debug/x55/.
- Đổi template thànhP${pid}/P?,cập nhật2expected fixture vàhướng dẫn frontend. Fixture overlay/build PASS;review diff chỉtext,không đổi font/vòng/data. Chuyển IN_REVIEW,xem Chrome bản cuối.

## Bug

- Chưa có bug mới.

## Tự review và bằng chứng

- `node frontend/verify-overlay-draw.mjs` và`npm.cmd run build`:PASS. Review diff riêng baseline chỉ1dòng nhãn runtime;fixture chỉexpected P1/P4,hướng dẫn frontend cập nhật text mới. git diff --check PASS.
- Chrome frame2144 xác nhận đủP1/P2/P3/P4,fonts20/22/18/18px giữ nguyên;default nội bộP1/33px giữ nguyên. Đãxemảnh thật,nhãn gọn dưới vòng. Evidence ignored data/debug/x55/{browser.json,smaller-labels.png}. Không thêmtest mới hoặc sửa dữ liệu.

## Kết thúc

- 2026-12-07: IN_REVIEW→DONE sau kiểmtra browser. [Changelog X.55](../tracking/CHANGELOG.md#x55--rút-gọn-nhãn-dưới-chân-thành-p1p4). Không có bug mới.
