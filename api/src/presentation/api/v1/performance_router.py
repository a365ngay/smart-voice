from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from src.application.dto import (
    GetPerformanceChartsQuery,
    GetPerformanceLogsQuery,
    GetPerformanceStatsQuery,
    GetPerformanceSummaryQuery,
)
from src.application.use_cases.performance import (
    GetPerformanceChartsUseCase,
    GetPerformanceLogsUseCase,
    GetPerformanceStatsUseCase,
    GetPerformanceSummaryUseCase,
)
from src.domain.repositories.performance_log_repository import PerformanceLogRepository
from src.presentation.dependencies import get_performance_log_repository
from src.presentation.schemas import (
    PerformanceChartsResponse,
    PerformanceLogListResponse,
    PerformanceLogResponse,
    PerformanceStatsResponse,
    PerformanceSummaryResponse,
)

router = APIRouter()


@router.get("/stats", response_model=PerformanceStatsResponse)
async def get_performance_stats(
    task_id: str | None = None,
    device: str | None = None,
    model_name: str | None = None,
    performance_log_repository: PerformanceLogRepository = Depends(get_performance_log_repository),
) -> PerformanceStatsResponse:
    use_case = GetPerformanceStatsUseCase(performance_log_repository)
    try:
        stats = await use_case.execute(
            GetPerformanceStatsQuery(
                task_id=task_id,
                device=device,
                model_name=model_name,
            )
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return PerformanceStatsResponse.from_dto(stats)


@router.get("/logs", response_model=PerformanceLogListResponse)
async def get_performance_logs(
    performance_log_id: str | None = None,
    task_id: str | None = None,
    device: str | None = None,
    model_name: str | None = None,
    limit: int | None = Query(default=None, ge=0),
    offset: int = Query(default=0, ge=0),
    performance_log_repository: PerformanceLogRepository = Depends(get_performance_log_repository),
) -> PerformanceLogListResponse:
    use_case = GetPerformanceLogsUseCase(performance_log_repository)
    try:
        logs = await use_case.execute(
            GetPerformanceLogsQuery(
                performance_log_id=performance_log_id,
                task_id=task_id,
                device=device,
                model_name=model_name,
                limit=limit,
                offset=offset,
            )
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    items = [PerformanceLogResponse.from_dto(log) for log in logs]
    return PerformanceLogListResponse(items=items, total=len(items), limit=limit, offset=offset)


@router.get("/summary", response_model=PerformanceSummaryResponse)
async def get_performance_summary(
    task_id: str | None = None,
    device: str | None = None,
    model_name: str | None = None,
    performance_log_repository: PerformanceLogRepository = Depends(get_performance_log_repository),
) -> PerformanceSummaryResponse:
    use_case = GetPerformanceSummaryUseCase(performance_log_repository)
    try:
        summary = await use_case.execute(
            GetPerformanceSummaryQuery(
                task_id=task_id,
                device=device,
                model_name=model_name,
            )
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return PerformanceSummaryResponse.from_dto(summary)


@router.get("/charts", response_model=PerformanceChartsResponse)
async def get_performance_charts(
    task_id: str | None = None,
    device: str | None = None,
    model_name: str | None = None,
    bucket: str = Query(default="day"),
    performance_log_repository: PerformanceLogRepository = Depends(get_performance_log_repository),
) -> PerformanceChartsResponse:
    use_case = GetPerformanceChartsUseCase(performance_log_repository)
    try:
        charts = await use_case.execute(
            GetPerformanceChartsQuery(
                task_id=task_id,
                device=device,
                model_name=model_name,
                bucket=bucket,
            )
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return PerformanceChartsResponse.from_dto(charts)
