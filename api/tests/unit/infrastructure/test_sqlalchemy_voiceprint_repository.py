from __future__ import annotations

from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.domain.entities.voiceprint import Voiceprint
from src.domain.value_objects.voiceprint_status import VoiceprintStatus
from src.infrastructure.persistence.models.voiceprint_model import VoiceprintModel
from src.infrastructure.persistence.repositories import SQLAlchemyVoiceprintRepository
from src.infrastructure.persistence.session import Base


def make_pending_voiceprint(
    *,
    voiceprint_id: str,
    created_at: datetime,
    user_id: str = "user_001",
    phone: str = "0971234567",
) -> Voiceprint:
    return Voiceprint(
        voiceprint_id=voiceprint_id,
        user_id=user_id,
        phone=phone,
        status=VoiceprintStatus.PENDING,
        created_at=created_at,
    )


def make_enrolled_voiceprint(
    *,
    voiceprint_id: str,
    created_at: datetime,
    user_id: str = "user_001",
    phone: str = "0971234567",
    source_task_id: str = "task_001",
) -> Voiceprint:
    return Voiceprint(
        voiceprint_id=voiceprint_id,
        user_id=user_id,
        phone=phone,
        status=VoiceprintStatus.ENROLLED,
        embedding=(0.1, 0.2, 0.3),
        model_name="speechbrain/spkrec-ecapa-voxceleb",
        model_version="2026.05",
        source_task_id=source_task_id,
        source_segment_ids=("segment_001", "segment_002"),
        enrolled_at=created_at,
        created_at=created_at,
        updated_at=created_at,
    )


def build_repository() -> SQLAlchemyVoiceprintRepository:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine, tables=[VoiceprintModel.__table__])
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    return SQLAlchemyVoiceprintRepository(session_factory)


@pytest.mark.asyncio
async def test_save_persists_new_voiceprint() -> None:
    repository = build_repository()
    voiceprint = make_pending_voiceprint(
        voiceprint_id="voiceprint_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
    )

    saved = await repository.save(voiceprint)
    persisted = await repository.find_by_id("voiceprint_001")

    assert saved == voiceprint
    assert persisted == voiceprint


@pytest.mark.asyncio
async def test_save_updates_existing_voiceprint() -> None:
    repository = build_repository()
    original = make_pending_voiceprint(
        voiceprint_id="voiceprint_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
    )
    await repository.save(original)

    updated = make_enrolled_voiceprint(
        voiceprint_id="voiceprint_001",
        created_at=datetime(2026, 5, 1, 2, 0, 0, tzinfo=timezone.utc),
        user_id="user_002",
        phone="+84 971 234 567",
        source_task_id="task_002",
    )

    saved = await repository.save(updated)

    assert saved == updated
    assert await repository.find_by_id("voiceprint_001") == updated


@pytest.mark.asyncio
async def test_find_by_id_returns_none_for_missing_voiceprint() -> None:
    repository = build_repository()

    assert await repository.find_by_id("missing") is None


@pytest.mark.asyncio
async def test_find_by_user_id_returns_sorted_voiceprints() -> None:
    repository = build_repository()
    first = make_pending_voiceprint(
        voiceprint_id="voiceprint_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
        user_id="user_001",
    )
    second = make_enrolled_voiceprint(
        voiceprint_id="voiceprint_002",
        created_at=datetime(2026, 5, 1, 2, 0, 0, tzinfo=timezone.utc),
        user_id="user_001",
    )
    other = make_pending_voiceprint(
        voiceprint_id="voiceprint_003",
        created_at=datetime(2026, 5, 1, 3, 0, 0, tzinfo=timezone.utc),
        user_id="user_002",
    )

    for voiceprint in (first, second, other):
        await repository.save(voiceprint)

    found = await repository.find_by_user_id("user_001")

    assert list(found) == [first, second]


@pytest.mark.asyncio
async def test_find_by_phone_uses_normalized_phone() -> None:
    repository = build_repository()
    first = make_pending_voiceprint(
        voiceprint_id="voiceprint_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
        phone="+84971234567",
    )
    second = make_pending_voiceprint(
        voiceprint_id="voiceprint_002",
        created_at=datetime(2026, 5, 1, 2, 0, 0, tzinfo=timezone.utc),
        phone="0987654321",
    )

    await repository.save(first)
    await repository.save(second)

    found = await repository.find_by_phone("+84 971 234 567")

    assert list(found) == [first]


@pytest.mark.asyncio
async def test_find_all_returns_voiceprints_with_filters_limit_and_offset() -> None:
    repository = build_repository()
    first = make_pending_voiceprint(
        voiceprint_id="voiceprint_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
        user_id="user_001",
    )
    second = make_enrolled_voiceprint(
        voiceprint_id="voiceprint_002",
        created_at=datetime(2026, 5, 1, 2, 0, 0, tzinfo=timezone.utc),
        user_id="user_002",
        source_task_id="task_123",
    )
    third = make_enrolled_voiceprint(
        voiceprint_id="voiceprint_003",
        created_at=datetime(2026, 5, 1, 3, 0, 0, tzinfo=timezone.utc),
        user_id="user_003",
        source_task_id="task_123",
    )

    for voiceprint in (first, second, third):
        await repository.save(voiceprint)

    all_voiceprints = await repository.find_all()
    filtered = await repository.find_all(filters={"status": "Enrolled", "source_task_id": "task_123"})
    paged = await repository.find_all(limit=1, offset=1)

    assert list(all_voiceprints) == [first, second, third]
    assert list(filtered) == [second, third]
    assert list(paged) == [second]


@pytest.mark.asyncio
async def test_find_all_supports_phone_filter_with_normalization() -> None:
    repository = build_repository()
    first = make_pending_voiceprint(
        voiceprint_id="voiceprint_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
        phone="+84971234567",
    )
    second = make_pending_voiceprint(
        voiceprint_id="voiceprint_002",
        created_at=datetime(2026, 5, 1, 2, 0, 0, tzinfo=timezone.utc),
        phone="0987654321",
    )

    await repository.save(first)
    await repository.save(second)

    filtered = await repository.find_all(filters={"phone": "+84 971 234 567"})

    assert list(filtered) == [first]


@pytest.mark.asyncio
async def test_find_all_rejects_unsupported_filter() -> None:
    repository = build_repository()

    with pytest.raises(ValueError, match="Unsupported voiceprint filter: unknown"):
        await repository.find_all(filters={"unknown": "value"})


@pytest.mark.asyncio
async def test_find_all_rejects_negative_limit_and_offset() -> None:
    repository = build_repository()

    with pytest.raises(ValueError, match="limit must be greater than or equal to 0"):
        await repository.find_all(limit=-1)

    with pytest.raises(ValueError, match="offset must be greater than or equal to 0"):
        await repository.find_all(offset=-1)


@pytest.mark.asyncio
async def test_delete_removes_voiceprint_and_reports_missing_rows() -> None:
    repository = build_repository()
    voiceprint = make_pending_voiceprint(
        voiceprint_id="voiceprint_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
    )
    await repository.save(voiceprint)

    deleted = await repository.delete("voiceprint_001")
    deleted_missing = await repository.delete("voiceprint_001")

    assert deleted is True
    assert deleted_missing is False
    assert await repository.find_by_id("voiceprint_001") is None
