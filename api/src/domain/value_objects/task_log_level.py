from __future__ import annotations

from enum import StrEnum


class TaskLogLevel(StrEnum):
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"

    @classmethod
    def from_value(cls, value: "TaskLogLevel | str") -> "TaskLogLevel":
        if isinstance(value, cls):
            return value

        normalized = value.strip().upper()
        for level in cls:
            if normalized in {level.value, level.name}:
                return level

        raise ValueError("level must be one of: ERROR, INFO, WARNING")
