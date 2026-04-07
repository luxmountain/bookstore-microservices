"""Smoke test để xác nhận Hypothesis đã cài đặt và cấu hình đúng."""

from hypothesis import given, settings

from tests.strategies import behavior_events, behavior_records, behavior_record_lists


@given(event=behavior_events())
def test_behavior_event_strategy_generates_valid_events(event):
    """Xác nhận strategy BehaviorEvent sinh dữ liệu hợp lệ."""
    assert event.customer_id
    assert event.action_type in ("view", "add_to_cart", "purchase", "review")
    assert event.product_id
    assert event.timestamp is not None
    assert event.session_id


@given(record=behavior_records())
def test_behavior_record_strategy_generates_valid_records(record):
    """Xác nhận strategy BehaviorRecord sinh dữ liệu hợp lệ."""
    assert record.event_id
    assert record.customer_id
    assert record.action_type in ("view", "add_to_cart", "purchase", "review")
    assert record.product_id
    assert record.timestamp is not None
    assert record.session_id


@given(records=behavior_record_lists(min_size=1, max_size=10))
def test_behavior_record_list_strategy_generates_lists(records):
    """Xác nhận strategy danh sách BehaviorRecord sinh danh sách không rỗng."""
    assert len(records) >= 1
    for record in records:
        assert record.event_id
        assert record.action_type in ("view", "add_to_cart", "purchase", "review")
