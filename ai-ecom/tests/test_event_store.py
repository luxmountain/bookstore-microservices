"""Unit tests cho EventStore."""

from datetime import datetime

from behavior_analysis.event_store import EventStore
from behavior_analysis.models import BehaviorEvent


def _make_event(
    customer_id: str = "cust1",
    action_type: str = "view",
    product_id: str = "prod1",
    timestamp: datetime | None = None,
    session_id: str = "sess1",
) -> BehaviorEvent:
    """Tạo BehaviorEvent mẫu cho testing."""
    return BehaviorEvent(
        customer_id=customer_id,
        action_type=action_type,
        product_id=product_id,
        timestamp=timestamp or datetime(2024, 1, 1, 12, 0, 0),
        session_id=session_id,
    )


class TestEventStoreStoreAndRetrieve:
    """Test store và fetch_batch cơ bản."""

    def test_store_and_retrieve_single_event(self) -> None:
        store = EventStore()
        event = _make_event()
        store.store(event, "evt-1")

        batch = store.fetch_batch(10)

        assert len(batch) == 1
        record = batch[0]
        assert record.event_id == "evt-1"
        assert record.customer_id == event.customer_id
        assert record.action_type == event.action_type
        assert record.product_id == event.product_id
        assert record.timestamp == event.timestamp
        assert record.session_id == event.session_id

    def test_store_returns_event_id(self) -> None:
        store = EventStore()
        event = _make_event()

        result = store.store(event, "my-id-123")

        assert result == "my-id-123"

    def test_store_multiple_and_fetch_batch(self) -> None:
        store = EventStore()
        events = [
            (_make_event(customer_id=f"cust{i}"), f"evt-{i}")
            for i in range(5)
        ]
        for event, eid in events:
            store.store(event, eid)

        batch = store.fetch_batch(10)

        assert len(batch) == 5
        assert [r.event_id for r in batch] == [f"evt-{i}" for i in range(5)]


class TestEventStoreFetchBatchProcessing:
    """Test fetch_batch xử lý trạng thái processed/unprocessed."""

    def test_fetch_batch_returns_only_unprocessed(self) -> None:
        store = EventStore()
        for i in range(4):
            store.store(_make_event(customer_id=f"cust{i}"), f"evt-{i}")

        # Lần fetch đầu: lấy 2 bản ghi
        first = store.fetch_batch(2)
        assert len(first) == 2
        assert [r.event_id for r in first] == ["evt-0", "evt-1"]

        # Lần fetch thứ hai: chỉ lấy bản ghi chưa xử lý
        second = store.fetch_batch(10)
        assert len(second) == 2
        assert [r.event_id for r in second] == ["evt-2", "evt-3"]

    def test_fetch_batch_respects_batch_size_limit(self) -> None:
        store = EventStore()
        for i in range(10):
            store.store(_make_event(customer_id=f"cust{i}"), f"evt-{i}")

        batch = store.fetch_batch(3)

        assert len(batch) == 3

    def test_fetch_batch_returns_empty_when_no_unprocessed(self) -> None:
        store = EventStore()
        store.store(_make_event(), "evt-1")

        # Fetch tất cả
        store.fetch_batch(10)

        # Không còn bản ghi chưa xử lý
        batch = store.fetch_batch(10)
        assert batch == []

    def test_fetch_batch_empty_store(self) -> None:
        store = EventStore()

        batch = store.fetch_batch(10)

        assert batch == []

    def test_fetch_batch_preserves_insertion_order(self) -> None:
        store = EventStore()
        ids = ["z-last", "a-first", "m-middle"]
        for eid in ids:
            store.store(_make_event(customer_id=eid), eid)

        batch = store.fetch_batch(10)

        assert [r.event_id for r in batch] == ids
