"""Unit tests for data models."""

from datetime import datetime

from behavior_analysis.models import (
    BatchReport,
    BatchResult,
    BehaviorEvent,
    BehaviorRecord,
    CollectionResult,
    ProcessedRecord,
    ValidationResult,
)


class TestBehaviorEvent:
    def test_create_with_required_fields(self):
        event = BehaviorEvent(
            customer_id="C001",
            action_type="view",
            product_id="P001",
            timestamp=datetime(2024, 1, 1, 12, 0),
            session_id="S001",
        )
        assert event.customer_id == "C001"
        assert event.action_type == "view"
        assert event.product_id == "P001"
        assert event.session_id == "S001"
        assert event.metadata is None

    def test_create_with_metadata(self):
        event = BehaviorEvent(
            customer_id="C001",
            action_type="purchase",
            product_id="P002",
            timestamp=datetime(2024, 1, 1),
            session_id="S001",
            metadata={"source": "mobile"},
        )
        assert event.metadata == {"source": "mobile"}


class TestBehaviorRecord:
    def test_create_with_required_fields(self):
        record = BehaviorRecord(
            event_id="E001",
            customer_id="C001",
            action_type="view",
            product_id="P001",
            timestamp=datetime(2024, 1, 1),
            session_id="S001",
        )
        assert record.event_id == "E001"
        assert record.product_price is None
        assert record.product_category is None
        assert record.quantity is None

    def test_create_with_optional_fields(self):
        record = BehaviorRecord(
            event_id="E001",
            customer_id="C001",
            action_type="purchase",
            product_id="P001",
            timestamp=datetime(2024, 1, 1),
            session_id="S001",
            product_price=29.99,
            product_category="electronics",
            quantity=2,
        )
        assert record.product_price == 29.99
        assert record.product_category == "electronics"
        assert record.quantity == 2


class TestValidationResult:
    def test_valid_result(self):
        result = ValidationResult(is_valid=True, missing_fields=[], record_id="E001")
        assert result.is_valid is True
        assert result.missing_fields == []

    def test_invalid_result(self):
        result = ValidationResult(
            is_valid=False,
            missing_fields=["customer_id", "product_id"],
            record_id="E002",
        )
        assert result.is_valid is False
        assert len(result.missing_fields) == 2


class TestProcessedRecord:
    def test_create(self):
        record = ProcessedRecord(
            event_id="E001",
            customer_id="C001",
            action_type_encoded=[1, 0, 0, 0],
            product_category_encoded=[0, 1, 0],
            product_price_normalized=0.5,
            quantity_normalized=0.25,
            timestamp=datetime(2024, 1, 1),
            session_id="S001",
        )
        assert record.action_type_encoded == [1, 0, 0, 0]
        assert record.product_price_normalized == 0.5


class TestBatchResult:
    def test_create_with_defaults(self):
        result = BatchResult(
            input_count=100,
            valid_count=90,
            rejected_count=5,
            deduplicated_count=5,
        )
        assert result.input_count == 100
        assert result.missing_field_rates == {}
        assert result.processed_records == []

    def test_create_with_all_fields(self):
        processed = ProcessedRecord(
            event_id="E001",
            customer_id="C001",
            action_type_encoded=[1, 0],
            product_category_encoded=[0, 1],
            product_price_normalized=0.5,
            quantity_normalized=0.3,
            timestamp=datetime(2024, 1, 1),
            session_id="S001",
        )
        result = BatchResult(
            input_count=10,
            valid_count=8,
            rejected_count=1,
            deduplicated_count=1,
            missing_field_rates={"product_price": 0.1},
            processed_records=[processed],
        )
        assert len(result.processed_records) == 1
        assert result.missing_field_rates["product_price"] == 0.1


class TestBatchReport:
    def test_create(self):
        report = BatchReport(
            batch_id="B001",
            input_count=100,
            valid_count=90,
            rejected_count=10,
            missing_field_rates={"product_price": 0.05},
            created_at=datetime(2024, 1, 1),
        )
        assert report.batch_id == "B001"
        assert report.valid_count == 90


class TestCollectionResult:
    def test_success(self):
        result = CollectionResult(event_id="E001", success=True)
        assert result.success is True
        assert result.error is None

    def test_failure(self):
        result = CollectionResult(
            event_id="E001", success=False, error="Connection refused"
        )
        assert result.success is False
        assert result.error == "Connection refused"
