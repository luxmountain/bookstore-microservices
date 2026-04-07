"""Unit tests for EventCollector (Tasks 2.1, 2.2)."""

import hashlib
from datetime import datetime
from unittest.mock import MagicMock

import pytest

from behavior_analysis.event_collector import EventCollector, PII_FIELDS
from behavior_analysis.event_store import EventStore
from behavior_analysis.models import BehaviorEvent, CollectionResult


def _make_event(**overrides) -> BehaviorEvent:
    """Helper to create a valid BehaviorEvent with optional overrides."""
    defaults = {
        "customer_id": "cust123",
        "action_type": "view",
        "product_id": "prod456",
        "timestamp": datetime(2024, 1, 15, 10, 30, 0),
        "session_id": "sess789",
    }
    defaults.update(overrides)
    return BehaviorEvent(**defaults)


# --- Successful collection ---

class TestCollectEventSuccess:
    def test_returns_success_without_store(self):
        collector = EventCollector()
        result = collector.collect_event(_make_event())

        assert result.success is True
        assert result.event_id != ""
        assert result.error is None

    def test_generates_unique_event_ids(self):
        collector = EventCollector()
        ids = {collector.collect_event(_make_event()).event_id for _ in range(10)}
        assert len(ids) == 10

    def test_returns_success_with_store(self):
        store = MagicMock(spec=EventStore)
        collector = EventCollector(store=store)
        result = collector.collect_event(_make_event())

        assert result.success is True
        assert result.event_id != ""
        store.store.assert_called_once()

    def test_store_receives_event_and_event_id(self):
        store = MagicMock(spec=EventStore)
        collector = EventCollector(store=store)
        event = _make_event()
        result = collector.collect_event(event)

        call_args = store.store.call_args
        stored_event = call_args[0][0]
        stored_id = call_args[0][1]

        # The stored event should be anonymized (hashed customer_id)
        assert stored_event.customer_id == _sha256(event.customer_id)
        assert stored_id == result.event_id


# --- Validation failures ---

class TestCollectEventValidation:
    def test_rejects_empty_customer_id(self):
        result = EventCollector().collect_event(_make_event(customer_id=""))
        assert result.success is False
        assert "customer_id" in result.error

    def test_rejects_whitespace_customer_id(self):
        result = EventCollector().collect_event(_make_event(customer_id="   "))
        assert result.success is False
        assert "customer_id" in result.error

    def test_rejects_empty_action_type(self):
        result = EventCollector().collect_event(_make_event(action_type=""))
        assert result.success is False
        assert "action_type" in result.error

    def test_rejects_empty_product_id(self):
        result = EventCollector().collect_event(_make_event(product_id=""))
        assert result.success is False
        assert "product_id" in result.error

    def test_rejects_empty_session_id(self):
        result = EventCollector().collect_event(_make_event(session_id=""))
        assert result.success is False
        assert "session_id" in result.error

    def test_validation_failure_returns_empty_event_id(self):
        result = EventCollector().collect_event(_make_event(customer_id=""))
        assert result.event_id == ""

    def test_reports_multiple_missing_fields(self):
        result = EventCollector().collect_event(
            _make_event(customer_id="", product_id="", session_id="")
        )
        assert result.success is False
        assert "customer_id" in result.error
        assert "product_id" in result.error
        assert "session_id" in result.error


# --- Connection error / retry queue ---

class TestCollectEventRetry:
    def test_connection_error_enqueues_for_retry(self):
        store = MagicMock(spec=EventStore)
        store.store.side_effect = ConnectionError("connection lost")
        collector = EventCollector(store=store)

        event = _make_event()
        result = collector.collect_event(event)

        assert result.success is False
        assert "retry" in result.error.lower()
        assert len(collector._retry_queue) == 1
        assert collector._retry_queue[0] is event

    def test_connection_error_still_returns_event_id(self):
        store = MagicMock(spec=EventStore)
        store.store.side_effect = ConnectionError()
        collector = EventCollector(store=store)

        result = collector.collect_event(_make_event())
        assert result.event_id != ""


# --- Anonymize ---

def _sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


