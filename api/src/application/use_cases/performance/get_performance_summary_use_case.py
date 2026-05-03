from __future__ import annotations

from typing import Any

from src.application.dto.performance_dto import (
    GetPerformanceSummaryQuery,
    PerformanceSummaryDTO,
)
from src.domain.entities.performance_log import ProcessingDevice
from src.domain.repositories.performance_log_repository import PerformanceLogRepository


class GetPerformanceSummaryUseCase:
    def __init__(self, performance_log_repository: PerformanceLogRepository) -> None:
        self._performance_log_repository = performance_log_repository

    async def execute(self, query: GetPerformanceSummaryQuery) -> PerformanceSummaryDTO:
        filters: dict[str, Any] = {}
        if query.task_id is not None:
            filters["task_id"] = query.task_id
        if query.device is not None:
            filters["device"] = ProcessingDevice.from_value(query.device).value
        if query.model_name is not None:
            filters["model_name"] = query.model_name

        logs = list(await self._performance_log_repository.find_all(filters or None))

        module_sums = {
            "upload_time": 0.0,
            "vad_time": 0.0,
            "diarization_time": 0.0,
            "snr_time": 0.0,
            "asr_time": 0.0,
            "voicebio_time": 0.0,
        }
        slowest_module_counts: dict[str, int] = {}
        total_audio_duration = 0.0
        total_measured_pipeline_time = 0.0

        for log in logs:
            if log.audio_duration is not None:
                total_audio_duration += log.audio_duration
            total_measured_pipeline_time += log.measured_pipeline_time()

            for field_name in module_sums:
                value = getattr(log, field_name)
                if value is not None:
                    module_sums[field_name] += value

            slowest = log.slowest_module()
            if slowest is not None:
                module_name, _ = slowest
                slowest_module_counts[module_name] = slowest_module_counts.get(module_name, 0) + 1

        log_count = len(logs)
        module_avg_times = {
            key: (value / log_count if log_count else 0.0) for key, value in module_sums.items()
        }
        slowest_module_leader = None
        if slowest_module_counts:
            slowest_module_leader = max(
                slowest_module_counts.items(),
                key=lambda item: (item[1], item[0]),
            )[0]

        return PerformanceSummaryDTO(
            total_logs=log_count,
            total_audio_duration=total_audio_duration,
            total_measured_pipeline_time=total_measured_pipeline_time,
            module_total_times=module_sums,
            module_avg_times=module_avg_times,
            slowest_module_counts=slowest_module_counts,
            slowest_module_leader=slowest_module_leader,
        )
