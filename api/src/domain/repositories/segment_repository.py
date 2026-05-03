from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from typing import Any

from src.domain.entities.segment import Segment


class SegmentRepository(ABC):
    @abstractmethod
    async def save(self, segment: Segment) -> Segment:
        raise NotImplementedError

    @abstractmethod
    async def find_by_id(self, segment_id: str) -> Segment | None:
        raise NotImplementedError

    @abstractmethod
    async def find_by_task_id(self, task_id: str) -> Sequence[Segment]:
        raise NotImplementedError

    @abstractmethod
    async def find_all(
        self,
        filters: Mapping[str, Any] | None = None,
        *,
        limit: int | None = None,
        offset: int = 0,
    ) -> Sequence[Segment]:
        raise NotImplementedError

    @abstractmethod
    async def delete(self, segment_id: str) -> bool:
        raise NotImplementedError
