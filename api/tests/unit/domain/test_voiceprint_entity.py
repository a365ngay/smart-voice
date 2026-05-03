from __future__ import annotations

from datetime import datetime, timezone

import pytest

from src.domain.entities.voiceprint import Voiceprint, normalize_embedding, normalize_segment_ids
from src.domain.value_objects.voiceprint_status import VoiceprintStatus


def created_at() -> datetime:
    return datetime(2026, 4, 30, tzinfo=timezone.utc)


def make_pending_voiceprint() -> Voiceprint:
    return Voiceprint(
        voiceprint_id="vp_001",
        user_id="user_001",
        phone=" 097-123-4567 ",
        status=VoiceprintStatus.PENDING,
        created_at=created_at(),
    )


def make_enrolled_voiceprint() -> Voiceprint:
    return Voiceprint(
        voiceprint_id=" vp_001 ",
        user_id=" user_001 ",
        phone=" 097-123-4567 ",
        status="Enrolled",
        embedding=(0.1, 0.2, 0.3),
        model_name=" speechbrain/spkrec-ecapa-voxceleb ",
        model_version=" v1 ",
        source_task_id=" task_001 ",
        source_segment_ids=(" seg_001 ", "seg_002"),
        enrolled_at=created_at(),
        created_at=created_at(),
    )


def test_pending_voiceprint_normalizes_identity_fields() -> None:
    voiceprint = make_pending_voiceprint()

    assert voiceprint.voiceprint_id == "vp_001"
    assert voiceprint.user_id == "user_001"
    assert voiceprint.phone == "0971234567"
    assert voiceprint.status == VoiceprintStatus.PENDING
    assert voiceprint.embedding is None
    assert not voiceprint.can_verify()


def test_enrolled_voiceprint_normalizes_metadata() -> None:
    voiceprint = make_enrolled_voiceprint()

    assert voiceprint.is_enrolled()
    assert voiceprint.can_verify()
    assert voiceprint.can_identify()
    assert voiceprint.embedding == (0.1, 0.2, 0.3)
    assert voiceprint.embedding_dimension() == 3
    assert voiceprint.model_name == "speechbrain/spkrec-ecapa-voxceleb"
    assert voiceprint.model_version == "v1"
    assert voiceprint.model_identity() == "speechbrain/spkrec-ecapa-voxceleb:v1"
    assert voiceprint.source_task_id == "task_001"
    assert voiceprint.source_segment_ids == ("seg_001", "seg_002")


def test_model_identity_without_version_uses_model_name_only() -> None:
    voiceprint = make_enrolled_voiceprint()
    voiceprint.model_version = None

    assert voiceprint.model_identity() == "speechbrain/spkrec-ecapa-voxceleb"


def test_relationship_helpers_use_normalized_values() -> None:
    voiceprint = make_enrolled_voiceprint()

    assert voiceprint.belongs_to_user(" user_001 ")
    assert not voiceprint.belongs_to_user("user_002")
    assert voiceprint.matches_phone("097 123 4567")
    assert not voiceprint.matches_phone("0971234568")
    assert voiceprint.was_created_from_segment(" seg_001 ")
    assert not voiceprint.was_created_from_segment("seg_999")


def test_mark_enrolled_sets_embedding_metadata_and_timestamps() -> None:
    voiceprint = make_pending_voiceprint()
    now = datetime(2026, 4, 30, 1, 2, 3, tzinfo=timezone.utc)

    voiceprint.mark_enrolled(
        embedding=[0.4, 0.5, 0.6],
        model_name="speechbrain/spkrec-ecapa-voxceleb",
        model_version="v1",
        source_task_id="task_001",
        source_segment_ids=["seg_001", "seg_002"],
        now=now,
    )

    assert voiceprint.status == VoiceprintStatus.ENROLLED
    assert voiceprint.embedding == (0.4, 0.5, 0.6)
    assert voiceprint.model_identity() == "speechbrain/spkrec-ecapa-voxceleb:v1"
    assert voiceprint.source_task_id == "task_001"
    assert voiceprint.source_segment_ids == ("seg_001", "seg_002")
    assert voiceprint.enrolled_at == now
    assert voiceprint.updated_at == now
    assert voiceprint.failure_reason is None


def test_mark_enrolled_requires_model_name() -> None:
    voiceprint = make_pending_voiceprint()

    with pytest.raises(ValueError, match="model_name is required"):
        voiceprint.mark_enrolled(embedding=[0.1], model_name=" ")


