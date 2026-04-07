# Danh sách Tác vụ: Phân tích hành vi khách hàng để tư vấn dịch vụ

## 1. Thiết lập cấu trúc dự án và mô hình dữ liệu
- [x] 1.1 Tạo cấu trúc thư mục dự án và file cấu hình (pyproject.toml hoặc requirements.txt)
- [x] 1.2 Định nghĩa các data models: BehaviorEvent, BehaviorRecord, ValidationResult, BatchResult, BatchReport, ProcessedRecord
- [x] 1.3 Cài đặt và cấu hình thư viện Hypothesis cho property-based testing

## 2. Xây dựng EventCollector (Bộ thu thập dữ liệu)
- [x] 2.1 Triển khai phương thức `collect_event` để thu thập sự kiện hành vi với đầy đủ các trường bắt buộc (customer_id, action_type, product_id, timestamp, session_id)
- [x] 2.2 Triển khai phương thức `anonymize` để ẩn danh hóa thông tin cá nhân nhạy cảm
- [x] 2.3 Triển khai cơ chế hàng đợi cục bộ (local queue) và retry khi mất kết nối
- [x] 2.4 Triển khai serialization sự kiện sang định dạng JSON có cấu trúc
- [x] 2.5 Viết property test cho Property 1: Event collection round trip (Feature: ai-customer-behavior-advisor, Property 1)
- [x] 2.6 Viết property test cho Property 2: Failed events go to retry queue (Feature: ai-customer-behavior-advisor, Property 2)
- [x] 2.7 Viết property test cho Property 3: Anonymization removes PII (Feature: ai-customer-behavior-advisor, Property 3)

## 3. Xây dựng DataPreprocessor (Bộ tiền xử lý)
- [x] 3.1 Triển khai phương thức `deduplicate` loại bỏ bản ghi trùng lặp dựa trên bộ khóa (customer_id, action_type, product_id, timestamp)
- [x] 3.2 Triển khai phương thức `validate` kiểm tra trường bắt buộc và trả về ValidationResult
- [x] 3.3 Triển khai phương thức `normalize_minmax` chuẩn hóa giá trị số về khoảng [0, 1]
- [x] 3.4 Triển khai phương thức `one_hot_encode` mã hóa biến phân loại
- [x] 3.5 Triển khai phương thức `process_batch` kết hợp toàn bộ pipeline tiền xử lý
- [x] 3.6 Triển khai phương thức `generate_report` tạo báo cáo thống kê batch
- [x] 3.7 Viết property test cho Property 4: Deduplication uniqueness & idempotence (Feature: ai-customer-behavior-advisor, Property 4)
- [x] 3.8 Viết property test cho Property 5: Min-Max normalization range (Feature: ai-customer-behavior-advisor, Property 5)
- [x] 3.9 Viết property test cho Property 6: Validation detects missing fields (Feature: ai-customer-behavior-advisor, Property 6)
- [x] 3.10 Viết property test cho Property 7: One-Hot encoding correctness (Feature: ai-customer-behavior-advisor, Property 7)
- [x] 3.11 Viết property test cho Property 8: Batch report consistency (Feature: ai-customer-behavior-advisor, Property 8)

## 4. Xây dựng EventStore và tích hợp
- [x] 4.1 Triển khai EventStore với phương thức `store` và `fetch_batch`
- [x] 4.2 Tích hợp EventCollector → EventStore → DataPreprocessor
- [x] 4.3 Viết unit tests cho tích hợp end-to-end pipeline
- [x] 4.4 Viết unit tests cho các trường hợp biên (batch rỗng, tất cả trùng lặp, tất cả không hợp lệ)
