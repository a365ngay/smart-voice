from __future__ import annotations

from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.domain.entities.performance_log import PerformanceLog, ProcessingDevice
from src.infrastructure.persistence.models.performance_log_model import PerformanceLogModel
from src.infrastructure.persistence.repositories import SQLAlchemyPerformanceLogRepository
from src.infrastructure.persistence.session import Base


def make_performance_log(
    *,
    performance_log_id: str | None,
    created_at: datetime,
    task_id: str = "task_001",
    device: ProcessingDevice = ProcessingDevice.CPU,
    audio_duration: float | None = 60.0,
    upload_time: float | None = 0.5,
    vad_time: float | None = 0.7,
    diarization_time: float | None = 1.0,
    snr_time: float | None = 0.2,
    asr_time: float | None = 2.0,
    voicebio_time: float | None = 0.6,
    total_time: float | None = 5.0,
    throughput: float | None = 12.0,
    gpu_memory_mb: int | None = None,
    cpu_usage_percent: float | None = 50.0,
    model_name: str | None = "pipeline-v1",
) -> PerformanceLog:
    return PerformanceLog(
        performance_log_id=performance_log_id,
        task_id=task_id,
        device=device,
        created_at=created_at,
        audio_duration=audio_duration,
        upload_time=upload_time,
        vad_time=vad_time,
        diarization_time=diarization_time,
        snr_time=snr_time,
        asr_time=asr_time,
        voicebio_time=voicebio_time,
        total_time=total_time,
        throughput=throughput,
        gpu_memory_mb=gpu_memory_mb,
        cpu_usage_percent=cpu_usage_percent,
        model_name=model_name,
    )


def build_repository() -> SQLAlchemyPerformanceLogRepository:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine, tables=[PerformanceLogModel.__table__])
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    return SQLAlchemyPerformanceLogRepository(session_factory)


@pytest.mark.asyncio
async def test_save_persists_new_performance_log() -> None:
    repository = build_repository()
    performance_log = make_performance_log(
        performance_log_id="perf_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
    )

    saved = await repository.save(performance_log)
    persisted = await repository.find_by_id("perf_001")

    assert saved == performance_log
    assert persisted == performance_log


@pytest.mark.asyncio
async def test_save_updates_existing_performance_log() -> None:
    repository = build_repository()
    original = make_performance_log(
        performance_log_id="perf_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
        device=ProcessingDevice.CPU,
    )
    await repository.save(original)

    updated = make_performance_log(
        performance_log_id="perf_001",
        created_at=datetime(2026, 5, 1, 2, 0, 0, tzinfo=timezone.utc),
        task_id="task_002",
        device=ProcessingDevice.CUDA,
        gpu_memory_mb=4096,
        cpu_usage_percent=35.0,
        model_name="pipeline-v2",
    )

    saved = await repository.save(updated)

    assert saved == updated
    assert await repository.find_by_id("perf_001") == updated


@pytest.mark.asyncio
async def test_save_rejects_missing_performance_log_id() -> None:
    repository = build_repository()
    performance_log = make_performance_log(
        performance_log_id=None,
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
    )

    with pytest.raises(ValueError, match="performance_log_id is required for persistence"):
        await repository.save(performance_log)


@pytest.mark.asyncio
async def test_find_by_id_returns_none_for_missing_performance_log() -> None:
    repository = build_repository()

    assert await repository.find_by_id("missing") is None


@pytest.mark.asyncio
async def test_find_by_task_id_returns_sorted_performance_logs() -> None:
    repository = build_repository()
    first = make_performance_log(
        performance_log_id="perf_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
        task_id="task_001",
    )
    second = make_performance_log(
        performance_log_id="perf_002",
        created_at=datetime(2026, 5, 1, 2, 0, 0, tzinfo=timezone.utc),
        task_id="task_001",
    )
    other = make_performance_log(
        performance_log_id="perf_003",
        created_at=datetime(2026, 5, 1, 3, 0, 0, tzinfo=timezone.utc),
        task_id="task_002",
    )

    for performance_log in (first, second, other):
        await repository.save(performance_log)

    found = await repository.find_by_task_id("task_001")

    assert list(found) == [first, second]


@pytest.mark.asyncio
async def test_find_all_returns_logs_with_filters_limit_and_offset() -> None:
    repository = build_repository()
    first = make_performance_log(
        performance_log_id="perf_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
        device=ProcessingDevice.CPU,
        model_name="pipeline-v1",
    )
    second = make_performance_log(
        performance_log_id="perf_002",
        created_at=datetime(2026, 5, 1, 2, 0, 0, tzinfo=timezone.utc),
        device=ProcessingDevice.CUDA,
        model_name="pipeline-v2",
    )
    third = make_performance_log(
        performance_log_id="perf_003",
        created_at=datetime(2026, 5, 1, 3, 0, 0, tzinfo=timezone.utc),
        device=ProcessingDevice.CUDA,
        model_name="pipeline-v2",
    )

    for performance_log in (first, second, third):
        await repository.save(performance_log)

    all_logs = await repository.find_all()
    filtered = await repository.find_all(filters={"device": "cuda", "model_name": "pipeline-v2"})
    paged = await repository.find_all(limit=1, offset=1)

    assert list(all_logs) == [first, second, third]
    assert list(filtered) == [second, third]
    assert list(paged) == [second]


@pytest.mark.asyncio
async def test_find_all_rejects_unsupported_filter() -> None:
    repository = build_repository()

    with pytest.raises(ValueError, match="Unsupported performance log filter: unknown"):
        await repository.find_all(filters={"unknown": "value"})


@pytest.mark.asyncio
async def test_find_all_rejects_negative_limit_and_offset() -> None:
    repository = build_repository()

    with pytest.raises(ValueError, match="limit must be greater than or equal to 0"):
        await repository.find_all(limit=-1)

    with pytest.raises(ValueError, match="offset must be greater than or equal to 0"):
        await repository.find_all(offset=-1)


@pytest.mark.asyncio
async def test_delete_removes_performance_log_and_reports_missing_rows() -> None:
    repository = build_repository()
    performance_log = make_performance_log(
        performance_log_id="perf_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
    )
    await repository.save(performance_log)

    deleted = await repository.delete("perf_001")
    deleted_missing = await repository.delete("perf_001")

    assert deleted is True
    assert deleted_missing is False
    assert await repository.find_by_id("perf_001") is None
