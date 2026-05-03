from __future__ import annotations

from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from src.domain.entities.voiceprint import Voiceprint
from src.domain.value_objects.voiceprint_status import VoiceprintStatus
from src.infrastructure.persistence.models import VoiceprintModel
from src.infrastructure.persistence.session import Base


def make_enrolled_voiceprint() -> Voiceprint:
    return Voiceprint(
        voiceprint_id="voiceprint_001",
        user_id="user_001",
        phone="0971234567",
        status=VoiceprintStatus.ENROLLED,
        embedding=(0.1, 0.2, 0.3),
        model_name="speechbrain/spkrec-ecapa-voxceleb",
        model_version="2026.05",
        source_task_id="task_001",
        source_segment_ids=("segment_001", "segment_002"),
        enrolled_at=datetime(2026, 5, 1, 1, 4, 3, tzinfo=timezone.utc),
        created_at=datetime(2026, 5, 1, 1, 2, 3, tzinfo=timezone.utc),
        updated_at=datetime(2026, 5, 1, 1, 5, 3, tzinfo=timezone.utc),
    )


def make_pending_voiceprint() -> Voiceprint:
    return Voiceprint(
        voiceprint_id="voiceprint_001",
        user_id="user_001",
        phone="0971234567",
        status=VoiceprintStatus.PENDING,
        created_at=datetime(2026, 5, 1, 1, 2, 3, tzinfo=timezone.utc),
    )


def test_voiceprint_model_table_metadata() -> None:
    table = VoiceprintModel.__table__

    assert table.name == "voiceprints"
    assert set(table.columns.keys()) == {
        "voiceprint_id",
        "user_id",
        "phone",
        "status",
        "embedding",
        "model_name",
        "model_version",
        "source_task_id",
        "source_segment_ids",
        "enrolled_at",
        "created_at",
        "updated_at",
        "failure_reason",
    }
    assert table.c.voiceprint_id.primary_key
    assert not table.c.user_id.nullable
    assert not table.c.phone.nullable
    assert not table.c.status.nullable
    assert not table.c.source_segment_ids.nullable
    assert not table.c.created_at.nullable


def test_voiceprint_model_from_entity_maps_all_fields() -> None:
    voiceprint = make_enrolled_voiceprint()

    model = VoiceprintModel.from_entity(voiceprint)

    assert model.voiceprint_id == "voiceprint_001"
    assert model.user_id == "user_001"
    assert model.phone == "0971234567"
    assert model.status == "Enrolled"
    assert model.embedding == [0.1, 0.2, 0.3]
    assert model.model_name == "speechbrain/spkrec-ecapa-voxceleb"
    assert model.model_version == "2026.05"
    assert model.source_task_id == "task_001"
    assert model.source_segment_ids == ["segment_001", "segment_002"]
    assert model.enrolled_at == voiceprint.enrolled_at
    assert model.created_at == voiceprint.created_at
    assert model.updated_at == voiceprint.updated_at
    assert model.failure_reason is None


def test_voiceprint_model_to_entity_maps_all_fields() -> None:
    model = VoiceprintModel(
        voiceprint_id="voiceprint_001",
        user_id="user_001",
        phone="0971234567",
        status="Enrolled",
        embedding=[0.1, 0.2, 0.3],
        model_name="speechbrain/spkrec-ecapa-voxceleb",
        model_version="2026.05",
        source_task_id="task_001",
        source_segment_ids=["segment_001", "segment_002"],
        enrolled_at=datetime(2026, 5, 1, 1, 4, 3, tzinfo=timezone.utc),
        created_at=datetime(2026, 5, 1, 1, 2, 3, tzinfo=timezone.utc),
        updated_at=datetime(2026, 5, 1, 1, 5, 3, tzinfo=timezone.utc),
        failure_reason=None,
    )

    voiceprint = model.to_entity()

    assert voiceprint == make_enrolled_voiceprint()


def test_voiceprint_model_round_trip_preserves_pending_entity() -> None:
    voiceprint = make_pending_voiceprint()

    model = VoiceprintModel.from_entity(voiceprint)
    restored = model.to_entity()

    assert restored == voiceprint
    assert restored.status == VoiceprintStatus.PENDING
    assert restored.embedding is None
    assert restored.source_segment_ids == ()


def test_voiceprint_model_update_from_entity_updates_mutable_fields() -> None:
    model = VoiceprintModel.from_entity(make_enrolled_voiceprint())
    updated_voiceprint = Voiceprint(
        voiceprint_id="voiceprint_001",
        user_id="user_002",
        phone="+84971234567",
        status=VoiceprintStatus.FAILED,
        created_at=datetime(2026, 5, 1, 1, 2, 3, tzinfo=timezone.utc),
        updated_at=datetime(2026, 5, 1, 2, 0, 0, tzinfo=timezone.utc),
        failure_reason="no valid speech segment",
    )

    model.update_from_entity(updated_voiceprint)

    assert model.voiceprint_id == "voiceprint_001"
    assert model.user_id == "user_002"
    assert model.phone == "+84971234567"
    assert model.status == "Failed"
    assert model.embedding is None
    assert model.model_name is None
    assert model.model_version is None
    assert model.source_task_id is None
    assert model.source_segment_ids == []
    assert model.enrolled_at is None
    assert model.updated_at == updated_voiceprint.updated_at
    assert model.failure_reason == "no valid speech segment"


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("status", "unknown", "Unknown voiceprint status"),
        ("embedding", [], "embedding must contain at least one value"),
        ("embedding", [0.1, float("nan")], "embedding values must be finite numbers"),
        ("source_segment_ids", ["segment_001", "segment_001"], "source_segment_ids must be unique"),
        ("model_name", None, "enrolled voiceprint requires model_name"),
        ("status", "Failed", "failed voiceprint requires failure_reason"),
    ],
)
def test_voiceprint_model_to_entity_reuses_domain_validation(
    field: str,
    value: str | list[float] | list[str] | None,
    message: str,
) -> None:
    model = VoiceprintModel.from_entity(make_enrolled_voiceprint())
    setattr(model, field, value)

    with pytest.raises(ValueError, match=message):
        model.to_entity()


def test_voiceprint_model_can_create_sqlite_table_and_persist_row() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine, tables=[VoiceprintModel.__table__])
    session_factory = sessionmaker(bind=engine)

    inspector = inspect(engine)
    assert "voiceprints" in inspector.get_table_names()

    with session_factory() as session:
        session.add(VoiceprintModel.from_entity(make_enrolled_voiceprint()))
        session.commit()

        persisted = session.get(VoiceprintModel, "voiceprint_001")

    assert persisted is not None
    assert persisted.to_entity() == make_enrolled_voiceprint()
