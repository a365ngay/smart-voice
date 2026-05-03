from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime

from src.domain.value_objects.task_log_level import TaskLogLevel


def normalize_required_text(value: str, field_name: str) -> str:
    normalized = " ".join(value.strip().split())
    if not normalized:
        raise ValueError(f"{field_name} is required")
    return normalized


def normalize_optional_text(value: str | None) -> str | None:
    if value is None:
        return None

    normalized = " ".join(value.strip().split())
    return normalized or None


def normalize_progress(progress: float | None) -> float | None:
    if progress is None:
        return None

    normalized = float(progress)
    if not math.isfinite(normalized):
        raise ValueError("progress must be a finite number")
    if not 0 <= normalized <= 100:
        raise ValueError("progress must be between 0 and 100")
    return normalized


@dataclass
class TaskLog:
    task_id: str
    level: TaskLogLevel | str
    module: str
    message: str
    created_at: datetime
    progress: float | None = None
    task_log_id: str | None = None

    def __post_init__(self) -> None:
        self.task_id = normalize_required_text(self.task_id, "task_id")
        self.level = TaskLogLevel.from_value(self.level)
        self.module = normalize_required_text(self.module, "module")
        self.message = normalize_required_text(self.message, "message")
        self.progress = normalize_progress(self.progress)
        self.task_log_id = normalize_optional_text(self.task_log_id)

    def is_error(self) -> bool:
        return self.level == TaskLogLevel.ERROR

    def is_warning(self) -> bool:
        return self.level == TaskLogLevel.WARNING

    def is_info(self) -> bool:
        return self.level == TaskLogLevel.INFO

    def has_progress(self) -> bool:
        return self.progress is not None

    def progress_percent(self) -> float:
        return self.progress if self.progress is not None else 0.0
