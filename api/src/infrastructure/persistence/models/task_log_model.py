from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Float, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.domain.entities.task_log import TaskLog
from src.domain.value_objects.task_log_level import TaskLogLevel
from src.infrastructure.persistence.models.datetime_utils import ensure_timezone
from src.infrastructure.persistence.session import Base


class TaskLogModel(Base):
    __tablename__ = "task_logs"

    task_log_id: Mapped[str | None] = mapped_column(String(255), primary_key=True)
    task_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    level: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    module: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    progress: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)

    def to_entity(self) -> TaskLog:
        return TaskLog(
            task_log_id=self.task_log_id,
            task_id=self.task_id,
            level=TaskLogLevel.from_value(self.level),
            module=self.module,
            message=self.message,
            progress=self.progress,
            created_at=ensure_timezone(self.created_at),
        )

    @classmethod
    def from_entity(cls, task_log: TaskLog) -> "TaskLogModel":
        return cls(
            task_log_id=task_log.task_log_id,
            task_id=task_log.task_id,
            level=task_log.level.value,
            module=task_log.module,
            message=task_log.message,
            progress=task_log.progress,
            created_at=task_log.created_at,
        )

    def update_from_entity(self, task_log: TaskLog) -> None:
        self.task_id = task_log.task_id
        self.level = task_log.level.value
        self.module = task_log.module
        self.message = task_log.message
        self.progress = task_log.progress
        self.created_at = task_log.created_at
