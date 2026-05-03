from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from typing import Any

import pytest

from src.application.dto import GetPerformanceLogsQuery
from src.application.dto.performance_dto import (
    GetPerformanceChartsQuery,
    GetPerformanceStatsQuery,
    GetPerformanceSummaryQuery,
)
from src.application.use_cases.performance import (
    GetPerformanceChartsUseCase,
    GetPerformanceLogsUseCase,
    GetPerformanceStatsUseCase,
    GetPerformanceSummaryUseCase,
)
from src.domain.entities.performance_log import PerformanceLog, ProcessingDevice
from src.domain.repositories.performance_log_repository import PerformanceLogRepository


def make_performance_log(
    *,
    performance_log_id: str = "perf-001",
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
    total_time: float | None = 5.0,
    throughput: float | None = 12.0,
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


class InMemoryPerformanceLogRepository(PerformanceLogRepository):
    def __init__(self, logs: Sequence[PerformanceLog] | None = None) -> None:
        self._logs = {log.performance_log_id: log for log in logs or [] if log.performance_log_id is not None}
        self.last_filters: Mapping[str, Any] | None = None
        self.last_limit: int | None = None
        self.last_offset: int = 0

    async def save(self, performance_log: PerformanceLog) -> PerformanceLog:
        if performance_log.performance_log_id is not None:
            self._logs[performance_log.performance_log_id] = performance_log
        return performance_log

    async def find_by_id(self, performance_log_id: str) -> PerformanceLog | None:
        return self._logs.get(performance_log_id)

    async def find_by_task_id(self, task_id: str) -> Sequence[PerformanceLog]:
        return [log for log in self._logs.values() if log.task_id == task_id]

    async def find_all(
        self,
        filters: Mapping[str, Any] | None = None,
        *,
        limit: int | None = None,
        offset: int = 0,
    ) -> Sequence[PerformanceLog]:
        self.last_filters = filters
        self.last_limit = limit
        self.last_offset = offset
        items = list(self._logs.values())
        if filters:
            for field_name, value in filters.items():
                items = [item for item in items if getattr(item, field_name) == value]
        items.sort(key=lambda item: (item.created_at, item.performance_log_id or ""))
        if offset:
            items = items[offset:]
        if limit is not None:
            items = items[:limit]
        return items

    async def delete(self, performance_log_id: str) -> bool:
        return self._logs.pop(performance_log_id, None) is not None


async def test_get_performance_logs_use_case_returns_dtos_with_effective_metrics() -> None:
    repository = InMemoryPerformanceLogRepository(
        [make_performance_log(performance_log_id="perf-001", total_time=None, throughput=None)]
    )
    use_case = GetPerformanceLogsUseCase(repository)

    result = await use_case.execute(GetPerformanceLogsQuery())

    assert len(result) == 1
    assert result[0].performance_log_id == "perf-001"
    assert result[0].effective_total_time == 5.0
    assert result[0].effective_throughput == 12.0


async def test_get_performance_logs_use_case_normalizes_filters_before_repository_call() -> None:
    repository = InMemoryPerformanceLogRepository(
        [make_performance_log(performance_log_id="perf-001", device=ProcessingDevice.CUDA)]
    )
    use_case = GetPerformanceLogsUseCase(repository)

    await use_case.execute(
        GetPerformanceLogsQuery(device="cuda", task_id="task-001", limit=5, offset=1)
    )

    assert repository.last_filters == {"task_id": "task-001", "device": "cuda"}
    assert repository.last_limit == 5
    assert repository.last_offset == 1


async def test_get_performance_stats_use_case_returns_aggregated_metrics() -> None:
    repository = InMemoryPerformanceLogRepository(
        [
            make_performance_log(
                performance_log_id="perf-001",
                task_id="task-001",
                device=ProcessingDevice.CPU,
                total_time=5.0,
                throughput=12.0,
                model_name="pipeline-v1",
            ),
            make_performance_log(
                performance_log_id="perf-002",
                task_id="task-002",
                device=ProcessingDevice.CUDA,
                total_time=7.0,
                throughput=10.0,
                model_name="pipeline-v1",
            ),
        ]
    )
    use_case = GetPerformanceStatsUseCase(repository)

    result = await use_case.execute(GetPerformanceStatsQuery(model_name="pipeline-v1"))

    assert repository.last_filters == {"model_name": "pipeline-v1"}
    assert result.total_logs == 2
    assert result.unique_tasks == 2
    assert result.avg_audio_duration == 60.0
    assert result.avg_effective_total_time == 6.0
    assert result.avg_effective_throughput == 11.0
    assert result.min_effective_total_time == 5.0
    assert result.max_effective_total_time == 7.0
    assert result.device_counts == {"cpu": 1, "cuda": 1}


async def test_get_performance_summary_use_case_returns_aggregated_summary() -> None:
    repository = InMemoryPerformanceLogRepository(
        [
            make_performance_log(
                performance_log_id="perf-001",
                task_id="task-001",
                device=ProcessingDevice.CPU,
                total_time=5.0,
                throughput=12.0,
                model_name="pipeline-v1",
            ),
            make_performance_log(
                performance_log_id="perf-002",
                task_id="task-002",
                device=ProcessingDevice.CUDA,
                total_time=7.0,
                throughput=10.0,
                model_name="pipeline-v1",
            ),
        ]
    )
    use_case = GetPerformanceSummaryUseCase(repository)

    result = await use_case.execute(GetPerformanceSummaryQuery(model_name="pipeline-v1"))

    assert repository.last_filters == {"model_name": "pipeline-v1"}
    assert result.total_logs == 2
    assert result.total_audio_duration == 120.0
    assert result.total_measured_pipeline_time == 10.0
    assert result.module_total_times == {
        "upload_time": 1.0,
        "vad_time": 1.4,
        "diarization_time": 2.0,
        "snr_time": 0.4,
        "asr_time": 4.0,
        "voicebio_time": 1.2,
    }
    assert result.module_avg_times == {
        "upload_time": 0.5,
        "vad_time": 0.7,
        "diarization_time": 1.0,
        "snr_time": 0.2,
        "asr_time": 2.0,
        "voicebio_time": 0.6,
    }
    assert result.slowest_module_counts == {"asr_time": 2}
    assert result.slowest_module_leader == "asr_time"


async def test_get_performance_charts_use_case_returns_bucketed_chart_data() -> None:
    repository = InMemoryPerformanceLogRepository(
        [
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
            ),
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
            ),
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
            ),
        ]
    )
    use_case = GetPerformanceChartsUseCase(repository)

    result = await use_case.execute(
        GetPerformanceChartsQuery(model_name="pipeline-v1", bucket="hour")
    )

    assert repository.last_filters == {"model_name": "pipeline-v1"}
    assert result.total_logs == 3
    assert result.bucket == "hour"
    assert result.device_counts == {"cpu": 2, "cuda": 1}
    assert result.module_avg_times == pytest.approx(
        {
            "upload_time": 0.5,
            "vad_time": 0.7666666666666667,
            "diarization_time": 1.2666666666666666,
            "snr_time": 0.3,
            "asr_time": 2.466666666666667,
            "voicebio_time": 0.7000000000000001,
        }
    )
    assert result.slowest_module_counts == {"asr_time": 3}
    assert len(result.timeline) == 2
    assert result.timeline[0].label == "2026-05-01T00:00:00Z"
    assert result.timeline[0].log_count == 2
    assert result.timeline[0].avg_audio_duration == 45.0
    assert result.timeline[0].avg_effective_total_time == 5.5
    assert result.timeline[0].avg_effective_throughput == 8.5
    assert result.timeline[1].label == "2026-05-01T01:00:00Z"
    assert result.timeline[1].log_count == 1
    assert result.timeline[1].avg_audio_duration == 90.0
    assert result.timeline[1].avg_effective_total_time == 7.0
    assert result.timeline[1].avg_effective_throughput == 9.0
