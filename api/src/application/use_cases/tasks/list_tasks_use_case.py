from __future__ import annotations

from typing import Any

from src.application.dto.task_dto import ListTasksQuery, TaskDTO
from src.domain.repositories.task_repository import TaskRepository
from src.domain.value_objects.processing_mode import ProcessingMode
from src.domain.value_objects.task_status import TaskStatus


class ListTasksUseCase:
    def __init__(self, task_repository: TaskRepository) -> None:
        self._task_repository = task_repository

    async def execute(self, query: ListTasksQuery) -> list[TaskDTO]:
        filters: dict[str, Any] = {}
        if query.task_id is not None:
            filters["task_id"] = query.task_id
        if query.file_name is not None:
            filters["file_name"] = query.file_name
        if query.mode is not None:
            filters["mode"] = ProcessingMode.from_value(query.mode).value
        if query.phone is not None:
            filters["phone"] = query.phone
        if query.status is not None:
            filters["status"] = TaskStatus.from_value(query.status).value

        tasks = await self._task_repository.find_all(
            filters or None,
            limit=query.limit,
            offset=query.offset,
        )
        return [TaskDTO.from_entity(task) for task in tasks]
