# Tài liệu Thiết kế: Phân tích hành vi khách hàng để tư vấn dịch vụ

## Tổng quan

Hệ thống "Phân tích hành vi khách hàng để tư vấn dịch vụ" được thiết kế theo kiến trúc microservices, bao gồm hai pipeline chính:

1. **Pipeline thu thập dữ liệu**: Thu thập sự kiện hành vi khách hàng từ nền tảng e-commerce theo thời gian thực, ẩn danh hóa dữ liệu nhạy cảm, và lưu trữ dưới dạng JSON có cấu trúc.
2. **Pipeline tiền xử lý**: Làm sạch, chuẩn hóa và mã hóa dữ liệu hành vi thô để chuẩn bị cho mô hình Deep Learning.

Hệ thống sử dụng hàng đợi tin nhắn (message queue) để đảm bảo độ tin cậy khi thu thập dữ liệu, và xử lý theo batch cho giai đoạn tiền xử lý. Thiết kế hướng đến khả năng mở rộng (scalability) và chịu lỗi (fault tolerance).

## Kiến trúc

### Sơ đồ kiến trúc tổng thể

```mermaid
graph TB
    subgraph "Nền tảng E-commerce"
        EC[E-commerce Platform]
    end

    subgraph "Pipeline Thu thập"
        EL[Event Listener]
        AN[Anonymizer]
        LQ[Local Queue / Retry]
        ES[Event Store - JSON]
    end

    subgraph "Pipeline Tiền xử lý"
        DD[Deduplicator]
        VL[Validator]
        NM[Normalizer - MinMax]
        OH[One-Hot Encoder]
        RP[Report Generator]
        CS[Clean Data Store]
    end

    EC -->|Sự kiện hành vi| EL
    EL -->|Ẩn danh hóa| AN
    AN --> ES
    EL -.->|Lỗi kết nối| LQ
    LQ -.->|Retry 30s| EL
    ES -->|Batch| DD
    DD --> VL
    VL -->|Hợp lệ| NM
    VL -.->|Không hợp lệ| RP
    NM --> OH
    OH --> CS
    OH --> RP
```

### Luồng dữ liệu

1. Khách hàng tương tác trên e-commerce → Event Listener nhận sự kiện
2. Anonymizer ẩn danh hóa PII → Lưu vào Event Store (JSON)
3. Nếu mất kết nối → Local Queue lưu tạm → Retry mỗi 30 giây
4. Batch processor lấy dữ liệu thô → Deduplicator loại trùng lặp
5. Validator kiểm tra trường bắt buộc → Normalizer chuẩn hóa số
6. One-Hot Encoder mã hóa biến phân loại → Lưu vào Clean Data Store
7. Report Generator tạo báo cáo thống kê cho mỗi batch

## Thành phần và Giao diện

### 1. EventCollector (Bộ thu thập dữ liệu)

**Trách nhiệm**: Thu thập sự kiện hành vi từ nền tảng e-commerce.

```python
class EventCollector:
    def collect_event(self, event: BehaviorEvent) -> CollectionResult:
        """Thu thập một sự kiện hành vi từ e-commerce platform."""
        pass

    def anonymize(self, event: BehaviorEvent) -> BehaviorEvent:
        """Ẩn danh hóa thông tin cá nhân nhạy cảm."""
        pass

    def enqueue_for_retry(self, event: BehaviorEvent) -> None:
        """Đưa sự kiện vào hàng đợi retry khi mất kết nối."""
        pass

    def process_retry_queue(self) -> int:
        """Xử lý hàng đợi retry, trả về số sự kiện đã gửi lại thành công."""
        pass
```

### 2. DataPreprocessor (Bộ tiền xử lý)

**Trách nhiệm**: Làm sạch, chuẩn hóa và mã hóa dữ liệu hành vi.

```python
class DataPreprocessor:
    def deduplicate(self, records: list[BehaviorRecord]) -> list[BehaviorRecord]:
        """Loại bỏ bản ghi trùng lặp dựa trên (customer_id, action_type, product_id, timestamp)."""
        pass

    def validate(self, record: BehaviorRecord) -> ValidationResult:
        """Kiểm tra bản ghi có đầy đủ trường bắt buộc không."""
        pass

    def normalize_minmax(self, values: list[float], min_val: float, max_val: float) -> list[float]:
        """Chuẩn hóa giá trị số về khoảng [0, 1] bằng Min-Max Scaling."""
        pass

    def one_hot_encode(self, categories: list[str], known_categories: list[str]) -> list[list[int]]:
        """Mã hóa biến phân loại bằng One-Hot Encoding."""
        pass

    def process_batch(self, records: list[BehaviorRecord]) -> BatchResult:
        """Xử lý một batch dữ liệu: deduplicate → validate → normalize → encode."""
        pass

    def generate_report(self, batch_result: BatchResult) -> BatchReport:
        """Tạo báo cáo thống kê cho batch đã xử lý."""
        pass
```