class TestAnonymize:
    def test_hashes_customer_id(self):
        collector = EventCollector()
        event = _make_event(customer_id="cust123")
        result = collector.anonymize(event)

        assert result.customer_id == _sha256("cust123")
        assert result.customer_id != "cust123"

    def test_returns_new_event(self):
        collector = EventCollector()
        event = _make_event()
        result = collector.anonymize(event)

        assert result is not event

    def test_preserves_non_sensitive_fields(self):
        collector = EventCollector()
        event = _make_event(
            action_type="purchase",
            product_id="prod456",
            session_id="sess789",
            timestamp=datetime(2024, 1, 15, 10, 30, 0),
        )
        result = collector.anonymize(event)

        assert result.action_type == "purchase"
        assert result.product_id == "prod456"
        assert result.session_id == "sess789"
        assert result.timestamp == datetime(2024, 1, 15, 10, 30, 0)

    def test_does_not_mutate_original_event(self):
        collector = EventCollector()
        event = _make_event(customer_id="original_id")
        collector.anonymize(event)

        assert event.customer_id == "original_id"

    def test_hashes_pii_in_metadata(self):
        collector = EventCollector()
        event = _make_event(metadata={
            "email": "user@example.com",
            "phone": "123456789",
            "name": "John Doe",
        })
        result = collector.anonymize(event)

        assert result.metadata["email"] == _sha256("user@example.com")
        assert result.metadata["phone"] == _sha256("123456789")
        assert result.metadata["name"] == _sha256("John Doe")

    def test_preserves_non_pii_metadata(self):
        collector = EventCollector()
        event = _make_event(metadata={
            "referrer": "google.com",
            "browser": "Chrome",
        })
        result = collector.anonymize(event)

        assert result.metadata["referrer"] == "google.com"
        assert result.metadata["browser"] == "Chrome"

    def test_handles_none_metadata(self):
        collector = EventCollector()
        event = _make_event(metadata=None)
        result = collector.anonymize(event)

        assert result.metadata is None

    def test_handles_mixed_metadata(self):
        collector = EventCollector()
        event = _make_event(metadata={
            "email": "a@b.com",
            "browser": "Firefox",
            "address": "123 Main St",
        })
        result = collector.anonymize(event)

        assert result.metadata["email"] == _sha256("a@b.com")
        assert result.metadata["address"] == _sha256("123 Main St")
        assert result.metadata["browser"] == "Firefox"

    def test_all_pii_fields_are_hashed(self):
        collector = EventCollector()
        metadata = {field: f"value_{field}" for field in PII_FIELDS}
        event = _make_event(metadata=metadata)
        result = collector.anonymize(event)

        for field in PII_FIELDS:
            assert result.metadata[field] != f"value_{field}"
            assert result.metadata[field] == _sha256(f"value_{field}")

    def test_original_pii_not_in_output(self):
        collector = EventCollector()
        original_id = "sensitive_customer_42"
        event = _make_event(
            customer_id=original_id,
            metadata={"email": "secret@mail.com", "ip_address": "192.168.1.1"},
        )
        result = collector.anonymize(event)

        assert original_id not in result.customer_id
        assert "secret@mail.com" not in str(result.metadata)
        assert "192.168.1.1" not in str(result.metadata)


# --- Task 2.3: Local queue and retry mechanism ---


class TestEnqueueForRetry:
    """Tests for enqueue_for_retry with max queue size enforcement."""

    def test_event_added_to_retry_queue(self):
        collector = EventCollector()
        event = _make_event()
        collector.enqueue_for_retry(event)

        assert collector.retry_queue_size == 1
        assert collector._retry_queue[0] is event

    def test_multiple_events_enqueued(self):
        collector = EventCollector()
        events = [_make_event(customer_id=f"cust{i}") for i in range(5)]
        for e in events:
            collector.enqueue_for_retry(e)

        assert collector.retry_queue_size == 5

    def test_queue_rejects_when_full(self):
        collector = EventCollector(max_retry_queue_size=3)
        for i in range(3):
            collector.enqueue_for_retry(_make_event(customer_id=f"cust{i}"))

        # Queue is now full — this event should be rejected
        collector.enqueue_for_retry(_make_event(customer_id="rejected"))
        assert collector.retry_queue_size == 3

    def test_queue_accepts_after_space_freed(self):
        collector = EventCollector(max_retry_queue_size=2)
        collector.enqueue_for_retry(_make_event(customer_id="a"))
        collector.enqueue_for_retry(_make_event(customer_id="b"))
        assert collector.retry_queue_size == 2

        # Manually free space
        collector._retry_queue.pop(0)
        collector.enqueue_for_retry(_make_event(customer_id="c"))
        assert collector.retry_queue_size == 2

    def test_connection_error_during_collect_enqueues_event(self):
        store = MagicMock(spec=EventStore)
        store.store.side_effect = ConnectionError("down")
        collector = EventCollector(store=store)

        event = _make_event()
        collector.collect_event(event)

        assert collector.retry_queue_size == 1
        assert collector._retry_queue[0] is event


