"""Bộ tiền xử lý dữ liệu hành vi khách hàng."""

import logging
import uuid
from datetime import datetime

from behavior_analysis.models import (
    BatchReport,
    BatchResult,
    BehaviorRecord,
    ProcessedRecord,
    ValidationResult,
)

logger = logging.getLogger(__name__)

REQUIRED_FIELDS: list[str] = [
    "event_id",
    "customer_id",
    "action_type",
    "product_id",
    "timestamp",
    "session_id",
]

KNOWN_ACTION_TYPES: list[str] = ["view", "add_to_cart", "purchase", "review"]

KNOWN_PRODUCT_CATEGORIES: list[str] = [
    "electronics", "clothing", "books", "food", "toys",
    "sports", "home", "beauty", "automotive", "garden",
]


class DataPreprocessor:
    """Làm sạch, chuẩn hóa và mã hóa dữ liệu hành vi."""

    def deduplicate(self, records: list[BehaviorRecord]) -> list[BehaviorRecord]:
        """Loại bỏ bản ghi trùng lặp dựa trên (customer_id, action_type, product_id, timestamp).

        Giữ lại bản ghi xuất hiện đầu tiên cho mỗi bộ khóa composite.
        Trả về danh sách mới, không thay đổi danh sách đầu vào.
        """
        seen: set[tuple] = set()
        result: list[BehaviorRecord] = []
        for record in records:
            key = (
                record.customer_id,
                record.action_type,
                record.product_id,
                record.timestamp,
            )
            if key not in seen:
                seen.add(key)
                result.append(record)
        return result

    def validate(self, record: BehaviorRecord) -> ValidationResult:
        """Kiểm tra bản ghi có đầy đủ trường bắt buộc không."""
        missing_fields: list[str] = []
        for field_name in REQUIRED_FIELDS:
            value = getattr(record, field_name, None)
            if value is None:
                missing_fields.append(field_name)
            elif isinstance(value, str) and not value.strip():
                missing_fields.append(field_name)

        is_valid = len(missing_fields) == 0

        if not is_valid:
            logger.warning(
                "Invalid record %s: missing fields %s",
                record.event_id,
                missing_fields,
            )

        return ValidationResult(
            is_valid=is_valid,
            missing_fields=missing_fields,
            record_id=record.event_id,
        )

    def normalize_minmax(
        self, values: list[float], min_val: float, max_val: float
    ) -> list[float]:
        """Chuẩn hóa giá trị số về khoảng [0, 1] bằng Min-Max Scaling.

        Formula: normalized = (value - min_val) / (max_val - min_val)
        Nếu min_val == max_val, trả về danh sách các giá trị 0.0.
        """
        if min_val == max_val:
            return [0.0] * len(values)
        range_val = max_val - min_val
        return [(v - min_val) / range_val for v in values]

    def one_hot_encode(
        self, categories: list[str], known_categories: list[str]
    ) -> list[list[int]]:
        """Mã hóa biến phân loại bằng One-Hot Encoding.

        Với mỗi category trong categories, tạo vector có độ dài len(known_categories).
        Nếu category nằm trong known_categories, đặt giá trị 1 tại chỉ mục tương ứng.
        Nếu category KHÔNG nằm trong known_categories, trả về vector toàn 0 và ghi log cảnh báo.
        """
        num_categories = len(known_categories)
        result: list[list[int]] = []
        for category in categories:
            vector = [0] * num_categories
            if category in known_categories:
                idx = known_categories.index(category)
                vector[idx] = 1
            else:
                logger.warning(
                    "Unknown category '%s' not in known categories %s, using zero vector",
                    category,
                    known_categories,
                )
            result.append(vector)
        return result

    def process_batch(self, records: list[BehaviorRecord]) -> BatchResult:
        """Xử lý một batch dữ liệu: deduplicate → validate → normalize → encode."""
        input_count = len(records)

        # 1. Deduplicate
        deduped = self.deduplicate(records)
        deduplicated_count = input_count - len(deduped)

        # 2. Validate
        valid_records: list[BehaviorRecord] = []
        invalid_records: list[BehaviorRecord] = []
        for record in deduped:
            result = self.validate(record)
            if result.is_valid:
                valid_records.append(record)
            else:
                invalid_records.append(record)

        # 3. Compute missing_field_rates over all deduped records
        missing_field_rates: dict[str, float] = {}
        total_deduped = len(deduped)
        if total_deduped > 0:
            for field_name in REQUIRED_FIELDS:
                missing_count = 0
                for record in deduped:
                    value = getattr(record, field_name, None)
                    if value is None:
                        missing_count += 1
                    elif isinstance(value, str) and not value.strip():
                        missing_count += 1
                missing_field_rates[field_name] = missing_count / total_deduped

        # 4. Normalize product_price and quantity for valid records
        prices = [r.product_price if r.product_price is not None else 0.0 for r in valid_records]
        quantities = [float(r.quantity if r.quantity is not None else 1) for r in valid_records]

        if prices:
            price_min, price_max = min(prices), max(prices)
            normalized_prices = self.normalize_minmax(prices, price_min, price_max)
        else:
            normalized_prices = []

        if quantities:
            qty_min, qty_max = min(quantities), max(quantities)
            normalized_quantities = self.normalize_minmax(quantities, qty_min, qty_max)
        else:
            normalized_quantities = []

        # 5. One-hot encode action_type
        action_types = [r.action_type for r in valid_records]
        action_encoded = self.one_hot_encode(action_types, KNOWN_ACTION_TYPES)

        # 6. One-hot encode product_category (None → "unknown")
        categories = [r.product_category if r.product_category is not None else "unknown" for r in valid_records]
        category_encoded = self.one_hot_encode(categories, KNOWN_PRODUCT_CATEGORIES)

        # 7. Build ProcessedRecord for each valid record
        processed_records: list[ProcessedRecord] = []
        for i, record in enumerate(valid_records):
            processed_records.append(
                ProcessedRecord(
                    event_id=record.event_id,
                    customer_id=record.customer_id,
                    action_type_encoded=action_encoded[i],
                    product_category_encoded=category_encoded[i],
                    product_price_normalized=normalized_prices[i],
                    quantity_normalized=normalized_quantities[i],
                    timestamp=record.timestamp,
                    session_id=record.session_id,
                )
            )

        return BatchResult(
            input_count=input_count,
            valid_count=len(valid_records),
            rejected_count=len(invalid_records),
            deduplicated_count=deduplicated_count,
            missing_field_rates=missing_field_rates,
            processed_records=processed_records,
        )

    def generate_report(self, batch_result: BatchResult) -> BatchReport:
        """Tạo báo cáo thống kê cho batch đã xử lý."""
        return BatchReport(
            batch_id=str(uuid.uuid4()),
            input_count=batch_result.input_count,
            valid_count=batch_result.valid_count,
            rejected_count=batch_result.rejected_count,
            missing_field_rates=dict(batch_result.missing_field_rates),
            created_at=datetime.now(),
        )
