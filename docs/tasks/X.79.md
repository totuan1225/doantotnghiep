# X.79 — Làm rõ và chuyển động hóa màn hình đăng nhập/đăng ký

**`IN_REVIEW` · 2026-12-22**

Nguồn yêu cầu: người dùng muốn đưa thiết kế login/signup và animation từ preview vào frontend riêng PickleIQ; form đăng ký cần khác form đăng nhập và hiển thị rõ ở màn hình hẹp.

## Phân tích

- Mục tiêu: đưa ngôn ngữ hình ảnh card trắng/nền xanh, panel cong, bóng pickleball và animation vào màn auth thật, làm signup có phân cấp và nội dung riêng.
- Phạm vi: frontend repo tách riêng `../doadoantotngh2`, component `src/AuthScreen.jsx` cùng CSS mới. Giữ state login/register, validation input, busy/error và lời gọi `api.login`/`api.register` hiện tại. Không đổi backend hoặc API.
- Hiện trạng: React/Vite; AuthScreen dùng inline styles; mode login/register nằm trong một component. Repo frontend có `npm run build`. Màn nội bộ Studio là route khác và không cần sửa.
- Tài liệu tham chiếu: PickleIQ `docs/FRONTEND_GUIDELINES.md`; X.77 ghi nhận frontend split thành repo độc lập `doadoantotngh2` và submodule tại `frontend/`.
- Rủi ro: animation/state CSS có thể che form register ở breakpoint hẹp; CSS phải scoped dưới `.auth-screen` để không ảnh hưởng Studio. Không đổi text/API state ngoài nhu cầu giao diện.

## Kế hoạch

1. Tách markup auth thành panel welcome, login form và signup form có trường theo mode, nhưng giữ nguyên một form submit và API flow.
2. Thêm CSS riêng: panel cong chuyển vị trí theo mode; bóng trang trí và quả bóng đi trên SVG path; form signup có nhãn bước, password hint và CTA khác; bố cục mobile xếp welcome trên form.
3. Chạy `npm.cmd run build` trong frontend repo; review diff và kiểm tra các trạng thái mode/error/busy theo mã.

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| Đăng nhập và đăng ký vẫn gọi đúng API với name/email/password tương ứng; lỗi/busy tiếp tục hiện. | Review submit và JSX theo mode; frontend build. |
| Signup có visual hierarchy và CTA riêng, hiển thị đầy đủ trên mobile. | Review CSS breakpoint và build. |
| Panel cong, bóng và form animation không tác động Studio. | CSS namespace `.auth-screen`; review selector scope. |

- Không có migration hoặc dữ liệu lưu trữ cần khôi phục.
- 2026-12-22: đọc lại component và package, xác nhận frontend repo độc lập và build script; giữ nguyên API/state, thực hiện đúng kế hoạch.

## Nhật ký triển khai

- Đã đọc lại kế hoạch và xác nhận `AuthScreen.jsx` giữ submit/login/register bằng state cục bộ; adapter gửi `{name,email,password}` khi đăng ký và `{email,password}` khi đăng nhập. Giữ nguyên luồng này. Working tree frontend có thay đổi ở các màn Studio khác; không đụng tới các file đó.
- Thay `src/AuthScreen.jsx` bằng bố cục hai trạng thái responsive; thêm `src/auth-screen.css` với panel cong, quả bóng SVG đi đúng path, form stagger, hover và reduced-motion. Không sửa các file Studio hoặc `api.js`.

## Bug

- Chưa ghi nhận bug ngoài phạm vi mới.

## Tự review và bằng chứng

- Review diff: API vẫn nhận đúng payload; state `busy`/`error`, `onAuthenticated`, autocomplete và minLength đăng ký được giữ. CSS auth namespace; breakpoint 760px xếp welcome trên form để form không bị che.
- `npm.cmd run build` tại `doadoantotngh2`: PASS, Vite 5.4.21, 78 modules.
- Chưa có Chrome/Edge để chụp browser; chưa xác nhận bằng mắt sau build. Cần xem tại browser ở viewport desktop và hẹp khi tiện.

## Kết thúc

- Chưa hoàn thành.


