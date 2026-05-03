from __future__ import annotations

from typing import Any

from src.application.dto.voiceprint_dto import ListVoiceprintsQuery, VoiceprintDTO
from src.domain.repositories.voiceprint_repository import VoiceprintRepository
from src.domain.value_objects.voiceprint_status import VoiceprintStatus


class ListVoiceprintsUseCase:
    def __init__(self, voiceprint_repository: VoiceprintRepository) -> None:
        self._voiceprint_repository = voiceprint_repository

    async def execute(self, query: ListVoiceprintsQuery) -> list[VoiceprintDTO]:
        filters: dict[str, Any] = {}
        if query.voiceprint_id is not None:
            filters["voiceprint_id"] = query.voiceprint_id
        if query.user_id is not None:
            filters["user_id"] = query.user_id
        if query.phone is not None:
            filters["phone"] = query.phone
        if query.status is not None:
            filters["status"] = VoiceprintStatus.from_value(query.status).value
        if query.source_task_id is not None:
            filters["source_task_id"] = query.source_task_id

        voiceprints = await self._voiceprint_repository.find_all(
            filters or None,
            limit=query.limit,
            offset=query.offset,
        )
        return [VoiceprintDTO.from_entity(voiceprint) for voiceprint in voiceprints]
