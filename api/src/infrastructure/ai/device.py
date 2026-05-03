from __future__ import annotations

from dataclasses import dataclass

from src.infrastructure.config.settings import Settings, get_settings


@dataclass(frozen=True)
class DeviceInfo:
    selected: str
    cuda_available: bool
    reason: str


def _torch_cuda_available() -> bool:
    try:
        import torch
    except ImportError:
        return False
    return bool(torch.cuda.is_available())


def get_device_info(settings: Settings | None = None) -> DeviceInfo:
    settings = settings or get_settings()

    if settings.force_cpu:
        return DeviceInfo(selected="cpu", cuda_available=False, reason="FORCE_CPU is enabled")

    if settings.device == "cpu":
        return DeviceInfo(selected="cpu", cuda_available=False, reason="DEVICE is set to cpu")

    cuda_available = _torch_cuda_available()

    if settings.device == "cuda":
        selected = "cuda" if cuda_available else "cpu"
        reason = "DEVICE is set to cuda" if cuda_available else "CUDA requested but unavailable"
        return DeviceInfo(selected=selected, cuda_available=cuda_available, reason=reason)

    selected = "cuda" if cuda_available else "cpu"
    reason = "Auto-detected CUDA" if cuda_available else "Auto-detected CPU"
    return DeviceInfo(selected=selected, cuda_available=cuda_available, reason=reason)
