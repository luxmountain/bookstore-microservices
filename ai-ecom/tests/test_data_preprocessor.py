"""Unit tests cho DataPreprocessor — phương thức deduplicate và validate."""

from datetime import datetime

import pytest

from behavior_analysis.data_preprocessor import DataPreprocessor, REQUIRED_FIELDS
from behavior_analysis.models import BehaviorRecord, ValidationResult


@pytest.fixture
def preprocessor() -> DataPreprocessor:
    return DataPreprocessor()


def _make_record(
    customer_id: str = "C001",
    action_type: str = "view",
    product_id: str = "P001",
    timestamp: datetime | None = None,
    event_id: str = "E001",
    session_id: str = "S001",
) -> BehaviorRecord:
    return BehaviorRecord(
        event_id=event_id,
        customer_id=customer_id,
        action_type=action_type,
        product_id=product_id,
        timestamp=timestamp or datetime(2024, 1, 1, 12, 0, 0),
        session_id=session_id,
    )


class TestDeduplicateEmpty:
    """Danh sách rỗng trả về danh sách rỗng."""

    def test_empty_list(self, preprocessor: DataPreprocessor) -> None:
        result = preprocessor.deduplicate([])
        assert result == []


class TestDeduplicateNoDuplicates:
    """Không có bản ghi trùng lặp — trả về tất cả bản ghi."""

    def test_unique_records_returned(self, preprocessor: DataPreprocessor) -> None:
        records = [
            _make_record(customer_id="C001", product_id="P001"),
            _make_record(customer_id="C002", product_id="P002", event_id="E002"),
        ]
        result = preprocessor.deduplicate(records)
        assert len(result) == 2

    def test_does_not_mutate_input(self, preprocessor: DataPreprocessor) -> None:
        records = [
            _make_record(customer_id="C001"),
            _make_record(customer_id="C002", event_id="E002"),
        ]
        original_len = len(records)
        preprocessor.deduplicate(records)
        assert len(records) == original_len


class TestDeduplicateRemovesDuplicates:
    """Bản ghi trùng lặp bị loại bỏ, giữ bản ghi đầu tiên."""

    def test_exact_duplicates_removed(self, preprocessor: DataPreprocessor) -> None:
        ts = datetime(2024, 1, 1, 12, 0, 0)
        first = _make_record(event_id="E001", customer_id="C001", product_id="P001", timestamp=ts)
        duplicate = _make_record(event_id="E002", customer_id="C001", product_id="P001", timestamp=ts)
        result = preprocessor.deduplicate([first, duplicate])
        assert len(result) == 1
        assert result[0].event_id == "E001"

    def test_keeps_first_occurrence(self, preprocessor: DataPreprocessor) -> None:
        ts = datetime(2024, 6, 15, 10, 30, 0)
        records = [
            _make_record(event_id="first", customer_id="C1", action_type="view", product_id="P1", timestamp=ts),
            _make_record(event_id="second", customer_id="C1", action_type="view", product_id="P1", timestamp=ts),
            _make_record(event_id="third", customer_id="C1", action_type="view", product_id="P1", timestamp=ts),
        ]
        result = preprocessor.deduplicate(records)
        assert len(result) == 1
        assert result[0].event_id == "first"


class TestDeduplicateCompositeKey:
    """Bộ khóa composite — cùng customer_id nhưng khác action_type KHÔNG phải trùng lặp."""

    def test_different_action_type_not_duplicate(self, preprocessor: DataPreprocessor) -> None:
        ts = datetime(2024, 1, 1, 12, 0, 0)
        r1 = _make_record(customer_id="C001", action_type="view", product_id="P001", timestamp=ts, event_id="E1")
        r2 = _make_record(customer_id="C001", action_type="purchase", product_id="P001", timestamp=ts, event_id="E2")
        result = preprocessor.deduplicate([r1, r2])
        assert len(result) == 2

    def test_different_product_id_not_duplicate(self, preprocessor: DataPreprocessor) -> None:
        ts = datetime(2024, 1, 1, 12, 0, 0)
        r1 = _make_record(customer_id="C001", action_type="view", product_id="P001", timestamp=ts, event_id="E1")
        r2 = _make_record(customer_id="C001", action_type="view", product_id="P002", timestamp=ts, event_id="E2")
        result = preprocessor.deduplicate([r1, r2])
        assert len(result) == 2

    def test_different_timestamp_not_duplicate(self, preprocessor: DataPreprocessor) -> None:
        r1 = _make_record(
            customer_id="C001", action_type="view", product_id="P001",
            timestamp=datetime(2024, 1, 1, 12, 0, 0), event_id="E1",
        )
        r2 = _make_record(
            customer_id="C001", action_type="view", product_id="P001",
            timestamp=datetime(2024, 1, 1, 12, 0, 1), event_id="E2",
        )
        result = preprocessor.deduplicate([r1, r2])
        assert len(result) == 2

    def test_different_customer_id_not_duplicate(self, preprocessor: DataPreprocessor) -> None:
        ts = datetime(2024, 1, 1, 12, 0, 0)
        r1 = _make_record(customer_id="C001", action_type="view", product_id="P001", timestamp=ts, event_id="E1")
        r2 = _make_record(customer_id="C002", action_type="view", product_id="P001", timestamp=ts, event_id="E2")
        result = preprocessor.deduplicate([r1, r2])
        assert len(result) == 2


