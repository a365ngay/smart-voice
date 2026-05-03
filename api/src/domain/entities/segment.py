from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timezone

from src.domain.value_objects.audio_quality import AudioQuality

MIN_SAMPLE_DURATION_SECONDS = 1.5
MAX_SAMPLE_DURATION_SECONDS = 15.0
SUPPORTED_LANGUAGES = {"vi", "en"}


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def normalize_required_text(value: str, field_name: str) -> str:
    normalized = value.strip()
    if not normalized:
        raise ValueError(f"{field_name} is required")
    return normalized


def normalize_optional_text(value: str | None) -> str | None:
    if value is None:
        return None

    normalized = " ".join(value.strip().split())
    return normalized or None


def normalize_language(lang: str | None) -> str | None:
    normalized = normalize_optional_text(lang)
    if normalized is None:
        return None

    normalized = normalized.lower()
    if normalized not in SUPPORTED_LANGUAGES:
        raise ValueError("lang must be one of: en, vi")
    return normalized


def normalize_duration(duration: float) -> float:
    normalized = float(duration)
    if not math.isfinite(normalized):
        raise ValueError("duration must be a finite number")
    if normalized <= 0:
        raise ValueError("duration must be greater than 0")
    return normalized


def normalize_audio_quality(value: AudioQuality | float | None) -> AudioQuality:
    if isinstance(value, AudioQuality):
        return value
    if value is None:
        return AudioQuality.unknown()
    return AudioQuality(snr_db=value)


@dataclass
class Segment:
    segment_id: str
    task_id: str
    speaker_label: str
    audio_path: str
    duration: float
    audio_quality: AudioQuality | float | None
    created_at: datetime
    lang: str | None = None
    transcript: str | None = None
    is_valid: bool = True
    has_single_speaker: bool = True
    updated_at: datetime | None = None

    def __post_init__(self) -> None:
        self.segment_id = normalize_required_text(self.segment_id, "segment_id")
        self.task_id = normalize_required_text(self.task_id, "task_id")
        self.speaker_label = normalize_required_text(self.speaker_label, "speaker_label")
        self.audio_path = normalize_required_text(self.audio_path, "audio_path")
        self.duration = normalize_duration(self.duration)
        self.audio_quality = normalize_audio_quality(self.audio_quality)
        self.lang = normalize_language(self.lang)
        self.transcript = normalize_optional_text(self.transcript)
        self.is_valid = bool(self.is_valid)
        self.has_single_speaker = bool(self.has_single_speaker)

    @property
    def snr(self) -> float | None:
        return self.audio_quality.snr_db

    def has_transcript(self) -> bool:
        return self.transcript is not None

    def has_audio(self) -> bool:
        return bool(self.audio_path)

    def has_snr(self) -> bool:
        return self.audio_quality.has_snr()

    def meets_duration_requirement(
        self,
        *,
        min_duration: float = MIN_SAMPLE_DURATION_SECONDS,
        max_duration: float = MAX_SAMPLE_DURATION_SECONDS,
    ) -> bool:
        return min_duration <= self.duration <= max_duration

    def meets_quality_requirement(self) -> bool:
        return self.audio_quality.meets_snr_threshold()

    def is_sample_eligible(self) -> bool:
        return not self.sample_ineligibility_reasons()

    def sample_ineligibility_reasons(self) -> tuple[str, ...]:
        reasons: list[str] = []

        if not self.is_valid:
            reasons.append("segment is marked invalid")
        if not self.has_audio():
            reasons.append("audio_path is missing")
        if not self.meets_duration_requirement():
            if self.duration < MIN_SAMPLE_DURATION_SECONDS:
                reasons.append("duration is below 1.5 seconds")
            else:
                reasons.append("duration is above 15 seconds")
        if not self.meets_quality_requirement():
            if not self.has_snr():
                reasons.append("snr is missing")
            else:
                reasons.append("snr is below 10 dB")
        if not self.has_single_speaker:
            reasons.append("segment has multiple speakers")
        if not self.has_transcript():
            reasons.append("transcript is missing")

        return tuple(reasons)

    def mark_valid(self, now: datetime | None = None) -> None:
        if self.is_valid:
            return
        self.is_valid = True
        self.updated_at = now or _utcnow()

    def mark_invalid(self, now: datetime | None = None) -> None:
        if not self.is_valid:
            return
        self.is_valid = False
        self.updated_at = now or _utcnow()

    def update_transcript(
        self,
        transcript: str | None,
        *,
        lang: str | None = None,
        now: datetime | None = None,
    ) -> None:
        normalized_transcript = normalize_optional_text(transcript)
        normalized_lang = normalize_language(lang) if lang is not None else self.lang
        if normalized_transcript == self.transcript and normalized_lang == self.lang:
            return

        self.transcript = normalized_transcript
        self.lang = normalized_lang
        self.updated_at = now or _utcnow()

    def update_audio_quality(
        self,
        audio_quality: AudioQuality | float | None,
        now: datetime | None = None,
    ) -> None:
        normalized_audio_quality = normalize_audio_quality(audio_quality)
        if normalized_audio_quality == self.audio_quality:
            return

        self.audio_quality = normalized_audio_quality
        self.updated_at = now or _utcnow()