class TestRetryQueueSizeProperty:
    """Tests for the retry_queue_size property."""

    def test_empty_queue(self):
        collector = EventCollector()
        assert collector.retry_queue_size == 0

    def test_reflects_queue_length(self):
        collector = EventCollector()
        for i in range(7):
            collector.enqueue_for_retry(_make_event(customer_id=f"c{i}"))
        assert collector.retry_queue_size == 7


class TestProcessRetryQueue:
    """Tests for process_retry_queue."""

    def test_retries_successfully_when_connection_restored(self):
        store = MagicMock(spec=EventStore)
        # First call fails (during collect_event), subsequent calls succeed
        store.store.side_effect = [ConnectionError("down"), None, None]

        collector = EventCollector(store=store)
        e1 = _make_event(customer_id="cust1")
        e2 = _make_event(customer_id="cust2")

        # collect_event triggers ConnectionError → enqueues e1
        collector.collect_event(e1)
        assert collector.retry_queue_size == 1

        # Manually enqueue e2 as well
        collector.enqueue_for_retry(e2)
        assert collector.retry_queue_size == 2

        # Now store works — process_retry_queue should succeed
        retried = collector.process_retry_queue()
        assert retried == 2
        assert collector.retry_queue_size == 0

    def test_keeps_events_when_connection_still_fails(self):
        store = MagicMock(spec=EventStore)
        store.store.side_effect = ConnectionError("still down")

        collector = EventCollector(store=store)
        collector.enqueue_for_retry(_make_event(customer_id="c1"))
        collector.enqueue_for_retry(_make_event(customer_id="c2"))

        retried = collector.process_retry_queue()
        assert retried == 0
        assert collector.retry_queue_size == 2

    def test_partial_success(self):
        store = MagicMock(spec=EventStore)
        # First event succeeds, second fails
        store.store.side_effect = [None, ConnectionError("partial")]

        collector = EventCollector(store=store)
        collector.enqueue_for_retry(_make_event(customer_id="ok"))
        collector.enqueue_for_retry(_make_event(customer_id="fail"))

        retried = collector.process_retry_queue()
        assert retried == 1
        assert collector.retry_queue_size == 1

    def test_returns_zero_when_queue_empty(self):
        store = MagicMock(spec=EventStore)
        collector = EventCollector(store=store)

        assert collector.process_retry_queue() == 0

    def test_returns_zero_when_no_store(self):
        collector = EventCollector(store=None)
        collector.enqueue_for_retry(_make_event())

        assert collector.process_retry_queue() == 0
        # Events remain in queue since there's no store to retry with
        assert collector.retry_queue_size == 1


# --- Task 2.4: JSON serialization ---

import json


