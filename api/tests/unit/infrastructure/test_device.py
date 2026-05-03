from __future__ import annotations

from src.infrastructure.ai.device import get_device_info
from src.infrastructure.config.settings import Settings


def test_force_cpu_overrides_auto_detection() -> None:
    settings = Settings(force_cpu=True, device="auto")

    device = get_device_info(settings)

    assert device.selected == "cpu"
    assert device.cuda_available is False
    assert device.reason == "FORCE_CPU is enabled"


def test_cpu_setting_selects_cpu() -> None:
    settings = Settings(device="cpu")

    device = get_device_info(settings)

    assert device.selected == "cpu"
    assert device.reason == "DEVICE is set to cpu"
