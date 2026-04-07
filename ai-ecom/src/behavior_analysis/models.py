"""Data models cho hệ thống phân tích hành vi khách hàng."""

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class BehaviorEvent:
    """Sự kiện hành vi thô từ nền tảng e-commerce."""

    customer_id: str
    action_type: str  # "view", "add_to_cart", "purchase", "review"
    product_id: str
    timestamp: datetime
    session_id: str
    metadata: dict | None = None


@dataclass
class BehaviorRecord:
    """Bản ghi hành vi đã lưu trữ (đã ẩn danh hóa)."""

    event_id: str
    customer_id: str
    action_type: str
    product_id: str
    timestamp: datetime
    session_id: str
    product_price: float | None = None
    product_category: str | None = None
    quantity: int | None = None


@dataclass
class ValidationResult:
    """Kết quả xác thực bản ghi hành vi."""

    is_valid: bool
    missing_fields: list[str]
    record_id: str


@dataclass
class ProcessedRecord:
    """Bản ghi đã tiền xử lý, sẵn sàng cho mô hình Deep Learning."""

    event_id: str
    customer_id: str
    action_type_encoded: list[int]
    product_category_encoded: list[int]
    product_price_normalized: float
    quantity_normalized: float
    timestamp: datetime
    session_id: str


@dataclass
class BatchResult:
    """Kết quả xử lý một batch dữ liệu."""

    input_count: int
    valid_count: int
    rejected_count: int
    deduplicated_count: int
    missing_field_rates: dict[str, float] = field(default_factory=dict)
    processed_records: list[ProcessedRecord] = field(default_factory=list)


@dataclass
class BatchReport:
    """Báo cáo thống kê cho batch đã xử lý."""

    batch_id: str
    input_count: int
    valid_count: int
    rejected_count: int
    missing_field_rates: dict[str, float]
    created_at: datetime


@dataclass
class CollectionResult:
    """Kết quả thu thập sự kiện từ EventCollector."""

    event_id: str
    success: bool
    error: str | None = None
