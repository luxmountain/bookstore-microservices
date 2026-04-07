"""Property-based tests for DataPreprocessor.

Feature: ai-customer-behavior-advisor
"""

from hypothesis import given, settings
from hypothesis import strategies as st

from behavior_analysis.data_preprocessor import DataPreprocessor, REQUIRED_FIELDS
from behavior_analysis.models import BehaviorRecord
from tests.strategies import behavior_record_lists, behavior_records


class TestPropertyDeduplicationUniquenessIdempotence:
    """Property 4: Deduplication uniqueness & idempotence.

    For any list of behavior records, after deduplication:
    (a) no two records share the same composite key
        (customer_id, action_type, product_id, timestamp), and
    (b) applying deduplication a second time gives the same result
        (idempotence).

    **Validates: Requirements 2.1**
    """

    @given(records=behavior_record_lists())
    @settings(max_examples=100)
    def test_deduplication_uniqueness_and_idempotence(
        self, records: list[BehaviorRecord]
    ):
        """Feature: ai-customer-behavior-advisor, Property 4: Deduplication uniqueness & idempotence"""
        preprocessor = DataPreprocessor()

        # First deduplication pass
        deduped = preprocessor.deduplicate(records)

        # (a) Uniqueness: no two records share the same composite key
        keys = [
            (r.customer_id, r.action_type, r.product_id, r.timestamp)
            for r in deduped
        ]
        assert len(keys) == len(set(keys)), (
            f"Duplicate composite keys found after deduplication: "
            f"{len(keys)} records but only {len(set(keys))} unique keys"
        )

        # (b) Idempotence: applying deduplicate again yields identical result
        deduped_twice = preprocessor.deduplicate(deduped)

        assert len(deduped_twice) == len(deduped), (
            f"Idempotence violated: first pass gave {len(deduped)} records, "
            f"second pass gave {len(deduped_twice)}"
        )

        for r1, r2 in zip(deduped, deduped_twice):
            assert r1.event_id == r2.event_id
            assert r1.customer_id == r2.customer_id
            assert r1.action_type == r2.action_type
            assert r1.product_id == r2.product_id
            assert r1.timestamp == r2.timestamp
            assert r1.session_id == r2.session_id
            assert r1.product_price == r2.product_price
            assert r1.product_category == r2.product_category
            assert r1.quantity == r2.quantity


class TestPropertyMinMaxNormalizationRange:
    """Property 5: Min-Max normalization range.

    For any list of numeric values with at least 2 distinct values,
    after Min-Max normalization:
    (a) all output values are in [0, 1],
    (b) the minimum value maps to 0, and
    (c) the maximum value maps to 1.

    **Validates: Requirements 2.2**
    """

    @given(
        values=st.lists(
            st.floats(min_value=-1e6, max_value=1e6, allow_nan=False, allow_infinity=False),
            min_size=2,
        ).filter(lambda vs: len(set(vs)) >= 2)
    )
    @settings(max_examples=100)
    def test_minmax_normalization_range(self, values: list[float]):
        """Feature: ai-customer-behavior-advisor, Property 5: Min-Max normalization range"""
        preprocessor = DataPreprocessor()

        min_val = min(values)
        max_val = max(values)

        normalized = preprocessor.normalize_minmax(values, min_val, max_val)

        # (a) All output values are in [0, 1]
        for i, nv in enumerate(normalized):
            assert 0.0 <= nv <= 1.0, (
                f"Normalized value at index {i} is {nv}, expected in [0, 1]. "
                f"Original value: {values[i]}, min={min_val}, max={max_val}"
            )

        # (b) The minimum input value maps to 0.0
        min_indices = [i for i, v in enumerate(values) if v == min_val]
        for i in min_indices:
            assert normalized[i] == 0.0, (
                f"Min value {min_val} at index {i} mapped to {normalized[i]}, expected 0.0"
            )

        # (c) The maximum input value maps to 1.0
        max_indices = [i for i, v in enumerate(values) if v == max_val]
        for i in max_indices:
            assert normalized[i] == 1.0, (
                f"Max value {max_val} at index {i} mapped to {normalized[i]}, expected 1.0"
            )