# ---------------------------------------------------------------------------
# Tests cho phương thức validate
# ---------------------------------------------------------------------------


class TestValidateValidRecord:
    """Bản ghi hợp lệ trả về is_valid=True với missing_fields rỗng."""

    def test_valid_record(self, preprocessor: DataPreprocessor) -> None:
        record = _make_record()
        result = preprocessor.validate(record)
        assert result.is_valid is True
        assert result.missing_fields == []
        assert result.record_id == record.event_id


class TestValidateMissingOneField:
    """Bản ghi thiếu một trường trả về is_valid=False với trường đó trong missing_fields."""

    def test_missing_customer_id(self, preprocessor: DataPreprocessor) -> None:
        record = _make_record(customer_id=None)  # type: ignore[arg-type]
        result = preprocessor.validate(record)
        assert result.is_valid is False
        assert result.missing_fields == ["customer_id"]

    def test_missing_session_id(self, preprocessor: DataPreprocessor) -> None:
        record = _make_record(session_id=None)  # type: ignore[arg-type]
        result = preprocessor.validate(record)
        assert result.is_valid is False
        assert result.missing_fields == ["session_id"]


class TestValidateMissingMultipleFields:
    """Bản ghi thiếu nhiều trường liệt kê tất cả trong missing_fields."""

    def test_missing_two_fields(self, preprocessor: DataPreprocessor) -> None:
        record = _make_record(customer_id=None, action_type=None)  # type: ignore[arg-type]
        result = preprocessor.validate(record)
        assert result.is_valid is False
        assert "customer_id" in result.missing_fields
        assert "action_type" in result.missing_fields
        assert len(result.missing_fields) == 2


class TestValidateEmptyStringFields:
    """Chuỗi rỗng được coi là thiếu trường."""

    def test_empty_string_customer_id(self, preprocessor: DataPreprocessor) -> None:
        record = _make_record(customer_id="")
        result = preprocessor.validate(record)
        assert result.is_valid is False
        assert "customer_id" in result.missing_fields

    def test_empty_string_product_id(self, preprocessor: DataPreprocessor) -> None:
        record = _make_record(product_id="")
        result = preprocessor.validate(record)
        assert result.is_valid is False
        assert "product_id" in result.missing_fields


class TestValidateWhitespaceOnlyFields:
    """Chuỗi chỉ chứa khoảng trắng được coi là thiếu trường."""

    def test_whitespace_only_action_type(self, preprocessor: DataPreprocessor) -> None:
        record = _make_record(action_type="   ")
        result = preprocessor.validate(record)
        assert result.is_valid is False
        assert "action_type" in result.missing_fields

    def test_tab_only_event_id(self, preprocessor: DataPreprocessor) -> None:
        record = _make_record(event_id="\t")
        result = preprocessor.validate(record)
        assert result.is_valid is False
        assert "event_id" in result.missing_fields


class TestValidateRecordId:
    """record_id trong kết quả phải khớp với event_id của bản ghi."""

    def test_record_id_matches_event_id(self, preprocessor: DataPreprocessor) -> None:
        record = _make_record(event_id="EVT-42")
        result = preprocessor.validate(record)
        assert result.record_id == "EVT-42"

    def test_record_id_for_invalid_record(self, preprocessor: DataPreprocessor) -> None:
        record = _make_record(event_id="EVT-99", customer_id=None)  # type: ignore[arg-type]
        result = preprocessor.validate(record)
        assert result.record_id == "EVT-99"


