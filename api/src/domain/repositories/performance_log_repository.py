from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from typing import Any

from src.domain.entities.performance_log import PerformanceLog


class PerformanceLogRepository(ABC):
    @abstractmethod
    async def save(self, performance_log: PerformanceLog) -> PerformanceLog:
        raise NotImplementedError

    @abstractmethod
    async def find_by_id(self, performance_log_id: str) -> PerformanceLog | None:
        raise NotImplementedError

    @abstractmethod
    async def find_by_task_id(self, task_id: str) -> Sequence[PerformanceLog]:
        raise NotImplementedError

    @abstractmethod
    async def find_all(
        self,
        filters: Mapping[str, Any] | None = None,
        *,
        limit: int | None = None,
        offset: int = 0,
    ) -> Sequence[PerformanceLog]:
        raise NotImplementedError

    @abstractmethod
    async def delete(self, performance_log_id: str) -> bool:
        raise NotImplementedError
