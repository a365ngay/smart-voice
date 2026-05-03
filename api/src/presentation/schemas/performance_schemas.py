from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from src.application.dto.performance_dto import PerformanceLogDTO


class PerformanceLogResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    performance_log_id: str | None
    task_id: str
    device: str
    created_at: datetime
    audio_duration: float | None
    upload_time: float | None
    vad_time: float | None
    diarization_time: float | None
    snr_time: float | None
    asr_time: float | None
    voicebio_time: float | None
    total_time: float | None
    effective_total_time: float | None
    throughput: float | None
    effective_throughput: float | None
    gpu_memory_mb: int | None
    cpu_usage_percent: float | None
    model_name: str | None

    @classmethod
    def from_dto(cls, dto: PerformanceLogDTO) -> "PerformanceLogResponse":
        return cls(
            performance_log_id=dto.performance_log_id,
            task_id=dto.task_id,
            device=dto.device,
            created_at=dto.created_at,
            audio_duration=dto.audio_duration,
            upload_time=dto.upload_time,
            vad_time=dto.vad_time,
            diarization_time=dto.diarization_time,
            snr_time=dto.snr_time,
            asr_time=dto.asr_time,
            voicebio_time=dto.voicebio_time,
            total_time=dto.total_time,
            effective_total_time=dto.effective_total_time,
            throughput=dto.throughput,
            effective_throughput=dto.effective_throughput,
            gpu_memory_mb=dto.gpu_memory_mb,
            cpu_usage_percent=dto.cpu_usage_percent,
            model_name=dto.model_name,
        )


class PerformanceLogListResponse(BaseModel):
    items: list[PerformanceLogResponse]
    total: int
    limit: int | None
    offset: int