# ---------------------------------------------------------------------------
# Tests cho phương thức normalize_minmax
# ---------------------------------------------------------------------------


class TestNormalizeMinmaxBasic:
    """Chuẩn hóa cơ bản: [0, 50, 100] với min=0, max=100 → [0.0, 0.5, 1.0]."""

    def test_basic_normalization(self, preprocessor: DataPreprocessor) -> None:
        result = preprocessor.normalize_minmax([0, 50, 100], min_val=0, max_val=100)
        assert result == [0.0, 0.5, 1.0]


class TestNormalizeMinmaxAllSameValues:
    """Tất cả giá trị giống nhau → trả về danh sách 0.0."""

    def test_all_same_values(self, preprocessor: DataPreprocessor) -> None:
        result = preprocessor.normalize_minmax([5, 5, 5], min_val=5, max_val=5)
        assert result == [0.0, 0.0, 0.0]


class TestNormalizeMinmaxNegativeValues:
    """Giá trị âm được chuẩn hóa đúng."""

    def test_negative_values(self, preprocessor: DataPreprocessor) -> None:
        result = preprocessor.normalize_minmax([-10, 0, 10], min_val=-10, max_val=10)
        assert result == [0.0, 0.5, 1.0]


class TestNormalizeMinmaxSingleValue:
    """Danh sách một phần tử với min == max → [0.0]."""

    def test_single_value(self, preprocessor: DataPreprocessor) -> None:
        result = preprocessor.normalize_minmax([42], min_val=42, max_val=42)
        assert result == [0.0]


class TestNormalizeMinmaxEmptyList:
    """Danh sách rỗng trả về danh sách rỗng."""

    def test_empty_list(self, preprocessor: DataPreprocessor) -> None:
        result = preprocessor.normalize_minmax([], min_val=0, max_val=100)
        assert result == []


class TestNormalizeMinmaxMinMaxMapping:
    """Giá trị nhỏ nhất ánh xạ thành 0, lớn nhất ánh xạ thành 1."""

    def test_min_maps_to_zero(self, preprocessor: DataPreprocessor) -> None:
        result = preprocessor.normalize_minmax([10, 20, 30], min_val=10, max_val=30)
        assert result[0] == 0.0

    def test_max_maps_to_one(self, preprocessor: DataPreprocessor) -> None:
        result = preprocessor.normalize_minmax([10, 20, 30], min_val=10, max_val=30)
        assert result[2] == 1.0


# ---------------------------------------------------------------------------
# Tests cho phương thức one_hot_encode
# ---------------------------------------------------------------------------

KNOWN_ACTIONS = ["view", "add_to_cart", "purchase", "review"]


class TestOneHotEncodeSingleCategory:
    """Một category đơn lẻ được mã hóa đúng."""

    def test_single_known_category(self, preprocessor: DataPreprocessor) -> None:
        result = preprocessor.one_hot_encode(["view"], KNOWN_ACTIONS)
        assert result == [[1, 0, 0, 0]]

    def test_single_last_category(self, preprocessor: DataPreprocessor) -> None:
        result = preprocessor.one_hot_encode(["review"], KNOWN_ACTIONS)
        assert result == [[0, 0, 0, 1]]


class TestOneHotEncodeMultipleCategories:
    """Nhiều categories được mã hóa đúng."""

    def test_multiple_categories(self, preprocessor: DataPreprocessor) -> None:
        result = preprocessor.one_hot_encode(["view", "purchase"], KNOWN_ACTIONS)
        assert result == [[1, 0, 0, 0], [0, 0, 1, 0]]

    def test_all_known_categories(self, preprocessor: DataPreprocessor) -> None:
        result = preprocessor.one_hot_encode(KNOWN_ACTIONS, KNOWN_ACTIONS)
        assert len(result) == 4
        for i, vec in enumerate(result):
            assert vec[i] == 1
            assert sum(vec) == 1


