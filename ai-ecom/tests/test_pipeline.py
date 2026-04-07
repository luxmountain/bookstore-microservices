"""Integration tests for BehaviorPipeline (Task 4.2)."""

from datetime import datetime

from behavior_analysis.models import (
    BatchReport,
    BatchResult,
    BehaviorEvent,
    CollectionResult,
)
from behavior_analysis.pipeline import BehaviorPipeline


def _make_event(**overrides) -> BehaviorEvent:
    defaults = {
        "customer_id": "cust001",
        "action_type": "view",
        "product_id": "prod001",
        "timestamp": datetime(2024, 6, 1, 12, 0, 0),
        "session_id": "sess001",
    }
    defaults.update(overrides)
    return BehaviorEvent(**defaults)


class TestPipelineIngestAndProcess:
    """Ingest events and process them through the full pipeline."""

    def test_single_event_end_to_end(self):
        pipeline = BehaviorPipeline()
        event = _make_event()

        result = pipeline.ingest_event(event)
        assert result.success is True
        assert result.event_id != ""

        batch_result, report = pipeline.process_pending()

        assert isinstance(batch_result, BatchResult)
        assert isinstance(report, BatchReport)
        assert batch_result.input_count == 1
        assert batch_result.valid_count == 1
        assert batch_result.rejected_count == 0
        assert len(batch_result.processed_records) == 1

    def test_multiple_events_end_to_end(self):
        pipeline = BehaviorPipeline()
        events = [
            _make_event(customer_id=f"cust{i}", product_id=f"prod{i}")
            for i in range(5)
        ]
        for e in events:
            result = pipeline.ingest_event(e)
            assert result.success is True

        batch_result, report = pipeline.process_pending()

        assert batch_result.input_count == 5
        assert batch_result.valid_count == 5
        assert len(batch_result.processed_records) == 5

    def test_processed_events_not_fetched_again(self):
        pipeline = BehaviorPipeline()
        pipeline.ingest_event(_make_event())

        # First process picks up the event
        batch_result1, _ = pipeline.process_pending()
        assert batch_result1.input_count == 1

        # Second process should find nothing pending
        batch_result2, _ = pipeline.process_pending()
        assert batch_result2.input_count == 0


class TestPipelineBatchResultAndReport:
    """Verify the pipeline produces correct BatchResult and BatchReport."""

    def test_report_matches_batch_result(self):
        pipeline = BehaviorPipeline()
        for i in range(3):
            pipeline.ingest_event(
                _make_event(customer_id=f"c{i}", product_id=f"p{i}")
            )

        batch_result, report = pipeline.process_pending()

        assert report.input_count == batch_result.input_count
        assert report.valid_count == batch_result.valid_count
        assert report.rejected_count == batch_result.rejected_count
        assert report.batch_id  # non-empty

    def test_processed_records_have_encoded_fields(self):
        pipeline = BehaviorPipeline()
        pipeline.ingest_event(
            _make_event(action_type="purchase", customer_id="buyer1")
        )

        batch_result, _ = pipeline.process_pending()
        rec = batch_result.processed_records[0]

        # action_type_encoded should be a one-hot vector
        assert isinstance(rec.action_type_encoded, list)
        assert sum(rec.action_type_encoded) == 1
        # product_category_encoded should exist (zero vector for None category)
        assert isinstance(rec.product_category_encoded, list)

    def test_deduplication_reflected_in_result(self):
        pipeline = BehaviorPipeline()
        # Ingest two events that will produce identical dedup keys after anonymization
        event = _make_event()
        pipeline.ingest_event(event)
        pipeline.ingest_event(event)

        batch_result, report = pipeline.process_pending()

        # Both stored, but after dedup at most one should remain
        # Note: each ingest generates a unique event_id, but dedup is on
        # (customer_id, action_type, product_id, timestamp) which are the same
        assert batch_result.input_count == 2
        assert batch_result.deduplicated_count >= 1


class TestPipelineRetry:
    """Verify retry mechanism works through the pipeline."""

    def test_retry_processes_failed_events(self):
        pipeline = BehaviorPipeline()

        # Manually enqueue an event into the retry queue
        event = _make_event(customer_id="retry_cust")
        pipeline.collector.enqueue_for_retry(event)
        assert pipeline.collector.retry_queue_size == 1

        # Retry should succeed since the store is healthy
        retried = pipeline.retry_failed()
        assert retried == 1
        assert pipeline.collector.retry_queue_size == 0

        # The retried event should now be in the store and processable
        batch_result, _ = pipeline.process_pending()
        assert batch_result.input_count == 1
        assert batch_result.valid_count == 1

    def test_retry_returns_zero_when_queue_empty(self):
        pipeline = BehaviorPipeline()
        assert pipeline.retry_failed() == 0


