from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from typing import Any

from src.domain.entities.voiceprint import Voiceprint


class VoiceprintRepository(ABC):
    @abstractmethod
    async def save(self, voiceprint: Voiceprint) -> Voiceprint:
        raise NotImplementedError

    @abstractmethod
    async def find_by_id(self, voiceprint_id: str) -> Voiceprint | None:
        raise NotImplementedError

    @abstractmethod
    async def find_by_user_id(self, user_id: str) -> Sequence[Voiceprint]:
        raise NotImplementedError

    @abstractmethod
    async def find_by_phone(self, phone: str) -> Sequence[Voiceprint]:
        raise NotImplementedError

    @abstractmethod
    async def find_all(
        self,
        filters: Mapping[str, Any] | None = None,
        *,
        limit: int | None = None,
        offset: int = 0,
    ) -> Sequence[Voiceprint]:
        raise NotImplementedError

    @abstractmethod
    async def delete(self, voiceprint_id: str) -> bool:
        raise NotImplementedError
