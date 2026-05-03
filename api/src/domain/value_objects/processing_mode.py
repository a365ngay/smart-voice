from __future__ import annotations

from enum import StrEnum


class ProcessingMode(StrEnum):
    MANUAL = "manual"
    API = "api"
    FTP = "ftp"

    @classmethod
    def from_value(cls, value: "ProcessingMode | str") -> "ProcessingMode":
        if isinstance(value, cls):
            return value

        normalized = value.strip().lower()
        for mode in cls:
            if normalized in {mode.value, mode.name.lower()}:
                return mode

        raise ValueError(f"Unknown processing mode: {value}")
