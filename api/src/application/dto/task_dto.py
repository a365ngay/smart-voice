from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from src.domain.entities.task import Task


@dataclass(frozen=True)
class TaskDTO:
    task_id: str
    file_name: str
    source_storage_url: str | None
    source_stored_file_name: str | None
    source_content_type: str | None
    mode: str
    phone: str | None
    status: str
    duration: float | None
    processing_time: float | None
    created_at: datetime
    updated_at: datetime | None

    @classmethod
    def from_entity(cls, task: Task) -> "TaskDTO":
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


@dataclass(frozen=True)
class CreateTaskCommand:
    file_name: str
    mode: str
    phone: str | None = None
    duration: float | None = None
    source_storage_url: str | None = None
    source_stored_file_name: str | None = None
    source_content_type: str | None = None


@dataclass(frozen=True)
class ListTasksQuery:
    task_id: str | None = None
    file_name: str | None = None
    mode: str | None = None
    phone: str | None = None
    status: str | None = None
    limit: int | None = None
    offset: int = 0


@dataclass(frozen=True)
class ExportTaskDTO:
    task: TaskDTO
    export_name: str
    exported_at: datetime
    format: str
    summary: str
