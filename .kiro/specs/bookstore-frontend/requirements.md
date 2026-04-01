# Tài liệu Yêu cầu: BookStore Frontend

## Giới thiệu

Hệ thống BookStore Frontend cung cấp giao diện người dùng cho hệ thống microservice BookStore đã có sẵn. Frontend được xây dựng bằng Next.js, sử dụng shadcn/ui cho các component giao diện và Lucide React cho icon. Hệ thống gồm 2 ứng dụng riêng biệt: Buyer App (dành cho khách hàng mua sách) và Administration App (dành cho nhân viên/quản lý). Cả hai ứng dụng đều kết nối tới backend thông qua API Gateway tại cổng 8000 với xác thực JWT.

## Thuật ngữ

- **Buyer_App**: Ứng dụng Next.js dành cho khách hàng, cung cấp chức năng duyệt sách, giỏ hàng, đặt hàng, đánh giá sách.
- **Admin_App**: Ứng dụng Next.js dành cho nhân viên và quản lý, cung cấp chức năng quản lý sách, danh mục, tài khoản, đơn hàng, đánh giá.
- **API_Client**: Module HTTP client dùng chung để gọi API tới API Gateway, xử lý JWT token và lỗi mạng.
- **Auth_Module**: Module xác thực người dùng, quản lý đăng nhập, đăng ký, lưu trữ và làm mới JWT token.
- **API_Gateway**: Cổng API backend tại port 8000, proxy request tới các microservice và xác thực JWT.
- **JWT_Token**: JSON Web Token dùng cho xác thực stateless giữa frontend và backend.
- **Book_List_Page**: Trang hiển thị danh sách sách cho khách hàng duyệt.
- **Book_Detail_Page**: Trang hiển thị chi tiết một cuốn sách bao gồm thông tin, đánh giá và gợi ý.
- **Cart_Page**: Trang hiển thị giỏ hàng của khách hàng.
- **Checkout_Page**: Trang đặt hàng, chọn phương thức thanh toán và vận chuyển.
- **Order_History_Page**: Trang hiển thị lịch sử đơn hàng của khách hàng.
- **Dashboard_Page**: Trang tổng quan quản trị cho Admin App.
- **shadcn_ui**: Thư viện component UI dựa trên Radix UI và Tailwind CSS.
- **Lucide_React**: Thư viện icon React dùng cho giao diện.

## Yêu cầu

### Yêu cầu 1: Cấu trúc dự án và thiết lập cơ bản

**User Story:** Là một lập trình viên, tôi muốn có 2 ứng dụng Next.js riêng biệt (Buyer và Admin) với cấu hình sẵn shadcn/ui và Lucide React để bắt đầu phát triển giao diện.

#### Tiêu chí chấp nhận

1. THE Buyer_App SHALL là một dự án Next.js độc lập sử dụng App Router, TypeScript, Tailwind CSS, shadcn_ui và Lucide_React.
2. THE Admin_App SHALL là một dự án Next.js độc lập sử dụng App Router, TypeScript, Tailwind CSS, shadcn_ui và Lucide_React.
3. THE Buyer_App SHALL được đặt trong thư mục `bookstore-frontend/buyer-app`.
4. THE Admin_App SHALL được đặt trong thư mục `bookstore-frontend/admin-app`.
5. THE API_Client SHALL được cấu hình để gửi request tới API_Gateway tại địa chỉ `http://localhost:8000`.

### Yêu cầu 2: Xác thực người dùng cho Buyer App

**User Story:** Là một khách hàng, tôi muốn đăng ký tài khoản và đăng nhập để có thể mua sách và quản lý đơn hàng.

#### Tiêu chí chấp nhận

