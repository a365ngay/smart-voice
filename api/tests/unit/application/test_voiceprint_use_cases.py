from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from typing import Any

from src.application.dto.voiceprint_dto import ListVoiceprintsQuery
from src.application.use_cases.voiceprints import GetVoiceprintUseCase, ListVoiceprintsUseCase
from src.domain.entities.voiceprint import Voiceprint
from src.domain.repositories.voiceprint_repository import VoiceprintRepository
from src.domain.value_objects.voiceprint_status import VoiceprintStatus


def make_voiceprint(
    *,
    voiceprint_id: str = "voiceprint-001",
    user_id: str = "user-001",
    phone: str = "0971234567",
    status: VoiceprintStatus | str = VoiceprintStatus.PENDING,
    created_at: datetime | None = None,
    source_task_id: str | None = None,
) -> Voiceprint:
    normalized_status = VoiceprintStatus.from_value(status)
    base_time = created_at or datetime(2026, 5, 1, tzinfo=timezone.utc)
    if normalized_status == VoiceprintStatus.ENROLLED:
        return Voiceprint(
            voiceprint_id=voiceprint_id,
            user_id=user_id,
            phone=phone,
            status=normalized_status,
            embedding=(0.1, 0.2, 0.3),
            model_name="speechbrain/spkrec-ecapa-voxceleb",
            model_version="2026.05",
            source_task_id=source_task_id or "task-001",
            source_segment_ids=("segment-001", "segment-002"),
            enrolled_at=base_time,
            created_at=base_time,
            updated_at=base_time,
        )
    return Voiceprint(
        voiceprint_id=voiceprint_id,
        user_id=user_id,
        phone=phone,
        status=normalized_status,
        created_at=base_time,
        source_task_id=source_task_id,
    )


class InMemoryVoiceprintRepository(VoiceprintRepository):
    def __init__(self, voiceprints: Sequence[Voiceprint] | None = None) -> None:
        self._voiceprints = {
            voiceprint.voiceprint_id: voiceprint for voiceprint in voiceprints or []
        }
        self.last_filters: Mapping[str, Any] | None = None
        self.last_limit: int | None = None
        self.last_offset: int = 0

    async def save(self, voiceprint: Voiceprint) -> Voiceprint:
        self._voiceprints[voiceprint.voiceprint_id] = voiceprint
        return voiceprint

    async def find_by_id(self, voiceprint_id: str) -> Voiceprint | None:
        return self._voiceprints.get(voiceprint_id)

    async def find_by_user_id(self, user_id: str) -> Sequence[Voiceprint]:
        return [voiceprint for voiceprint in self._voiceprints.values() if voiceprint.user_id == user_id]

    async def find_by_phone(self, phone: str) -> Sequence[Voiceprint]:
        return [voiceprint for voiceprint in self._voiceprints.values() if voiceprint.matches_phone(phone)]

    async def find_all(
        self,
        filters: Mapping[str, Any] | None = None,
        *,
        limit: int | None = None,
        offset: int = 0,
    ) -> Sequence[Voiceprint]:
        self.last_filters = filters
        self.last_limit = limit
        self.last_offset = offset
        items = list(self._voiceprints.values())
        if filters:
            for field_name, value in filters.items():
                items = [item for item in items if getattr(item, field_name) == value]
        items.sort(key=lambda item: (item.created_at, item.voiceprint_id))
        if offset:
            items = items[offset:]
        if limit is not None:
            items = items[:limit]
        return items

    async def delete(self, voiceprint_id: str) -> bool:
        return self._voiceprints.pop(voiceprint_id, None) is not None


async def test_list_voiceprints_use_case_normalizes_filters_before_repository_call() -> None:
    repository = InMemoryVoiceprintRepository(
        [make_voiceprint(voiceprint_id="voiceprint-001", status=VoiceprintStatus.ENROLLED)]
    )
    use_case = ListVoiceprintsUseCase(repository)

    result = await use_case.execute(
        ListVoiceprintsQuery(
            phone="+84 971 234 567",
            status="enrolled",
            source_task_id="task-001",
            limit=5,
            offset=1,
        )
    )

    assert repository.last_filters == {
        "phone": "+84 971 234 567",
        "status": "Enrolled",
        "source_task_id": "task-001",
    }
    assert repository.last_limit == 5
    assert repository.last_offset == 1
    assert result == []


async def test_list_voiceprints_use_case_returns_dtos_without_raw_embedding() -> None:
    repository = InMemoryVoiceprintRepository(
        [
            make_voiceprint(
                voiceprint_id="voiceprint-001",
                user_id="user-001",
                phone="0971234567",
                status=VoiceprintStatus.ENROLLED,
                created_at=datetime(2026, 5, 1, tzinfo=timezone.utc),
                source_task_id="task-001",
            )
        ]
    )
    use_case = ListVoiceprintsUseCase(repository)

    result = await use_case.execute(ListVoiceprintsQuery())

    assert len(result) == 1
    dto = result[0]
    assert dto.voiceprint_id == "voiceprint-001"
    assert dto.status == "Enrolled"
    assert dto.model_identity == "speechbrain/spkrec-ecapa-voxceleb:2026.05"
    assert dto.embedding_dimension == 3
    assert dto.can_verify is True
    assert dto.can_identify is True
    assert dto.source_segment_ids == ("segment-001", "segment-002")


async def test_get_voiceprint_use_case_returns_none_for_missing_voiceprint() -> None:
    repository = InMemoryVoiceprintRepository()
    use_case = GetVoiceprintUseCase(repository)

    result = await use_case.execute("missing-voiceprint")

    assert result is None


async def test_get_voiceprint_use_case_returns_voiceprint_dto() -> None:
    repository = InMemoryVoiceprintRepository(
        [
            make_voiceprint(
                voiceprint_id="voiceprint-001",
                user_id="user-001",
                phone="0971234567",
                status=VoiceprintStatus.ENROLLED,
                created_at=datetime(2026, 5, 1, tzinfo=timezone.utc),
                source_task_id="task-001",
            )
        ]
    )
    use_case = GetVoiceprintUseCase(repository)

    result = await use_case.execute("voiceprint-001")

    assert result is not None
    assert result.voiceprint_id == "voiceprint-001"
    assert result.status == "Enrolled"
    assert result.model_identity == "speechbrain/spkrec-ecapa-voxceleb:2026.05"
    assert result.embedding_dimension == 3
