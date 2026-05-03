from __future__ import annotations

import math
from dataclasses import dataclass


MIN_VALID_SNR_DB = 10.0


@dataclass(frozen=True)
class AudioQuality:
    snr_db: float | None
    min_snr_db: float = MIN_VALID_SNR_DB

    def __post_init__(self) -> None:
        if self.snr_db is not None:
            snr_db = float(self.snr_db)
            if not math.isfinite(snr_db):
                raise ValueError("snr_db must be a finite number")
            object.__setattr__(self, "snr_db", snr_db)

        min_snr_db = float(self.min_snr_db)
        if not math.isfinite(min_snr_db):
            raise ValueError("min_snr_db must be a finite number")
        object.__setattr__(self, "min_snr_db", min_snr_db)

    @classmethod
    def unknown(cls, min_snr_db: float = MIN_VALID_SNR_DB) -> "AudioQuality":
        return cls(snr_db=None, min_snr_db=min_snr_db)

    def has_snr(self) -> bool:
        return self.snr_db is not None

    def meets_snr_threshold(self) -> bool:
        return self.snr_db is not None and self.snr_db >= self.min_snr_db

    def distance_from_threshold(self) -> float | None:
        if self.snr_db is None:
            return None
        return self.snr_db - self.min_snr_db
