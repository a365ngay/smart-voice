"""Domain repository interfaces."""

from src.domain.repositories.performance_log_repository import PerformanceLogRepository
from src.domain.repositories.segment_repository import SegmentRepository
from src.domain.repositories.task_log_repository import TaskLogRepository
from src.domain.repositories.task_repository import TaskRepository
from src.domain.repositories.user_repository import UserRepository
from src.domain.repositories.voiceprint_repository import VoiceprintRepository

__all__ = [
    "PerformanceLogRepository",
    "SegmentRepository",
    "TaskLogRepository",
    "TaskRepository",
    "UserRepository",
    "VoiceprintRepository",
]
