from __future__ import annotations

from enum import StrEnum


class TaskStatus(StrEnum):
    PENDING = "Pending"
    PROCESSING = "Processing"
    DONE_SAMPLES = "Done - Samples"
    DONE_NO_SAMPLES = "Done - No Samples"
    DONE_TEMP = "Done - Temp"
    FAILED = "Failed"

    @classmethod
    def from_value(cls, value: "TaskStatus | str") -> "TaskStatus":
        if isinstance(value, cls):
            return value

        normalized = value.strip().lower().replace("_", " ").replace("-", " ")
        for status in cls:
            status_normalized = status.value.lower().replace("-", " ")
            if normalized == status_normalized or normalized == status.name.lower().replace("_", " "):
                return status

        raise ValueError(f"Unknown task status: {value}")

    def is_done(self) -> bool:
        return self in {self.DONE_SAMPLES, self.DONE_NO_SAMPLES, self.DONE_TEMP}

    def is_terminal(self) -> bool:
        return self.is_done() or self == self.FAILED
