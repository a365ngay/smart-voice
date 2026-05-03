from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.application.dto import CreateTaskCommand, ListTasksQuery
from src.application.use_cases.tasks import (
    CreateTaskUseCase,
    DeleteTaskUseCase,
    ExportTaskUseCase,
    GetTaskUseCase,
    ListTasksUseCase,
)
from src.domain.repositories.task_repository import TaskRepository
from src.presentation.dependencies import get_task_repository
from src.presentation.schemas import (
    CreateTaskRequest,
    DeleteTaskResponse,
    ExportTaskResponse,
    TaskListResponse,
    TaskResponse,
)

router = APIRouter()


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    request: CreateTaskRequest,
    task_repository: TaskRepository = Depends(get_task_repository),
) -> TaskResponse:
    use_case = CreateTaskUseCase(task_repository)
    try:
        uploaded_audio = request.uploaded_audio
        effective_file_name = request.file_name or (
            uploaded_audio.file_name if uploaded_audio is not None else ""
        )
        task = await use_case.execute(
            CreateTaskCommand(
                file_name=effective_file_name,
                mode=request.mode,
                phone=request.phone,
                duration=request.duration,
                source_storage_url=uploaded_audio.storage_url if uploaded_audio else None,
                source_stored_file_name=uploaded_audio.stored_file_name if uploaded_audio else None,
                source_content_type=uploaded_audio.content_type if uploaded_audio else None,
            )
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return TaskResponse.from_dto(task)


@router.get("", response_model=TaskListResponse)
async def list_tasks(
    task_id: str | None = None,
    file_name: str | None = None,
    mode: str | None = None,
    phone: str | None = None,
    status_value: str | None = Query(default=None, alias="status"),
    limit: int | None = Query(default=None, ge=0),
    offset: int = Query(default=0, ge=0),
    task_repository: TaskRepository = Depends(get_task_repository),
) -> TaskListResponse:
    use_case = ListTasksUseCase(task_repository)
    try:
        tasks = await use_case.execute(
            ListTasksQuery(
                task_id=task_id,
                file_name=file_name,
                mode=mode,
                phone=phone,
                status=status_value,
                limit=limit,
                offset=offset,
            )
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    items = [TaskResponse.from_dto(task) for task in tasks]
    return TaskListResponse(items=items, total=len(items), limit=limit, offset=offset)


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: str,
    task_repository: TaskRepository = Depends(get_task_repository),
) -> TaskResponse:
    use_case = GetTaskUseCase(task_repository)
    task = await use_case.execute(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail=f"Task not found: {task_id}")
    return TaskResponse.from_dto(task)


@router.delete("/{task_id}", response_model=DeleteTaskResponse)
async def delete_task(
    task_id: str,
    task_repository: TaskRepository = Depends(get_task_repository),
) -> DeleteTaskResponse:
    use_case = DeleteTaskUseCase(task_repository)
    try:
        deleted = await use_case.execute(task_id)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    if not deleted:
        raise HTTPException(status_code=404, detail=f"Task not found: {task_id}")
    return DeleteTaskResponse(task_id=task_id, deleted=True)


@router.get("/{task_id}/export", response_model=ExportTaskResponse)
async def export_task(
    task_id: str,
    task_repository: TaskRepository = Depends(get_task_repository),
) -> ExportTaskResponse:
    use_case = ExportTaskUseCase(task_repository)
    try:
        exported = await use_case.execute(task_id)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if exported is None:
        raise HTTPException(status_code=404, detail=f"Task not found: {task_id}")
    return ExportTaskResponse.from_dto(exported)
