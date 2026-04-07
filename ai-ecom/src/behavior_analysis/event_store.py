"""EventStore - Lưu trữ sự kiện hành vi trong bộ nhớ."""

from collections import OrderedDict

from behavior_analysis.models import BehaviorEvent, BehaviorRecord


class EventStore:
    """Lưu trữ sự kiện hành vi trong bộ nhớ (in-memory).

    Sử dụng OrderedDict để duy trì thứ tự chèn, cho phép fetch_batch
    trả về bản ghi theo đúng thứ tự lưu trữ.
    """

    def __init__(self) -> None:
        self._records: OrderedDict[str, BehaviorRecord] = OrderedDict()
        self._processed: set[str] = set()

    def store(self, event: BehaviorEvent, event_id: str) -> str:
        """Lưu sự kiện, trả về event_id.

        Chuyển đổi BehaviorEvent thành BehaviorRecord và lưu vào bộ nhớ.
        Bản ghi mới được đánh dấu là chưa xử lý (unprocessed).
        """
        record = BehaviorRecord(
            event_id=event_id,
            customer_id=event.customer_id,
            action_type=event.action_type,
            product_id=event.product_id,
            timestamp=event.timestamp,
            session_id=event.session_id,
        )
        self._records[event_id] = record
        return event_id

    def fetch_batch(self, batch_size: int) -> list[BehaviorRecord]:
        """Lấy batch bản ghi chưa xử lý.

        Trả về tối đa batch_size bản ghi chưa được xử lý, theo thứ tự
        chèn. Các bản ghi trả về sẽ được đánh dấu là đã xử lý.
        """
        batch: list[BehaviorRecord] = []
        for event_id, record in self._records.items():
            if event_id not in self._processed:
                batch.append(record)
                if len(batch) >= batch_size:
                    break

        for record in batch:
            self._processed.add(record.event_id)

        return batch
