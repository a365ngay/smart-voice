from __future__ import annotations

from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from src.domain.entities.task import Task
from src.domain.value_objects.processing_mode import ProcessingMode
from src.domain.value_objects.task_status import TaskStatus
from src.infrastructure.persistence.models import TaskModel
from src.infrastructure.persistence.session import Base


def make_task(status: TaskStatus = TaskStatus.DONE_SAMPLES) -> Task:
    return Task(
        task_id="task_001",
        file_name="call_001.mp3",
        source_storage_url="https://storage.example/call_001.mp3",
        source_stored_file_name="stored_call_001.mp3",
        source_content_type="audio/mpeg",
        mode=ProcessingMode.MANUAL,
        phone="0971234567",
        status=status,
        duration=120.5,
        processing_time=32.1,
        created_at=datetime(2026, 5, 1, 1, 2, 3, tzinfo=timezone.utc),
        updated_at=datetime(2026, 5, 1, 1, 3, 3, tzinfo=timezone.utc),
    )


def test_task_model_table_metadata() -> None:
    table = TaskModel.__table__

    assert table.name == "tasks"
    assert set(table.columns.keys()) == {
        "task_id",
        "file_name",
        "source_storage_url",
        "source_stored_file_name",
        "source_content_type",
        "mode",
        "phone",
        "status",
        "duration",
        "processing_time",
        "created_at",
        "updated_at",
    }
    assert table.c.task_id.primary_key
    assert not table.c.file_name.nullable
    assert not table.c.mode.nullable
    assert not table.c.status.nullable
    assert not table.c.created_at.nullable


def test_task_model_from_entity_maps_all_fields() -> None:
    task = make_task()

    model = TaskModel.from_entity(task)

    assert model.task_id == "task_001"
    assert model.file_name == "call_001.mp3"
    assert model.source_storage_url == "https://storage.example/call_001.mp3"
    assert model.source_stored_file_name == "stored_call_001.mp3"
    assert model.source_content_type == "audio/mpeg"
    assert model.mode == "manual"
    assert model.phone == "0971234567"
    assert model.status == "Done - Samples"
    assert model.duration == 120.5
    assert model.processing_time == 32.1
    assert model.created_at == task.created_at
    assert model.updated_at == task.updated_at


def test_task_model_to_entity_maps_all_fields() -> None:
    model = TaskModel(
        task_id="task_001",
        file_name="call_001.mp3",
        source_storage_url="https://storage.example/call_001.mp3",
        source_stored_file_name="stored_call_001.mp3",
        source_content_type="audio/mpeg",
        mode="manual",
        phone="0971234567",
        status="Done - Samples",
        duration=120.5,
        processing_time=32.1,
        created_at=datetime(2026, 5, 1, 1, 2, 3, tzinfo=timezone.utc),
        updated_at=datetime(2026, 5, 1, 1, 3, 3, tzinfo=timezone.utc),
    )

    task = model.to_entity()

    assert task == make_task()


def test_task_model_round_trip_preserves_domain_entity() -> None:
    task = make_task(status=TaskStatus.PROCESSING)

    model = TaskModel.from_entity(task)
    restored = model.to_entity()

    assert restored == task
    assert restored.status == TaskStatus.PROCESSING
    assert restored.mode == ProcessingMode.MANUAL


def test_task_model_update_from_entity_updates_mutable_fields() -> None:
    model = TaskModel.from_entity(make_task())
    updated_task = Task(
        task_id="task_001",
        file_name="call_001_reprocessed.wav",
        source_storage_url=None,
        source_stored_file_name=None,
        source_content_type=None,
        mode=ProcessingMode.API,
        phone=None,
        status=TaskStatus.FAILED,
        duration=None,
        processing_time=8.2,
        created_at=datetime(2026, 5, 1, 1, 2, 3, tzinfo=timezone.utc),
        updated_at=datetime(2026, 5, 1, 2, 0, 0, tzinfo=timezone.utc),
    )

    model.update_from_entity(updated_task)

    assert model.task_id == "task_001"
    assert model.file_name == "call_001_reprocessed.wav"
    assert model.mode == "api"
    assert model.phone is None
    assert model.status == "Failed"
    assert model.duration is None
    assert model.processing_time == 8.2
    assert model.updated_at == updated_task.updated_at


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("mode", "unknown", "Unknown processing mode"),
        ("status", "unknown", "Unknown task status"),
        ("duration", -1.0, "duration must be greater than or equal to 0"),
        ("processing_time", -1.0, "processing_time must be greater than or equal to 0"),
        (
            "source_stored_file_name",
            "stored_call_001.mp3",
            "source_storage_url is required when source_stored_file_name is provided",
        ),
    ],
)
def test_task_model_to_entity_reuses_domain_validation(
    field: str,
    value: str | float,
    message: str,
) -> None:
    model = TaskModel.from_entity(make_task())
    if field == "source_stored_file_name":
        model.source_storage_url = None
    setattr(model, field, value)

    with pytest.raises(ValueError, match=message):
        model.to_entity()


def test_task_model_can_create_sqlite_table_and_persist_row() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine, tables=[TaskModel.__table__])
    session_factory = sessionmaker(bind=engine)

    inspector = inspect(engine)
    assert "tasks" in inspector.get_table_names()

    with session_factory() as session:
        session.add(TaskModel.from_entity(make_task()))
        session.commit()

        persisted = session.get(TaskModel, "task_001")

    assert persisted is not None
    assert persisted.to_entity() == make_task()
