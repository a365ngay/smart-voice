from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone

from src.domain.entities.user import normalize_phone
from src.domain.value_objects.voiceprint_status import VoiceprintStatus


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def normalize_embedding(embedding: Sequence[float] | None) -> tuple[float, ...] | None:
    if embedding is None:
        return None

    normalized = tuple(float(value) for value in embedding)
    if not normalized:
        raise ValueError("embedding must contain at least one value")
    if not all(math.isfinite(value) for value in normalized):
        raise ValueError("embedding values must be finite numbers")

    return normalized


def normalize_segment_ids(segment_ids: Iterable[str] | None) -> tuple[str, ...]:
    if segment_ids is None:
        return ()

    normalized = tuple(segment_id.strip() for segment_id in segment_ids if segment_id.strip())
    if len(normalized) != len(set(normalized)):
        raise ValueError("source_segment_ids must be unique")

    return normalized


def normalize_optional_text(value: str | None) -> str | None:
    if value is None:
        return None

    normalized = value.strip()
    return normalized or None


@dataclass
class Voiceprint:
    voiceprint_id: str
    user_id: str
    phone: str
    status: VoiceprintStatus
    created_at: datetime
    embedding: tuple[float, ...] | None = None
    model_name: str | None = None
    model_version: str | None = None
    source_task_id: str | None = None
    source_segment_ids: tuple[str, ...] = ()
    enrolled_at: datetime | None = None
    updated_at: datetime | None = None
    failure_reason: str | None = None

    def __post_init__(self) -> None:
        self.voiceprint_id = self.voiceprint_id.strip()
        self.user_id = self.user_id.strip()
        self.phone = normalize_phone(self.phone)
        self.status = VoiceprintStatus.from_value(self.status)
        self.embedding = normalize_embedding(self.embedding)
        self.model_name = normalize_optional_text(self.model_name)
        self.model_version = normalize_optional_text(self.model_version)
        self.source_task_id = normalize_optional_text(self.source_task_id)
        self.source_segment_ids = normalize_segment_ids(self.source_segment_ids)
        self.failure_reason = normalize_optional_text(self.failure_reason)

        if not self.voiceprint_id:
            raise ValueError("voiceprint_id is required")
        if not self.user_id:
            raise ValueError("user_id is required")

        self._validate_status_consistency()

    def is_pending(self) -> bool:
        return self.status == VoiceprintStatus.PENDING

    def is_enrolled(self) -> bool:
        return self.status == VoiceprintStatus.ENROLLED

    def is_failed(self) -> bool:
        return self.status == VoiceprintStatus.FAILED

    def is_disabled(self) -> bool:
        return self.status == VoiceprintStatus.DISABLED

    def has_embedding(self) -> bool:
        return self.embedding is not None

    def embedding_dimension(self) -> int:
        return len(self.embedding or ())

    def can_verify(self) -> bool:
        return self.status.can_verify() and self.has_embedding()

    def can_identify(self) -> bool:
        return self.can_verify()

    def model_identity(self) -> str | None:
        if not self.model_name:
            return None
        if not self.model_version:
            return self.model_name
        return f"{self.model_name}:{self.model_version}"

    def belongs_to_user(self, user_id: str) -> bool:
        return self.user_id == user_id.strip()

    def matches_phone(self, phone: str) -> bool:
        return self.phone == normalize_phone(phone)

    def was_created_from_segment(self, segment_id: str) -> bool:
        return segment_id.strip() in self.source_segment_ids

    def mark_enrolled(
        self,
        *,
        embedding: Sequence[float],
        model_name: str,
        model_version: str | None = None,
        source_task_id: str | None = None,
        source_segment_ids: Iterable[str] | None = None,
        now: datetime | None = None,
    ) -> None:
        normalized_embedding = normalize_embedding(embedding)
        normalized_model_name = normalize_optional_text(model_name)
        if normalized_model_name is None:
            raise ValueError("model_name is required")

        self.embedding = normalized_embedding
        self.model_name = normalized_model_name
        self.model_version = normalize_optional_text(model_version)
        self.source_task_id = normalize_optional_text(source_task_id)
        self.source_segment_ids = normalize_segment_ids(source_segment_ids)
        self.status = VoiceprintStatus.ENROLLED
        self.enrolled_at = now or _utcnow()
        self.updated_at = self.enrolled_at
        self.failure_reason = None

    def mark_failed(self, reason: str, now: datetime | None = None) -> None:
        normalized_reason = normalize_optional_text(reason)
        if normalized_reason is None:
            raise ValueError("failure reason is required")

        self.status = VoiceprintStatus.FAILED
        self.failure_reason = normalized_reason
        self.updated_at = now or _utcnow()

    def disable(self, now: datetime | None = None) -> None:
        if self.is_disabled():
            return

        self.status = VoiceprintStatus.DISABLED
        self.updated_at = now or _utcnow()

    def reactivate(self, now: datetime | None = None) -> None:
        if not self.is_disabled():
            return
        if not self.has_embedding():
            raise ValueError("disabled voiceprint cannot be reactivated without an embedding")

        self.status = VoiceprintStatus.ENROLLED
        self.updated_at = now or _utcnow()

    def _validate_status_consistency(self) -> None:
        if self.status == VoiceprintStatus.ENROLLED:
            if self.embedding is None:
                raise ValueError("enrolled voiceprint requires an embedding")
            if self.model_name is None:
                raise ValueError("enrolled voiceprint requires model_name")
            if self.enrolled_at is None:
                raise ValueError("enrolled voiceprint requires enrolled_at")

        if self.status == VoiceprintStatus.FAILED and self.failure_reason is None:
            raise ValueError("failed voiceprint requires failure_reason")
