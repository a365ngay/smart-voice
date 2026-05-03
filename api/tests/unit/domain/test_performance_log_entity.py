from __future__ import annotations

from datetime import datetime, timezone

import pytest

from src.domain.entities.performance_log import PerformanceLog, ProcessingDevice


def created_at() -> datetime:
    return datetime(2026, 4, 30, tzinfo=timezone.utc)


def make_performance_log(**overrides) -> PerformanceLog:
    kwargs = {
        "performance_log_id": " perf_001 ",
        "task_id": " task_001 ",
        "audio_duration": 120.0,
        "upload_time": 2.0,
        "vad_time": 3.0,
        "diarization_time": 4.0,
        "snr_time": 1.0,
        "asr_time": 12.0,
        "voicebio_time": 3.0,
        "total_time": 25.0,
        "throughput": 4.8,
        "device": " CUDA ",
        "gpu_memory_mb": 2048,
        "cpu_usage_percent": 65.5,
        "model_name": " speechbrain/spkrec-ecapa-voxceleb ",
        "created_at": created_at(),
    }
    kwargs.update(overrides)
    return PerformanceLog(**kwargs)


def test_performance_log_normalizes_fields() -> None:
    log = make_performance_log()

    assert log.performance_log_id == "perf_001"
    assert log.task_id == "task_001"
    assert log.device == ProcessingDevice.CUDA
    assert log.uses_gpu()
    assert log.has_gpu_metrics()
    assert log.has_cpu_metrics()
    assert log.model_name == "speechbrain/spkrec-ecapa-voxceleb"
    assert log.audio_duration == 120.0
    assert log.throughput == 4.8


def test_module_and_pipeline_timings_exclude_missing_values() -> None:
    log = make_performance_log(
        total_time=None,
        throughput=None,
        vad_time=None,
        asr_time=None,
    )

    assert log.module_timings() == {
        "diarization_time": 4.0,
        "snr_time": 1.0,
        "voicebio_time": 3.0,
    }
    assert log.pipeline_timings() == {
        "upload_time": 2.0,
        "diarization_time": 4.0,
        "snr_time": 1.0,
        "voicebio_time": 3.0,
    }
    assert log.module_processing_time() == 8.0
    assert log.measured_pipeline_time() == 10.0


def test_effective_total_time_prefers_explicit_total_time() -> None:
    log = make_performance_log(total_time=30.0)

    assert log.effective_total_time() == 30.0
    assert log.calculate_throughput() == 4.0


def test_effective_total_time_uses_measured_pipeline_when_total_missing() -> None:
    log = make_performance_log(total_time=None, throughput=None)

    assert log.effective_total_time() == 25.0
    assert log.calculate_throughput() == 4.8
    assert log.effective_throughput() == 4.8
    assert log.is_complete()


def test_effective_throughput_prefers_explicit_value() -> None:
    log = make_performance_log(total_time=20.0, throughput=99.0)

    assert log.calculate_throughput() == 6.0
    assert log.effective_throughput() == 99.0


@pytest.mark.parametrize(
    "overrides",
    [
        {"audio_duration": None},
        {"audio_duration": 0},
        {"total_time": 0, "vad_time": None, "diarization_time": None, "snr_time": None, "asr_time": None, "voicebio_time": None, "upload_time": None},
    ],
)
def test_calculate_throughput_returns_none_when_inputs_are_missing_or_zero(overrides: dict) -> None:
    log = make_performance_log(throughput=None, **overrides)

    assert log.calculate_throughput() is None


def test_slowest_module_returns_largest_module_timing() -> None:
    log = make_performance_log()

    assert log.slowest_module() == ("asr_time", 12.0)


def test_slowest_module_returns_none_without_module_timings() -> None:
    log = make_performance_log(
        vad_time=None,
        diarization_time=None,
        snr_time=None,
        asr_time=None,
        voicebio_time=None,
    )

    assert log.slowest_module() is None


def test_recalculate_totals_sets_total_time_and_throughput() -> None:
    log = make_performance_log(total_time=None, throughput=None)

    log.recalculate_totals()

    assert log.total_time == 25.0
    assert log.throughput == 4.8


def test_recalculate_totals_preserves_existing_total_when_no_timings_exist() -> None:
    log = make_performance_log(
        total_time=10.0,
        throughput=None,
        upload_time=None,
        vad_time=None,
        diarization_time=None,
        snr_time=None,
        asr_time=None,
        voicebio_time=None,
    )

    log.recalculate_totals()

    assert log.total_time == 10.0
    assert log.throughput == 12.0


def test_cpu_device_has_no_gpu_metrics_by_default() -> None:
    log = make_performance_log(device=ProcessingDevice.CPU, gpu_memory_mb=None)

    assert log.device == ProcessingDevice.CPU
    assert not log.uses_gpu()
    assert not log.has_gpu_metrics()


def test_task_id_is_required() -> None:
    with pytest.raises(ValueError, match="task_id is required"):
        make_performance_log(task_id=" ")


def test_unknown_device_is_rejected() -> None:
    with pytest.raises(ValueError, match="device must be one of"):
        make_performance_log(device="tpu")


@pytest.mark.parametrize(
    "field_name",
    [
        "audio_duration",
        "upload_time",
        "vad_time",
        "diarization_time",
        "snr_time",
        "asr_time",
        "voicebio_time",
        "total_time",
        "throughput",
    ],
)
def test_non_negative_float_fields_reject_negative_values(field_name: str) -> None:
    with pytest.raises(ValueError, match=f"{field_name} must be greater than or equal to 0"):
        make_performance_log(**{field_name: -0.1})


@pytest.mark.parametrize(
    "field_name",
    [
        "audio_duration",
        "upload_time",
        "vad_time",
        "diarization_time",
        "snr_time",
        "asr_time",
        "voicebio_time",
        "total_time",
        "throughput",
    ],
)
def test_float_fields_reject_non_finite_values(field_name: str) -> None:
    with pytest.raises(ValueError, match=f"{field_name} must be a finite number"):
        make_performance_log(**{field_name: float("nan")})


def test_gpu_memory_must_be_non_negative() -> None:
    with pytest.raises(ValueError, match="gpu_memory_mb must be greater than or equal to 0"):
        make_performance_log(gpu_memory_mb=-1)


@pytest.mark.parametrize("cpu_usage_percent", [-0.1, 100.1])
def test_cpu_usage_must_be_between_zero_and_one_hundred(cpu_usage_percent: float) -> None:
    with pytest.raises(ValueError, match="cpu_usage_percent must be"):
        make_performance_log(cpu_usage_percent=cpu_usage_percent)


def test_optional_text_fields_can_be_cleared() -> None:
    log = make_performance_log(performance_log_id=" ", model_name=" ")

    assert log.performance_log_id is None
    assert log.model_name is None