1. WHEN khách hàng truy cập trang đăng ký, THE Buyer_App SHALL hiển thị form đăng ký với các trường: tên, email.
2. WHEN khách hàng gửi form đăng ký hợp lệ, THE Auth_Module SHALL gửi request POST tới `/api/customers/` qua API_Gateway.
3. WHEN API_Gateway trả về thành công, THE Auth_Module SHALL lưu JWT_Token vào bộ nhớ trình duyệt và chuyển hướng tới trang chủ.
4. WHEN khách hàng truy cập trang đăng nhập, THE Buyer_App SHALL hiển thị form đăng nhập với các trường: email, mật khẩu.
5. WHEN khách hàng gửi form đăng nhập hợp lệ, THE Auth_Module SHALL gửi request xác thực tới API_Gateway và lưu JWT_Token khi thành công.
6. IF JWT_Token hết hạn hoặc không hợp lệ, THEN THE Auth_Module SHALL xóa token, chuyển hướng người dùng tới trang đăng nhập.
7. WHILE người dùng chưa đăng nhập, THE Buyer_App SHALL chỉ cho phép truy cập trang duyệt sách và trang chi tiết sách.

### Yêu cầu 3: Duyệt và xem chi tiết sách

**User Story:** Là một khách hàng, tôi muốn duyệt danh sách sách và xem chi tiết từng cuốn sách để quyết định mua hàng.

#### Tiêu chí chấp nhận

1. WHEN khách hàng truy cập Book_List_Page, THE Buyer_App SHALL gửi request GET tới `/api/books/` và hiển thị danh sách sách dưới dạng lưới (grid) với tiêu đề, tác giả, giá và ảnh bìa.
2. WHEN khách hàng nhấn vào một cuốn sách, THE Buyer_App SHALL chuyển tới Book_Detail_Page và gửi request GET tới `/api/books/{id}/` để hiển thị thông tin chi tiết.
3. WHEN Book_Detail_Page được tải, THE Buyer_App SHALL gửi request GET tới `/api/reviews/?book_id={id}` để hiển thị danh sách đánh giá của cuốn sách.
4. WHEN Book_Detail_Page được tải và người dùng đã đăng nhập, THE Buyer_App SHALL gửi request GET tới `/api/recommendations/{customer_id}/` để hiển thị danh sách sách gợi ý.
5. IF API_Gateway trả về lỗi khi tải danh sách sách, THEN THE Buyer_App SHALL hiển thị thông báo lỗi và nút thử lại.

### Yêu cầu 4: Quản lý giỏ hàng

**User Story:** Là một khách hàng, tôi muốn thêm sách vào giỏ hàng, cập nhật số lượng và xóa sản phẩm để chuẩn bị đặt hàng.

#### Tiêu chí chấp nhận

1. WHEN khách hàng nhấn nút "Thêm vào giỏ" trên Book_Detail_Page, THE Buyer_App SHALL gửi request POST tới `/api/cart-items/` với book_id và quantity.
2. WHEN khách hàng truy cập Cart_Page, THE Buyer_App SHALL gửi request GET tới `/api/carts/{customer_id}/` và hiển thị danh sách sản phẩm trong giỏ hàng với tên sách, số lượng và giá.
3. WHEN khách hàng thay đổi số lượng sản phẩm trong giỏ, THE Buyer_App SHALL gửi request PUT tới `/api/cart-items/{id}/` với số lượng mới.
4. WHEN khách hàng nhấn nút xóa sản phẩm khỏi giỏ, THE Buyer_App SHALL gửi request DELETE tới `/api/cart-items/{id}/` và cập nhật giao diện giỏ hàng.
5. IF giỏ hàng trống, THEN THE Cart_Page SHALL hiển thị thông báo giỏ hàng trống và nút chuyển tới trang duyệt sách.
6. THE Cart_Page SHALL hiển thị tổng tiền của tất cả sản phẩm trong giỏ hàng.

### Yêu cầu 5: Đặt hàng

**User Story:** Là một khách hàng, tôi muốn đặt hàng từ giỏ hàng, chọn phương thức thanh toán và vận chuyển để hoàn tất mua sắm.

#### Tiêu chí chấp nhận

