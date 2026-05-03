from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.domain.entities.segment import Segment
from src.domain.value_objects.audio_quality import AudioQuality
from src.infrastructure.persistence.models.datetime_utils import ensure_timezone
from src.infrastructure.persistence.session import Base


class SegmentModel(Base):
    __tablename__ = "segments"

    segment_id: Mapped[str] = mapped_column(String(255), primary_key=True)
    task_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    speaker_label: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    audio_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    duration: Mapped[float] = mapped_column(Float, nullable=False)
    snr: Mapped[float | None] = mapped_column(Float, nullable=True)
    lang: Mapped[str | None] = mapped_column(String(16), nullable=True, index=True)
    transcript: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_valid: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)
    has_single_speaker: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def to_entity(self) -> Segment:
        return Segment(
            segment_id=self.segment_id,
            task_id=self.task_id,
            speaker_label=self.speaker_label,
            audio_path=self.audio_path,
            duration=self.duration,
            audio_quality=AudioQuality(snr_db=self.snr),
            created_at=ensure_timezone(self.created_at),
            lang=self.lang,
            transcript=self.transcript,
            is_valid=self.is_valid,
            has_single_speaker=self.has_single_speaker,
            updated_at=ensure_timezone(self.updated_at),
        )

    @classmethod
    def from_entity(cls, segment: Segment) -> "SegmentModel":
        return cls(
            segment_id=segment.segment_id,
            task_id=segment.task_id,
            speaker_label=segment.speaker_label,
            audio_path=segment.audio_path,
            duration=segment.duration,
            snr=segment.snr,
            lang=segment.lang,
            transcript=segment.transcript,
            is_valid=segment.is_valid,
            has_single_speaker=segment.has_single_speaker,
            created_at=segment.created_at,
            updated_at=segment.updated_at,
        )

    def update_from_entity(self, segment: Segment) -> None:
        self.task_id = segment.task_id
        self.speaker_label = segment.speaker_label
        self.audio_path = segment.audio_path
        self.duration = segment.duration
        self.snr = segment.snr
        self.lang = segment.lang
        self.transcript = segment.transcript
        self.is_valid = segment.is_valid
        self.has_single_speaker = segment.has_single_speaker
        self.created_at = segment.created_at
        self.updated_at = segment.updated_at