def test_mark_failed_sets_reason_and_timestamp() -> None:
    voiceprint = make_pending_voiceprint()
    now = datetime(2026, 4, 30, 1, 2, 3, tzinfo=timezone.utc)

    voiceprint.mark_failed(" cannot extract embedding ", now=now)

    assert voiceprint.is_failed()
    assert voiceprint.failure_reason == "cannot extract embedding"
    assert voiceprint.updated_at == now
    assert not voiceprint.can_verify()


def test_mark_failed_requires_reason() -> None:
    voiceprint = make_pending_voiceprint()

    with pytest.raises(ValueError, match="failure reason is required"):
        voiceprint.mark_failed(" ")


def test_disable_and_reactivate_enrolled_voiceprint() -> None:
    voiceprint = make_enrolled_voiceprint()
    disabled_at = datetime(2026, 4, 30, 1, 2, 3, tzinfo=timezone.utc)
    reactivated_at = datetime(2026, 4, 30, 1, 3, 3, tzinfo=timezone.utc)

    voiceprint.disable(now=disabled_at)
    assert voiceprint.is_disabled()
    assert not voiceprint.can_verify()
    assert voiceprint.updated_at == disabled_at

    voiceprint.reactivate(now=reactivated_at)
    assert voiceprint.is_enrolled()
    assert voiceprint.can_verify()
    assert voiceprint.updated_at == reactivated_at


def test_reactivate_disabled_voiceprint_requires_embedding() -> None:
    voiceprint = make_pending_voiceprint()
    voiceprint.disable()

    with pytest.raises(ValueError, match="cannot be reactivated without an embedding"):
        voiceprint.reactivate()


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("voiceprint_id", " ", "voiceprint_id is required"),
        ("user_id", " ", "user_id is required"),
        ("phone", " ", "phone is required"),
    ],
)
def test_voiceprint_validates_required_fields(field: str, value: str, message: str) -> None:
    kwargs = {
        "voiceprint_id": "vp_001",
        "user_id": "user_001",
        "phone": "0971234567",
        "status": VoiceprintStatus.PENDING,
        "created_at": created_at(),
    }
    kwargs[field] = value

    with pytest.raises(ValueError, match=message):
        Voiceprint(**kwargs)


def test_enrolled_voiceprint_requires_embedding_model_and_enrolled_at() -> None:
    base_kwargs = {
        "voiceprint_id": "vp_001",
        "user_id": "user_001",
        "phone": "0971234567",
        "status": VoiceprintStatus.ENROLLED,
        "created_at": created_at(),
        "embedding": (0.1,),
        "model_name": "speechbrain/spkrec-ecapa-voxceleb",
        "enrolled_at": created_at(),
    }

    for field, message in [
        ("embedding", "enrolled voiceprint requires an embedding"),
        ("model_name", "enrolled voiceprint requires model_name"),
        ("enrolled_at", "enrolled voiceprint requires enrolled_at"),
    ]:
        kwargs = dict(base_kwargs)
        kwargs[field] = None
        with pytest.raises(ValueError, match=message):
            Voiceprint(**kwargs)


def test_failed_voiceprint_requires_failure_reason() -> None:
    with pytest.raises(ValueError, match="failed voiceprint requires failure_reason"):
        Voiceprint(
            voiceprint_id="vp_001",
            user_id="user_001",
            phone="0971234567",
            status=VoiceprintStatus.FAILED,
            created_at=created_at(),
        )


@pytest.mark.parametrize(
    ("embedding", "message"),
    [
        ([], "embedding must contain at least one value"),
        ([float("nan")], "embedding values must be finite numbers"),
        ([float("inf")], "embedding values must be finite numbers"),
    ],
)
def test_normalize_embedding_rejects_invalid_values(
    embedding: list[float],
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        normalize_embedding(embedding)


def test_normalize_embedding_converts_values_to_tuple_of_float() -> None:
    assert normalize_embedding([1, "2.5"]) == (1.0, 2.5)


def test_source_segment_ids_must_be_unique() -> None:
    with pytest.raises(ValueError, match="source_segment_ids must be unique"):
        normalize_segment_ids(["seg_001", " seg_001 "])


def test_unknown_voiceprint_status_is_rejected() -> None:
    with pytest.raises(ValueError, match="Unknown voiceprint status"):
        VoiceprintStatus.from_value("unknown")