class TestPropertyValidationDetectsMissingFields:
    """Property 6: Validation detects missing fields.

    For any behavior record missing at least one required field,
    the validator must mark it as invalid and missing_fields must
    contain exactly the missing fields.

    **Validates: Requirements 2.3**
    """

    @given(
        record=behavior_records(),
        fields_to_remove=st.lists(
            st.sampled_from(REQUIRED_FIELDS), min_size=1, unique=True
        ),
    )
    @settings(max_examples=100)
    def test_validation_detects_missing_fields(
        self, record: BehaviorRecord, fields_to_remove: list[str]
    ):
        """Feature: ai-customer-behavior-advisor, Property 6: Validation detects missing fields"""
        preprocessor = DataPreprocessor()

        # Create a modified record with selected required fields set to None
        modified_kwargs = {
            "event_id": record.event_id,
            "customer_id": record.customer_id,
            "action_type": record.action_type,
            "product_id": record.product_id,
            "timestamp": record.timestamp,
            "session_id": record.session_id,
            "product_price": record.product_price,
            "product_category": record.product_category,
            "quantity": record.quantity,
        }
        for field_name in fields_to_remove:
            modified_kwargs[field_name] = None

        modified_record = BehaviorRecord(**modified_kwargs)

        result = preprocessor.validate(modified_record)

        # Record must be marked as invalid
        assert result.is_valid is False, (
            f"Expected is_valid=False when fields {fields_to_remove} are None, "
            f"but got is_valid=True"
        )

        # missing_fields must contain exactly the fields set to None
        assert set(result.missing_fields) == set(fields_to_remove), (
            f"Expected missing_fields={sorted(fields_to_remove)}, "
            f"got missing_fields={sorted(result.missing_fields)}"
        )


class TestPropertyOneHotEncodingCorrectness:
    """Property 7: One-Hot encoding correctness.

    For any categorical value in the known categories set, the one-hot
    encoded vector must have:
    (a) length equal to number of categories,
    (b) exactly one element with value 1,
    (c) all other elements with value 0, and
    (d) the position of 1 corresponds to the correct category index.

    **Validates: Requirements 2.4**
    """

    @given(
        data=st.data(),
        known_categories=st.lists(
            st.text(min_size=1, max_size=10),
            min_size=1,
            max_size=10,
            unique=True,
        ),
    )
    @settings(max_examples=100)
    def test_one_hot_encoding_correctness(
        self, data, known_categories: list[str]
    ):
        """Feature: ai-customer-behavior-advisor, Property 7: One-Hot encoding correctness"""
        # Pick a random category from the known list
        category = data.draw(st.sampled_from(known_categories))

        preprocessor = DataPreprocessor()
        result = preprocessor.one_hot_encode([category], known_categories)

        assert len(result) == 1, (
            f"Expected 1 encoded vector, got {len(result)}"
        )
        vector = result[0]

        # (a) Vector length equals number of known categories
        assert len(vector) == len(known_categories), (
            f"Vector length {len(vector)} != number of categories {len(known_categories)}"
        )

        # (b) Exactly one element has value 1
        assert sum(vector) == 1, (
            f"Expected exactly one 1 in vector, got sum={sum(vector)}: {vector}"
        )

        # (c) All other elements are 0
        for i, val in enumerate(vector):
            assert val in (0, 1), (
                f"Element at index {i} is {val}, expected 0 or 1"
            )

        # (d) The position of 1 matches the correct category index
        expected_index = known_categories.index(category)
        assert vector[expected_index] == 1, (
            f"Expected 1 at index {expected_index} for category '{category}', "
            f"but got {vector[expected_index]}. Vector: {vector}"
        )


class TestPropertyBatchReportConsistency:
    """Property 8: Batch report consistency.

    For any batch of input data, the statistical report must satisfy:
    (a) input_count equals the actual input count,
    (b) valid_count + rejected_count equals the number of records after
        deduplication, and
    (c) the missing data rate for each field equals the number of records
        missing that field divided by the total number of records.

    **Validates: Requirements 2.5**
    """

    @given(records=behavior_record_lists())
    @settings(max_examples=100)
    def test_batch_report_consistency(self, records: list[BehaviorRecord]):
        """Feature: ai-customer-behavior-advisor, Property 8: Batch report consistency"""
        preprocessor = DataPreprocessor()

        batch_result = preprocessor.process_batch(records)
        report = preprocessor.generate_report(batch_result)

        # (a) input_count equals the actual input count
        assert report.input_count == len(records), (
            f"report.input_count={report.input_count} != len(records)={len(records)}"
        )

        # (b) valid_count + rejected_count equals records after deduplication
        deduped_count = len(records) - batch_result.deduplicated_count
        assert report.valid_count + report.rejected_count == deduped_count, (
            f"valid_count({report.valid_count}) + rejected_count({report.rejected_count}) "
            f"= {report.valid_count + report.rejected_count} != "
            f"deduped_count({deduped_count})"
        )

        # (c) missing_field_rate for each required field equals
        #     count of records missing that field / total deduped records
        if deduped_count > 0:
            deduped_records = preprocessor.deduplicate(records)
            for field_name in REQUIRED_FIELDS:
                missing_count = sum(
                    1 for r in deduped_records
                    if getattr(r, field_name, None) is None
                    or (isinstance(getattr(r, field_name), str) and not getattr(r, field_name).strip())
                )
                expected_rate = missing_count / deduped_count
                actual_rate = report.missing_field_rates.get(field_name, 0.0)
                assert abs(actual_rate - expected_rate) < 1e-9, (
                    f"missing_field_rate['{field_name}']={actual_rate} != "
                    f"expected {expected_rate} ({missing_count}/{deduped_count})"
                )
