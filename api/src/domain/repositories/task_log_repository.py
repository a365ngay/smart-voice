from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from typing import Any

from src.domain.entities.task_log import TaskLog


class TaskLogRepository(ABC):
    @abstractmethod
    async def save(self, task_log: TaskLog) -> TaskLog:
        raise NotImplementedError

    @abstractmethod
    async def find_by_id(self, task_log_id: str) -> TaskLog | None:
        raise NotImplementedError

    @abstractmethod
    async def find_by_task_id(
        self,
        task_id: str,
        *,
        limit: int | None = None,
        offset: int = 0,
    ) -> Sequence[TaskLog]:
        raise NotImplementedError

    @abstractmethod
    async def find_all(
        self,
        filters: Mapping[str, Any] | None = None,
        *,
        limit: int | None = None,
        offset: int = 0,
    ) -> Sequence[TaskLog]:
        raise NotImplementedError

    @abstractmethod
    async def delete(self, task_log_id: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    async def delete_by_task_id(self, task_id: str) -> int:
        raise NotImplementedError