### 3. Giao diện giữa các thành phần

```python
# EventCollector → DataPreprocessor
class EventStore:
    def store(self, event: BehaviorEvent) -> str:
        """Lưu sự kiện, trả về event_id."""
        pass

    def fetch_batch(self, batch_size: int) -> list[BehaviorRecord]:
        """Lấy batch bản ghi chưa xử lý."""
        pass
```

## Mô hình Dữ liệu

### BehaviorEvent (Sự kiện hành vi thô)

```python
@dataclass
class BehaviorEvent:
    customer_id: str
    action_type: str          # "view", "add_to_cart", "purchase", "review"
    product_id: str
    timestamp: datetime
    session_id: str
    metadata: dict | None = None  # Dữ liệu bổ sung tùy chọn
```

### BehaviorRecord (Bản ghi hành vi đã lưu trữ)

```python
@dataclass
class BehaviorRecord:
    event_id: str
    customer_id: str          # Đã ẩn danh hóa
    action_type: str
    product_id: str
    timestamp: datetime
    session_id: str
    product_price: float | None = None
    product_category: str | None = None
    quantity: int | None = None
```

### ValidationResult

```python
@dataclass
class ValidationResult:
    is_valid: bool
    missing_fields: list[str]
    record_id: str
```

### BatchResult

```python
@dataclass
class BatchResult:
    input_count: int
    valid_count: int
    rejected_count: int
    deduplicated_count: int
    missing_field_rates: dict[str, float]  # field_name → tỷ lệ thiếu
    processed_records: list[ProcessedRecord]
```

### BatchReport

```python
@dataclass
class BatchReport:
    batch_id: str
    input_count: int
    valid_count: int
    rejected_count: int
    missing_field_rates: dict[str, float]
    created_at: datetime
```

### ProcessedRecord (Bản ghi đã tiền xử lý)

```python
@dataclass
class ProcessedRecord:
    event_id: str
    customer_id: str
    action_type_encoded: list[int]       # One-hot encoded
    product_category_encoded: list[int]  # One-hot encoded
    product_price_normalized: float      # [0, 1]
    quantity_normalized: float           # [0, 1]
    timestamp: datetime
    session_id: str
```


## Thuộc tính Đúng đắn (Correctness Properties)

*Thuộc tính đúng đắn là một đặc điểm hoặc hành vi phải luôn đúng trong mọi lần thực thi hợp lệ của hệ thống — về bản chất là một phát biểu hình thức về những gì hệ thống phải thực hiện. Các thuộc tính này đóng vai trò cầu nối giữa đặc tả dễ đọc cho con người và đảm bảo tính đúng đắn có thể kiểm chứng bằng máy.*

### Property 1: Vòng lặp thu thập sự kiện (Event collection round trip)

*Với bất kỳ* sự kiện hành vi hợp lệ nào, khi thu thập và lưu trữ dưới dạng JSON, bản ghi kết quả phải chứa đầy đủ các trường bắt buộc: customer_id, action_type, product_id, timestamp, session_id — và giá trị của chúng phải tương ứng với sự kiện gốc.

**Validates: Requirements 1.1, 1.2**

### Property 2: Sự kiện lỗi được đưa vào hàng đợi retry

*Với bất kỳ* sự kiện hành vi nào, khi kết nối đến nền tảng e-commerce bị lỗi, sự kiện đó phải xuất hiện trong hàng đợi cục bộ (local queue) và không bị mất dữ liệu.

**Validates: Requirements 1.3**

### Property 3: Ẩn danh hóa loại bỏ PII

*Với bất kỳ* sự kiện hành vi nào chứa thông tin cá nhân nhạy cảm, sau khi ẩn danh hóa, bản ghi đầu ra không được chứa giá trị PII gốc, và các trường không nhạy cảm phải được giữ nguyên.

**Validates: Requirements 1.4**

### Property 4: Loại bỏ trùng lặp đảm bảo tính duy nhất và tính lũy đẳng

*Với bất kỳ* danh sách bản ghi hành vi nào, sau khi loại bỏ trùng lặp: (a) không có hai bản ghi nào chia sẻ cùng bộ khóa (customer_id, action_type, product_id, timestamp), và (b) áp dụng loại bỏ trùng lặp lần thứ hai phải cho kết quả giống hệt lần đầu (tính lũy đẳng).

**Validates: Requirements 2.1**

### Property 5: Chuẩn hóa Min-Max đảm bảo khoảng giá trị

*Với bất kỳ* danh sách giá trị số có ít nhất 2 phần tử khác nhau, sau khi chuẩn hóa Min-Max: (a) tất cả giá trị đầu ra nằm trong khoảng [0, 1], (b) giá trị nhỏ nhất ánh xạ thành 0, và (c) giá trị lớn nhất ánh xạ thành 1.

