from __future__ import annotations

from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.domain.entities.task import Task
from src.domain.value_objects.processing_mode import ProcessingMode
from src.domain.value_objects.task_status import TaskStatus
from src.infrastructure.persistence.models.task_model import TaskModel
from src.infrastructure.persistence.repositories import SQLAlchemyTaskRepository
from src.infrastructure.persistence.session import Base


def make_task(
    *,
    task_id: str,
    created_at: datetime,
    file_name: str = "call.mp3",
    mode: ProcessingMode = ProcessingMode.MANUAL,
    phone: str | None = "0971234567",
    status: TaskStatus = TaskStatus.PENDING,
    duration: float | None = 10.0,
    processing_time: float | None = None,
    updated_at: datetime | None = None,
) -> Task:
    return Task(
        task_id=task_id,
        file_name=file_name,
        source_storage_url=None,
        source_stored_file_name=None,
        source_content_type=None,
        mode=mode,
        phone=phone,
        status=status,
        duration=duration,
        processing_time=processing_time,
        created_at=created_at,
        updated_at=updated_at,
    )


def build_repository() -> SQLAlchemyTaskRepository:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine, tables=[TaskModel.__table__])
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    return SQLAlchemyTaskRepository(session_factory)


@pytest.mark.asyncio
async def test_save_persists_new_task() -> None:
    repository = build_repository()
    task = make_task(
        task_id="task_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
    )

    saved = await repository.save(task)
    persisted = await repository.find_by_id("task_001")

    assert saved == task
    assert persisted == task


@pytest.mark.asyncio
async def test_save_updates_existing_task() -> None:
    repository = build_repository()
    original = make_task(
        task_id="task_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
    )
    await repository.save(original)

    updated = make_task(
        task_id="task_001",
        file_name="call_reprocessed.wav",
        mode=ProcessingMode.API,
        phone=None,
        status=TaskStatus.DONE_SAMPLES,
        duration=25.0,
        processing_time=4.5,
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
        updated_at=datetime(2026, 5, 1, 2, 0, 0, tzinfo=timezone.utc),
    )

    saved = await repository.save(updated)

    assert saved == updated
    assert await repository.find_by_id("task_001") == updated


@pytest.mark.asyncio
async def test_find_by_id_returns_none_for_missing_task() -> None:
    repository = build_repository()

    assert await repository.find_by_id("missing") is None


@pytest.mark.asyncio
async def test_find_all_returns_tasks_with_filters_limit_and_offset() -> None:
    repository = build_repository()
    first = make_task(
        task_id="task_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
        status=TaskStatus.PENDING,
        mode=ProcessingMode.MANUAL,
    )
    second = make_task(
        task_id="task_002",
        created_at=datetime(2026, 5, 1, 2, 0, 0, tzinfo=timezone.utc),
        status=TaskStatus.DONE_SAMPLES,
        mode=ProcessingMode.API,
    )
    third = make_task(
        task_id="task_003",
        created_at=datetime(2026, 5, 1, 3, 0, 0, tzinfo=timezone.utc),
        phone="0987654321",
        status=TaskStatus.DONE_SAMPLES,
        mode=ProcessingMode.API,
    )

    for task in (first, second, third):
        await repository.save(task)

    all_tasks = await repository.find_all()
    filtered = await repository.find_all(filters={"status": "Done - Samples", "mode": "api"})
    paged = await repository.find_all(limit=1, offset=1)

    assert list(all_tasks) == [first, second, third]
    assert list(filtered) == [second, third]
    assert list(paged) == [second]


@pytest.mark.asyncio
async def test_find_all_supports_phone_filter() -> None:
    repository = build_repository()
    first = make_task(
        task_id="task_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
        phone="0971234567",
    )
    second = make_task(
        task_id="task_002",
        created_at=datetime(2026, 5, 1, 2, 0, 0, tzinfo=timezone.utc),
        phone="0987654321",
    )

    await repository.save(first)
    await repository.save(second)

    filtered = await repository.find_all(filters={"phone": "0987654321"})

    assert list(filtered) == [second]


@pytest.mark.asyncio
async def test_find_all_rejects_unsupported_filter() -> None:
    repository = build_repository()

    with pytest.raises(ValueError, match="Unsupported task filter: unknown"):
        await repository.find_all(filters={"unknown": "value"})


@pytest.mark.asyncio
async def test_find_all_rejects_negative_limit_and_offset() -> None:
    repository = build_repository()

    with pytest.raises(ValueError, match="limit must be greater than or equal to 0"):
        await repository.find_all(limit=-1)

    with pytest.raises(ValueError, match="offset must be greater than or equal to 0"):
        await repository.find_all(offset=-1)


@pytest.mark.asyncio
async def test_delete_removes_task_and_reports_missing_rows() -> None:
    repository = build_repository()
    task = make_task(
        task_id="task_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
    )
    await repository.save(task)

    deleted = await repository.delete("task_001")
    deleted_missing = await repository.delete("task_001")

    assert deleted is True
    assert deleted_missing is False
    assert await repository.find_by_id("task_001") is None
