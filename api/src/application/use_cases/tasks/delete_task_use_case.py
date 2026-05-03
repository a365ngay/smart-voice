from __future__ import annotations

from src.domain.repositories.task_repository import TaskRepository


class DeleteTaskUseCase:
    def __init__(self, task_repository: TaskRepository) -> None:
        self._task_repository = task_repository

    async def execute(self, task_id: str) -> bool:
        task = await self._task_repository.find_by_id(task_id)
        if task is None:
            return False
        if not task.can_delete():
            raise ValueError("Processing tasks cannot be deleted")
        return await self._task_repository.delete(task_id)
