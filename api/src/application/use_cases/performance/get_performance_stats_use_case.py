from __future__ import annotations

from statistics import fmean
from typing import Any

from src.application.dto.performance_dto import GetPerformanceStatsQuery, PerformanceStatsDTO
from src.domain.entities.performance_log import ProcessingDevice
from src.domain.repositories.performance_log_repository import PerformanceLogRepository


def _average(values: list[float]) -> float | None:
    return fmean(values) if values else None


class GetPerformanceStatsUseCase:
    def __init__(self, performance_log_repository: PerformanceLogRepository) -> None:
        self._performance_log_repository = performance_log_repository

    async def execute(self, query: GetPerformanceStatsQuery) -> PerformanceStatsDTO:
        filters: dict[str, Any] = {}
        if query.task_id is not None:
            filters["task_id"] = query.task_id
        if query.device is not None:
            filters["device"] = ProcessingDevice.from_value(query.device).value
        if query.model_name is not None:
            filters["model_name"] = query.model_name

        logs = list(await self._performance_log_repository.find_all(filters or None))

        audio_durations = [value for log in logs if (value := log.audio_duration) is not None]
        total_times = [
            value for log in logs if (value := log.effective_total_time()) is not None
        ]
        throughputs = [
            value for log in logs if (value := log.effective_throughput()) is not None
        ]

        device_counts: dict[str, int] = {}
        for log in logs:
            device_counts[log.device.value] = device_counts.get(log.device.value, 0) + 1

        return PerformanceStatsDTO(
            total_logs=len(logs),
            unique_tasks=len({log.task_id for log in logs}),
            avg_audio_duration=_average(audio_durations),
            avg_effective_total_time=_average(total_times),
            avg_effective_throughput=_average(throughputs),
            min_effective_total_time=min(total_times) if total_times else None,
            max_effective_total_time=max(total_times) if total_times else None,
            device_counts=device_counts,
        )
