from __future__ import annotations

import pytest

from src.domain.value_objects.audio_quality import AudioQuality


def test_audio_quality_normalizes_snr_to_float() -> None:
    quality = AudioQuality(snr_db="15.2")

    assert quality.snr_db == 15.2
    assert quality.has_snr()
    assert quality.meets_snr_threshold()
    assert quality.distance_from_threshold() == pytest.approx(5.2)


def test_unknown_audio_quality_has_no_snr() -> None:
    quality = AudioQuality.unknown()

    assert quality.snr_db is None
    assert not quality.has_snr()
    assert not quality.meets_snr_threshold()
    assert quality.distance_from_threshold() is None


def test_audio_quality_uses_custom_threshold() -> None:
    quality = AudioQuality(snr_db=12.0, min_snr_db=15.0)

    assert not quality.meets_snr_threshold()
    assert quality.distance_from_threshold() == -3.0


@pytest.mark.parametrize("snr_db", [float("nan"), float("inf"), float("-inf")])
def test_audio_quality_rejects_non_finite_snr(snr_db: float) -> None:
    with pytest.raises(ValueError, match="snr_db must be a finite number"):
        AudioQuality(snr_db=snr_db)


@pytest.mark.parametrize("min_snr_db", [float("nan"), float("inf"), float("-inf")])
def test_audio_quality_rejects_non_finite_threshold(min_snr_db: float) -> None:
    with pytest.raises(ValueError, match="min_snr_db must be a finite number"):
        AudioQuality(snr_db=15.0, min_snr_db=min_snr_db)
