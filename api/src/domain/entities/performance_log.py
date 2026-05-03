from __future__ import annotations

import math
from dataclasses import dataclass
from enum import StrEnum
from typing import ClassVar

from datetime import datetime


class ProcessingDevice(StrEnum):
    CPU = "cpu"
    CUDA = "cuda"

    @classmethod
    def from_value(cls, value: "ProcessingDevice | str") -> "ProcessingDevice":
        if isinstance(value, cls):
            return value

        normalized = value.strip().lower()
        for device in cls:
            if normalized in {device.value, device.name.lower()}:
                return device

        raise ValueError("device must be one of: cpu, cuda")


def normalize_required_text(value: str, field_name: str) -> str:
    normalized = value.strip()
    if not normalized:
        raise ValueError(f"{field_name} is required")
    return normalized


def normalize_optional_text(value: str | None) -> str | None:
    if value is None:
        return None

    normalized = value.strip()
    return normalized or None


def normalize_non_negative_float(value: float | None, field_name: str) -> float | None:
    if value is None:
        return None

    normalized = float(value)
    if not math.isfinite(normalized):
        raise ValueError(f"{field_name} must be a finite number")
    if normalized < 0:
        raise ValueError(f"{field_name} must be greater than or equal to 0")
    return normalized


def normalize_percentage(value: float | None, field_name: str) -> float | None:
    normalized = normalize_non_negative_float(value, field_name)
    if normalized is not None and normalized > 100:
        raise ValueError(f"{field_name} must be between 0 and 100")
    return normalized


def normalize_non_negative_int(value: int | None, field_name: str) -> int | None:
    if value is None:
        return None

    normalized = int(value)
    if normalized < 0:
        raise ValueError(f"{field_name} must be greater than or equal to 0")
    return normalized


@dataclass
class PerformanceLog:
    task_id: str
    device: ProcessingDevice | str
    created_at: datetime
    audio_duration: float | None = None
    upload_time: float | None = None
    vad_time: float | None = None
    diarization_time: float | None = None
    snr_time: float | None = None
    asr_time: float | None = None
    voicebio_time: float | None = None
    total_time: float | None = None
    throughput: float | None = None
    gpu_memory_mb: int | None = None
    cpu_usage_percent: float | None = None
    model_name: str | None = None
    performance_log_id: str | None = None

    MODULE_TIMING_FIELDS: ClassVar[tuple[str, ...]] = (
        "vad_time",
        "diarization_time",
        "snr_time",
        "asr_time",
        "voicebio_time",
    )
    PIPELINE_TIMING_FIELDS: ClassVar[tuple[str, ...]] = ("upload_time", *MODULE_TIMING_FIELDS)

    def __post_init__(self) -> None:
        self.task_id = normalize_required_text(self.task_id, "task_id")
        self.device = ProcessingDevice.from_value(self.device)
        self.performance_log_id = normalize_optional_text(self.performance_log_id)
        self.model_name = normalize_optional_text(self.model_name)

        for field_name in (
            "audio_duration",
            "upload_time",
            "vad_time",
            "diarization_time",
            "snr_time",
            "asr_time",
            "voicebio_time",
            "total_time",
            "throughput",
        ):
            setattr(self, field_name, normalize_non_negative_float(getattr(self, field_name), field_name))

        self.gpu_memory_mb = normalize_non_negative_int(self.gpu_memory_mb, "gpu_memory_mb")
        self.cpu_usage_percent = normalize_percentage(self.cpu_usage_percent, "cpu_usage_percent")

    def uses_gpu(self) -> bool:
        return self.device == ProcessingDevice.CUDA

    def has_gpu_metrics(self) -> bool:
        return self.gpu_memory_mb is not None

    def has_cpu_metrics(self) -> bool:
        return self.cpu_usage_percent is not None

    def module_timings(self) -> dict[str, float]:
        return {
            field_name: getattr(self, field_name)
            for field_name in self.MODULE_TIMING_FIELDS
            if getattr(self, field_name) is not None
        }

    def pipeline_timings(self) -> dict[str, float]:
        return {
            field_name: getattr(self, field_name)
            for field_name in self.PIPELINE_TIMING_FIELDS
            if getattr(self, field_name) is not None
        }

    def module_processing_time(self) -> float:
        return sum(self.module_timings().values())

    def measured_pipeline_time(self) -> float:
        return sum(self.pipeline_timings().values())

    def effective_total_time(self) -> float | None:
        if self.total_time is not None:
            return self.total_time

        measured_time = self.measured_pipeline_time()
        return measured_time if measured_time > 0 else None

    def calculate_throughput(self) -> float | None:
        total_time = self.effective_total_time()
        if self.audio_duration is None or self.audio_duration <= 0:
            return None
        if total_time is None or total_time <= 0:
            return None

        return self.audio_duration / total_time

    def effective_throughput(self) -> float | None:
        return self.throughput if self.throughput is not None else self.calculate_throughput()

    def is_complete(self) -> bool:
        return self.audio_duration is not None and self.effective_total_time() is not None

    def slowest_module(self) -> tuple[str, float] | None:
        timings = self.module_timings()
        if not timings:
            return None
        return max(timings.items(), key=lambda item: item[1])

    def recalculate_totals(self) -> None:
        measured_time = self.measured_pipeline_time()
        self.total_time = measured_time if measured_time > 0 else self.total_time
        self.throughput = self.calculate_throughput()
