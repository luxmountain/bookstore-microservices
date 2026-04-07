"""BehaviorPipeline - Tích hợp EventCollector → EventStore → DataPreprocessor."""

from behavior_analysis.data_preprocessor import DataPreprocessor
from behavior_analysis.event_collector import EventCollector
from behavior_analysis.event_store import EventStore
from behavior_analysis.models import (
    BatchReport,
    BatchResult,
    BehaviorEvent,
    CollectionResult,
)


class BehaviorPipeline:
    """Pipeline tích hợp thu thập, lưu trữ và tiền xử lý dữ liệu hành vi."""

    def __init__(self) -> None:
        self.store = EventStore()
        self.collector = EventCollector(store=self.store)
        self.preprocessor = DataPreprocessor()

    def ingest_event(self, event: BehaviorEvent) -> CollectionResult:
        """Collect and store a single event."""
        return self.collector.collect_event(event)

    def process_pending(self, batch_size: int = 100) -> tuple[BatchResult, BatchReport]:
        """Fetch pending events from store, preprocess, and generate report."""
        records = self.store.fetch_batch(batch_size)
        batch_result = self.preprocessor.process_batch(records)
        report = self.preprocessor.generate_report(batch_result)
        return batch_result, report

    def retry_failed(self) -> int:
        """Process the retry queue."""
        return self.collector.process_retry_queue()
