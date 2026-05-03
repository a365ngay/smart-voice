from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Float, String
from sqlalchemy.orm import Mapped, mapped_column

from src.domain.entities.task import Task
from src.domain.value_objects.processing_mode import ProcessingMode
from src.domain.value_objects.task_status import TaskStatus
from src.infrastructure.persistence.models.datetime_utils import ensure_timezone
from src.infrastructure.persistence.session import Base


class TaskModel(Base):
    __tablename__ = "tasks"

    task_id: Mapped[str] = mapped_column(String(255), primary_key=True)
    file_name: Mapped[str] = mapped_column(String(512), nullable=False)
    source_storage_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    source_stored_file_name: Mapped[str | None] = mapped_column(String(512), nullable=True)
    source_content_type: Mapped[str | None] = mapped_column(String(255), nullable=True)
    mode: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    duration: Mapped[float | None] = mapped_column(Float, nullable=True)
    processing_time: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def to_entity(self) -> Task:
        return Task(
            task_id=self.task_id,
            file_name=self.file_name,
            source_storage_url=self.source_storage_url,
            source_stored_file_name=self.source_stored_file_name,
            source_content_type=self.source_content_type,
            mode=ProcessingMode.from_value(self.mode),
            phone=self.phone,
            status=TaskStatus.from_value(self.status),
            duration=self.duration,
            processing_time=self.processing_time,
            created_at=ensure_timezone(self.created_at),
            updated_at=ensure_timezone(self.updated_at),
        )

    @classmethod
    def from_entity(cls, task: Task) -> "TaskModel":
        return cls(
            task_id=task.task_id,
            file_name=task.file_name,
            source_storage_url=task.source_storage_url,
            source_stored_file_name=task.source_stored_file_name,
            source_content_type=task.source_content_type,
            mode=task.mode.value,
            phone=task.phone,
            status=task.status.value,
            duration=task.duration,
            processing_time=task.processing_time,
            created_at=task.created_at,
            updated_at=task.updated_at,
        )

    def update_from_entity(self, task: Task) -> None:
        self.file_name = task.file_name
        self.source_storage_url = task.source_storage_url
        self.source_stored_file_name = task.source_stored_file_name
        self.source_content_type = task.source_content_type
        self.mode = task.mode.value
        self.phone = task.phone
        self.status = task.status.value
        self.duration = task.duration
        self.processing_time = task.processing_time
        self.created_at = task.created_at
        self.updated_at = task.updated_at
