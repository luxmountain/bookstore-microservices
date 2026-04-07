"""EventCollector - Bộ thu thập sự kiện hành vi khách hàng."""

from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime
from uuid import uuid4

from behavior_analysis.event_store import EventStore
from behavior_analysis.models import BehaviorEvent, CollectionResult

REQUIRED_FIELDS = ("customer_id", "action_type", "product_id", "timestamp", "session_id")

PII_FIELDS = frozenset({
    "email", "phone", "name", "address", "ip_address", "ip", "phone_number",
})

logger = logging.getLogger(__name__)

DEFAULT_MAX_RETRY_QUEUE_SIZE = 10_000


class EventCollector:
    """Thu thập sự kiện hành vi từ nền tảng e-commerce."""

    def __init__(
        self,
        store: EventStore | None = None,
        max_retry_queue_size: int = DEFAULT_MAX_RETRY_QUEUE_SIZE,
    ) -> None:
        self._store = store
        self._retry_queue: list[BehaviorEvent] = []
        self._max_retry_queue_size = max_retry_queue_size

    @property
    def retry_queue_size(self) -> int:
        """Trả về số lượng sự kiện hiện tại trong hàng đợi retry."""
        return len(self._retry_queue)

    def collect_event(self, event: BehaviorEvent) -> CollectionResult:
        """Thu thập một sự kiện hành vi.

        - Validate các trường bắt buộc
        - Sinh event_id duy nhất
        - Ẩn danh hóa sự kiện
        - Lưu vào EventStore (nếu có). Nếu lỗi kết nối, đưa vào retry queue.
        - Trả về CollectionResult
        """
        # 1. Validate required fields
        missing = self._validate_required_fields(event)
        if missing:
            return CollectionResult(
                event_id="",
                success=False,
                error=f"Missing required fields: {', '.join(missing)}",
            )

        # 2. Generate unique event_id
        event_id = str(uuid4())

        # 3. Anonymize event
        anonymized = self.anonymize(event)

        # 4. Store event (if store is available)
        if self._store is not None:
            try:
                self._store.store(anonymized, event_id)
            except ConnectionError:
                self.enqueue_for_retry(event)
                return CollectionResult(
                    event_id=event_id,
                    success=False,
                    error="Connection error: event enqueued for retry",
                )

        return CollectionResult(event_id=event_id, success=True)

    @staticmethod
    def _hash_value(value: str) -> str:
        """Hash a string value using SHA-256."""
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    def anonymize(self, event: BehaviorEvent) -> BehaviorEvent:
        """Ẩn danh hóa thông tin cá nhân nhạy cảm.

        - Hash customer_id bằng SHA-256
        - Hash hoặc xóa các trường PII trong metadata
        - Giữ nguyên các trường không nhạy cảm
        - Trả về BehaviorEvent mới (không thay đổi bản gốc)
        """
        anonymized_customer_id = self._hash_value(event.customer_id)

        anonymized_metadata: dict | None = None
        if event.metadata is not None:
            anonymized_metadata = {}
            for key, value in event.metadata.items():
                if key.lower() in PII_FIELDS:
                    anonymized_metadata[key] = self._hash_value(str(value))
                else:
                    anonymized_metadata[key] = value

        return BehaviorEvent(
            customer_id=anonymized_customer_id,
            action_type=event.action_type,
            product_id=event.product_id,
            timestamp=event.timestamp,
            session_id=event.session_id,
            metadata=anonymized_metadata,
        )

    def enqueue_for_retry(self, event: BehaviorEvent) -> None:
        """Đưa sự kiện vào hàng đợi retry khi mất kết nối.

        Nếu hàng đợi đã đạt giới hạn max_retry_queue_size, ghi log cảnh báo
        nghiêm trọng và từ chối sự kiện mới.
        """
        if len(self._retry_queue) >= self._max_retry_queue_size:
            logger.critical(
                "Retry queue is full (%d events). Rejecting new event for customer %s.",
                self._max_retry_queue_size,
                event.customer_id,
            )
            return
        self._retry_queue.append(event)

    def process_retry_queue(self) -> int:
        """Xử lý hàng đợi retry: ẩn danh hóa và lưu lại từng sự kiện.

        Trả về số sự kiện đã gửi lại thành công.
        Sự kiện lưu thất bại sẽ được giữ lại trong hàng đợi.
        """
        if not self._retry_queue or self._store is None:
            return 0

        succeeded = 0
        remaining: list[BehaviorEvent] = []

        for event in self._retry_queue:
            try:
                anonymized = self.anonymize(event)
                event_id = str(uuid4())
                self._store.store(anonymized, event_id)
                succeeded += 1
            except ConnectionError:
                remaining.append(event)

        self._retry_queue = remaining
        return succeeded

    def serialize_event(self, event: BehaviorEvent) -> str:
        """Chuyển đổi BehaviorEvent thành chuỗi JSON.

        Timestamp được serialize theo định dạng ISO 8601.
        Bao gồm tất cả các trường kể cả metadata tùy chọn.
        """
        data = {
            "customer_id": event.customer_id,
            "action_type": event.action_type,
            "product_id": event.product_id,
            "timestamp": event.timestamp.isoformat(),
            "session_id": event.session_id,
            "metadata": event.metadata,
        }
        return json.dumps(data, ensure_ascii=False)

    @classmethod
    def deserialize_event(cls, json_str: str) -> BehaviorEvent:
        """Tái tạo BehaviorEvent từ chuỗi JSON.

        Timestamp được parse từ định dạng ISO 8601.
        """
        data = json.loads(json_str)
        return BehaviorEvent(
            customer_id=data["customer_id"],
            action_type=data["action_type"],
            product_id=data["product_id"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            session_id=data["session_id"],
            metadata=data.get("metadata"),
        )

    @staticmethod
    def _validate_required_fields(event: BehaviorEvent) -> list[str]:
        """Kiểm tra các trường bắt buộc, trả về danh sách trường thiếu/rỗng."""
        missing: list[str] = []
        for field_name in REQUIRED_FIELDS:
            value = getattr(event, field_name, None)
            if value is None:
                missing.append(field_name)
            elif isinstance(value, str) and not value.strip():
                missing.append(field_name)
        return missing
