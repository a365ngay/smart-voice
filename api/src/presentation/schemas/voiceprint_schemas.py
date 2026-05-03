from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from src.application.dto.voiceprint_dto import VoiceprintDTO


class VoiceprintResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    voiceprint_id: str
    user_id: str
    phone: str
    status: str
    model_name: str | None
    model_version: str | None
    model_identity: str | None
    source_task_id: str | None
    source_segment_ids: list[str]
    embedding_dimension: int
    can_verify: bool
    can_identify: bool
    enrolled_at: datetime | None
    created_at: datetime
    updated_at: datetime | None
    failure_reason: str | None

    @classmethod
    def from_dto(cls, dto: VoiceprintDTO) -> "VoiceprintResponse":
        return cls(
            voiceprint_id=dto.voiceprint_id,
            user_id=dto.user_id,
            phone=dto.phone,
            status=dto.status,
            model_name=dto.model_name,
            model_version=dto.model_version,
            model_identity=dto.model_identity,
            source_task_id=dto.source_task_id,
            source_segment_ids=list(dto.source_segment_ids),
            embedding_dimension=dto.embedding_dimension,
            can_verify=dto.can_verify,
            can_identify=dto.can_identify,
            enrolled_at=dto.enrolled_at,
            created_at=dto.created_at,
            updated_at=dto.updated_at,
            failure_reason=dto.failure_reason,
        )


class VoiceprintListResponse(BaseModel):
    items: list[VoiceprintResponse]
    total: int
    limit: int | None
    offset: int
