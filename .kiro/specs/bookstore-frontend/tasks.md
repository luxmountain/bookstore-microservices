# Nhiệm vụ: BookStore Frontend

## Task 1: Khởi tạo dự án và cấu hình cơ bản

- [x] 1.1 Tạo dự án Next.js Buyer App tại `bookstore-frontend/buyer-app` với App Router, TypeScript, Tailwind CSS
- [x] 1.2 Tạo dự án Next.js Admin App tại `bookstore-frontend/admin-app` với App Router, TypeScript, Tailwind CSS
- [x] 1.3 Cài đặt và cấu hình shadcn/ui cho Buyer App (init, thêm các component cần thiết: Button, Input, Card, Dialog, Table, Select, Textarea, Badge, Skeleton)
- [x] 1.4 Cài đặt và cấu hình shadcn/ui cho Admin App (init, thêm các component cần thiết: Button, Input, Card, Dialog, Table, Select, Textarea, Badge, Skeleton, Sheet)
- [x] 1.5 Cài đặt Lucide React cho cả hai app
- [x] 1.6 Tạo file `lib/types.ts` dùng chung cho cả hai app với các TypeScript interfaces (Book, Customer, Staff, Manager, Catalog, Cart, CartItem, Order, Payment, Shipment, Review, Recommendation)

## Task 2: API Client và Auth Module

- [x] 2.1 Tạo `lib/api-client.ts` cho Buyer App: HTTP client với base URL `http://localhost:8000`, tự động gắn JWT token, xử lý lỗi 401/404/500
- [x] 2.2 Tạo `lib/api-client.ts` cho Admin App: tương tự Buyer App
- [x] 2.3 Tạo `lib/auth.ts` cho Buyer App: register, loginCustomer, getToken, setToken, clearToken, getUser, isAuthenticated
- [x] 2.4 Tạo `lib/auth.ts` cho Admin App: loginAdmin (với role Staff/Manager), getToken, setToken, clearToken, getUser, isAuthenticated
- [x] 2.5 Tạo middleware bảo vệ route cho Buyer App (chỉ cho phép truy cập books khi chưa đăng nhập)
- [x] 2.6 Tạo middleware bảo vệ route cho Admin App (chặn tất cả trang trừ login khi chưa đăng nhập)

## Task 3: Layout và điều hướng Buyer App

- [x] 3.1 Tạo `components/header.tsx`: logo, nav links (Trang chủ, Sách, Giỏ hàng, Đơn hàng, Đăng nhập/Đăng xuất), hiển thị tên user khi đã đăng nhập, icon Lucide
- [x] 3.2 Tạo `components/footer.tsx`: footer cố định
- [x] 3.3 Tạo `app/layout.tsx`: root layout với Header + Footer
- [x] 3.4 Tạo `app/page.tsx`: trang chủ Buyer App

## Task 4: Layout và điều hướng Admin App

- [x] 4.1 Tạo `components/sidebar.tsx`: sidebar điều hướng với các mục (Dashboard, Sách, Danh mục, Nhân viên, Quản lý, Khách hàng, Đơn hàng, Đánh giá), hiển thị tên + vai trò user, icon Lucide, responsive (hamburger trên mobile)
- [x] 4.2 Tạo `app/layout.tsx`: root layout với Sidebar
- [x] 4.3 Tạo `app/page.tsx`: Dashboard Page

## Task 5: Xác thực người dùng

- [x] 5.1 Tạo `app/register/page.tsx` (Buyer App): form đăng ký với trường tên, email
- [x] 5.2 Tạo `app/login/page.tsx` (Buyer App): form đăng nhập với trường email, mật khẩu
- [x] 5.3 Tạo `app/login/page.tsx` (Admin App): form đăng nhập với trường email, mật khẩu, lựa chọn vai trò (Staff/Manager)

## Task 6: Duyệt và xem chi tiết sách (Buyer App)