class TestSerializeEvent:
    """Tests for serialize_event."""

    def test_produces_valid_json(self):
        collector = EventCollector()
        event = _make_event()
        result = collector.serialize_event(event)

        parsed = json.loads(result)
        assert isinstance(parsed, dict)

    def test_contains_all_required_fields(self):
        collector = EventCollector()
        event = _make_event()
        parsed = json.loads(collector.serialize_event(event))

        for field in ("customer_id", "action_type", "product_id", "timestamp", "session_id"):
            assert field in parsed

    def test_timestamp_is_iso8601(self):
        collector = EventCollector()
        event = _make_event(timestamp=datetime(2024, 6, 15, 14, 30, 0))
        parsed = json.loads(collector.serialize_event(event))

        assert parsed["timestamp"] == "2024-06-15T14:30:00"

    def test_includes_metadata_dict(self):
        collector = EventCollector()
        event = _make_event(metadata={"browser": "Chrome", "referrer": "google.com"})
        parsed = json.loads(collector.serialize_event(event))

        assert parsed["metadata"] == {"browser": "Chrome", "referrer": "google.com"}

    def test_includes_none_metadata(self):
        collector = EventCollector()
        event = _make_event(metadata=None)
        parsed = json.loads(collector.serialize_event(event))

        assert parsed["metadata"] is None

    def test_handles_special_characters(self):
        collector = EventCollector()
        event = _make_event(
            customer_id='cust"with<special>&chars',
            product_id="prod/with\\slash",
        )
        result = collector.serialize_event(event)
        parsed = json.loads(result)

        assert parsed["customer_id"] == 'cust"with<special>&chars'
        assert parsed["product_id"] == "prod/with\\slash"

    def test_handles_unicode_characters(self):
        collector = EventCollector()
        event = _make_event(customer_id="khách_hàng_01", product_id="sản_phẩm_02")
        result = collector.serialize_event(event)
        parsed = json.loads(result)

        assert parsed["customer_id"] == "khách_hàng_01"
        assert parsed["product_id"] == "sản_phẩm_02"


class TestDeserializeEvent:
    """Tests for deserialize_event."""

    def test_reconstructs_event(self):
        json_str = json.dumps({
            "customer_id": "cust123",
            "action_type": "view",
            "product_id": "prod456",
            "timestamp": "2024-01-15T10:30:00",
            "session_id": "sess789",
            "metadata": None,
        })
        event = EventCollector.deserialize_event(json_str)

        assert event.customer_id == "cust123"
        assert event.action_type == "view"
        assert event.product_id == "prod456"
        assert event.timestamp == datetime(2024, 1, 15, 10, 30, 0)
        assert event.session_id == "sess789"
        assert event.metadata is None

    def test_reconstructs_with_metadata(self):
        json_str = json.dumps({
            "customer_id": "c1",
            "action_type": "purchase",
            "product_id": "p1",
            "timestamp": "2024-03-01T08:00:00",
            "session_id": "s1",
            "metadata": {"browser": "Firefox"},
        })
        event = EventCollector.deserialize_event(json_str)

        assert event.metadata == {"browser": "Firefox"}

    def test_returns_behavior_event_instance(self):
        json_str = json.dumps({
            "customer_id": "c",
            "action_type": "view",
            "product_id": "p",
            "timestamp": "2024-01-01T00:00:00",
            "session_id": "s",
            "metadata": None,
        })
        event = EventCollector.deserialize_event(json_str)
        assert isinstance(event, BehaviorEvent)


class TestSerializationRoundTrip:
    """Tests for serialize → deserialize round trip."""

    def test_round_trip_preserves_all_fields(self):
        collector = EventCollector()
        original = _make_event(
            customer_id="cust_rt",
            action_type="purchase",
            product_id="prod_rt",
            timestamp=datetime(2024, 7, 4, 12, 0, 0),
            session_id="sess_rt",
        )
        restored = EventCollector.deserialize_event(collector.serialize_event(original))

        assert restored.customer_id == original.customer_id
        assert restored.action_type == original.action_type
        assert restored.product_id == original.product_id
        assert restored.timestamp == original.timestamp
        assert restored.session_id == original.session_id

    def test_round_trip_with_metadata(self):
        collector = EventCollector()
        original = _make_event(metadata={"key": "value", "count": "42"})
        restored = EventCollector.deserialize_event(collector.serialize_event(original))

        assert restored.metadata == original.metadata

    def test_round_trip_with_none_metadata(self):
        collector = EventCollector()
        original = _make_event(metadata=None)
        restored = EventCollector.deserialize_event(collector.serialize_event(original))

        assert restored.metadata is None

    def test_round_trip_with_special_characters(self):
        collector = EventCollector()
        original = _make_event(
            customer_id='id"with<special>',
            metadata={"note": "line1\nline2\ttab"},
        )
        restored = EventCollector.deserialize_event(collector.serialize_event(original))

        assert restored.customer_id == original.customer_id
        assert restored.metadata == original.metadata
