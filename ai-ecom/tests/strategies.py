"""Hypothesis strategies cho các data models của hệ thống phân tích hành vi khách hàng."""

from datetime import datetime, timezone

from hypothesis import strategies as st

from behavior_analysis.models import BehaviorEvent, BehaviorRecord

# --- Constants ---

VALID_ACTION_TYPES = ["view", "add_to_cart", "purchase", "review"]

PRODUCT_CATEGORIES = [
    "electronics", "clothing", "books", "food", "toys",
    "sports", "home", "beauty", "automotive", "garden",
]


# --- Primitive strategies ---

customer_ids = st.text(
    alphabet=st.characters(whitelist_categories=("L", "N")),
    min_size=1,
    max_size=20,
)

product_ids = st.text(
    alphabet=st.characters(whitelist_categories=("L", "N")),
    min_size=1,
    max_size=20,
)

session_ids = st.text(
    alphabet=st.characters(whitelist_categories=("L", "N")),
    min_size=1,
    max_size=30,
)

event_ids = st.text(
    alphabet=st.characters(whitelist_categories=("L", "N")),
    min_size=1,
    max_size=30,
)

action_types = st.sampled_from(VALID_ACTION_TYPES)

timestamps = st.datetimes(
    min_value=datetime(2020, 1, 1),
    max_value=datetime(2030, 12, 31),
)


# --- BehaviorEvent strategy ---

@st.composite
def behavior_events(draw):
    """Sinh BehaviorEvent hợp lệ với các trường bắt buộc."""
    return BehaviorEvent(
        customer_id=draw(customer_ids),
        action_type=draw(action_types),
        product_id=draw(product_ids),
        timestamp=draw(timestamps),
        session_id=draw(session_ids),
        metadata=draw(st.none() | st.dictionaries(
            keys=st.text(min_size=1, max_size=10),
            values=st.text(max_size=50),
            max_size=3,
        )),
    )


# --- BehaviorRecord strategy ---

@st.composite
def behavior_records(draw):
    """Sinh BehaviorRecord hợp lệ với các trường bắt buộc và tùy chọn."""
    return BehaviorRecord(
        event_id=draw(event_ids),
        customer_id=draw(customer_ids),
        action_type=draw(action_types),
        product_id=draw(product_ids),
        timestamp=draw(timestamps),
        session_id=draw(session_ids),
        product_price=draw(st.none() | st.floats(min_value=0.01, max_value=10000.0, allow_nan=False)),
        product_category=draw(st.none() | st.sampled_from(PRODUCT_CATEGORIES)),
        quantity=draw(st.none() | st.integers(min_value=1, max_value=100)),
    )


# --- List of BehaviorRecord with optional duplicates ---

@st.composite
def behavior_record_lists(draw, min_size=0, max_size=20):
    """Sinh danh sách BehaviorRecord, có thể chứa bản ghi trùng lặp."""
    records = draw(st.lists(behavior_records(), min_size=min_size, max_size=max_size))

    # Tùy chọn thêm bản ghi trùng lặp
    if records:
        num_duplicates = draw(st.integers(min_value=0, max_value=min(5, len(records))))
        for _ in range(num_duplicates):
            original = draw(st.sampled_from(records))
            records.append(BehaviorRecord(
                event_id=original.event_id,
                customer_id=original.customer_id,
                action_type=original.action_type,
                product_id=original.product_id,
                timestamp=original.timestamp,
                session_id=original.session_id,
                product_price=original.product_price,
                product_category=original.product_category,
                quantity=original.quantity,
            ))

    return records
