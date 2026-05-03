from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from src.application.dto.performance_dto import PerformanceChartsDTO, PerformanceTimelinePointDTO


class PerformanceTimelinePointResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    label: str
    started_at: datetime
    ended_at: datetime
    log_count: int
    avg_audio_duration: float | None
    avg_effective_total_time: float | None
    avg_effective_throughput: float | None

    @classmethod
    def from_dto(cls, dto: PerformanceTimelinePointDTO) -> "PerformanceTimelinePointResponse":
        return cls(
            label=dto.label,
            started_at=dto.started_at,
            ended_at=dto.ended_at,
            log_count=dto.log_count,
            avg_audio_duration=dto.avg_audio_duration,
            avg_effective_total_time=dto.avg_effective_total_time,
            avg_effective_throughput=dto.avg_effective_throughput,
        )


class PerformanceChartsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    total_logs: int
    bucket: str
    timeline: list[PerformanceTimelinePointResponse]
    device_counts: dict[str, int]
    module_avg_times: dict[str, float]
    slowest_module_counts: dict[str, int]

    @classmethod
    def from_dto(cls, dto: PerformanceChartsDTO) -> "PerformanceChartsResponse":
        return cls(
            total_logs=dto.total_logs,
            bucket=dto.bucket,
            timeline=[PerformanceTimelinePointResponse.from_dto(item) for item in dto.timeline],
            device_counts=dto.device_counts,
            module_avg_times=dto.module_avg_times,
            slowest_module_counts=dto.slowest_module_counts,
        )