- [x] 6.1 Tạo `components/book-card.tsx`: card hiển thị sách (title, author, price, ảnh bìa)
- [x] 6.2 Tạo `components/book-grid.tsx`: grid responsive hiển thị danh sách sách (nhiều cột desktop, 1-2 cột mobile)
- [x] 6.3 Tạo `app/books/page.tsx`: Book List Page — gọi GET /api/books/, hiển thị BookGrid, xử lý lỗi với nút thử lại
- [x] 6.4 Tạo `components/review-list.tsx`: danh sách đánh giá
- [x] 6.5 Tạo `components/review-form.tsx`: form đánh giá (rating 1-5 sao, comment), validation rating phía client
- [x] 6.6 Tạo `components/recommendation-list.tsx`: carousel/danh sách ngang sách gợi ý, ẩn khi rỗng
- [x] 6.7 Tạo `app/books/[id]/page.tsx`: Book Detail Page — gọi GET /api/books/{id}/, hiển thị reviews, recommendations (nếu đăng nhập), form đánh giá (nếu đăng nhập)

## Task 7: Giỏ hàng (Buyer App)

- [x] 7.1 Tạo `components/cart-item.tsx`: một dòng sản phẩm trong giỏ (tên sách, số lượng, giá, nút cập nhật/xóa)
- [x] 7.2 Tạo `app/cart/page.tsx`: Cart Page — gọi GET /api/carts/{customer_id}/, hiển thị danh sách CartItem, tổng tiền, nút "Đặt hàng", thông báo giỏ trống khi không có item
- [x] 7.3 Implement thêm vào giỏ: nút "Thêm vào giỏ" trên Book Detail Page gọi POST /api/cart-items/
- [x] 7.4 Implement cập nhật số lượng: gọi PUT /api/cart-items/{id}/
- [x] 7.5 Implement xóa sản phẩm: gọi DELETE /api/cart-items/{id}/

## Task 8: Đặt hàng và lịch sử đơn hàng (Buyer App)

- [x] 8.1 Tạo `app/checkout/page.tsx`: Checkout Page — tóm tắt đơn hàng, form chọn payment_method và shipping_method, nút xác nhận gọi POST /api/orders/
- [x] 8.2 Tạo trang xác nhận đơn hàng thành công (hiển thị mã đơn, trạng thái)
- [x] 8.3 Tạo `components/order-card.tsx`: card tóm tắt đơn hàng
- [x] 8.4 Tạo `app/orders/page.tsx`: Order History Page — gọi GET /api/orders/, hiển thị danh sách OrderCard, sắp xếp mới nhất trước
- [x] 8.5 Tạo `app/orders/[id]/page.tsx`: Order Detail Page — gọi GET /api/orders/{id}/, hiển thị chi tiết đơn hàng

## Task 9: Quản lý sách và danh mục (Admin App)

- [x] 9.1 Tạo `components/data-table.tsx`: bảng dữ liệu dùng chung với columns, data, onEdit, onDelete
- [x] 9.2 Tạo `components/confirm-dialog.tsx`: dialog xác nhận xóa
- [x] 9.3 Tạo `components/entity-form.tsx`: form CRUD dùng chung với fields, initialData, onSubmit, errors
- [x] 9.4 Tạo `app/books/page.tsx` (Admin): quản lý sách — bảng (title, author, price, stock, catalog_id), nút thêm/sửa/xóa, form tạo/chỉnh sửa, hiển thị validation errors
- [x] 9.5 Tạo `app/catalogs/page.tsx` (Admin): quản lý danh mục — bảng (name, description), nút thêm/sửa/xóa, form tạo/chỉnh sửa

## Task 10: Quản lý tài khoản (Admin App)

- [x] 10.1 Tạo `app/staff/page.tsx`: quản lý nhân viên — bảng (name, email, role), nút thêm/sửa/xóa, form tạo/chỉnh sửa, xử lý lỗi email trùng
- [x] 10.2 Tạo `app/managers/page.tsx`: quản lý quản lý — bảng (name, email, role), nút thêm/sửa/xóa, form tạo/chỉnh sửa
- [x] 10.3 Tạo `app/customers/page.tsx`: xem danh sách khách hàng — bảng chỉ đọc (name, email, created_at)

