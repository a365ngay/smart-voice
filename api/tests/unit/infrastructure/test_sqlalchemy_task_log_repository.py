from __future__ import annotations

from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.domain.entities.task_log import TaskLog
from src.domain.value_objects.task_log_level import TaskLogLevel
from src.infrastructure.persistence.models.task_log_model import TaskLogModel
from src.infrastructure.persistence.repositories import SQLAlchemyTaskLogRepository
from src.infrastructure.persistence.session import Base


def make_task_log(
    *,
    task_log_id: str | None,
    created_at: datetime,
    task_id: str = "task_001",
    level: TaskLogLevel = TaskLogLevel.INFO,
    module: str = "asr",
    message: str = "transcription completed",
    progress: float | None = 50.0,
) -> TaskLog:
    return TaskLog(
        task_log_id=task_log_id,
        task_id=task_id,
        level=level,
        module=module,
        message=message,
        progress=progress,
        created_at=created_at,
    )


def build_repository() -> SQLAlchemyTaskLogRepository:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine, tables=[TaskLogModel.__table__])
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    return SQLAlchemyTaskLogRepository(session_factory)


@pytest.mark.asyncio
async def test_save_persists_new_task_log() -> None:
    repository = build_repository()
    task_log = make_task_log(
        task_log_id="log_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
    )

    saved = await repository.save(task_log)
    persisted = await repository.find_by_id("log_001")

    assert saved == task_log
    assert persisted == task_log


@pytest.mark.asyncio
async def test_save_updates_existing_task_log() -> None:
    repository = build_repository()
    original = make_task_log(
        task_log_id="log_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
    )
    await repository.save(original)

    updated = make_task_log(
        task_log_id="log_001",
        created_at=datetime(2026, 5, 1, 2, 0, 0, tzinfo=timezone.utc),
        task_id="task_002",
        level=TaskLogLevel.WARNING,
        module="diarization",
        message="speaker split confidence is low",
        progress=72.5,
    )

    saved = await repository.save(updated)

    assert saved == updated
    assert await repository.find_by_id("log_001") == updated


@pytest.mark.asyncio
async def test_save_rejects_missing_task_log_id() -> None:
    repository = build_repository()
    task_log = make_task_log(
        task_log_id=None,
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
    )

    with pytest.raises(ValueError, match="task_log_id is required for persistence"):
        await repository.save(task_log)


@pytest.mark.asyncio
async def test_find_by_id_returns_none_for_missing_task_log() -> None:
    repository = build_repository()

    assert await repository.find_by_id("missing") is None


@pytest.mark.asyncio
async def test_find_by_task_id_returns_sorted_logs_and_supports_pagination() -> None:
    repository = build_repository()
    first = make_task_log(
        task_log_id="log_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
        task_id="task_001",
    )
    second = make_task_log(
        task_log_id="log_002",
        created_at=datetime(2026, 5, 1, 2, 0, 0, tzinfo=timezone.utc),
        task_id="task_001",
    )
    other = make_task_log(
        task_log_id="log_003",
        created_at=datetime(2026, 5, 1, 3, 0, 0, tzinfo=timezone.utc),
        task_id="task_002",
    )

    for task_log in (first, second, other):
        await repository.save(task_log)

    found = await repository.find_by_task_id("task_001")
    paged = await repository.find_by_task_id("task_001", limit=1, offset=1)

    assert list(found) == [first, second]
    assert list(paged) == [second]


@pytest.mark.asyncio
async def test_find_all_returns_logs_with_filters_limit_and_offset() -> None:
    repository = build_repository()
    first = make_task_log(
        task_log_id="log_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
        task_id="task_001",
        level=TaskLogLevel.INFO,
        module="asr",
    )
    second = make_task_log(
        task_log_id="log_002",
        created_at=datetime(2026, 5, 1, 2, 0, 0, tzinfo=timezone.utc),
        task_id="task_001",
        level=TaskLogLevel.ERROR,
        module="vad",
    )
    third = make_task_log(
        task_log_id="log_003",
        created_at=datetime(2026, 5, 1, 3, 0, 0, tzinfo=timezone.utc),
        task_id="task_002",
        level=TaskLogLevel.ERROR,
        module="vad",
    )

    for task_log in (first, second, third):
        await repository.save(task_log)

    all_logs = await repository.find_all()
    filtered = await repository.find_all(filters={"level": "ERROR", "module": "vad"})
    paged = await repository.find_all(limit=1, offset=1)

    assert list(all_logs) == [first, second, third]
    assert list(filtered) == [second, third]
    assert list(paged) == [second]


@pytest.mark.asyncio
async def test_find_all_rejects_unsupported_filter() -> None:
    repository = build_repository()

    with pytest.raises(ValueError, match="Unsupported task log filter: unknown"):
        await repository.find_all(filters={"unknown": "value"})


@pytest.mark.asyncio
async def test_find_all_and_find_by_task_id_reject_negative_limit_and_offset() -> None:
    repository = build_repository()

    with pytest.raises(ValueError, match="limit must be greater than or equal to 0"):
        await repository.find_all(limit=-1)

    with pytest.raises(ValueError, match="offset must be greater than or equal to 0"):
        await repository.find_all(offset=-1)

    with pytest.raises(ValueError, match="limit must be greater than or equal to 0"):
        await repository.find_by_task_id("task_001", limit=-1)

    with pytest.raises(ValueError, match="offset must be greater than or equal to 0"):
        await repository.find_by_task_id("task_001", offset=-1)


@pytest.mark.asyncio
async def test_delete_removes_task_log_and_reports_missing_rows() -> None:
    repository = build_repository()
    task_log = make_task_log(
        task_log_id="log_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
    )
    await repository.save(task_log)

    deleted = await repository.delete("log_001")
    deleted_missing = await repository.delete("log_001")

    assert deleted is True
    assert deleted_missing is False
    assert await repository.find_by_id("log_001") is None


@pytest.mark.asyncio
async def test_delete_by_task_id_removes_all_logs_for_task() -> None:
    repository = build_repository()
    first = make_task_log(
        task_log_id="log_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
        task_id="task_001",
    )
    second = make_task_log(
        task_log_id="log_002",
        created_at=datetime(2026, 5, 1, 2, 0, 0, tzinfo=timezone.utc),
        task_id="task_001",
    )
    other = make_task_log(
        task_log_id="log_003",
        created_at=datetime(2026, 5, 1, 3, 0, 0, tzinfo=timezone.utc),
        task_id="task_002",
    )

    for task_log in (first, second, other):
        await repository.save(task_log)

    deleted_count = await repository.delete_by_task_id("task_001")
    remaining_for_task = await repository.find_by_task_id("task_001")
    other_task_logs = await repository.find_by_task_id("task_002")

    assert deleted_count == 2
    assert list(remaining_for_task) == []
    assert list(other_task_logs) == [other]
