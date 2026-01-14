"""
Data models for the pipeline.
"""

from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum


class RecordStatus(str, Enum):
    """Status of a data record."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class DataRecord:
    """Represents a single data record."""
    id: str
    timestamp: str
    amount: float
    category: str
    user_id: str
    status: RecordStatus = RecordStatus.PENDING
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'DataRecord':
        """Create from dictionary."""
        return cls(**data)


@dataclass
class BatchMetrics:
    """Metrics for a data batch."""
    batch_id: str
    timestamp: int
    record_count: int
    null_count: int
    quality_score: float
    processing_time_ms: float
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)
