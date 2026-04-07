# Tài liệu Yêu cầu

## Giới thiệu

Hệ thống "Phân tích hành vi khách hàng để tư vấn dịch vụ" là một ứng dụng AI tích hợp trong nền tảng thương mại điện tử (e-commerce). Hệ thống bao gồm các thành phần chính: mô hình Deep Learning phân tích hành vi khách hàng (model_behavior), cơ sở tri thức (Knowledge Base) cho tư vấn, hệ thống chat tư vấn dựa trên RAG (Retrieval-Augmented Generation), và tích hợp triển khai trong hệ thống e-commerce. Mục tiêu là cung cấp trải nghiệm tư vấn cá nhân hóa, giúp khách hàng tìm được sản phẩm/dịch vụ phù hợp dựa trên hành vi mua sắm và tương tác của họ.

## Bảng thuật ngữ

- **Hệ_thống**: Toàn bộ ứng dụng "Phân tích hành vi khách hàng để tư vấn dịch vụ" bao gồm tất cả các thành phần con
- **Model_Behavior**: Mô hình Deep Learning được huấn luyện để phân tích và dự đoán hành vi khách hàng
- **Bộ_thu_thập_dữ_liệu**: Thành phần chịu trách nhiệm thu thập dữ liệu hành vi khách hàng từ nền tảng e-commerce
- **Bộ_tiền_xử_lý**: Thành phần xử lý và chuẩn hóa dữ liệu thô trước khi đưa vào mô hình
- **Knowledge_Base**: Cơ sở tri thức chứa thông tin sản phẩm, dịch vụ, chính sách và quy tắc tư vấn
- **RAG_Engine**: Thành phần Retrieval-Augmented Generation kết hợp truy xuất tri thức và sinh văn bản để tư vấn
- **Chat_Advisor**: Giao diện chat tư vấn cho khách hàng tương tác với hệ thống
- **API_Gateway**: Cổng API quản lý giao tiếp giữa hệ thống AI và nền tảng e-commerce
- **Hồ_sơ_hành_vi**: Tập hợp dữ liệu hành vi của một khách hàng bao gồm lịch sử duyệt web, lịch sử mua hàng, tương tác sản phẩm
- **Embedding**: Vector biểu diễn số học của văn bản hoặc dữ liệu hành vi trong không gian nhiều chiều
- **Vector_Store**: Kho lưu trữ các embedding vector phục vụ tìm kiếm tương đồng
- **Nền_tảng_E_commerce**: Hệ thống thương mại điện tử hiện có mà hệ thống AI tích hợp vào

## Yêu cầu

### Yêu cầu 1: Thu thập dữ liệu hành vi khách hàng

**Câu chuyện người dùng:** Là quản trị viên hệ thống, tôi muốn thu thập dữ liệu hành vi khách hàng từ nền tảng e-commerce, để có dữ liệu đầu vào cho mô hình phân tích hành vi.

#### Tiêu chí chấp nhận

1. WHEN khách hàng thực hiện hành động trên Nền_tảng_E_commerce (xem sản phẩm, thêm vào giỏ hàng, mua hàng, đánh giá), THE Bộ_thu_thập_dữ_liệu SHALL ghi nhận sự kiện đó kèm theo mã khách hàng, loại hành động, mã sản phẩm và thời gian thực hiện.
2. THE Bộ_thu_thập_dữ_liệu SHALL lưu trữ dữ liệu hành vi theo định dạng có cấu trúc (JSON) với các trường bắt buộc: customer_id, action_type, product_id, timestamp, session_id.
3. IF Bộ_thu_thập_dữ_liệu không thể kết nối đến Nền_tảng_E_commerce, THEN THE Bộ_thu_thập_dữ_liệu SHALL lưu trữ sự kiện vào hàng đợi cục bộ và thử gửi lại sau mỗi 30 giây.
4. WHEN dữ liệu hành vi được thu thập, THE Bộ_thu_thập_dữ_liệu SHALL ẩn danh hóa thông tin cá nhân nhạy cảm trước khi lưu trữ vào cơ sở dữ liệu phân tích.
5. THE Bộ_thu_thập_dữ_liệu SHALL xử lý tối thiểu 1000 sự kiện hành vi mỗi giây trong điều kiện tải bình thường.

### Yêu cầu 2: Tiền xử lý dữ liệu hành vi

**Câu chuyện người dùng:** Là kỹ sư dữ liệu, tôi muốn dữ liệu hành vi được chuẩn hóa và làm sạch, để mô hình Deep Learning có thể học hiệu quả từ dữ liệu chất lượng cao.

#### Tiêu chí chấp nhận

1. WHEN dữ liệu hành vi thô được nhận, THE Bộ_tiền_xử_lý SHALL loại bỏ các bản ghi trùng lặp dựa trên tổ hợp customer_id, action_type, product_id và timestamp.
2. WHEN dữ liệu hành vi thô được nhận, THE Bộ_tiền_xử_lý SHALL chuẩn hóa các giá trị số (giá sản phẩm, số lượng) về khoảng [0, 1] bằng phương pháp Min-Max Scaling.
3. IF bản ghi hành vi thiếu trường bắt buộc, THEN THE Bộ_tiền_xử_lý SHALL đánh dấu bản ghi đó là không hợp lệ và ghi log chi tiết lỗi.
4. THE Bộ_tiền_xử_lý SHALL mã hóa các biến phân loại (loại sản phẩm, loại hành động) bằng phương pháp One-Hot Encoding.
5. WHEN quá trình tiền xử lý hoàn tất cho một batch dữ liệu, THE Bộ_tiền_xử_lý SHALL tạo báo cáo thống kê bao gồm: số bản ghi đầu vào, số bản ghi hợp lệ, số bản ghi bị loại, và tỷ lệ dữ liệu thiếu theo từng trường.
