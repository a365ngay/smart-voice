from __future__ import annotations

from typing import Any

from src.application.dto.performance_dto import GetPerformanceLogsQuery, PerformanceLogDTO
from src.domain.entities.performance_log import ProcessingDevice
from src.domain.repositories.performance_log_repository import PerformanceLogRepository


class GetPerformanceLogsUseCase:
    def __init__(self, performance_log_repository: PerformanceLogRepository) -> None:
        self._performance_log_repository = performance_log_repository

    async def execute(self, query: GetPerformanceLogsQuery) -> list[PerformanceLogDTO]:
        filters: dict[str, Any] = {}
        if query.performance_log_id is not None:
            filters["performance_log_id"] = query.performance_log_id
        if query.task_id is not None:
            filters["task_id"] = query.task_id
        if query.device is not None:
            filters["device"] = ProcessingDevice.from_value(query.device).value
        if query.model_name is not None:
            filters["model_name"] = query.model_name

        logs = await self._performance_log_repository.find_all(
            filters or None,
            limit=query.limit,
            offset=query.offset,
        )
        return [PerformanceLogDTO.from_entity(log) for log in logs]
