from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.domain.entities.voiceprint import Voiceprint
from src.domain.value_objects.voiceprint_status import VoiceprintStatus
from src.infrastructure.persistence.models.datetime_utils import ensure_timezone
from src.infrastructure.persistence.session import Base


class VoiceprintModel(Base):
    __tablename__ = "voiceprints"

    voiceprint_id: Mapped[str] = mapped_column(String(255), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    phone: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    embedding: Mapped[list[float] | None] = mapped_column(JSON, nullable=True)
    model_name: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    model_version: Mapped[str | None] = mapped_column(String(100), nullable=True)
    source_task_id: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    source_segment_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    enrolled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    failure_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    def to_entity(self) -> Voiceprint:
        return Voiceprint(
            voiceprint_id=self.voiceprint_id,
            user_id=self.user_id,
            phone=self.phone,
            status=VoiceprintStatus.from_value(self.status),
            embedding=tuple(self.embedding) if self.embedding is not None else None,
            model_name=self.model_name,
            model_version=self.model_version,
            source_task_id=self.source_task_id,
            source_segment_ids=tuple(self.source_segment_ids or ()),
            enrolled_at=ensure_timezone(self.enrolled_at),
            created_at=ensure_timezone(self.created_at),
            updated_at=ensure_timezone(self.updated_at),
            failure_reason=self.failure_reason,
        )

    @classmethod
    def from_entity(cls, voiceprint: Voiceprint) -> "VoiceprintModel":
        return cls(
            voiceprint_id=voiceprint.voiceprint_id,
            user_id=voiceprint.user_id,
            phone=voiceprint.phone,
            status=voiceprint.status.value,
            embedding=list(voiceprint.embedding) if voiceprint.embedding is not None else None,
            model_name=voiceprint.model_name,
            model_version=voiceprint.model_version,
            source_task_id=voiceprint.source_task_id,
            source_segment_ids=list(voiceprint.source_segment_ids),
            enrolled_at=voiceprint.enrolled_at,
            created_at=voiceprint.created_at,
            updated_at=voiceprint.updated_at,
            failure_reason=voiceprint.failure_reason,
        )

    def update_from_entity(self, voiceprint: Voiceprint) -> None:
        self.user_id = voiceprint.user_id
        self.phone = voiceprint.phone
        self.status = voiceprint.status.value
        self.embedding = list(voiceprint.embedding) if voiceprint.embedding is not None else None
        self.model_name = voiceprint.model_name
        self.model_version = voiceprint.model_version
        self.source_task_id = voiceprint.source_task_id
        self.source_segment_ids = list(voiceprint.source_segment_ids)
        self.enrolled_at = voiceprint.enrolled_at
        self.created_at = voiceprint.created_at
        self.updated_at = voiceprint.updated_at
        self.failure_reason = voiceprint.failure_reason
