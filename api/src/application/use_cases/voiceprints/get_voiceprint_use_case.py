from __future__ import annotations

from src.application.dto.voiceprint_dto import VoiceprintDTO
from src.domain.repositories.voiceprint_repository import VoiceprintRepository


class GetVoiceprintUseCase:
    def __init__(self, voiceprint_repository: VoiceprintRepository) -> None:
        self._voiceprint_repository = voiceprint_repository

    async def execute(self, voiceprint_id: str) -> VoiceprintDTO | None:
        voiceprint = await self._voiceprint_repository.find_by_id(voiceprint_id)
        return None if voiceprint is None else VoiceprintDTO.from_entity(voiceprint)