## Task 11: Quản lý đơn hàng và đánh giá (Admin App)

- [x] 11.1 Tạo `app/orders/page.tsx` (Admin): danh sách đơn hàng — bảng (id, customer_id, total_amount, status, created_at), sắp xếp mới nhất trước
- [x] 11.2 Tạo `app/orders/[id]/page.tsx` (Admin): chi tiết đơn hàng — gọi GET /api/orders/{id}/, /api/payments/{id}/, /api/shipments/{id}/
- [x] 11.3 Tạo `app/reviews/page.tsx` (Admin): kiểm duyệt đánh giá — bảng (book_id, customer_id, rating, comment, created_at), nút xóa với dialog xác nhận

## Task 12: Xử lý lỗi và trạng thái tải

- [x] 12.1 Tạo component loading spinner/skeleton dùng chung cho cả hai app
- [x] 12.2 Tạo trang lỗi 404 "Không tìm thấy" cho cả hai app
- [x] 12.3 Tạo component thông báo lỗi với nút "Thử lại" cho lỗi 500/network
- [x] 12.4 Implement xử lý lỗi 401 tự động trong API Client (xóa token, redirect login)

## Task 13: Responsive Design

- [x] 13.1 Implement responsive cho Book_List_Page: grid nhiều cột (desktop) → 1-2 cột (mobile)
- [x] 13.2 Implement responsive cho Admin Sidebar: sidebar đầy đủ (desktop) → hamburger menu (mobile)

## Task 14: Property-Based Tests

- [x] 14.1 Cài đặt fast-check cho cả hai app
- [x] 14.2 ~PBT~ Property 1: API Client gửi đúng request cho mọi thao tác CRUD — generate random entity data và operations, verify HTTP method + endpoint + payload
- [x] 14.3 ~PBT~ Property 2: Auth token round-trip — generate random JWT tokens, verify setToken/getToken round-trip
- [x] 14.4 ~PBT~ Property 3: Token không hợp lệ bị xóa — generate random invalid tokens, simulate 401, verify token cleared
- [x] 14.5 ~PBT~ Property 4: Route protection — generate random protected routes, verify redirect khi chưa đăng nhập
- [x] 14.6 ~PBT~ Property 5: Render entity data hiển thị đầy đủ trường — generate random entity data, verify rendered output chứa đủ trường
- [x] 14.7 ~PBT~ Property 6: Tính toán tổng tiền giỏ hàng — generate random cart items, verify total = sum(price × quantity)
- [x] 14.8 ~PBT~ Property 7: Sắp xếp đơn hàng giảm dần — generate random orders, verify sorted descending by created_at
- [x] 14.9 ~PBT~ Property 8: Validation rating phía client — generate random integers ngoài 1-5, verify rejection
- [x] 14.10 ~PBT~ Property 9: Admin login routing theo vai trò — generate random role selections, verify correct endpoint
- [x] 14.11 ~PBT~ Property 10: JWT token gắn vào mọi API request — generate random paths + tokens, verify Authorization header
- [x] 14.12 ~PBT~ Property 11: Validation error hiển thị đúng trường — generate random error responses, verify field-level display
- [x] 14.13 ~PBT~ Property 12: Hiển thị thông tin người dùng — generate random AuthUser, verify header/sidebar chứa tên + vai trò

## Task 15: Unit Tests

- [x] 15.1 Unit tests cho Auth Module: đăng ký thành công, đăng nhập thành công, xử lý lỗi
- [x] 15.2 Unit tests cho edge cases: giỏ hàng trống, gợi ý rỗng, email trùng lặp, lỗi 500/network, lỗi 404
- [x] 15.3 Unit tests cho UI interactions: dialog xác nhận xóa, đánh giá cập nhật không reload, navigation giữa các trang
