from __future__ import annotations

from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from src.domain.entities.task_log import TaskLog
from src.domain.value_objects.task_log_level import TaskLogLevel
from src.infrastructure.persistence.models import TaskLogModel
from src.infrastructure.persistence.session import Base


def make_task_log() -> TaskLog:
    return TaskLog(
        task_log_id="log_001",
        task_id="task_001",
        level=TaskLogLevel.INFO,
        module="asr",
        message="transcription completed",
        progress=75.5,
        created_at=datetime(2026, 5, 1, 1, 2, 3, tzinfo=timezone.utc),
    )


def make_error_task_log() -> TaskLog:
    return TaskLog(
        task_log_id="log_002",
        task_id="task_002",
        level=TaskLogLevel.ERROR,
        module="vad",
        message="voice activity detection failed",
        progress=None,
        created_at=datetime(2026, 5, 1, 2, 2, 3, tzinfo=timezone.utc),
    )


def test_task_log_model_table_metadata() -> None:
    table = TaskLogModel.__table__

    assert table.name == "task_logs"
    assert set(table.columns.keys()) == {
        "task_log_id",
        "task_id",
        "level",
        "module",
        "message",
        "progress",
        "created_at",
    }
    assert table.c.task_log_id.primary_key
    assert not table.c.task_id.nullable
    assert not table.c.level.nullable
    assert not table.c.module.nullable
    assert not table.c.message.nullable
    assert not table.c.created_at.nullable


def test_task_log_model_from_entity_maps_all_fields() -> None:
    task_log = make_task_log()

    model = TaskLogModel.from_entity(task_log)

    assert model.task_log_id == "log_001"
    assert model.task_id == "task_001"
    assert model.level == "INFO"
    assert model.module == "asr"
    assert model.message == "transcription completed"
    assert model.progress == 75.5
    assert model.created_at == task_log.created_at


def test_task_log_model_to_entity_maps_all_fields() -> None:
    model = TaskLogModel(
        task_log_id="log_001",
        task_id="task_001",
        level="INFO",
        module="asr",
        message="transcription completed",
        progress=75.5,
        created_at=datetime(2026, 5, 1, 1, 2, 3, tzinfo=timezone.utc),
    )

    task_log = model.to_entity()

    assert task_log == make_task_log()


def test_task_log_model_round_trip_preserves_domain_entity() -> None:
    task_log = make_error_task_log()

    model = TaskLogModel.from_entity(task_log)
    restored = model.to_entity()

    assert restored == task_log
    assert restored.level == TaskLogLevel.ERROR
    assert restored.progress is None


def test_task_log_model_update_from_entity_updates_mutable_fields() -> None:
    model = TaskLogModel.from_entity(make_task_log())
    updated_log = TaskLog(
        task_log_id="log_001",
        task_id="task_003",
        level=TaskLogLevel.WARNING,
        module="diarization",
        message="speaker split confidence is low",
        progress=42.0,
        created_at=datetime(2026, 5, 1, 3, 0, 0, tzinfo=timezone.utc),
    )

    model.update_from_entity(updated_log)

    assert model.task_log_id == "log_001"
    assert model.task_id == "task_003"
    assert model.level == "WARNING"
    assert model.module == "diarization"
    assert model.message == "speaker split confidence is low"
    assert model.progress == 42.0
    assert model.created_at == updated_log.created_at


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("task_id", " ", "task_id is required"),
        ("level", "debug", "level must be one of: ERROR, INFO, WARNING"),
        ("module", " ", "module is required"),
        ("message", " ", "message is required"),
        ("progress", -0.1, "progress must be between 0 and 100"),
        ("progress", float("nan"), "progress must be a finite number"),
    ],
)
def test_task_log_model_to_entity_reuses_domain_validation(
    field: str,
    value: str | float,
    message: str,
) -> None:
    model = TaskLogModel.from_entity(make_task_log())
    setattr(model, field, value)

    with pytest.raises(ValueError, match=message):
        model.to_entity()


def test_task_log_model_can_create_sqlite_table_and_persist_row() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine, tables=[TaskLogModel.__table__])
    session_factory = sessionmaker(bind=engine)

    inspector = inspect(engine)
    assert "task_logs" in inspector.get_table_names()

    with session_factory() as session:
        session.add(TaskLogModel.from_entity(make_task_log()))
        session.commit()

        persisted = session.get(TaskLogModel, "log_001")

    assert persisted is not None
    assert persisted.to_entity() == make_task_log()
