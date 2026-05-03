from __future__ import annotations

from src.application.dto.task_dto import TaskDTO
from src.domain.repositories.task_repository import TaskRepository


class GetTaskUseCase:
    def __init__(self, task_repository: TaskRepository) -> None:
        self._task_repository = task_repository

    async def execute(self, task_id: str) -> TaskDTO | None:
        task = await self._task_repository.find_by_id(task_id)
        return None if task is None else TaskDTO.from_entity(task)