class TestOneHotEncodeUnknownCategory:
    """Category không nằm trong known_categories trả về zero vector."""

    def test_unknown_category_returns_zero_vector(self, preprocessor: DataPreprocessor) -> None:
        result = preprocessor.one_hot_encode(["unknown_action"], KNOWN_ACTIONS)
        assert result == [[0, 0, 0, 0]]

    def test_mix_known_and_unknown(self, preprocessor: DataPreprocessor) -> None:
        result = preprocessor.one_hot_encode(["view", "unknown"], KNOWN_ACTIONS)
        assert result[0] == [1, 0, 0, 0]
        assert result[1] == [0, 0, 0, 0]


class TestOneHotEncodeEmptyCategories:
    """Danh sách categories rỗng trả về danh sách rỗng."""

    def test_empty_categories(self, preprocessor: DataPreprocessor) -> None:
        result = preprocessor.one_hot_encode([], KNOWN_ACTIONS)
        assert result == []


class TestOneHotEncodeVectorLength:
    """Độ dài vector phải bằng số known_categories."""

    def test_vector_length_matches_known(self, preprocessor: DataPreprocessor) -> None:
        known = ["a", "b", "c"]
        result = preprocessor.one_hot_encode(["a"], known)
        assert len(result[0]) == 3

    def test_vector_length_single_known(self, preprocessor: DataPreprocessor) -> None:
        result = preprocessor.one_hot_encode(["x"], ["x"])
        assert len(result[0]) == 1
        assert result[0] == [1]


class TestOneHotEncodePositionCorrectness:
    """Vị trí của 1 phải tương ứng đúng với chỉ mục category."""

    def test_position_matches_index(self, preprocessor: DataPreprocessor) -> None:
        known = ["a", "b", "c", "d"]
        for i, cat in enumerate(known):
            result = preprocessor.one_hot_encode([cat], known)
            assert result[0][i] == 1, f"Expected 1 at index {i} for category '{cat}'"
            assert sum(result[0]) == 1, f"Expected exactly one 1 for category '{cat}'"


# ---------------------------------------------------------------------------
# Tests cho phương thức process_batch
# ---------------------------------------------------------------------------

from behavior_analysis.data_preprocessor import KNOWN_ACTION_TYPES, KNOWN_PRODUCT_CATEGORIES
from behavior_analysis.models import BatchResult


def _make_full_record(
    event_id: str = "E001",
    customer_id: str = "C001",
    action_type: str = "view",
    product_id: str = "P001",
    timestamp: datetime | None = None,
    session_id: str = "S001",
    product_price: float | None = 100.0,
    product_category: str | None = "electronics",
    quantity: int | None = 2,
) -> BehaviorRecord:
    return BehaviorRecord(
        event_id=event_id,
        customer_id=customer_id,
        action_type=action_type,
        product_id=product_id,
        timestamp=timestamp or datetime(2024, 1, 1, 12, 0, 0),
        session_id=session_id,
        product_price=product_price,
        product_category=product_category,
        quantity=quantity,
    )


class TestProcessBatchEmpty:
    """Batch rỗng trả về zero counts."""

    def test_empty_batch(self, preprocessor: DataPreprocessor) -> None:
        result = preprocessor.process_batch([])
        assert result.input_count == 0
        assert result.valid_count == 0
        assert result.rejected_count == 0
        assert result.deduplicated_count == 0
        assert result.missing_field_rates == {}
        assert result.processed_records == []


