from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from src.domain.entities.performance_log import PerformanceLog


@dataclass(frozen=True)
class PerformanceLogDTO:
    performance_log_id: str | None
    task_id: str
    device: str
    created_at: datetime
    audio_duration: float | None
    upload_time: float | None
    vad_time: float | None
    diarization_time: float | None
    snr_time: float | None
    asr_time: float | None
    voicebio_time: float | None
    total_time: float | None
    effective_total_time: float | None
    throughput: float | None
    effective_throughput: float | None
    gpu_memory_mb: int | None
    cpu_usage_percent: float | None
    model_name: str | None

    @classmethod
    def from_entity(cls, performance_log: PerformanceLog) -> "PerformanceLogDTO":
        return cls(
            performance_log_id=performance_log.performance_log_id,
            task_id=performance_log.task_id,
            device=performance_log.device.value,
            created_at=performance_log.created_at,
            audio_duration=performance_log.audio_duration,
            upload_time=performance_log.upload_time,
            vad_time=performance_log.vad_time,
            diarization_time=performance_log.diarization_time,
            snr_time=performance_log.snr_time,
            asr_time=performance_log.asr_time,
            voicebio_time=performance_log.voicebio_time,
            total_time=performance_log.total_time,
            effective_total_time=performance_log.effective_total_time(),
            throughput=performance_log.throughput,
            effective_throughput=performance_log.effective_throughput(),
            gpu_memory_mb=performance_log.gpu_memory_mb,
            cpu_usage_percent=performance_log.cpu_usage_percent,
            model_name=performance_log.model_name,
        )


@dataclass(frozen=True)
class GetPerformanceLogsQuery:
    performance_log_id: str | None = None
    task_id: str | None = None
    device: str | None = None
    model_name: str | None = None
    limit: int | None = None
    offset: int = 0


@dataclass(frozen=True)
class GetPerformanceStatsQuery:
    task_id: str | None = None
    device: str | None = None
    model_name: str | None = None


@dataclass(frozen=True)
class PerformanceStatsDTO:
    total_logs: int
    unique_tasks: int
    avg_audio_duration: float | None
    avg_effective_total_time: float | None
    avg_effective_throughput: float | None
    min_effective_total_time: float | None
    max_effective_total_time: float | None
    device_counts: dict[str, int]


@dataclass(frozen=True)
class GetPerformanceSummaryQuery:
    task_id: str | None = None
    device: str | None = None
    model_name: str | None = None


@dataclass(frozen=True)
class PerformanceSummaryDTO:
    total_logs: int
    total_audio_duration: float
    total_measured_pipeline_time: float
    module_total_times: dict[str, float]
    module_avg_times: dict[str, float]
    slowest_module_counts: dict[str, int]
    slowest_module_leader: str | None


@dataclass(frozen=True)
class GetPerformanceChartsQuery:
    task_id: str | None = None
    device: str | None = None
    model_name: str | None = None
    bucket: str = "day"


@dataclass(frozen=True)
class PerformanceTimelinePointDTO:
    label: str
    started_at: datetime
    ended_at: datetime
    log_count: int
    avg_audio_duration: float | None
    avg_effective_total_time: float | None
    avg_effective_throughput: float | None


@dataclass(frozen=True)
class PerformanceChartsDTO:
    total_logs: int
    bucket: str
    timeline: list[PerformanceTimelinePointDTO]
    device_counts: dict[str, int]
    module_avg_times: dict[str, float]
    slowest_module_counts: dict[str, int]