**Validates: Requirements 2.2**

### Property 6: Xác thực phát hiện đúng các trường bắt buộc bị thiếu

*Với bất kỳ* bản ghi hành vi nào bị thiếu ít nhất một trường bắt buộc, bộ xác thực phải đánh dấu bản ghi đó là không hợp lệ và danh sách missing_fields phải chứa chính xác các trường bị thiếu.

**Validates: Requirements 2.3**

### Property 7: One-Hot Encoding đảm bảo tính đúng đắn

*Với bất kỳ* giá trị phân loại thuộc tập danh mục đã biết, vector one-hot encoded phải có: (a) độ dài bằng số danh mục, (b) đúng một phần tử có giá trị 1, (c) tất cả phần tử còn lại có giá trị 0, và (d) vị trí của phần tử 1 tương ứng đúng với chỉ mục của danh mục đó.

**Validates: Requirements 2.4**

### Property 8: Báo cáo thống kê batch nhất quán

*Với bất kỳ* batch dữ liệu đầu vào nào, báo cáo thống kê phải thỏa mãn: (a) input_count bằng số bản ghi đầu vào thực tế, (b) valid_count + rejected_count bằng số bản ghi sau khi loại trùng lặp, và (c) tỷ lệ thiếu dữ liệu cho mỗi trường phải bằng số bản ghi thiếu trường đó chia cho tổng số bản ghi.

**Validates: Requirements 2.5**

## Xử lý Lỗi

| Tình huống lỗi | Xử lý | Thành phần |
|---|---|---|
| Mất kết nối e-commerce | Lưu sự kiện vào hàng đợi cục bộ, retry mỗi 30 giây | EventCollector |
| Sự kiện thiếu trường bắt buộc | Đánh dấu không hợp lệ, ghi log chi tiết, đưa vào báo cáo | DataPreprocessor |
| Bản ghi trùng lặp | Loại bỏ tự động dựa trên bộ khóa composite | DataPreprocessor |
| Giá trị số ngoài phạm vi hợp lý | Ghi log cảnh báo, vẫn chuẩn hóa theo Min-Max | DataPreprocessor |
| Danh mục không nằm trong tập đã biết | Ghi log cảnh báo, sử dụng vector zero hoặc thêm danh mục "unknown" | DataPreprocessor |
| Lỗi serialization JSON | Ghi log lỗi, bỏ qua sự kiện, tăng bộ đếm lỗi | EventCollector |
| Hàng đợi retry đầy | Ghi log cảnh báo nghiêm trọng, từ chối sự kiện mới cho đến khi hàng đợi giảm tải | EventCollector |

## Chiến lược Kiểm thử

### Phương pháp kiểm thử kép

Hệ thống sử dụng kết hợp hai phương pháp kiểm thử bổ trợ lẫn nhau:

**Unit Tests** — Kiểm thử các ví dụ cụ thể, trường hợp biên và điều kiện lỗi:
- Kiểm thử sự kiện cụ thể với dữ liệu mẫu đã biết
- Kiểm thử trường hợp biên: batch rỗng, tất cả bản ghi trùng lặp, tất cả bản ghi thiếu trường
- Kiểm thử tích hợp giữa EventCollector và DataPreprocessor qua EventStore
- Kiểm thử lỗi kết nối và cơ chế retry

**Property-Based Tests** — Kiểm thử các thuộc tính phổ quát trên nhiều đầu vào ngẫu nhiên:
- Sử dụng thư viện **Hypothesis** (Python) cho property-based testing
- Mỗi property test chạy tối thiểu **100 iterations**
- Mỗi test phải tham chiếu đến property tương ứng trong tài liệu thiết kế
- Định dạng tag: **Feature: ai-customer-behavior-advisor, Property {number}: {property_text}**
- Mỗi thuộc tính đúng đắn (Correctness Property) được triển khai bằng **đúng một** property-based test

### Danh sách Property Tests

| Property | Mô tả | Generator |
|---|---|---|
| Property 1 | Event collection round trip | Random BehaviorEvent với các trường hợp lệ |
| Property 2 | Failed events go to retry queue | Random BehaviorEvent + simulated connection failure |
| Property 3 | Anonymization removes PII | Random BehaviorEvent với PII data ngẫu nhiên |
| Property 4 | Deduplication uniqueness & idempotence | Random list[BehaviorRecord] với duplicates ngẫu nhiên |
| Property 5 | Min-Max normalization range | Random list[float] với ít nhất 2 giá trị khác nhau |
| Property 6 | Validation detects missing fields | Random BehaviorRecord với trường bị xóa ngẫu nhiên |
| Property 7 | One-Hot encoding correctness | Random category từ tập danh mục đã biết |
| Property 8 | Batch report consistency | Random list[BehaviorRecord] với mix hợp lệ/không hợp lệ/trùng lặp |