class TestProcessBatchAllValid:
    """Batch với tất cả bản ghi hợp lệ."""

    def test_all_valid_counts(self, preprocessor: DataPreprocessor) -> None:
        records = [
            _make_full_record(event_id="E1", customer_id="C1", product_price=50.0, quantity=1),
            _make_full_record(event_id="E2", customer_id="C2", product_id="P002", product_price=150.0, quantity=3),
        ]
        result = preprocessor.process_batch(records)
        assert result.input_count == 2
        assert result.valid_count == 2
        assert result.rejected_count == 0
        assert result.deduplicated_count == 0
        assert len(result.processed_records) == 2

    def test_all_valid_normalized_prices(self, preprocessor: DataPreprocessor) -> None:
        records = [
            _make_full_record(event_id="E1", product_price=50.0, customer_id="C1"),
            _make_full_record(event_id="E2", product_price=150.0, customer_id="C2", product_id="P002"),
        ]
        result = preprocessor.process_batch(records)
        prices = [r.product_price_normalized for r in result.processed_records]
        assert min(prices) == 0.0
        assert max(prices) == 1.0

    def test_all_valid_action_encoded(self, preprocessor: DataPreprocessor) -> None:
        records = [
            _make_full_record(event_id="E1", action_type="purchase", customer_id="C1"),
        ]
        result = preprocessor.process_batch(records)
        encoded = result.processed_records[0].action_type_encoded
        assert len(encoded) == len(KNOWN_ACTION_TYPES)
        assert encoded[KNOWN_ACTION_TYPES.index("purchase")] == 1
        assert sum(encoded) == 1

    def test_all_valid_category_encoded(self, preprocessor: DataPreprocessor) -> None:
        records = [
            _make_full_record(event_id="E1", product_category="books", customer_id="C1"),
        ]
        result = preprocessor.process_batch(records)
        encoded = result.processed_records[0].product_category_encoded
        assert len(encoded) == len(KNOWN_PRODUCT_CATEGORIES)
        assert encoded[KNOWN_PRODUCT_CATEGORIES.index("books")] == 1
        assert sum(encoded) == 1

    def test_none_category_encoded_as_unknown(self, preprocessor: DataPreprocessor) -> None:
        records = [
            _make_full_record(event_id="E1", product_category=None, customer_id="C1"),
        ]
        result = preprocessor.process_batch(records)
        encoded = result.processed_records[0].product_category_encoded
        # "unknown" is not in KNOWN_PRODUCT_CATEGORIES → zero vector
        assert sum(encoded) == 0


class TestProcessBatchMixedValidInvalid:
    """Batch với hỗn hợp bản ghi hợp lệ và không hợp lệ."""

    def test_mixed_counts(self, preprocessor: DataPreprocessor) -> None:
        records = [
            _make_full_record(event_id="E1", customer_id="C1"),
            _make_full_record(event_id="E2", customer_id=None),  # type: ignore[arg-type]
            _make_full_record(event_id="E3", customer_id="C3", product_id="P003"),
        ]
        result = preprocessor.process_batch(records)
        assert result.input_count == 3
        assert result.valid_count == 2
        assert result.rejected_count == 1
        assert len(result.processed_records) == 2

    def test_invalid_records_not_in_processed(self, preprocessor: DataPreprocessor) -> None:
        records = [
            _make_full_record(event_id="E1", customer_id="C1"),
            _make_full_record(event_id="E2", customer_id=None),  # type: ignore[arg-type]
        ]
        result = preprocessor.process_batch(records)
        event_ids = [r.event_id for r in result.processed_records]
        assert "E1" in event_ids
        assert "E2" not in event_ids


class TestProcessBatchWithDuplicates:
    """Batch với bản ghi trùng lặp."""

    def test_duplicates_counted(self, preprocessor: DataPreprocessor) -> None:
        ts = datetime(2024, 1, 1, 12, 0, 0)
        records = [
            _make_full_record(event_id="E1", customer_id="C1", action_type="view", product_id="P1", timestamp=ts),
            _make_full_record(event_id="E2", customer_id="C1", action_type="view", product_id="P1", timestamp=ts),
            _make_full_record(event_id="E3", customer_id="C2", action_type="purchase", product_id="P2", timestamp=ts),
        ]
        result = preprocessor.process_batch(records)
        assert result.input_count == 3
        assert result.deduplicated_count == 1
        assert result.valid_count == 2
        assert len(result.processed_records) == 2

    def test_duplicates_keep_first(self, preprocessor: DataPreprocessor) -> None:
        ts = datetime(2024, 1, 1, 12, 0, 0)
        records = [
            _make_full_record(event_id="E1", customer_id="C1", action_type="view", product_id="P1", timestamp=ts),
            _make_full_record(event_id="E2", customer_id="C1", action_type="view", product_id="P1", timestamp=ts),
        ]
        result = preprocessor.process_batch(records)
        assert result.processed_records[0].event_id == "E1"