1. WHEN khách hàng nhấn nút "Đặt hàng" trên Cart_Page, THE Buyer_App SHALL chuyển tới Checkout_Page hiển thị tóm tắt đơn hàng.
2. THE Checkout_Page SHALL hiển thị form chọn phương thức thanh toán (payment_method) và phương thức vận chuyển (shipping_method).
3. WHEN khách hàng xác nhận đặt hàng, THE Buyer_App SHALL gửi request POST tới `/api/orders/` với customer_id, payment_method và shipping_method.
4. WHEN API_Gateway trả về đơn hàng thành công, THE Buyer_App SHALL hiển thị trang xác nhận đơn hàng với mã đơn và trạng thái.
5. IF API_Gateway trả về lỗi khi tạo đơn hàng, THEN THE Buyer_App SHALL hiển thị thông báo lỗi cụ thể và cho phép khách hàng thử lại.

### Yêu cầu 6: Lịch sử đơn hàng

**User Story:** Là một khách hàng, tôi muốn xem lịch sử đơn hàng để theo dõi trạng thái các đơn hàng đã đặt.

#### Tiêu chí chấp nhận

1. WHEN khách hàng truy cập Order_History_Page, THE Buyer_App SHALL gửi request GET tới `/api/orders/` và hiển thị danh sách đơn hàng với mã đơn, ngày đặt, tổng tiền và trạng thái.
2. WHEN khách hàng nhấn vào một đơn hàng, THE Buyer_App SHALL gửi request GET tới `/api/orders/{id}/` để hiển thị chi tiết đơn hàng bao gồm thông tin thanh toán và vận chuyển.
3. THE Order_History_Page SHALL sắp xếp đơn hàng theo thời gian tạo, đơn mới nhất hiển thị trước.

### Yêu cầu 7: Đánh giá và bình luận sách

**User Story:** Là một khách hàng, tôi muốn đánh giá và bình luận sách để chia sẻ trải nghiệm với người mua khác.

#### Tiêu chí chấp nhận

1. WHEN khách hàng đã đăng nhập xem Book_Detail_Page, THE Buyer_App SHALL hiển thị form đánh giá với trường rating (1-5 sao) và comment.
2. WHEN khách hàng gửi đánh giá hợp lệ, THE Buyer_App SHALL gửi request POST tới `/api/reviews/` với book_id, customer_id, rating và comment.
3. WHEN đánh giá được tạo thành công, THE Buyer_App SHALL cập nhật danh sách đánh giá trên Book_Detail_Page mà không cần tải lại trang.
4. IF khách hàng gửi rating ngoài phạm vi 1-5, THEN THE Buyer_App SHALL hiển thị lỗi validation phía client trước khi gửi request.

### Yêu cầu 8: Gợi ý sách

**User Story:** Là một khách hàng, tôi muốn xem sách được gợi ý để khám phá thêm sách phù hợp với sở thích.

#### Tiêu chí chấp nhận

1. WHEN khách hàng đã đăng nhập truy cập Book_Detail_Page, THE Buyer_App SHALL gửi request GET tới `/api/recommendations/{customer_id}/` và hiển thị danh sách sách gợi ý.
2. THE Buyer_App SHALL hiển thị sách gợi ý dưới dạng carousel hoặc danh sách ngang với tiêu đề, tác giả và giá.
3. IF API_Gateway trả về danh sách gợi ý rỗng, THEN THE Buyer_App SHALL ẩn phần gợi ý sách thay vì hiển thị danh sách trống.

### Yêu cầu 9: Xác thực cho Admin App

**User Story:** Là một nhân viên hoặc quản lý, tôi muốn đăng nhập vào hệ thống quản trị để thực hiện các tác vụ quản lý.

#### Tiêu chí chấp nhận

