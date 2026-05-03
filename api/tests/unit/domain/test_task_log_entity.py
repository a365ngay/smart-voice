from __future__ import annotations

from datetime import datetime, timezone

import pytest

from src.domain.entities.task_log import TaskLog
from src.domain.value_objects.task_log_level import TaskLogLevel


def created_at() -> datetime:
    return datetime(2026, 5, 1, tzinfo=timezone.utc)


def make_task_log(**overrides) -> TaskLog:
    kwargs = {
        "task_log_id": " log_001 ",
        "task_id": " task_001 ",
        "level": " info ",
        "module": " VAD ",
        "message": " Started   processing ",
        "progress": 25.5,
        "created_at": created_at(),
    }
    kwargs.update(overrides)
    return TaskLog(**kwargs)


def test_task_log_normalizes_fields() -> None:
    task_log = make_task_log()

    assert task_log.task_log_id == "log_001"
    assert task_log.task_id == "task_001"
    assert task_log.level == TaskLogLevel.INFO
    assert task_log.module == "VAD"
    assert task_log.message == "Started processing"
    assert task_log.progress == 25.5
    assert task_log.is_info()
    assert not task_log.is_warning()
    assert not task_log.is_error()
    assert task_log.has_progress()
    assert task_log.progress_percent() == 25.5


def test_task_log_progress_defaults_to_zero_percent_when_missing() -> None:
    task_log = make_task_log(progress=None)

    assert not task_log.has_progress()
    assert task_log.progress_percent() == 0.0


@pytest.mark.parametrize(
    ("level", "predicate"),
    [
        (TaskLogLevel.INFO, "is_info"),
        (TaskLogLevel.WARNING, "is_warning"),
        (TaskLogLevel.ERROR, "is_error"),
    ],
)
def test_task_log_level_predicates(level: TaskLogLevel, predicate: str) -> None:
    task_log = make_task_log(level=level)

    assert getattr(task_log, predicate)()


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("task_id", " ", "task_id is required"),
        ("module", " ", "module is required"),
        ("message", " ", "message is required"),
    ],
)
def test_task_log_validates_required_text(field: str, value: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        make_task_log(**{field: value})


@pytest.mark.parametrize("progress", [-0.1, 100.1])
def test_task_log_progress_must_be_between_zero_and_one_hundred(progress: float) -> None:
    with pytest.raises(ValueError, match="progress must be between 0 and 100"):
        make_task_log(progress=progress)


@pytest.mark.parametrize("progress", [float("nan"), float("inf")])
def test_task_log_progress_must_be_finite(progress: float) -> None:
    with pytest.raises(ValueError, match="progress must be a finite number"):
        make_task_log(progress=progress)


def test_unknown_log_level_is_rejected() -> None:
    with pytest.raises(ValueError, match="level must be one of"):
        TaskLogLevel.from_value("debug")


def test_task_log_id_can_be_empty() -> None:
    task_log = make_task_log(task_log_id=" ")

    assert task_log.task_log_id is None