class TestProcessBatchMissingFieldRates:
    """Tính toán missing_field_rates chính xác."""

    def test_no_missing_fields(self, preprocessor: DataPreprocessor) -> None:
        records = [
            _make_full_record(event_id="E1", customer_id="C1"),
            _make_full_record(event_id="E2", customer_id="C2", product_id="P002"),
        ]
        result = preprocessor.process_batch(records)
        for field_name in REQUIRED_FIELDS:
            assert result.missing_field_rates[field_name] == 0.0

    def test_some_missing_fields(self, preprocessor: DataPreprocessor) -> None:
        records = [
            _make_full_record(event_id="E1", customer_id="C1"),
            _make_full_record(event_id="E2", customer_id=None),  # type: ignore[arg-type]
        ]
        result = preprocessor.process_batch(records)
        assert result.missing_field_rates["customer_id"] == 0.5
        assert result.missing_field_rates["event_id"] == 0.0

    def test_all_missing_one_field(self, preprocessor: DataPreprocessor) -> None:
        records = [
            _make_full_record(event_id="E1", customer_id=None),  # type: ignore[arg-type]
            _make_full_record(event_id="E2", customer_id=None),  # type: ignore[arg-type]
        ]
        result = preprocessor.process_batch(records)
        assert result.missing_field_rates["customer_id"] == 1.0


# ---------------------------------------------------------------------------
# Tests cho phương thức generate_report
# ---------------------------------------------------------------------------

from behavior_analysis.models import BatchReport


class TestGenerateReportCounts:
    """Report phải có input_count, valid_count, rejected_count chính xác."""

    def test_counts_match_batch_result(self, preprocessor: DataPreprocessor) -> None:
        batch_result = BatchResult(
            input_count=10,
            valid_count=7,
            rejected_count=3,
            deduplicated_count=0,
            missing_field_rates={"customer_id": 0.3},
            processed_records=[],
        )
        report = preprocessor.generate_report(batch_result)
        assert report.input_count == 10
        assert report.valid_count == 7
        assert report.rejected_count == 3


class TestGenerateReportMissingFieldRates:
    """Report phải có missing_field_rates chính xác."""

    def test_missing_field_rates_copied(self, preprocessor: DataPreprocessor) -> None:
        rates = {"customer_id": 0.2, "event_id": 0.0, "action_type": 0.5}
        batch_result = BatchResult(
            input_count=10,
            valid_count=5,
            rejected_count=5,
            deduplicated_count=0,
            missing_field_rates=rates,
            processed_records=[],
        )
        report = preprocessor.generate_report(batch_result)
        assert report.missing_field_rates == rates


class TestGenerateReportBatchId:
    """Report phải có batch_id không rỗng."""

    def test_batch_id_non_empty(self, preprocessor: DataPreprocessor) -> None:
        batch_result = BatchResult(
            input_count=1,
            valid_count=1,
            rejected_count=0,
            deduplicated_count=0,
        )
        report = preprocessor.generate_report(batch_result)
        assert report.batch_id
        assert len(report.batch_id) > 0

    def test_batch_id_unique(self, preprocessor: DataPreprocessor) -> None:
        batch_result = BatchResult(
            input_count=1,
            valid_count=1,
            rejected_count=0,
            deduplicated_count=0,
        )
        report1 = preprocessor.generate_report(batch_result)
        report2 = preprocessor.generate_report(batch_result)
        assert report1.batch_id != report2.batch_id


class TestGenerateReportCreatedAt:
    """Report phải có created_at timestamp."""

    def test_created_at_is_datetime(self, preprocessor: DataPreprocessor) -> None:
        batch_result = BatchResult(
            input_count=5,
            valid_count=3,
            rejected_count=2,
            deduplicated_count=0,
        )
        report = preprocessor.generate_report(batch_result)
        assert isinstance(report.created_at, datetime)

    def test_created_at_is_recent(self, preprocessor: DataPreprocessor) -> None:
        before = datetime.now()
        batch_result = BatchResult(
            input_count=5,
            valid_count=3,
            rejected_count=2,
            deduplicated_count=0,
        )
        report = preprocessor.generate_report(batch_result)
        after = datetime.now()
        assert before <= report.created_at <= after


class TestGenerateReportEmptyBatch:
    """Report từ batch rỗng."""

    def test_empty_batch_report(self, preprocessor: DataPreprocessor) -> None:
        batch_result = BatchResult(
            input_count=0,
            valid_count=0,
            rejected_count=0,
            deduplicated_count=0,
            missing_field_rates={},
            processed_records=[],
        )
        report = preprocessor.generate_report(batch_result)
        assert report.input_count == 0
        assert report.valid_count == 0
        assert report.rejected_count == 0
        assert report.missing_field_rates == {}
        assert report.batch_id
        assert isinstance(report.created_at, datetime)
