from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from src.domain.entities.voiceprint import Voiceprint


@dataclass(frozen=True)
class VoiceprintDTO:
    voiceprint_id: str
    user_id: str
    phone: str
    status: str
    model_name: str | None
    model_version: str | None
    model_identity: str | None
    source_task_id: str | None
    source_segment_ids: tuple[str, ...]
    embedding_dimension: int
    can_verify: bool
    can_identify: bool
    enrolled_at: datetime | None
    created_at: datetime
    updated_at: datetime | None
    failure_reason: str | None

    @classmethod
    def from_entity(cls, voiceprint: Voiceprint) -> "VoiceprintDTO":
        return cls(
            voiceprint_id=voiceprint.voiceprint_id,
            user_id=voiceprint.user_id,
            phone=voiceprint.phone,
            status=voiceprint.status.value,
            model_name=voiceprint.model_name,
            model_version=voiceprint.model_version,
            model_identity=voiceprint.model_identity(),
            source_task_id=voiceprint.source_task_id,
            source_segment_ids=voiceprint.source_segment_ids,
            embedding_dimension=voiceprint.embedding_dimension(),
            can_verify=voiceprint.can_verify(),
            can_identify=voiceprint.can_identify(),
            enrolled_at=voiceprint.enrolled_at,
            created_at=voiceprint.created_at,
            updated_at=voiceprint.updated_at,
            failure_reason=voiceprint.failure_reason,
        )


@dataclass(frozen=True)
class ListVoiceprintsQuery:
    voiceprint_id: str | None = None
    user_id: str | None = None
    phone: str | None = None
    status: str | None = None
    source_task_id: str | None = None
    limit: int | None = None
    offset: int = 0
