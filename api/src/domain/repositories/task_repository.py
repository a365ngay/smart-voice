from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from typing import Any

from src.domain.entities.task import Task


class TaskRepository(ABC):
    @abstractmethod
    async def save(self, task: Task) -> Task:
        raise NotImplementedError

    @abstractmethod
    async def find_by_id(self, task_id: str) -> Task | None:
        raise NotImplementedError

    @abstractmethod
    async def find_all(
        self,
        filters: Mapping[str, Any] | None = None,
        *,
        limit: int | None = None,
        offset: int = 0,
    ) -> Sequence[Task]:
        raise NotImplementedError

    @abstractmethod
    async def delete(self, task_id: str) -> bool:
        raise NotImplementedError
