from __future__ import annotations

from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.domain.entities.segment import Segment
from src.domain.value_objects.audio_quality import AudioQuality
from src.infrastructure.persistence.models.segment_model import SegmentModel
from src.infrastructure.persistence.repositories import SQLAlchemySegmentRepository
from src.infrastructure.persistence.session import Base


def make_segment(
    *,
    segment_id: str,
    created_at: datetime,
    task_id: str = "task_001",
    speaker_label: str = "speaker_01",
    audio_path: str = "/tmp/segment.wav",
    duration: float = 4.0,
    snr: float | None = 18.2,
    lang: str | None = "vi",
    transcript: str | None = "xin chao",
    is_valid: bool = True,
    has_single_speaker: bool = True,
    updated_at: datetime | None = None,
) -> Segment:
    return Segment(
        segment_id=segment_id,
        task_id=task_id,
        speaker_label=speaker_label,
        audio_path=audio_path,
        duration=duration,
        audio_quality=AudioQuality(snr_db=snr) if snr is not None else None,
        created_at=created_at,
        lang=lang,
        transcript=transcript,
        is_valid=is_valid,
        has_single_speaker=has_single_speaker,
        updated_at=updated_at,
    )


def build_repository() -> SQLAlchemySegmentRepository:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine, tables=[SegmentModel.__table__])
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    return SQLAlchemySegmentRepository(session_factory)


@pytest.mark.asyncio
async def test_save_persists_new_segment() -> None:
    repository = build_repository()
    segment = make_segment(
        segment_id="segment_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
    )

    saved = await repository.save(segment)
    persisted = await repository.find_by_id("segment_001")

    assert saved == segment
    assert persisted == segment


@pytest.mark.asyncio
async def test_save_updates_existing_segment() -> None:
    repository = build_repository()
    original = make_segment(
        segment_id="segment_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
    )
    await repository.save(original)

    updated = make_segment(
        segment_id="segment_001",
        created_at=datetime(2026, 5, 1, 2, 0, 0, tzinfo=timezone.utc),
        task_id="task_002",
        speaker_label="speaker_09",
        audio_path="/tmp/segment_v2.wav",
        duration=2.5,
        snr=None,
        lang="en",
        transcript=None,
        is_valid=False,
        has_single_speaker=False,
        updated_at=datetime(2026, 5, 1, 2, 30, 0, tzinfo=timezone.utc),
    )

    saved = await repository.save(updated)

    assert saved == updated
    assert await repository.find_by_id("segment_001") == updated


@pytest.mark.asyncio
async def test_find_by_id_returns_none_for_missing_segment() -> None:
    repository = build_repository()

    assert await repository.find_by_id("missing") is None


@pytest.mark.asyncio
async def test_find_by_task_id_returns_sorted_segments() -> None:
    repository = build_repository()
    first = make_segment(
        segment_id="segment_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
        task_id="task_001",
    )
    second = make_segment(
        segment_id="segment_002",
        created_at=datetime(2026, 5, 1, 2, 0, 0, tzinfo=timezone.utc),
        task_id="task_001",
    )
    other = make_segment(
        segment_id="segment_003",
        created_at=datetime(2026, 5, 1, 3, 0, 0, tzinfo=timezone.utc),
        task_id="task_002",
    )

    for segment in (first, second, other):
        await repository.save(segment)

    found = await repository.find_by_task_id("task_001")

    assert list(found) == [first, second]


@pytest.mark.asyncio
async def test_find_all_returns_segments_with_filters_limit_and_offset() -> None:
    repository = build_repository()
    first = make_segment(
        segment_id="segment_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
        task_id="task_001",
        lang="vi",
        is_valid=True,
    )
    second = make_segment(
        segment_id="segment_002",
        created_at=datetime(2026, 5, 1, 2, 0, 0, tzinfo=timezone.utc),
        task_id="task_001",
        lang="en",
        is_valid=False,
        has_single_speaker=False,
    )
    third = make_segment(
        segment_id="segment_003",
        created_at=datetime(2026, 5, 1, 3, 0, 0, tzinfo=timezone.utc),
        task_id="task_002",
        lang="en",
        is_valid=False,
        has_single_speaker=False,
    )

    for segment in (first, second, third):
        await repository.save(segment)

    all_segments = await repository.find_all()
    filtered = await repository.find_all(filters={"lang": "EN", "is_valid": False, "has_single_speaker": False})
    paged = await repository.find_all(limit=1, offset=1)

    assert list(all_segments) == [first, second, third]
    assert list(filtered) == [second, third]
    assert list(paged) == [second]


@pytest.mark.asyncio
async def test_find_all_rejects_unsupported_filter() -> None:
    repository = build_repository()

    with pytest.raises(ValueError, match="Unsupported segment filter: unknown"):
        await repository.find_all(filters={"unknown": "value"})


@pytest.mark.asyncio
async def test_find_all_rejects_negative_limit_and_offset() -> None:
    repository = build_repository()

    with pytest.raises(ValueError, match="limit must be greater than or equal to 0"):
        await repository.find_all(limit=-1)

    with pytest.raises(ValueError, match="offset must be greater than or equal to 0"):
        await repository.find_all(offset=-1)


@pytest.mark.asyncio
async def test_delete_removes_segment_and_reports_missing_rows() -> None:
    repository = build_repository()
    segment = make_segment(
        segment_id="segment_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
    )
    await repository.save(segment)

    deleted = await repository.delete("segment_001")
    deleted_missing = await repository.delete("segment_001")

    assert deleted is True
    assert deleted_missing is False
    assert await repository.find_by_id("segment_001") is None
