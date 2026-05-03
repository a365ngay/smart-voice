from __future__ import annotations

from enum import StrEnum


class VoiceprintStatus(StrEnum):
    PENDING = "Pending"
    ENROLLED = "Enrolled"
    FAILED = "Failed"
    DISABLED = "Disabled"

    @classmethod
    def from_value(cls, value: "VoiceprintStatus | str") -> "VoiceprintStatus":
        if isinstance(value, cls):
            return value

        normalized = value.strip().lower().replace("_", " ").replace("-", " ")
        for status in cls:
            if normalized in {
                status.value.lower().replace("-", " "),
                status.name.lower().replace("_", " "),
            }:
                return status

        raise ValueError(f"Unknown voiceprint status: {value}")

    def can_verify(self) -> bool:
        return self == self.ENROLLED

    def is_terminal(self) -> bool:
        return self in {self.ENROLLED, self.FAILED, self.DISABLED}