1. WHEN nhân viên hoặc quản lý truy cập Admin_App, THE Admin_App SHALL hiển thị trang đăng nhập với các trường: email, mật khẩu và lựa chọn vai trò (Staff/Manager).
2. WHEN người dùng chọn vai trò Staff và gửi form đăng nhập, THE Auth_Module SHALL gửi request xác thực tới `/api/staff/` qua API_Gateway.
3. WHEN người dùng chọn vai trò Manager và gửi form đăng nhập, THE Auth_Module SHALL gửi request xác thực tới `/api/managers/` qua API_Gateway.
4. WHEN xác thực thành công, THE Auth_Module SHALL lưu JWT_Token và vai trò người dùng, chuyển hướng tới Dashboard_Page.
5. IF xác thực thất bại, THEN THE Admin_App SHALL hiển thị thông báo lỗi đăng nhập cụ thể.
6. WHILE người dùng chưa đăng nhập, THE Admin_App SHALL chặn truy cập tất cả các trang quản trị và chuyển hướng tới trang đăng nhập.

### Yêu cầu 10: Quản lý sách (Admin)

**User Story:** Là một nhân viên, tôi muốn thêm, sửa, xóa sách trong hệ thống để cập nhật kho sách cho khách hàng.

#### Tiêu chí chấp nhận

1. WHEN nhân viên truy cập trang quản lý sách, THE Admin_App SHALL gửi request GET tới `/api/books/` và hiển thị danh sách sách dưới dạng bảng với các cột: tiêu đề, tác giả, giá, tồn kho, danh mục.
2. WHEN nhân viên nhấn nút "Thêm sách", THE Admin_App SHALL hiển thị form tạo sách với các trường: title, author, price, stock, catalog_id.
3. WHEN nhân viên gửi form tạo sách hợp lệ, THE Admin_App SHALL gửi request POST tới `/api/books/` và cập nhật danh sách sách.
4. WHEN nhân viên nhấn nút "Sửa" trên một cuốn sách, THE Admin_App SHALL hiển thị form chỉnh sửa với dữ liệu hiện tại của sách.
5. WHEN nhân viên gửi form chỉnh sửa sách, THE Admin_App SHALL gửi request PUT tới `/api/books/{id}/` và cập nhật danh sách sách.
6. WHEN nhân viên nhấn nút "Xóa" trên một cuốn sách, THE Admin_App SHALL hiển thị dialog xác nhận trước khi gửi request DELETE tới `/api/books/{id}/`.
7. IF API_Gateway trả về lỗi validation, THEN THE Admin_App SHALL hiển thị lỗi cụ thể bên cạnh trường tương ứng trong form.

### Yêu cầu 11: Quản lý danh mục (Admin)

**User Story:** Là một nhân viên, tôi muốn quản lý danh mục sách để tổ chức sách theo chủ đề.

#### Tiêu chí chấp nhận

1. WHEN nhân viên truy cập trang quản lý danh mục, THE Admin_App SHALL gửi request GET tới `/api/catalogs/` và hiển thị danh sách danh mục dưới dạng bảng với các cột: tên, mô tả.
2. WHEN nhân viên nhấn nút "Thêm danh mục", THE Admin_App SHALL hiển thị form tạo danh mục với các trường: name, description.
3. WHEN nhân viên gửi form tạo danh mục hợp lệ, THE Admin_App SHALL gửi request POST tới `/api/catalogs/` và cập nhật danh sách danh mục.
4. WHEN nhân viên nhấn nút "Sửa" trên một danh mục, THE Admin_App SHALL hiển thị form chỉnh sửa với dữ liệu hiện tại.
5. WHEN nhân viên gửi form chỉnh sửa danh mục, THE Admin_App SHALL gửi request PUT tới `/api/catalogs/{id}/` và cập nhật danh sách.
6. WHEN nhân viên nhấn nút "Xóa" trên một danh mục, THE Admin_App SHALL hiển thị dialog xác nhận trước khi gửi request DELETE tới `/api/catalogs/{id}/`.

### Yêu cầu 12: Quản lý tài khoản nhân viên (Admin)

**User Story:** Là một quản lý, tôi muốn quản lý tài khoản nhân viên để kiểm soát quyền truy cập hệ thống.

#### Tiêu chí chấp nhận

