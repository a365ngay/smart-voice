from __future__ import annotations

from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.domain.entities.performance_log import PerformanceLog, ProcessingDevice
from src.infrastructure.persistence.models.performance_log_model import PerformanceLogModel
from src.infrastructure.persistence.repositories import SQLAlchemyPerformanceLogRepository
from src.infrastructure.persistence.session import Base
from src.main import create_app
from src.presentation.dependencies import get_performance_log_repository


def make_performance_log(
    *,
    performance_log_id: str,
    task_id: str = "task-001",
    device: ProcessingDevice | str = ProcessingDevice.CPU,
    created_at: datetime | None = None,
    audio_duration: float = 60.0,
    upload_time: float = 0.5,
    vad_time: float = 0.7,
    diarization_time: float = 1.0,
    snr_time: float = 0.2,
    asr_time: float = 2.0,
    voicebio_time: float = 0.6,
    total_time: float = 5.0,
    throughput: float = 12.0,
    model_name: str | None = "pipeline-v1",
) -> PerformanceLog:
    return PerformanceLog(
        performance_log_id=performance_log_id,
        task_id=task_id,
        device=device,
        created_at=created_at or datetime(2026, 5, 1, tzinfo=timezone.utc),
        audio_duration=audio_duration,
        upload_time=upload_time,
        vad_time=vad_time,
        diarization_time=diarization_time,
        snr_time=snr_time,
        asr_time=asr_time,
        voicebio_time=voicebio_time,
        total_time=total_time,
        throughput=throughput,
        gpu_memory_mb=2048 if ProcessingDevice.from_value(device) == ProcessingDevice.CUDA else None,
        cpu_usage_percent=50.0,
        model_name=model_name,
    )


def build_client() -> tuple[TestClient, SQLAlchemyPerformanceLogRepository, FastAPI]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine, tables=[PerformanceLogModel.__table__])
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    repository = SQLAlchemyPerformanceLogRepository(session_factory)
    app = create_app()
    app.dependency_overrides[get_performance_log_repository] = lambda: repository
    return TestClient(app), repository, app


def test_get_performance_logs_route_returns_paginated_logs() -> None:
    client, repository, app = build_client()
    import asyncio

    asyncio.run(repository.save(make_performance_log(performance_log_id="perf-001")))
    asyncio.run(
        repository.save(
            make_performance_log(
                performance_log_id="perf-002",
                created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
                device=ProcessingDevice.CUDA,
                model_name="pipeline-v2",
            )
        )
    )

    response = client.get("/api/v1/performance/logs", params={"limit": 1, "offset": 1})

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 1
    assert payload["items"][0]["performance_log_id"] == "perf-002"
    assert payload["items"][0]["effective_total_time"] == 5.0
    assert payload["items"][0]["effective_throughput"] == 12.0

    app.dependency_overrides.clear()


