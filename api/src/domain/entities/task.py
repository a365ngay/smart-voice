from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from src.domain.value_objects.processing_mode import ProcessingMode
from src.domain.value_objects.task_status import TaskStatus


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class Task:
    task_id: str
    file_name: str
    source_storage_url: str | None
    source_stored_file_name: str | None
    source_content_type: str | None
    mode: ProcessingMode
    phone: str | None
    status: TaskStatus
    duration: float | None
    processing_time: float | None
    created_at: datetime
    updated_at: datetime | None = None

    def __post_init__(self) -> None:
        self.task_id = self.task_id.strip()
        self.file_name = self.file_name.strip()
        self.source_storage_url = self.source_storage_url.strip() if self.source_storage_url else None
        self.source_stored_file_name = (
            self.source_stored_file_name.strip() if self.source_stored_file_name else None
        )
        self.source_content_type = self.source_content_type.strip() if self.source_content_type else None
        self.mode = ProcessingMode.from_value(self.mode)
        self.status = TaskStatus.from_value(self.status)
        self.phone = self.phone.strip() if self.phone else None

        if not self.task_id:
            raise ValueError("task_id is required")
        if not self.file_name:
            raise ValueError("file_name is required")
        if self.source_stored_file_name and not self.source_storage_url:
            raise ValueError("source_storage_url is required when source_stored_file_name is provided")
        if self.source_content_type and not self.source_storage_url:
            raise ValueError("source_storage_url is required when source_content_type is provided")
        if self.duration is not None and self.duration < 0:
            raise ValueError("duration must be greater than or equal to 0")
        if self.processing_time is not None and self.processing_time < 0:
            raise ValueError("processing_time must be greater than or equal to 0")

    def has_uploaded_source(self) -> bool:
        return self.source_storage_url is not None

    def is_pending(self) -> bool:
        return self.status == TaskStatus.PENDING

    def is_processing(self) -> bool:
        return self.status == TaskStatus.PROCESSING

    def is_done(self) -> bool:
        return self.status.is_done()

    def is_failed(self) -> bool:
        return self.status == TaskStatus.FAILED

    def can_start_processing(self) -> bool:
        return self.status == TaskStatus.PENDING

    def can_export(self) -> bool:
        return self.status in {TaskStatus.DONE_SAMPLES, TaskStatus.DONE_NO_SAMPLES}

    def can_delete(self) -> bool:
        return not self.is_processing()

    def mark_processing(self, now: datetime | None = None) -> None:
        if not self.can_start_processing():
            raise ValueError("Only pending tasks can start processing")
        self.status = TaskStatus.PROCESSING
        self.updated_at = now or _utcnow()

    def mark_done_samples(
        self,
        *,
        duration: float | None = None,
        processing_time: float | None = None,
        now: datetime | None = None,
    ) -> None:
        self._mark_done(TaskStatus.DONE_SAMPLES, duration, processing_time, now)

    def mark_done_no_samples(
        self,
        *,
        duration: float | None = None,
        processing_time: float | None = None,
        now: datetime | None = None,
    ) -> None:
        self._mark_done(TaskStatus.DONE_NO_SAMPLES, duration, processing_time, now)

    def mark_done_temp(
        self,
        *,
        duration: float | None = None,
        processing_time: float | None = None,
        now: datetime | None = None,
    ) -> None:
        self._mark_done(TaskStatus.DONE_TEMP, duration, processing_time, now)

    def mark_failed(
        self,
        *,
        processing_time: float | None = None,
        now: datetime | None = None,
    ) -> None:
        if processing_time is not None and processing_time < 0:
            raise ValueError("processing_time must be greater than or equal to 0")
        self.status = TaskStatus.FAILED
        self.processing_time = processing_time
        self.updated_at = now or _utcnow()

    def _mark_done(
        self,
        status: TaskStatus,
        duration: float | None,
        processing_time: float | None,
        now: datetime | None,
    ) -> None:
        if duration is not None and duration < 0:
            raise ValueError("duration must be greater than or equal to 0")
        if processing_time is not None and processing_time < 0:
            raise ValueError("processing_time must be greater than or equal to 0")
        self.status = status
        self.duration = duration if duration is not None else self.duration
        self.processing_time = processing_time
        self.updated_at = now or _utcnow()
