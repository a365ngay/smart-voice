from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone

from src.application.dto.task_dto import ExportTaskDTO, TaskDTO
from src.domain.repositories.task_repository import TaskRepository


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ExportTaskUseCase:
    def __init__(
        self,
        task_repository: TaskRepository,
        *,
        now_factory: Callable[[], datetime] | None = None,
    ) -> None:
        self._task_repository = task_repository
        self._now_factory = now_factory or _utcnow

    async def execute(self, task_id: str) -> ExportTaskDTO | None:
        task = await self._task_repository.find_by_id(task_id)
        if task is None:
            return None
        if not task.can_export():
            raise ValueError(f"Task is not exportable in status: {task.status.value}")

        task_dto = TaskDTO.from_entity(task)
        export_stem = task.file_name.rsplit(".", 1)[0] if "." in task.file_name else task.file_name
        export_name = f"{export_stem}-{task.task_id}.json"
        summary = f"Export manifest for task {task.task_id} in status {task.status.value}"

        return ExportTaskDTO(
            task=task_dto,
            export_name=export_name,
            exported_at=self._now_factory(),
            format="json",
            summary=summary,
        )
