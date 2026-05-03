from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.domain.entities.performance_log import PerformanceLog, ProcessingDevice
from src.infrastructure.persistence.models.datetime_utils import ensure_timezone
from src.infrastructure.persistence.session import Base


class PerformanceLogModel(Base):
    __tablename__ = "performance_logs"

    performance_log_id: Mapped[str | None] = mapped_column(String(255), primary_key=True)
    task_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    device: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    audio_duration: Mapped[float | None] = mapped_column(Float, nullable=True)
    upload_time: Mapped[float | None] = mapped_column(Float, nullable=True)
    vad_time: Mapped[float | None] = mapped_column(Float, nullable=True)
    diarization_time: Mapped[float | None] = mapped_column(Float, nullable=True)
    snr_time: Mapped[float | None] = mapped_column(Float, nullable=True)
    asr_time: Mapped[float | None] = mapped_column(Float, nullable=True)
    voicebio_time: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_time: Mapped[float | None] = mapped_column(Float, nullable=True)
    throughput: Mapped[float | None] = mapped_column(Float, nullable=True)
    gpu_memory_mb: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cpu_usage_percent: Mapped[float | None] = mapped_column(Float, nullable=True)
    model_name: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)

    def to_entity(self) -> PerformanceLog:
        return PerformanceLog(
            performance_log_id=self.performance_log_id,
            task_id=self.task_id,
            device=ProcessingDevice.from_value(self.device),
            created_at=ensure_timezone(self.created_at),
            audio_duration=self.audio_duration,
            upload_time=self.upload_time,
            vad_time=self.vad_time,
            diarization_time=self.diarization_time,
            snr_time=self.snr_time,
            asr_time=self.asr_time,
            voicebio_time=self.voicebio_time,
            total_time=self.total_time,
            throughput=self.throughput,
            gpu_memory_mb=self.gpu_memory_mb,
            cpu_usage_percent=self.cpu_usage_percent,
            model_name=self.model_name,
        )

    @classmethod
    def from_entity(cls, performance_log: PerformanceLog) -> "PerformanceLogModel":
        return cls(
            performance_log_id=performance_log.performance_log_id,
            task_id=performance_log.task_id,
            device=performance_log.device.value,
            created_at=performance_log.created_at,
            audio_duration=performance_log.audio_duration,
            upload_time=performance_log.upload_time,
            vad_time=performance_log.vad_time,
            diarization_time=performance_log.diarization_time,
            snr_time=performance_log.snr_time,
            asr_time=performance_log.asr_time,
            voicebio_time=performance_log.voicebio_time,
            total_time=performance_log.total_time,
            throughput=performance_log.throughput,
            gpu_memory_mb=performance_log.gpu_memory_mb,
            cpu_usage_percent=performance_log.cpu_usage_percent,
            model_name=performance_log.model_name,
        )

    def update_from_entity(self, performance_log: PerformanceLog) -> None:
        self.task_id = performance_log.task_id
        self.device = performance_log.device.value
        self.created_at = performance_log.created_at
        self.audio_duration = performance_log.audio_duration
        self.upload_time = performance_log.upload_time
        self.vad_time = performance_log.vad_time
        self.diarization_time = performance_log.diarization_time
        self.snr_time = performance_log.snr_time
        self.asr_time = performance_log.asr_time
        self.voicebio_time = performance_log.voicebio_time
        self.total_time = performance_log.total_time
        self.throughput = performance_log.throughput
        self.gpu_memory_mb = performance_log.gpu_memory_mb
        self.cpu_usage_percent = performance_log.cpu_usage_percent
        self.model_name = performance_log.model_name
