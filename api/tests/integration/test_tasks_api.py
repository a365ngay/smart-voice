from __future__ import annotations

from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import sessionmaker

from src.domain.entities.task import Task
from src.domain.value_objects.processing_mode import ProcessingMode
from src.domain.value_objects.task_status import TaskStatus
from src.infrastructure.persistence.models.task_model import TaskModel
from src.infrastructure.persistence.repositories import SQLAlchemyTaskRepository
from src.infrastructure.persistence.session import Base
from src.main import create_app
from src.presentation.dependencies import get_task_repository


def make_task(
    *,
    task_id: str,
    file_name: str = "meeting.wav",
    mode: ProcessingMode | str = ProcessingMode.MANUAL,
    phone: str | None = "0971234567",
    status: TaskStatus | str = TaskStatus.PENDING,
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
        duration=12.0,
        processing_time=None,
        created_at=datetime(2026, 5, 1, tzinfo=timezone.utc),
        updated_at=None,
    )


def build_client() -> tuple[TestClient, SQLAlchemyTaskRepository, FastAPI]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine, tables=[TaskModel.__table__])
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    repository = SQLAlchemyTaskRepository(session_factory)

    app = create_app()
    app.dependency_overrides[get_task_repository] = lambda: repository
    return TestClient(app), repository, app


def test_create_and_get_task_routes() -> None:
    client, _, app = build_client()

    create_response = client.post(
        "/api/v1/tasks",
        json={
            "file_name": "uploaded.wav",
            "mode": "manual",
            "phone": "0971234567",
            "duration": 15.5,
        },
    )

    assert create_response.status_code == 201
    payload = create_response.json()
    assert payload["file_name"] == "uploaded.wav"
    assert payload["source_storage_url"] is None
    assert payload["mode"] == "manual"
    assert payload["status"] == "Pending"

    task_id = payload["task_id"]
    get_response = client.get(f"/api/v1/tasks/{task_id}")

    assert get_response.status_code == 200
    assert get_response.json()["task_id"] == task_id

    app.dependency_overrides.clear()


def test_list_tasks_route_supports_filters_and_pagination() -> None:
    client, repository, app = build_client()
    for task in (
        make_task(task_id="task-1", mode=ProcessingMode.MANUAL, status=TaskStatus.PENDING),
        make_task(task_id="task-2", mode=ProcessingMode.API, status=TaskStatus.FAILED),
        make_task(task_id="task-3", mode=ProcessingMode.API, status=TaskStatus.FAILED),
    ):
        import asyncio

        asyncio.run(repository.save(task))

    response = client.get("/api/v1/tasks", params={"mode": "api", "status": "failed", "limit": 1})

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 1
    assert payload["items"][0]["task_id"] == "task-2"
    assert payload["items"][0]["status"] == "Failed"

    app.dependency_overrides.clear()


def test_delete_task_route_returns_conflict_for_processing_task() -> None:
    client, repository, app = build_client()
    import asyncio

    asyncio.run(repository.save(make_task(task_id="task-1", status=TaskStatus.PROCESSING)))

    response = client.delete("/api/v1/tasks/task-1")

    assert response.status_code == 409
    assert response.json()["detail"] == "Processing tasks cannot be deleted"

    app.dependency_overrides.clear()


def test_delete_task_route_deletes_terminal_task() -> None:
    client, repository, app = build_client()
    import asyncio

    asyncio.run(repository.save(make_task(task_id="task-1", status=TaskStatus.DONE_SAMPLES)))

    response = client.delete("/api/v1/tasks/task-1")

    assert response.status_code == 200
    assert response.json() == {"task_id": "task-1", "deleted": True}

    get_response = client.get("/api/v1/tasks/task-1")
    assert get_response.status_code == 404

    app.dependency_overrides.clear()


def test_export_task_route_returns_manifest_for_done_task() -> None:
    client, repository, app = build_client()
    import asyncio

    asyncio.run(repository.save(make_task(task_id="task-1", file_name="call.wav", status=TaskStatus.DONE_SAMPLES)))

    response = client.get("/api/v1/tasks/task-1/export")

    assert response.status_code == 200
    payload = response.json()
    assert payload["task"]["task_id"] == "task-1"
    assert payload["export_name"] == "call-task-1.json"
    assert payload["format"] == "json"

    app.dependency_overrides.clear()


def test_export_task_route_rejects_non_exportable_task() -> None:
    client, repository, app = build_client()
    import asyncio

    asyncio.run(repository.save(make_task(task_id="task-1", status=TaskStatus.PROCESSING)))

    response = client.get("/api/v1/tasks/task-1/export")

    assert response.status_code == 409
    assert response.json()["detail"] == "Task is not exportable in status: Processing"

    app.dependency_overrides.clear()


def test_create_task_route_accepts_uploaded_audio_reference() -> None:
    client, _, app = build_client()

    create_response = client.post(
        "/api/v1/tasks",
        json={
            "mode": "manual",
            "phone": "0971234567",
            "uploaded_audio": {
                "file_name": "uploaded.wav",
                "content_type": "audio/wav",
                "size_bytes": 2048,
                "storage_url": "https://storage.example/uploaded.wav",
                "stored_file_name": "stored-uploaded.wav",
                "uploaded_at": "2026-05-01T14:00:00Z"
            }
        },
    )

    assert create_response.status_code == 201
    payload = create_response.json()
    assert payload["file_name"] == "uploaded.wav"
    assert payload["source_storage_url"] == "https://storage.example/uploaded.wav"
    assert payload["source_stored_file_name"] == "stored-uploaded.wav"
    assert payload["source_content_type"] == "audio/wav"

    app.dependency_overrides.clear()


def test_upload_then_create_task_linked_flow() -> None:
    from src.application.interfaces import StorageService, UploadedFileResult
    from src.presentation.dependencies import get_storage_service

    class FakeStorageService(StorageService):
        async def upload_file(
            self,
            *,
            file_name: str,
            content: bytes,
            content_type: str | None = None,
        ) -> UploadedFileResult:
            return UploadedFileResult(
                storage_url=f"https://storage.example/{file_name}",
                stored_file_name=f"stored-{file_name}",
                uploaded_at=datetime(2026, 5, 1, 14, 0, tzinfo=timezone.utc),
            )

    client, _, app = build_client()
    app.dependency_overrides[get_storage_service] = lambda: FakeStorageService()

    upload_response = client.post(
        "/api/v1/audio/upload",
        files={"file": ("call.wav", b"audio-bytes", "audio/wav")},
    )
    assert upload_response.status_code == 201

    uploaded_audio = upload_response.json()
    create_response = client.post(
        "/api/v1/tasks",
        json={
            "mode": "manual",
            "uploaded_audio": uploaded_audio,
        },
    )

    assert create_response.status_code == 201
    payload = create_response.json()
    assert payload["file_name"] == "call.wav"
    assert payload["source_storage_url"] == "https://storage.example/call.wav"
    assert payload["source_stored_file_name"] == "stored-call.wav"

    app.dependency_overrides.clear()