# ---------------------------------------------------------------------------
# Task 4.3 — Comprehensive end-to-end integration tests
# ---------------------------------------------------------------------------

import hashlib


class TestPipelineDiverseActionTypes:
    """Full pipeline flow with all four action types."""

    def test_all_action_types_one_hot_encoded_correctly(self):
        """Each action type maps to the correct one-hot position."""
        pipeline = BehaviorPipeline()
        action_types = ["view", "add_to_cart", "purchase", "review"]

        for i, action in enumerate(action_types):
            pipeline.ingest_event(
                _make_event(
                    customer_id=f"cust_{action}_{i}",
                    action_type=action,
                    product_id=f"prod_{action}_{i}",
                    timestamp=datetime(2024, 6, 1, 12, i, 0),
                )
            )

        batch_result, report = pipeline.process_pending()

        assert batch_result.valid_count == 4
        assert len(batch_result.processed_records) == 4

        for rec in batch_result.processed_records:
            # Exactly one 1 in the vector (valid one-hot)
            assert sum(rec.action_type_encoded) == 1
            assert len(rec.action_type_encoded) == len(action_types)

    def test_each_action_type_maps_to_unique_index(self):
        """Different action types produce different one-hot vectors."""
        pipeline = BehaviorPipeline()
        action_types = ["view", "add_to_cart", "purchase", "review"]

        for i, action in enumerate(action_types):
            pipeline.ingest_event(
                _make_event(
                    customer_id=f"c{i}",
                    action_type=action,
                    product_id=f"p{i}",
                    timestamp=datetime(2024, 7, 1, 10, i, 0),
                )
            )

        batch_result, _ = pipeline.process_pending()
        vectors = [tuple(r.action_type_encoded) for r in batch_result.processed_records]
        # All vectors should be distinct
        assert len(set(vectors)) == len(action_types)


class TestPipelineMetadataHandling:
    """Pipeline handles events with product_price/product_category metadata."""

    def test_metadata_with_price_and_category_graceful(self):
        """EventStore doesn't carry price/category — pipeline handles None gracefully."""
        pipeline = BehaviorPipeline()
        event = _make_event(
            metadata={"product_price": 29.99, "product_category": "electronics"},
        )
        result = pipeline.ingest_event(event)
        assert result.success is True

        batch_result, report = pipeline.process_pending()

        assert batch_result.valid_count == 1
        rec = batch_result.processed_records[0]
        # product_price is None in BehaviorRecord → defaults to 0.0 → normalized to 0.0
        assert rec.product_price_normalized == 0.0
        # product_category is None → treated as "unknown" → zero vector
        assert isinstance(rec.product_category_encoded, list)
        assert sum(rec.product_category_encoded) == 0  # zero vector for unknown

    def test_multiple_events_with_metadata_processed(self):
        """Multiple events with metadata are all processed without errors."""
        pipeline = BehaviorPipeline()
        for i in range(3):
            pipeline.ingest_event(
                _make_event(
                    customer_id=f"meta_cust_{i}",
                    product_id=f"meta_prod_{i}",
                    timestamp=datetime(2024, 8, 1, 12, i, 0),
                    metadata={
                        "product_price": 10.0 * (i + 1),
                        "product_category": "books",
                    },
                )
            )

        batch_result, _ = pipeline.process_pending()
        assert batch_result.valid_count == 3
        assert batch_result.rejected_count == 0


class TestPipelineAnonymization:
    """Verify customer_ids are hashed (anonymized) through the pipeline."""

    def test_customer_id_is_hashed_in_processed_records(self):
        """Processed records contain SHA-256 hashed customer_id, not the original."""
        pipeline = BehaviorPipeline()
        original_id = "real_customer_123"
        pipeline.ingest_event(_make_event(customer_id=original_id))

        batch_result, _ = pipeline.process_pending()

        rec = batch_result.processed_records[0]
        expected_hash = hashlib.sha256(original_id.encode("utf-8")).hexdigest()
        assert rec.customer_id == expected_hash
        assert rec.customer_id != original_id

    def test_different_customers_produce_different_hashes(self):
        """Two different customer_ids produce distinct hashed values."""
        pipeline = BehaviorPipeline()
        pipeline.ingest_event(
            _make_event(customer_id="alice", product_id="p1", timestamp=datetime(2024, 1, 1, 0, 0, 0))
        )
        pipeline.ingest_event(
            _make_event(customer_id="bob", product_id="p2", timestamp=datetime(2024, 1, 1, 0, 1, 0))
        )

        batch_result, _ = pipeline.process_pending()
        ids = [r.customer_id for r in batch_result.processed_records]
        assert len(set(ids)) == 2
        assert "alice" not in ids
        assert "bob" not in ids


