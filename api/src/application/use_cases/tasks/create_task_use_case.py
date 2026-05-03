from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone
from uuid import uuid4

from src.application.dto.task_dto import CreateTaskCommand, TaskDTO
from src.domain.entities.task import Task
from src.domain.repositories.task_repository import TaskRepository
from src.domain.value_objects.processing_mode import ProcessingMode
from src.domain.value_objects.task_status import TaskStatus


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class CreateTaskUseCase:
    def __init__(
        self,
        task_repository: TaskRepository,
        *,
        task_id_factory: Callable[[], str] | None = None,
        now_factory: Callable[[], datetime] | None = None,
    ) -> None:
        self._task_repository = task_repository
        self._task_id_factory = task_id_factory or (lambda: str(uuid4()))
        self._now_factory = now_factory or _utcnow

    async def execute(self, command: CreateTaskCommand) -> TaskDTO:
        task = Task(
            task_id=self._task_id_factory(),
            file_name=command.file_name,
            source_storage_url=command.source_storage_url,
            source_stored_file_name=command.source_stored_file_name,
            source_content_type=command.source_content_type,
            mode=ProcessingMode.from_value(command.mode),
            phone=command.phone,
            status=TaskStatus.PENDING,
            duration=command.duration,
            processing_time=None,
            created_at=self._now_factory(),
            updated_at=None,
        )
        saved_task = await self._task_repository.save(task)
        return TaskDTO.from_entity(saved_task)
