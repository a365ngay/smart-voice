from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from statistics import fmean
from typing import Any

from src.application.dto.performance_dto import (
    GetPerformanceChartsQuery,
    PerformanceChartsDTO,
    PerformanceTimelinePointDTO,
)
from src.domain.entities.performance_log import PerformanceLog, ProcessingDevice
from src.domain.repositories.performance_log_repository import PerformanceLogRepository

SUPPORTED_BUCKETS = {"day", "hour"}


def _average(values: list[float]) -> float | None:
    return fmean(values) if values else None


def _normalize_bucket(bucket: str) -> str:
    normalized = bucket.strip().lower()
    if normalized not in SUPPORTED_BUCKETS:
        raise ValueError("bucket must be one of: day, hour")
    return normalized


def _bucket_bounds(created_at: datetime, bucket: str) -> tuple[datetime, datetime, str]:
    current = created_at.astimezone(timezone.utc)
    if bucket == "hour":
        start = current.replace(minute=0, second=0, microsecond=0)
        end = start + timedelta(hours=1)
        label = start.strftime("%Y-%m-%dT%H:00:00Z")
        return start, end, label

    start = current.replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + timedelta(days=1)
    label = start.strftime("%Y-%m-%d")
    return start, end, label


class GetPerformanceChartsUseCase:
    def __init__(self, performance_log_repository: PerformanceLogRepository) -> None:
        self._performance_log_repository = performance_log_repository

    async def execute(self, query: GetPerformanceChartsQuery) -> PerformanceChartsDTO:
        filters: dict[str, Any] = {}
        if query.task_id is not None:
            filters["task_id"] = query.task_id
        if query.device is not None:
            filters["device"] = ProcessingDevice.from_value(query.device).value
        if query.model_name is not None:
            filters["model_name"] = query.model_name

        bucket = _normalize_bucket(query.bucket)
        logs = list(await self._performance_log_repository.find_all(filters or None))

        grouped_logs: dict[str, list[PerformanceLog]] = defaultdict(list)
        bucket_ranges: dict[str, tuple[datetime, datetime]] = {}
        device_counts: dict[str, int] = {}
        module_sums = {
            "upload_time": 0.0,
            "vad_time": 0.0,
            "diarization_time": 0.0,
            "snr_time": 0.0,
            "asr_time": 0.0,
            "voicebio_time": 0.0,
        }
        slowest_module_counts: dict[str, int] = {}

        for log in logs:
            start, end, label = _bucket_bounds(log.created_at, bucket)
            grouped_logs[label].append(log)
            bucket_ranges[label] = (start, end)

            device_counts[log.device.value] = device_counts.get(log.device.value, 0) + 1

            for field_name in module_sums:
                value = getattr(log, field_name)
                if value is not None:
                    module_sums[field_name] += value

            slowest = log.slowest_module()
            if slowest is not None:
                slowest_module_counts[slowest[0]] = slowest_module_counts.get(slowest[0], 0) + 1

        timeline: list[PerformanceTimelinePointDTO] = []
        for label in sorted(grouped_logs):
            items = grouped_logs[label]
            started_at, ended_at = bucket_ranges[label]
            audio_durations = [value for log in items if (value := log.audio_duration) is not None]
            total_times = [value for log in items if (value := log.effective_total_time()) is not None]
            throughputs = [value for log in items if (value := log.effective_throughput()) is not None]
            timeline.append(
                PerformanceTimelinePointDTO(
                    label=label,
                    started_at=started_at,
                    ended_at=ended_at,
                    log_count=len(items),
                    avg_audio_duration=_average(audio_durations),
                    avg_effective_total_time=_average(total_times),
                    avg_effective_throughput=_average(throughputs),
                )
            )

        log_count = len(logs)
        module_avg_times = {
            key: (value / log_count if log_count else 0.0) for key, value in module_sums.items()
        }

        return PerformanceChartsDTO(
            total_logs=log_count,
            bucket=bucket,
            timeline=timeline,
            device_counts=device_counts,
            module_avg_times=module_avg_times,
            slowest_module_counts=slowest_module_counts,
        )