class TestPipelineLargeBatch:
    """Large batch processing (50+ events)."""

    def test_large_batch_processing(self):
        """Ingest 60 events and verify all are processed correctly."""
        pipeline = BehaviorPipeline()
        n = 60
        action_types = ["view", "add_to_cart", "purchase", "review"]

        for i in range(n):
            pipeline.ingest_event(
                _make_event(
                    customer_id=f"bulk_cust_{i}",
                    action_type=action_types[i % len(action_types)],
                    product_id=f"bulk_prod_{i}",
                    timestamp=datetime(2024, 6, 1, 12, i % 60, i // 60),
                )
            )

        batch_result, report = pipeline.process_pending()

        assert batch_result.input_count == n
        assert batch_result.valid_count == n
        assert batch_result.rejected_count == 0
        assert len(batch_result.processed_records) == n
        assert report.input_count == n

        # Every processed record has a valid one-hot action encoding
        for rec in batch_result.processed_records:
            assert sum(rec.action_type_encoded) == 1


class TestPipelineMultipleBatchCycles:
    """Multiple batch processing cycles."""

    def test_two_ingest_process_cycles(self):
        """Ingest → process → ingest more → process again."""
        pipeline = BehaviorPipeline()

        # Cycle 1: ingest 3 events
        for i in range(3):
            pipeline.ingest_event(
                _make_event(
                    customer_id=f"cycle1_c{i}",
                    product_id=f"cycle1_p{i}",
                    timestamp=datetime(2024, 6, 1, 10, i, 0),
                )
            )
        batch1, report1 = pipeline.process_pending()
        assert batch1.input_count == 3
        assert batch1.valid_count == 3

        # Cycle 2: ingest 2 more events
        for i in range(2):
            pipeline.ingest_event(
                _make_event(
                    customer_id=f"cycle2_c{i}",
                    product_id=f"cycle2_p{i}",
                    timestamp=datetime(2024, 6, 2, 10, i, 0),
                )
            )
        batch2, report2 = pipeline.process_pending()
        assert batch2.input_count == 2
        assert batch2.valid_count == 2

        # Cycle 1 events should NOT reappear
        all_ids_cycle2 = {r.event_id for r in batch2.processed_records}
        all_ids_cycle1 = {r.event_id for r in batch1.processed_records}
        assert all_ids_cycle1.isdisjoint(all_ids_cycle2)

    def test_empty_cycle_after_processing(self):
        """After processing all events, next cycle returns empty batch."""
        pipeline = BehaviorPipeline()
        pipeline.ingest_event(_make_event())
        pipeline.process_pending()

        batch, report = pipeline.process_pending()
        assert batch.input_count == 0
        assert batch.valid_count == 0
        assert len(batch.processed_records) == 0


class TestPipelineBatchSizeParameter:
    """Verify process_pending respects the batch_size limit."""

    def test_batch_size_limits_records_fetched(self):
        """Only batch_size records are fetched and processed per call."""
        pipeline = BehaviorPipeline()
        for i in range(10):
            pipeline.ingest_event(
                _make_event(
                    customer_id=f"bs_cust_{i}",
                    product_id=f"bs_prod_{i}",
                    timestamp=datetime(2024, 6, 1, 12, i, 0),
                )
            )

        batch1, _ = pipeline.process_pending(batch_size=4)
        assert batch1.input_count == 4
        assert len(batch1.processed_records) == 4

        # Remaining 6 events still pending
        batch2, _ = pipeline.process_pending(batch_size=4)
        assert batch2.input_count == 4

        batch3, _ = pipeline.process_pending(batch_size=4)
        assert batch3.input_count == 2  # only 2 left

    def test_batch_size_larger_than_pending(self):
        """batch_size larger than pending events returns all pending."""
        pipeline = BehaviorPipeline()
        for i in range(3):
            pipeline.ingest_event(
                _make_event(
                    customer_id=f"big_bs_{i}",
                    product_id=f"big_bp_{i}",
                    timestamp=datetime(2024, 6, 1, 12, i, 0),
                )
            )

        batch, _ = pipeline.process_pending(batch_size=100)
        assert batch.input_count == 3
        assert len(batch.processed_records) == 3


# ---------------------------------------------------------------------------
# Task 4.4 — Edge case tests
# ---------------------------------------------------------------------------

from behavior_analysis.data_preprocessor import DataPreprocessor
from behavior_analysis.models import BehaviorRecord


class TestPipelineEdgeCases:
    """Edge cases: empty batch, all duplicates, all invalid, mixed, single event."""

    # 1. Empty batch — process_pending when nothing has been ingested
    def test_empty_batch(self):
        pipeline = BehaviorPipeline()
        batch_result, report = pipeline.process_pending()

        assert batch_result.input_count == 0
        assert batch_result.valid_count == 0
        assert batch_result.rejected_count == 0
        assert batch_result.deduplicated_count == 0
        assert batch_result.processed_records == []

    # 2. All duplicates — same (customer_id, action_type, product_id, timestamp)
    def test_all_duplicates(self):
        pipeline = BehaviorPipeline()
        event = _make_event(
            customer_id="dup_cust",
            action_type="view",
            product_id="dup_prod",
            timestamp=datetime(2024, 6, 1, 12, 0, 0),
            session_id="dup_sess",
        )
        # Ingest the same event 5 times — each gets a unique event_id
        # but the dedup key (customer_id, action_type, product_id, timestamp)
        # will be identical after anonymization (same hash for same customer_id).
        for _ in range(5):
            result = pipeline.ingest_event(event)
            assert result.success is True

        batch_result, report = pipeline.process_pending()

        assert batch_result.input_count == 5
        assert batch_result.deduplicated_count == 4  # 5 - 1 unique
        assert batch_result.valid_count == 1
        assert len(batch_result.processed_records) == 1

    # 3. All invalid — test at DataPreprocessor level with missing required fields
    def test_all_invalid_records(self):
        preprocessor = DataPreprocessor()
        invalid_records = [
            BehaviorRecord(
                event_id="inv1",
                customer_id="",       # empty → invalid
                action_type="view",
                product_id="p1",
                timestamp=datetime(2024, 1, 1),
                session_id="s1",
            ),
            BehaviorRecord(
                event_id="inv2",
                customer_id="c2",
                action_type="",        # empty → invalid
                product_id="p2",
                timestamp=datetime(2024, 1, 2),
                session_id="s2",
            ),
            BehaviorRecord(
                event_id="inv3",
                customer_id="c3",
                action_type="view",
                product_id="",         # empty → invalid
                timestamp=datetime(2024, 1, 3),
                session_id="s3",
            ),
        ]

        batch_result = preprocessor.process_batch(invalid_records)

        assert batch_result.input_count == 3
        assert batch_result.valid_count == 0
        assert batch_result.rejected_count == 3
        assert batch_result.processed_records == []

    # 4. Mix of duplicates and valid events
    def test_mixed_duplicates_and_valid(self):
        pipeline = BehaviorPipeline()

        # Two identical events (will dedup to 1)
        dup_event = _make_event(
            customer_id="mix_dup",
            action_type="purchase",
            product_id="mix_prod",
            timestamp=datetime(2024, 6, 1, 12, 0, 0),
        )
        pipeline.ingest_event(dup_event)
        pipeline.ingest_event(dup_event)

        # One unique event
        unique_event = _make_event(
            customer_id="mix_unique",
            action_type="view",
            product_id="mix_prod2",
            timestamp=datetime(2024, 6, 1, 13, 0, 0),
        )
        pipeline.ingest_event(unique_event)

        batch_result, report = pipeline.process_pending()

        assert batch_result.input_count == 3
        assert batch_result.deduplicated_count == 1  # one duplicate removed
        assert batch_result.valid_count == 2          # 2 unique valid records
        assert len(batch_result.processed_records) == 2
        # Counts must be consistent
        assert (
            batch_result.valid_count + batch_result.rejected_count
            == batch_result.input_count - batch_result.deduplicated_count
        )

    # 5. Single event batch — normalization when min == max
    def test_single_event_normalization(self):
        pipeline = BehaviorPipeline()
        pipeline.ingest_event(
            _make_event(
                customer_id="solo",
                product_id="solo_prod",
                timestamp=datetime(2024, 6, 1, 12, 0, 0),
            )
        )

        batch_result, _ = pipeline.process_pending()

        assert batch_result.valid_count == 1
        assert len(batch_result.processed_records) == 1

        rec = batch_result.processed_records[0]
        # With a single value, min == max → normalized to 0.0
        assert rec.product_price_normalized == 0.0
        assert rec.quantity_normalized == 0.0
