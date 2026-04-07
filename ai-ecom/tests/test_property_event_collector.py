"""Property-based tests for EventCollector.

Feature: ai-customer-behavior-advisor
"""

import json

from hypothesis import given, settings

from behavior_analysis.event_collector import EventCollector
from behavior_analysis.models import BehaviorEvent
from tests.strategies import behavior_events


class TestPropertyEventCollectionRoundTrip:
    """Property 1: Event collection round trip.

    For any valid behavior event, when collected and stored as JSON,
    the resulting record must contain all required fields: customer_id,
    action_type, product_id, timestamp, session_id — and their values
    must correspond to the original event.

    **Validates: Requirements 1.1, 1.2**
    """

    @given(event=behavior_events())
    @settings(max_examples=100)
    def test_event_round_trip_preserves_all_required_fields(self, event: BehaviorEvent):
        """Feature: ai-customer-behavior-advisor, Property 1: Event collection round trip"""
        collector = EventCollector()

        # Serialize to JSON
        json_str = collector.serialize_event(event)

        # Deserialize back
        restored = EventCollector.deserialize_event(json_str)

        # All 5 required fields must be present and match the original
        assert restored.customer_id == event.customer_id
        assert restored.action_type == event.action_type
        assert restored.product_id == event.product_id
        assert restored.timestamp == event.timestamp
        assert restored.session_id == event.session_id


class MockFailingEventStore:
    """EventStore mock that always raises ConnectionError on store()."""

    def store(self, event, event_id: str) -> str:
        raise ConnectionError("Simulated connection failure")

    def fetch_batch(self, batch_size: int):
        return []


class TestPropertyFailedEventsRetryQueue:
    """Property 2: Failed events go to retry queue.

    For any behavior event, when the connection to the e-commerce platform
    fails, that event must appear in the local queue and not be lost.

    **Validates: Requirements 1.3**
    """

    @given(event=behavior_events())
    @settings(max_examples=100)
    def test_failed_event_appears_in_retry_queue(self, event: BehaviorEvent):
        """Feature: ai-customer-behavior-advisor, Property 2: Failed events go to retry queue"""
        store = MockFailingEventStore()
        collector = EventCollector(store=store)

        # Collect event — store will raise ConnectionError
        result = collector.collect_event(event)

        # The event must not be lost: it should be in the retry queue
        assert collector.retry_queue_size == 1, (
            f"Expected 1 event in retry queue, got {collector.retry_queue_size}"
        )

        # The queued event must match the original (data not lost)
        queued_event = collector._retry_queue[0]
        assert queued_event.customer_id == event.customer_id
        assert queued_event.action_type == event.action_type
        assert queued_event.product_id == event.product_id
        assert queued_event.timestamp == event.timestamp
        assert queued_event.session_id == event.session_id
        assert queued_event.metadata == event.metadata

        # The result should indicate failure with retry info
        assert result.success is False
        assert result.error is not None


# --- Strategies for Property 3: PII metadata ---

from hypothesis import strategies as st
from tests.strategies import customer_ids, action_types, product_ids, timestamps, session_ids

# PII strategies
_emails = st.from_regex(r"[a-z]{3,8}@[a-z]{3,6}\.(com|org|net)", fullmatch=True)
_phones = st.from_regex(r"\+?\d{7,15}", fullmatch=True)
_names = st.text(
    alphabet=st.characters(whitelist_categories=("L",)),
    min_size=2,
    max_size=20,
)
_addresses = st.text(min_size=5, max_size=60)
_ips = st.tuples(
    st.integers(1, 255), st.integers(0, 255), st.integers(0, 255), st.integers(1, 254),
).map(lambda t: f"{t[0]}.{t[1]}.{t[2]}.{t[3]}")

PII_KEY_STRATEGY_MAP = {
    "email": _emails,
    "phone": _phones,
    "name": _names,
    "address": _addresses,
    "ip_address": _ips,
    "ip": _ips,
    "phone_number": _phones,
}

NON_PII_KEYS = ["browser", "referrer", "campaign", "device", "locale"]


@st.composite
def behavior_events_with_pii(draw):
    """Generate a BehaviorEvent whose metadata contains at least one PII field
    plus optional non-PII fields."""
    # Pick at least 1 PII key, up to all of them
    pii_keys = draw(
        st.lists(
            st.sampled_from(sorted(PII_KEY_STRATEGY_MAP.keys())),
            min_size=1,
            max_size=len(PII_KEY_STRATEGY_MAP),
            unique=True,
        )
    )
    metadata: dict[str, str] = {}
    for key in pii_keys:
        metadata[key] = draw(PII_KEY_STRATEGY_MAP[key])

    # Optionally add non-PII keys
    non_pii_keys = draw(
        st.lists(st.sampled_from(NON_PII_KEYS), min_size=0, max_size=3, unique=True)
    )
    for key in non_pii_keys:
        metadata[key] = draw(st.text(min_size=1, max_size=30))

    return BehaviorEvent(
        customer_id=draw(customer_ids),
        action_type=draw(action_types),
        product_id=draw(product_ids),
        timestamp=draw(timestamps),
        session_id=draw(session_ids),
        metadata=metadata,
    )


class TestPropertyAnonymizationRemovesPII:
    """Property 3: Anonymization removes PII.

    For any behavior event containing sensitive personal information,
    after anonymization, the output record must NOT contain the original
    PII values, and non-sensitive fields must be preserved.

    **Validates: Requirements 1.4**
    """

    @given(event=behavior_events_with_pii())
    @settings(max_examples=100)
    def test_anonymization_removes_pii_and_preserves_non_sensitive(
        self, event: BehaviorEvent
    ):
        """Feature: ai-customer-behavior-advisor, Property 3: Anonymization removes PII"""
        from behavior_analysis.event_collector import PII_FIELDS

        collector = EventCollector()
        anonymized = collector.anonymize(event)

        # 1. Original customer_id must NOT appear in anonymized customer_id
        assert anonymized.customer_id != event.customer_id, (
            "Anonymized customer_id must differ from original"
        )

        # 2. Original PII values from metadata must NOT appear in anonymized metadata
        assert event.metadata is not None
        assert anonymized.metadata is not None

        for key, value in event.metadata.items():
            if key.lower() in PII_FIELDS:
                original_val = str(value)
                anonymized_val = str(anonymized.metadata[key])
                assert anonymized_val != original_val, (
                    f"PII key '{key}' still contains original value '{original_val}'"
                )

        # 3. Non-sensitive fields must be preserved unchanged
        assert anonymized.action_type == event.action_type
        assert anonymized.product_id == event.product_id
        assert anonymized.timestamp == event.timestamp
        assert anonymized.session_id == event.session_id

        # 4. Non-PII metadata keys must be preserved unchanged
        for key, value in event.metadata.items():
            if key.lower() not in PII_FIELDS:
                assert key in anonymized.metadata, (
                    f"Non-PII key '{key}' missing from anonymized metadata"
                )
                assert anonymized.metadata[key] == value, (
                    f"Non-PII key '{key}' value changed after anonymization"
                )
