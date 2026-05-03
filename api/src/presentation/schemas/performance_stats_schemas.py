from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from src.application.dto.performance_dto import PerformanceStatsDTO


class PerformanceStatsResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total_logs: int
    unique_tasks: int
    avg_audio_duration: float | None
    avg_effective_total_time: float | None
    avg_effective_throughput: float | None
    min_effective_total_time: float | None
    max_effective_total_time: float | None
    device_counts: dict[str, int]

    @classmethod
    def from_dto(cls, dto: PerformanceStatsDTO) -> "PerformanceStatsResponse":
        return cls(
            total_logs=dto.total_logs,
            unique_tasks=dto.unique_tasks,
            avg_audio_duration=dto.avg_audio_duration,
            avg_effective_total_time=dto.avg_effective_total_time,
            avg_effective_throughput=dto.avg_effective_throughput,
            min_effective_total_time=dto.min_effective_total_time,
            max_effective_total_time=dto.max_effective_total_time,
            device_counts=dto.device_counts,
        )
