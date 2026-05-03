from __future__ import annotations

from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from src.domain.entities.performance_log import PerformanceLog, ProcessingDevice
from src.infrastructure.persistence.models import PerformanceLogModel
from src.infrastructure.persistence.session import Base


def make_performance_log() -> PerformanceLog:
    return PerformanceLog(
        performance_log_id="perf_001",
        task_id="task_001",
        device=ProcessingDevice.CUDA,
        created_at=datetime(2026, 5, 1, 1, 2, 3, tzinfo=timezone.utc),
        audio_duration=120.0,
        upload_time=1.2,
        vad_time=2.3,
        diarization_time=3.4,
        snr_time=0.8,
        asr_time=8.9,
        voicebio_time=1.7,
        total_time=18.3,
        throughput=6.56,
        gpu_memory_mb=4096,
        cpu_usage_percent=37.5,
        model_name="pipeline-v1",
    )


def make_cpu_performance_log() -> PerformanceLog:
    return PerformanceLog(
        performance_log_id="perf_002",
        task_id="task_002",
        device=ProcessingDevice.CPU,
        created_at=datetime(2026, 5, 1, 2, 2, 3, tzinfo=timezone.utc),
        audio_duration=60.0,
        upload_time=0.5,
        total_time=12.0,
        throughput=5.0,
        cpu_usage_percent=72.4,
        model_name=None,
    )


def test_performance_log_model_table_metadata() -> None:
    table = PerformanceLogModel.__table__

    assert table.name == "performance_logs"
    assert set(table.columns.keys()) == {
        "performance_log_id",
        "task_id",
        "device",
        "created_at",
        "audio_duration",
        "upload_time",
        "vad_time",
        "diarization_time",
        "snr_time",
        "asr_time",
        "voicebio_time",
        "total_time",
        "throughput",
        "gpu_memory_mb",
        "cpu_usage_percent",
        "model_name",
    }
    assert table.c.performance_log_id.primary_key
    assert not table.c.task_id.nullable
    assert not table.c.device.nullable
    assert not table.c.created_at.nullable


def test_performance_log_model_from_entity_maps_all_fields() -> None:
    performance_log = make_performance_log()

    model = PerformanceLogModel.from_entity(performance_log)

    assert model.performance_log_id == "perf_001"
    assert model.task_id == "task_001"
    assert model.device == "cuda"
    assert model.created_at == performance_log.created_at
    assert model.audio_duration == 120.0
    assert model.upload_time == 1.2
    assert model.vad_time == 2.3
    assert model.diarization_time == 3.4
    assert model.snr_time == 0.8
    assert model.asr_time == 8.9
    assert model.voicebio_time == 1.7
    assert model.total_time == 18.3
    assert model.throughput == 6.56
    assert model.gpu_memory_mb == 4096
    assert model.cpu_usage_percent == 37.5
    assert model.model_name == "pipeline-v1"


def test_performance_log_model_to_entity_maps_all_fields() -> None:
    model = PerformanceLogModel(
        performance_log_id="perf_001",
        task_id="task_001",
        device="cuda",
        created_at=datetime(2026, 5, 1, 1, 2, 3, tzinfo=timezone.utc),
        audio_duration=120.0,
        upload_time=1.2,
        vad_time=2.3,
        diarization_time=3.4,
        snr_time=0.8,
        asr_time=8.9,
        voicebio_time=1.7,
        total_time=18.3,
        throughput=6.56,
        gpu_memory_mb=4096,
        cpu_usage_percent=37.5,
        model_name="pipeline-v1",
    )

    performance_log = model.to_entity()

    assert performance_log == make_performance_log()


def test_performance_log_model_round_trip_preserves_domain_entity() -> None:
    performance_log = make_cpu_performance_log()

    model = PerformanceLogModel.from_entity(performance_log)
    restored = model.to_entity()

    assert restored == performance_log
    assert restored.device == ProcessingDevice.CPU
    assert restored.gpu_memory_mb is None


def test_performance_log_model_update_from_entity_updates_mutable_fields() -> None:
    model = PerformanceLogModel.from_entity(make_performance_log())
    updated_log = PerformanceLog(
        performance_log_id="perf_001",
        task_id="task_003",
        device=ProcessingDevice.CPU,
        created_at=datetime(2026, 5, 1, 3, 0, 0, tzinfo=timezone.utc),
        audio_duration=30.0,
        upload_time=0.4,
        vad_time=0.7,
        diarization_time=1.1,
        snr_time=0.2,
        asr_time=2.3,
        voicebio_time=0.6,
        total_time=5.3,
        throughput=5.66,
        gpu_memory_mb=None,
        cpu_usage_percent=81.0,
        model_name="pipeline-v2",
    )

    model.update_from_entity(updated_log)

    assert model.performance_log_id == "perf_001"
    assert model.task_id == "task_003"
    assert model.device == "cpu"
    assert model.created_at == updated_log.created_at
    assert model.audio_duration == 30.0
    assert model.total_time == 5.3
    assert model.throughput == 5.66
    assert model.gpu_memory_mb is None
    assert model.cpu_usage_percent == 81.0
    assert model.model_name == "pipeline-v2"


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("task_id", " ", "task_id is required"),
        ("device", "tpu", "device must be one of: cpu, cuda"),
        ("audio_duration", -1.0, "audio_duration must be greater than or equal to 0"),
        ("throughput", float("nan"), "throughput must be a finite number"),
        ("gpu_memory_mb", -1, "gpu_memory_mb must be greater than or equal to 0"),
        ("cpu_usage_percent", 120.0, "cpu_usage_percent must be between 0 and 100"),
    ],
)
def test_performance_log_model_to_entity_reuses_domain_validation(
    field: str,
    value: str | float | int,
    message: str,
) -> None:
    model = PerformanceLogModel.from_entity(make_performance_log())
    setattr(model, field, value)

    with pytest.raises(ValueError, match=message):
        model.to_entity()


def test_performance_log_model_can_create_sqlite_table_and_persist_row() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine, tables=[PerformanceLogModel.__table__])
    session_factory = sessionmaker(bind=engine)

    inspector = inspect(engine)
    assert "performance_logs" in inspector.get_table_names()

    with session_factory() as session:
        session.add(PerformanceLogModel.from_entity(make_performance_log()))
        session.commit()

        persisted = session.get(PerformanceLogModel, "perf_001")

    assert persisted is not None
    assert persisted.to_entity() == make_performance_log()