def test_get_performance_logs_route_supports_filters() -> None:
    client, repository, app = build_client()
    import asyncio

    asyncio.run(repository.save(make_performance_log(performance_log_id="perf-001", device=ProcessingDevice.CPU)))
    asyncio.run(
        repository.save(
            make_performance_log(
                performance_log_id="perf-002",
                device=ProcessingDevice.CUDA,
                model_name="pipeline-v2",
            )
        )
    )

    response = client.get(
        "/api/v1/performance/logs",
        params={"device": "cuda", "model_name": "pipeline-v2"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 1
    assert payload["items"][0]["performance_log_id"] == "perf-002"
    assert payload["items"][0]["device"] == "cuda"

    app.dependency_overrides.clear()


def test_get_performance_logs_route_rejects_invalid_device_filter() -> None:
    client, _, app = build_client()

    response = client.get("/api/v1/performance/logs", params={"device": "tpu"})

    assert response.status_code == 400
    assert response.json()["detail"] == "device must be one of: cpu, cuda"

    app.dependency_overrides.clear()


def test_get_performance_stats_route_returns_aggregated_metrics() -> None:
    client, repository, app = build_client()
    import asyncio

    asyncio.run(
        repository.save(
            make_performance_log(
                performance_log_id="perf-001",
                task_id="task-001",
                device=ProcessingDevice.CPU,
                model_name="pipeline-v1",
            )
        )
    )
    asyncio.run(
        repository.save(
            make_performance_log(
                performance_log_id="perf-002",
                task_id="task-002",
                created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
                device=ProcessingDevice.CUDA,
                model_name="pipeline-v1",
            )
        )
    )

    response = client.get("/api/v1/performance/stats", params={"model_name": "pipeline-v1"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["total_logs"] == 2
    assert payload["unique_tasks"] == 2
    assert payload["avg_audio_duration"] == 60.0
    assert payload["avg_effective_total_time"] == 5.0
    assert payload["avg_effective_throughput"] == 12.0
    assert payload["device_counts"] == {"cpu": 1, "cuda": 1}

    app.dependency_overrides.clear()


def test_get_performance_stats_route_rejects_invalid_device_filter() -> None:
    client, _, app = build_client()

    response = client.get("/api/v1/performance/stats", params={"device": "tpu"})

    assert response.status_code == 400
    assert response.json()["detail"] == "device must be one of: cpu, cuda"

    app.dependency_overrides.clear()


def test_get_performance_summary_route_returns_aggregated_summary() -> None:
    client, repository, app = build_client()
    import asyncio

    asyncio.run(
        repository.save(
            make_performance_log(
                performance_log_id="perf-001",
                task_id="task-001",
                device=ProcessingDevice.CPU,
                model_name="pipeline-v1",
            )
        )
    )
    asyncio.run(
        repository.save(
            make_performance_log(
                performance_log_id="perf-002",
                task_id="task-002",
                created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
                device=ProcessingDevice.CUDA,
                model_name="pipeline-v1",
            )
        )
    )

    response = client.get("/api/v1/performance/summary", params={"model_name": "pipeline-v1"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["total_logs"] == 2
    assert payload["total_audio_duration"] == 120.0
    assert payload["total_measured_pipeline_time"] == 10.0
    assert payload["module_total_times"] == {
        "upload_time": 1.0,
        "vad_time": 1.4,
        "diarization_time": 2.0,
        "snr_time": 0.4,
        "asr_time": 4.0,
        "voicebio_time": 1.2,
    }
    assert payload["module_avg_times"] == {
        "upload_time": 0.5,
        "vad_time": 0.7,
        "diarization_time": 1.0,
        "snr_time": 0.2,
        "asr_time": 2.0,
        "voicebio_time": 0.6,
    }
    assert payload["slowest_module_counts"] == {"asr_time": 2}
    assert payload["slowest_module_leader"] == "asr_time"

    app.dependency_overrides.clear()


def test_get_performance_summary_route_rejects_invalid_device_filter() -> None:
    client, _, app = build_client()

    response = client.get("/api/v1/performance/summary", params={"device": "tpu"})

    assert response.status_code == 400
    assert response.json()["detail"] == "device must be one of: cpu, cuda"

    app.dependency_overrides.clear()


def test_get_performance_charts_route_returns_bucketed_chart_data() -> None:
    client, repository, app = build_client()
    import asyncio

    asyncio.run(
        repository.save(
            make_performance_log(
                performance_log_id="perf-001",
                task_id="task-001",
                device=ProcessingDevice.CPU,
                created_at=datetime(2026, 5, 1, 0, 15, tzinfo=timezone.utc),
                audio_duration=60.0,
                upload_time=0.4,
                vad_time=0.6,
                diarization_time=1.2,
                snr_time=0.3,
                asr_time=2.4,
                voicebio_time=0.5,
                total_time=5.0,
                throughput=12.0,
                model_name="pipeline-v1",
            )
        )
    )
    asyncio.run(
        repository.save(
            make_performance_log(
                performance_log_id="perf-002",
                task_id="task-002",
                device=ProcessingDevice.CUDA,
                created_at=datetime(2026, 5, 1, 0, 45, tzinfo=timezone.utc),
                audio_duration=30.0,
                upload_time=0.6,
                vad_time=0.9,
                diarization_time=1.5,
                snr_time=0.2,
                asr_time=2.0,
                voicebio_time=0.7,
                total_time=6.0,
                throughput=5.0,
                model_name="pipeline-v1",
            )
        )
    )
    asyncio.run(
        repository.save(
            make_performance_log(
                performance_log_id="perf-003",
                task_id="task-003",
                device=ProcessingDevice.CPU,
                created_at=datetime(2026, 5, 1, 1, 10, tzinfo=timezone.utc),
                audio_duration=90.0,
                upload_time=0.5,
                vad_time=0.8,
                diarization_time=1.1,
                snr_time=0.4,
                asr_time=3.0,
                voicebio_time=0.9,
                total_time=7.0,
                throughput=9.0,
                model_name="pipeline-v1",
            )
        )
    )

    response = client.get(
        "/api/v1/performance/charts",
        params={"model_name": "pipeline-v1", "bucket": "hour"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["total_logs"] == 3
    assert payload["bucket"] == "hour"
    assert payload["device_counts"] == {"cpu": 2, "cuda": 1}
    assert payload["module_avg_times"] == pytest.approx(
        {
            "upload_time": 0.5,
            "vad_time": 0.7666666666666667,
            "diarization_time": 1.2666666666666666,
            "snr_time": 0.3,
            "asr_time": 2.466666666666667,
            "voicebio_time": 0.7000000000000001,
        }
    )
    assert payload["slowest_module_counts"] == {"asr_time": 3}
    assert payload["timeline"][0]["label"] == "2026-05-01T00:00:00Z"
    assert payload["timeline"][0]["log_count"] == 2
    assert payload["timeline"][0]["avg_audio_duration"] == 45.0
    assert payload["timeline"][0]["avg_effective_total_time"] == 5.5
    assert payload["timeline"][0]["avg_effective_throughput"] == 8.5
    assert payload["timeline"][1]["label"] == "2026-05-01T01:00:00Z"
    assert payload["timeline"][1]["log_count"] == 1
    assert payload["timeline"][1]["avg_audio_duration"] == 90.0
    assert payload["timeline"][1]["avg_effective_total_time"] == 7.0
    assert payload["timeline"][1]["avg_effective_throughput"] == 9.0

    app.dependency_overrides.clear()


def test_get_performance_charts_route_rejects_invalid_bucket() -> None:
    client, _, app = build_client()

    response = client.get("/api/v1/performance/charts", params={"bucket": "week"})

    assert response.status_code == 400
    assert response.json()["detail"] == "bucket must be one of: day, hour"

    app.dependency_overrides.clear()
