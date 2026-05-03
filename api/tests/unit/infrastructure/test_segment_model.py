from __future__ import annotations

from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from src.domain.entities.segment import Segment
from src.domain.value_objects.audio_quality import AudioQuality
from src.infrastructure.persistence.models import SegmentModel
from src.infrastructure.persistence.session import Base


def make_segment() -> Segment:
    return Segment(
        segment_id="segment_001",
        task_id="task_001",
        speaker_label="speaker_01",
        audio_path="/tmp/segments/segment_001.wav",
        duration=4.5,
        audio_quality=AudioQuality(snr_db=18.2),
        created_at=datetime(2026, 5, 1, 1, 2, 3, tzinfo=timezone.utc),
        lang="vi",
        transcript="xin chao",
        is_valid=True,
        has_single_speaker=True,
        updated_at=datetime(2026, 5, 1, 1, 5, 3, tzinfo=timezone.utc),
    )


def make_unknown_quality_segment() -> Segment:
    return Segment(
        segment_id="segment_002",
        task_id="task_001",
        speaker_label="speaker_02",
        audio_path="/tmp/segments/segment_002.wav",
        duration=3.0,
        audio_quality=None,
        created_at=datetime(2026, 5, 1, 1, 10, 3, tzinfo=timezone.utc),
        lang=None,
        transcript=None,
        is_valid=False,
        has_single_speaker=False,
        updated_at=None,
    )


def test_segment_model_table_metadata() -> None:
    table = SegmentModel.__table__

    assert table.name == "segments"
    assert set(table.columns.keys()) == {
        "segment_id",
        "task_id",
        "speaker_label",
        "audio_path",
        "duration",
        "snr",
        "lang",
        "transcript",
        "is_valid",
        "has_single_speaker",
        "created_at",
        "updated_at",
    }
    assert table.c.segment_id.primary_key
    assert not table.c.task_id.nullable
    assert not table.c.speaker_label.nullable
    assert not table.c.audio_path.nullable
    assert not table.c.duration.nullable
    assert not table.c.is_valid.nullable
    assert not table.c.has_single_speaker.nullable
    assert not table.c.created_at.nullable


def test_segment_model_from_entity_maps_all_fields() -> None:
    segment = make_segment()

    model = SegmentModel.from_entity(segment)

    assert model.segment_id == "segment_001"
    assert model.task_id == "task_001"
    assert model.speaker_label == "speaker_01"
    assert model.audio_path == "/tmp/segments/segment_001.wav"
    assert model.duration == 4.5
    assert model.snr == 18.2
    assert model.lang == "vi"
    assert model.transcript == "xin chao"
    assert model.is_valid is True
    assert model.has_single_speaker is True
    assert model.created_at == segment.created_at
    assert model.updated_at == segment.updated_at


def test_segment_model_to_entity_maps_all_fields() -> None:
    model = SegmentModel(
        segment_id="segment_001",
        task_id="task_001",
        speaker_label="speaker_01",
        audio_path="/tmp/segments/segment_001.wav",
        duration=4.5,
        snr=18.2,
        lang="vi",
        transcript="xin chao",
        is_valid=True,
        has_single_speaker=True,
        created_at=datetime(2026, 5, 1, 1, 2, 3, tzinfo=timezone.utc),
        updated_at=datetime(2026, 5, 1, 1, 5, 3, tzinfo=timezone.utc),
    )

    segment = model.to_entity()

    assert segment == make_segment()


def test_segment_model_round_trip_preserves_unknown_audio_quality() -> None:
    segment = make_unknown_quality_segment()

    model = SegmentModel.from_entity(segment)
    restored = model.to_entity()

    assert restored == segment
    assert restored.snr is None
    assert restored.audio_quality == AudioQuality.unknown()


def test_segment_model_update_from_entity_updates_mutable_fields() -> None:
    model = SegmentModel.from_entity(make_segment())
    updated_segment = Segment(
        segment_id="segment_001",
        task_id="task_002",
        speaker_label="speaker_09",
        audio_path="/tmp/segments/segment_001_v2.wav",
        duration=2.5,
        audio_quality=None,
        created_at=datetime(2026, 5, 1, 1, 2, 3, tzinfo=timezone.utc),
        lang="en",
        transcript=None,
        is_valid=False,
        has_single_speaker=False,
        updated_at=datetime(2026, 5, 1, 2, 0, 0, tzinfo=timezone.utc),
    )

    model.update_from_entity(updated_segment)

    assert model.segment_id == "segment_001"
    assert model.task_id == "task_002"
    assert model.speaker_label == "speaker_09"
    assert model.audio_path == "/tmp/segments/segment_001_v2.wav"
    assert model.duration == 2.5
    assert model.snr is None
    assert model.lang == "en"
    assert model.transcript is None
    assert model.is_valid is False
    assert model.has_single_speaker is False
    assert model.updated_at == updated_segment.updated_at


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("segment_id", " ", "segment_id is required"),
        ("duration", 0.0, "duration must be greater than 0"),
        ("duration", float("nan"), "duration must be a finite number"),
        ("lang", "jp", "lang must be one of: en, vi"),
        ("snr", float("inf"), "snr_db must be a finite number"),
    ],
)
def test_segment_model_to_entity_reuses_domain_validation(
    field: str,
    value: str | float,
    message: str,
) -> None:
    model = SegmentModel.from_entity(make_segment())
    setattr(model, field, value)

    with pytest.raises(ValueError, match=message):
        model.to_entity()


def test_segment_model_can_create_sqlite_table_and_persist_row() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine, tables=[SegmentModel.__table__])
    session_factory = sessionmaker(bind=engine)

    inspector = inspect(engine)
    assert "segments" in inspector.get_table_names()

    with session_factory() as session:
        session.add(SegmentModel.from_entity(make_segment()))
        session.commit()

        persisted = session.get(SegmentModel, "segment_001")

    assert persisted is not None
    assert persisted.to_entity() == make_segment()
