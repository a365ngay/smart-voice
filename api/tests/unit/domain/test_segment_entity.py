from __future__ import annotations

from datetime import datetime, timezone

import pytest

from src.domain.entities.segment import Segment
from src.domain.value_objects.audio_quality import AudioQuality


def created_at() -> datetime:
    return datetime(2026, 4, 30, tzinfo=timezone.utc)


def make_segment(**overrides) -> Segment:
    kwargs = {
        "segment_id": " seg_001 ",
        "task_id": " task_001 ",
        "speaker_label": " Speaker A ",
        "audio_path": " /segments/seg_001.wav ",
        "duration": 2.3,
        "audio_quality": AudioQuality(snr_db=15.2),
        "created_at": created_at(),
        "lang": " VI ",
        "transcript": " xin   chao   anh   chi ",
        "is_valid": True,
        "has_single_speaker": True,
    }
    kwargs.update(overrides)
    return Segment(**kwargs)


def test_segment_normalizes_fields_and_is_sample_eligible() -> None:
    segment = make_segment()

    assert segment.segment_id == "seg_001"
    assert segment.task_id == "task_001"
    assert segment.speaker_label == "Speaker A"
    assert segment.audio_path == "/segments/seg_001.wav"
    assert segment.duration == 2.3
    assert segment.snr == 15.2
    assert segment.lang == "vi"
    assert segment.transcript == "xin chao anh chi"
    assert segment.has_audio()
    assert segment.has_transcript()
    assert segment.has_snr()
    assert segment.meets_duration_requirement()
    assert segment.meets_quality_requirement()
    assert segment.is_sample_eligible()
    assert segment.sample_ineligibility_reasons() == ()


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("segment_id", " ", "segment_id is required"),
        ("task_id", " ", "task_id is required"),
        ("speaker_label", " ", "speaker_label is required"),
        ("audio_path", " ", "audio_path is required"),
    ],
)
def test_segment_validates_required_text_fields(field: str, value: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        make_segment(**{field: value})


@pytest.mark.parametrize(
    ("duration", "message"),
    [
        (0, "duration must be greater than 0"),
        (-1, "duration must be greater than 0"),
        (float("nan"), "duration must be a finite number"),
        (float("inf"), "duration must be a finite number"),
    ],
)
def test_segment_validates_duration(duration: float, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        make_segment(duration=duration)


def test_segment_rejects_unknown_language() -> None:
    with pytest.raises(ValueError, match="lang must be one of"):
        make_segment(lang="fr")


@pytest.mark.parametrize(
    ("duration", "reason"),
    [
        (1.49, "duration is below 1.5 seconds"),
        (15.01, "duration is above 15 seconds"),
    ],
)
def test_segment_sample_eligibility_requires_duration_range(
    duration: float,
    reason: str,
) -> None:
    segment = make_segment(duration=duration)

    assert not segment.meets_duration_requirement()
    assert not segment.is_sample_eligible()
    assert reason in segment.sample_ineligibility_reasons()


@pytest.mark.parametrize(
    ("audio_quality", "reason"),
    [
        (AudioQuality.unknown(), "snr is missing"),
        (AudioQuality(snr_db=9.99), "snr is below 10 dB"),
    ],
)
def test_segment_sample_eligibility_requires_snr_threshold(
    audio_quality: AudioQuality,
    reason: str,
) -> None:
    segment = make_segment(audio_quality=audio_quality)

    assert not segment.meets_quality_requirement()
    assert not segment.is_sample_eligible()
    assert reason in segment.sample_ineligibility_reasons()


@pytest.mark.parametrize(
    ("overrides", "reason"),
    [
        ({"is_valid": False}, "segment is marked invalid"),
        ({"has_single_speaker": False}, "segment has multiple speakers"),
        ({"transcript": " "}, "transcript is missing"),
    ],
)
def test_segment_sample_eligibility_requires_valid_single_speaker_transcript(
    overrides: dict,
    reason: str,
) -> None:
    segment = make_segment(**overrides)

    assert not segment.is_sample_eligible()
    assert reason in segment.sample_ineligibility_reasons()


def test_segment_collects_multiple_ineligibility_reasons() -> None:
    segment = make_segment(
        duration=1.0,
        audio_quality=AudioQuality(snr_db=3.0),
        is_valid=False,
        has_single_speaker=False,
        transcript=None,
    )

    assert segment.sample_ineligibility_reasons() == (
        "segment is marked invalid",
        "duration is below 1.5 seconds",
        "snr is below 10 dB",
        "segment has multiple speakers",
        "transcript is missing",
    )


def test_mark_valid_and_invalid_update_state_and_timestamp() -> None:
    segment = make_segment()
    invalid_at = datetime(2026, 4, 30, 1, 2, 3, tzinfo=timezone.utc)
    valid_at = datetime(2026, 4, 30, 1, 3, 3, tzinfo=timezone.utc)

    segment.mark_invalid(now=invalid_at)
    assert not segment.is_valid
    assert segment.updated_at == invalid_at

    segment.mark_valid(now=valid_at)
    assert segment.is_valid
    assert segment.updated_at == valid_at


def test_mark_valid_and_invalid_noop_when_state_is_unchanged() -> None:
    segment = make_segment()

    segment.mark_valid()
    assert segment.updated_at is None

    segment.mark_invalid()
    updated_at = segment.updated_at
    segment.mark_invalid()
    assert segment.updated_at == updated_at


def test_update_transcript_changes_transcript_language_and_timestamp() -> None:
    segment = make_segment()
    now = datetime(2026, 4, 30, 1, 2, 3, tzinfo=timezone.utc)

    segment.update_transcript(" hello   there ", lang="en", now=now)

    assert segment.transcript == "hello there"
    assert segment.lang == "en"
    assert segment.updated_at == now


def test_update_transcript_noops_when_values_are_same() -> None:
    segment = make_segment()

    segment.update_transcript("xin chao anh chi", lang="vi")

    assert segment.updated_at is None


def test_update_audio_quality_accepts_float_and_updates_timestamp() -> None:
    segment = make_segment(audio_quality=AudioQuality.unknown())
    now = datetime(2026, 4, 30, 1, 2, 3, tzinfo=timezone.utc)

    segment.update_audio_quality(12.5, now=now)

    assert segment.snr == 12.5
    assert segment.meets_quality_requirement()
    assert segment.updated_at == now


def test_update_audio_quality_noops_when_value_is_same() -> None:
    segment = make_segment(audio_quality=AudioQuality(snr_db=12.5))

    segment.update_audio_quality(AudioQuality(snr_db=12.5))

    assert segment.updated_at is None
