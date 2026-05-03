from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from typing import Any

import pytest

from src.application.dto import CreateTaskCommand, ListTasksQuery
from src.application.use_cases.tasks import (
    CreateTaskUseCase,
    DeleteTaskUseCase,
    ExportTaskUseCase,
    GetTaskUseCase,
    ListTasksUseCase,
)
from src.domain.entities.task import Task
from src.domain.repositories.task_repository import TaskRepository
from src.domain.value_objects.processing_mode import ProcessingMode
from src.domain.value_objects.task_status import TaskStatus


def make_task(
    *,
    task_id: str = "task-001",
    file_name: str = "meeting.wav",
    mode: ProcessingMode | str = ProcessingMode.MANUAL,
    phone: str | None = "0971234567",
    status: TaskStatus | str = TaskStatus.PENDING,
    duration: float | None = 12.5,
    processing_time: float | None = None,
    created_at: datetime | None = None,
    updated_at: datetime | None = None,
) -> Task:
    return Task(
        task_id=task_id,
        file_name=file_name,
        source_storage_url=None,
        source_stored_file_name=None,
        source_content_type=None,
        mode=mode,
        phone=phone,
        status=status,
        duration=duration,
        processing_time=processing_time,
        created_at=created_at or datetime(2026, 5, 1, tzinfo=timezone.utc),
        updated_at=updated_at,
    )


class InMemoryTaskRepository(TaskRepository):
    def __init__(self, tasks: Sequence[Task] | None = None) -> None:
        self._tasks = {task.task_id: task for task in tasks or []}
        self.last_filters: Mapping[str, Any] | None = None
        self.last_limit: int | None = None
        self.last_offset: int = 0

    async def save(self, task: Task) -> Task:
        self._tasks[task.task_id] = task
        return task

    async def find_by_id(self, task_id: str) -> Task | None:
        return self._tasks.get(task_id)

    async def find_all(
        self,
        filters: Mapping[str, Any] | None = None,
        *,
        limit: int | None = None,
        offset: int = 0,
    ) -> Sequence[Task]:
        self.last_filters = filters
        self.last_limit = limit
        self.last_offset = offset

        items = list(self._tasks.values())
        if filters:
            for field_name, value in filters.items():
                items = [task for task in items if getattr(task, field_name) == value]

        items.sort(key=lambda task: (task.created_at, task.task_id))
        if offset:
            items = items[offset:]
        if limit is not None:
            items = items[:limit]
        return items

    async def delete(self, task_id: str) -> bool:
        return self._tasks.pop(task_id, None) is not None


async def test_create_task_use_case_creates_pending_task() -> None:
    repository = InMemoryTaskRepository()
    use_case = CreateTaskUseCase(
        repository,
        task_id_factory=lambda: "task-new",
        now_factory=lambda: datetime(2026, 5, 1, 10, 0, tzinfo=timezone.utc),
    )

    result = await use_case.execute(
        CreateTaskCommand(
            file_name="call.wav",
            mode="manual",
            phone="0971234567",
            duration=8.0,
        )
    )

    assert result.task_id == "task-new"
    assert result.status == "Pending"
    assert result.mode == "manual"
    assert result.created_at == datetime(2026, 5, 1, 10, 0, tzinfo=timezone.utc)
    saved = await repository.find_by_id("task-new")
    assert saved is not None
    assert saved.is_pending()


async def test_create_task_use_case_persists_uploaded_source_metadata() -> None:
    repository = InMemoryTaskRepository()
    use_case = CreateTaskUseCase(
        repository,
        task_id_factory=lambda: "task-uploaded",
        now_factory=lambda: datetime(2026, 5, 1, 10, 0, tzinfo=timezone.utc),
    )

    result = await use_case.execute(
        CreateTaskCommand(
            file_name="call.wav",
            mode="manual",
            source_storage_url="https://storage.example/call.wav",
            source_stored_file_name="stored-call.wav",
            source_content_type="audio/wav",
        )
    )

    assert result.source_storage_url == "https://storage.example/call.wav"
    assert result.source_stored_file_name == "stored-call.wav"
    assert result.source_content_type == "audio/wav"


async def test_create_task_use_case_propagates_domain_validation() -> None:
    repository = InMemoryTaskRepository()
    use_case = CreateTaskUseCase(repository, task_id_factory=lambda: "task-new")

    with pytest.raises(ValueError, match="Unknown processing mode"):
        await use_case.execute(CreateTaskCommand(file_name="call.wav", mode="bad-mode"))


async def test_get_task_use_case_returns_none_for_missing_task() -> None:
    use_case = GetTaskUseCase(InMemoryTaskRepository())

    result = await use_case.execute("missing")

    assert result is None


async def test_list_tasks_use_case_normalizes_filters_before_repository_call() -> None:
    repository = InMemoryTaskRepository(
        [
            make_task(task_id="task-1", mode=ProcessingMode.MANUAL, status=TaskStatus.PENDING),
            make_task(task_id="task-2", mode=ProcessingMode.API, status=TaskStatus.FAILED),
        ]
    )
    use_case = ListTasksUseCase(repository)

    result = await use_case.execute(
        ListTasksQuery(mode="api", status="failed", limit=5, offset=1)
    )

    assert repository.last_filters == {"mode": "api", "status": "Failed"}
    assert repository.last_limit == 5
    assert repository.last_offset == 1
    assert result == []


async def test_delete_task_use_case_rejects_processing_task() -> None:
    repository = InMemoryTaskRepository(
        [make_task(task_id="task-1", status=TaskStatus.PROCESSING)]
    )
    use_case = DeleteTaskUseCase(repository)

    with pytest.raises(ValueError, match="Processing tasks cannot be deleted"):
        await use_case.execute("task-1")


async def test_delete_task_use_case_returns_false_for_missing_task() -> None:
    use_case = DeleteTaskUseCase(InMemoryTaskRepository())

    deleted = await use_case.execute("missing")

    assert deleted is False


async def test_delete_task_use_case_deletes_terminal_task() -> None:
    repository = InMemoryTaskRepository(
        [make_task(task_id="task-1", status=TaskStatus.DONE_SAMPLES)]
    )
    use_case = DeleteTaskUseCase(repository)

    deleted = await use_case.execute("task-1")

    assert deleted is True
    assert await repository.find_by_id("task-1") is None


async def test_export_task_use_case_returns_manifest_for_exportable_task() -> None:
    repository = InMemoryTaskRepository(
        [make_task(task_id="task-1", file_name="call.wav", status=TaskStatus.DONE_SAMPLES)]
    )
    use_case = ExportTaskUseCase(
        repository,
        now_factory=lambda: datetime(2026, 5, 1, 12, 0, tzinfo=timezone.utc),
    )

    exported = await use_case.execute("task-1")

    assert exported is not None
    assert exported.task.task_id == "task-1"
    assert exported.export_name == "call-task-1.json"
    assert exported.exported_at == datetime(2026, 5, 1, 12, 0, tzinfo=timezone.utc)
    assert exported.format == "json"


async def test_export_task_use_case_returns_none_for_missing_task() -> None:
    use_case = ExportTaskUseCase(InMemoryTaskRepository())

    exported = await use_case.execute("missing")

    assert exported is None


async def test_export_task_use_case_rejects_non_exportable_status() -> None:
    repository = InMemoryTaskRepository(
        [make_task(task_id="task-1", status=TaskStatus.PROCESSING)]
    )
    use_case = ExportTaskUseCase(repository)

    with pytest.raises(ValueError, match="Task is not exportable in status: Processing"):
        await use_case.execute("task-1")
