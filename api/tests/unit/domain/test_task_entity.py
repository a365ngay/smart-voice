from __future__ import annotations

from datetime import datetime, timezone

import pytest

from src.domain.entities.task import Task
from src.domain.value_objects.processing_mode import ProcessingMode
from src.domain.value_objects.task_status import TaskStatus


def make_task(status: TaskStatus = TaskStatus.PENDING) -> Task:
    return Task(
        task_id="task_001",
        file_name="call_001.mp3",
        source_storage_url=None,
        source_stored_file_name=None,
        source_content_type=None,
        mode=ProcessingMode.MANUAL,
        phone=" 0971234567 ",
        status=status,
        duration=None,
        processing_time=None,
        created_at=datetime(2026, 4, 30, tzinfo=timezone.utc),
    )


def test_task_normalizes_value_objects_and_phone() -> None:
    task = Task(
        task_id=" task_001 ",
        file_name=" call_001.mp3 ",
        source_storage_url=" https://storage.example/call_001.mp3 ",
        source_stored_file_name=" stored_call_001.mp3 ",
        source_content_type=" audio/mpeg ",
        mode="manual",
        phone=" 0971234567 ",
        status="Pending",
        duration=None,
        processing_time=None,
        created_at=datetime(2026, 4, 30, tzinfo=timezone.utc),
    )

    assert task.task_id == "task_001"
    assert task.file_name == "call_001.mp3"
    assert task.source_storage_url == "https://storage.example/call_001.mp3"
    assert task.source_stored_file_name == "stored_call_001.mp3"
    assert task.source_content_type == "audio/mpeg"
    assert task.mode == ProcessingMode.MANUAL
    assert task.phone == "0971234567"
    assert task.status == TaskStatus.PENDING
    assert task.has_uploaded_source()


def test_pending_task_can_start_processing() -> None:
    task = make_task()
    now = datetime(2026, 4, 30, 1, 2, 3, tzinfo=timezone.utc)

    task.mark_processing(now)

    assert task.is_processing()
    assert task.updated_at == now
    assert not task.can_export()
    assert not task.can_delete()


def test_non_pending_task_cannot_start_processing() -> None:
    task = make_task(TaskStatus.PROCESSING)

    with pytest.raises(ValueError, match="Only pending tasks"):
        task.mark_processing()


def test_done_samples_task_can_export() -> None:
    task = make_task(TaskStatus.PROCESSING)
    now = datetime(2026, 4, 30, 1, 2, 3, tzinfo=timezone.utc)

    task.mark_done_samples(duration=120.5, processing_time=32.1, now=now)

    assert task.status == TaskStatus.DONE_SAMPLES
    assert task.is_done()
    assert task.can_export()
    assert task.can_delete()
    assert task.duration == 120.5
    assert task.processing_time == 32.1
    assert task.updated_at == now


def test_done_temp_task_is_done_but_not_exportable() -> None:
    task = make_task(TaskStatus.PROCESSING)

    task.mark_done_temp(duration=10.0, processing_time=2.0)

    assert task.is_done()
    assert not task.can_export()


def test_failed_task_is_terminal_and_deletable() -> None:
    task = make_task(TaskStatus.PROCESSING)

    task.mark_failed(processing_time=8.2)

    assert task.is_failed()
    assert task.status.is_terminal()
    assert task.can_delete()
    assert task.processing_time == 8.2


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("task_id", " ", "task_id is required"),
        ("file_name", " ", "file_name is required"),
        ("duration", -1.0, "duration must be greater than or equal to 0"),
        ("processing_time", -1.0, "processing_time must be greater than or equal to 0"),
    ],
)
def test_task_validates_required_fields_and_non_negative_numbers(
    field: str,
    value: str | float,
    message: str,
) -> None:
    kwargs = {
        "task_id": "task_001",
        "file_name": "call_001.mp3",
        "source_storage_url": None,
        "source_stored_file_name": None,
        "source_content_type": None,
        "mode": ProcessingMode.MANUAL,
        "phone": None,
        "status": TaskStatus.PENDING,
        "duration": None,
        "processing_time": None,
        "created_at": datetime(2026, 4, 30, tzinfo=timezone.utc),
    }
    kwargs[field] = value

    with pytest.raises(ValueError, match=message):
        Task(**kwargs)


def test_unknown_status_and_mode_are_rejected() -> None:
    with pytest.raises(ValueError, match="Unknown task status"):
        TaskStatus.from_value("unknown")

    with pytest.raises(ValueError, match="Unknown processing mode"):
        ProcessingMode.from_value("unknown")


def test_task_rejects_source_metadata_without_storage_url() -> None:
    with pytest.raises(
        ValueError,
        match="source_storage_url is required when source_stored_file_name is provided",
    ):
        Task(
            task_id="task_001",
            file_name="call_001.mp3",
            source_storage_url=None,
            source_stored_file_name="stored_call_001.mp3",
            source_content_type=None,
            mode=ProcessingMode.MANUAL,
            phone=None,
            status=TaskStatus.PENDING,
            duration=None,
            processing_time=None,
            created_at=datetime(2026, 4, 30, tzinfo=timezone.utc),
        )