1. WHEN quản lý truy cập trang quản lý nhân viên, THE Admin_App SHALL gửi request GET tới `/api/staff/` và hiển thị danh sách nhân viên dưới dạng bảng với các cột: tên, email, vai trò.
2. WHEN quản lý nhấn nút "Thêm nhân viên", THE Admin_App SHALL hiển thị form tạo nhân viên với các trường: name, email, role.
3. WHEN quản lý gửi form tạo nhân viên hợp lệ, THE Admin_App SHALL gửi request POST tới `/api/staff/` và cập nhật danh sách.
4. WHEN quản lý nhấn nút "Sửa" trên một nhân viên, THE Admin_App SHALL hiển thị form chỉnh sửa với dữ liệu hiện tại.
5. WHEN quản lý gửi form chỉnh sửa nhân viên, THE Admin_App SHALL gửi request PUT tới `/api/staff/{id}/` và cập nhật danh sách.
6. WHEN quản lý nhấn nút "Xóa" trên một nhân viên, THE Admin_App SHALL hiển thị dialog xác nhận trước khi gửi request DELETE tới `/api/staff/{id}/`.
7. IF API_Gateway trả về lỗi email trùng lặp, THEN THE Admin_App SHALL hiển thị thông báo email đã tồn tại.

### Yêu cầu 13: Quản lý tài khoản quản lý (Admin)

**User Story:** Là một quản lý, tôi muốn quản lý tài khoản quản lý khác để duy trì đội ngũ quản trị.

#### Tiêu chí chấp nhận

1. WHEN quản lý truy cập trang quản lý tài khoản quản lý, THE Admin_App SHALL gửi request GET tới `/api/managers/` và hiển thị danh sách quản lý dưới dạng bảng với các cột: tên, email, vai trò.
2. WHEN quản lý nhấn nút "Thêm quản lý", THE Admin_App SHALL hiển thị form tạo quản lý với các trường: name, email, role.
3. WHEN quản lý gửi form tạo quản lý hợp lệ, THE Admin_App SHALL gửi request POST tới `/api/managers/` và cập nhật danh sách.
4. WHEN quản lý nhấn nút "Sửa" trên một quản lý, THE Admin_App SHALL hiển thị form chỉnh sửa với dữ liệu hiện tại.
5. WHEN quản lý gửi form chỉnh sửa quản lý, THE Admin_App SHALL gửi request PUT tới `/api/managers/{id}/` và cập nhật danh sách.
6. WHEN quản lý nhấn nút "Xóa" trên một quản lý, THE Admin_App SHALL hiển thị dialog xác nhận trước khi gửi request DELETE tới `/api/managers/{id}/`.

### Yêu cầu 14: Xem danh sách khách hàng (Admin)

**User Story:** Là một nhân viên hoặc quản lý, tôi muốn xem danh sách khách hàng để hỗ trợ và quản lý người dùng.

#### Tiêu chí chấp nhận

1. WHEN nhân viên truy cập trang danh sách khách hàng, THE Admin_App SHALL gửi request GET tới `/api/customers/` và hiển thị danh sách khách hàng dưới dạng bảng với các cột: tên, email, ngày đăng ký.
2. THE Admin_App SHALL hiển thị danh sách khách hàng ở chế độ chỉ đọc (không cho phép chỉnh sửa hoặc xóa từ Admin_App).

### Yêu cầu 15: Quản lý đơn hàng (Admin)

**User Story:** Là một nhân viên hoặc quản lý, tôi muốn xem và theo dõi đơn hàng để quản lý quy trình bán hàng.

#### Tiêu chí chấp nhận

1. WHEN nhân viên truy cập trang quản lý đơn hàng, THE Admin_App SHALL gửi request GET tới `/api/orders/` và hiển thị danh sách đơn hàng dưới dạng bảng với các cột: mã đơn, customer_id, tổng tiền, trạng thái, ngày tạo.
2. WHEN nhân viên nhấn vào một đơn hàng, THE Admin_App SHALL gửi request GET tới `/api/orders/{id}/` để hiển thị chi tiết đơn hàng.
3. THE Admin_App SHALL gửi request GET tới `/api/payments/{id}/` và `/api/shipments/{id}/` để hiển thị thông tin thanh toán và vận chuyển trong chi tiết đơn hàng.
4. THE Admin_App SHALL sắp xếp đơn hàng theo thời gian tạo, đơn mới nhất hiển thị trước.

