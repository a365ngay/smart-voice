from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from src.application.dto.performance_dto import PerformanceSummaryDTO


class PerformanceSummaryResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total_logs: int
    total_audio_duration: float
    total_measured_pipeline_time: float
    module_total_times: dict[str, float]
    module_avg_times: dict[str, float]
    slowest_module_counts: dict[str, int]
    slowest_module_leader: str | None

    @classmethod
    def from_dto(cls, dto: PerformanceSummaryDTO) -> "PerformanceSummaryResponse":
        return cls(
            total_logs=dto.total_logs,
            total_audio_duration=dto.total_audio_duration,
            total_measured_pipeline_time=dto.total_measured_pipeline_time,
            module_total_times=dto.module_total_times,
            module_avg_times=dto.module_avg_times,
            slowest_module_counts=dto.slowest_module_counts,
            slowest_module_leader=dto.slowest_module_leader,
        )
