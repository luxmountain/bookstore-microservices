"""Phân tích hành vi khách hàng để tư vấn dịch vụ."""

from behavior_analysis.data_preprocessor import DataPreprocessor
from behavior_analysis.event_collector import EventCollector
from behavior_analysis.event_store import EventStore
from behavior_analysis.knowledge_base import KnowledgeBase
from behavior_analysis.models import (
    BatchReport,
    BatchResult,
    BehaviorEvent,
    BehaviorRecord,
    CollectionResult,
    ProcessedRecord,
    ValidationResult,
)
from behavior_analysis.pipeline import BehaviorPipeline
from behavior_analysis.rag_engine import RAGEngine


def __getattr__(name: str):
    """Lazy import cho các module cần torch."""
    if name in ("BehaviorModel", "BehaviorTrainer"):
        from behavior_analysis.model_behavior import BehaviorModel, BehaviorTrainer
        return {"BehaviorModel": BehaviorModel, "BehaviorTrainer": BehaviorTrainer}[name]
    if name in ("prepare_training_data", "save_dataset", "load_dataset"):
        from behavior_analysis import dataset
        return getattr(dataset, name)
    raise AttributeError(f"module 'behavior_analysis' has no attribute {name!r}")


__all__ = [
    "BehaviorEvent",
    "BehaviorRecord",
    "ValidationResult",
    "ProcessedRecord",
    "BatchResult",
    "BatchReport",
    "CollectionResult",
    "EventCollector",
    "EventStore",
    "DataPreprocessor",
    "BehaviorPipeline",
    "BehaviorModel",
    "BehaviorTrainer",
    "KnowledgeBase",
    "RAGEngine",
    "prepare_training_data",
    "save_dataset",
    "load_dataset",
]