### Yêu cầu 16: Kiểm duyệt đánh giá (Admin)

**User Story:** Là một nhân viên hoặc quản lý, tôi muốn xem và quản lý đánh giá sách để đảm bảo chất lượng nội dung.

#### Tiêu chí chấp nhận

1. WHEN nhân viên truy cập trang kiểm duyệt đánh giá, THE Admin_App SHALL gửi request GET tới `/api/reviews/` và hiển thị danh sách đánh giá dưới dạng bảng với các cột: book_id, customer_id, rating, comment, ngày tạo.
2. WHEN nhân viên nhấn nút "Xóa" trên một đánh giá, THE Admin_App SHALL hiển thị dialog xác nhận trước khi gửi request DELETE tới `/api/reviews/{id}/`.

### Yêu cầu 17: Layout và điều hướng chung

**User Story:** Là một người dùng, tôi muốn có giao diện nhất quán với thanh điều hướng rõ ràng để dễ dàng sử dụng ứng dụng.

#### Tiêu chí chấp nhận

1. THE Buyer_App SHALL có layout chung bao gồm header với logo, thanh điều hướng (Trang chủ, Sách, Giỏ hàng, Đơn hàng, Đăng nhập/Đăng xuất) và footer.
2. THE Admin_App SHALL có layout chung bao gồm sidebar điều hướng với các mục: Dashboard, Sách, Danh mục, Nhân viên, Quản lý, Khách hàng, Đơn hàng, Đánh giá.
3. WHILE người dùng đã đăng nhập, THE Buyer_App SHALL hiển thị tên người dùng và nút đăng xuất trên header.
4. WHILE người dùng đã đăng nhập, THE Admin_App SHALL hiển thị tên và vai trò người dùng trên sidebar.
5. THE Buyer_App SHALL sử dụng icon từ Lucide_React cho các mục điều hướng và nút hành động.
6. THE Admin_App SHALL sử dụng icon từ Lucide_React cho các mục sidebar và nút hành động.

### Yêu cầu 18: Xử lý lỗi và trạng thái tải

**User Story:** Là một người dùng, tôi muốn thấy trạng thái tải và thông báo lỗi rõ ràng để biết ứng dụng đang xử lý hoặc gặp sự cố.

#### Tiêu chí chấp nhận

1. WHILE API_Client đang chờ phản hồi từ API_Gateway, THE Buyer_App và Admin_App SHALL hiển thị chỉ báo tải (loading spinner hoặc skeleton).
2. IF API_Gateway trả về lỗi 401 Unauthorized, THEN THE Auth_Module SHALL xóa JWT_Token và chuyển hướng người dùng tới trang đăng nhập.
3. IF API_Gateway trả về lỗi 500 hoặc lỗi mạng, THEN THE Buyer_App và Admin_App SHALL hiển thị thông báo lỗi thân thiện với nút thử lại.
4. IF API_Gateway trả về lỗi 404, THEN THE Buyer_App và Admin_App SHALL hiển thị trang "Không tìm thấy" với nút quay lại.
5. THE API_Client SHALL gắn JWT_Token vào header Authorization cho mọi request tới endpoint `/api/*`.

### Yêu cầu 19: Responsive Design

**User Story:** Là một khách hàng, tôi muốn sử dụng ứng dụng trên nhiều kích thước màn hình để mua sách thuận tiện trên mọi thiết bị.

#### Tiêu chí chấp nhận

1. THE Buyer_App SHALL hiển thị giao diện phù hợp trên màn hình desktop (từ 1024px trở lên), tablet (768px-1023px) và mobile (dưới 768px).
2. WHILE người dùng xem Buyer_App trên mobile, THE Book_List_Page SHALL chuyển từ lưới nhiều cột sang lưới 1-2 cột.
3. WHILE người dùng xem Admin_App trên mobile, THE Admin_App SHALL thu gọn sidebar thành menu hamburger.
