from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def normalize_phone(phone: str) -> str:
    raw_phone = phone.strip()
    if not raw_phone:
        raise ValueError("phone is required")

    has_country_prefix = raw_phone.startswith("+")
    phone_body = raw_phone[1:] if has_country_prefix else raw_phone
    phone_body = re.sub(r"[\s().-]", "", phone_body)

    if not phone_body.isdigit():
        raise ValueError("phone must contain only digits and an optional leading +")
    if not 8 <= len(phone_body) <= 15:
        raise ValueError("phone must contain between 8 and 15 digits")

    return f"+{phone_body}" if has_country_prefix else phone_body


def normalize_full_name(full_name: str | None) -> str | None:
    if full_name is None:
        return None

    normalized = " ".join(full_name.strip().split())
    return normalized or None


@dataclass
class User:
    user_id: str
    phone: str
    full_name: str | None
    created_at: datetime
    updated_at: datetime | None = None
    is_active: bool = True

    def __post_init__(self) -> None:
        self.user_id = self.user_id.strip()
        self.phone = normalize_phone(self.phone)
        self.full_name = normalize_full_name(self.full_name)

        if not self.user_id:
            raise ValueError("user_id is required")

    def display_name(self) -> str:
        return self.full_name or self.phone

    def matches_phone(self, phone: str) -> bool:
        return self.phone == normalize_phone(phone)

    def change_phone(self, phone: str, now: datetime | None = None) -> None:
        normalized_phone = normalize_phone(phone)
        if normalized_phone == self.phone:
            return

        self.phone = normalized_phone
        self.updated_at = now or _utcnow()

    def update_full_name(self, full_name: str | None, now: datetime | None = None) -> None:
        normalized_full_name = normalize_full_name(full_name)
        if normalized_full_name == self.full_name:
            return

        self.full_name = normalized_full_name
        self.updated_at = now or _utcnow()

    def deactivate(self, now: datetime | None = None) -> None:
        if not self.is_active:
            return

        self.is_active = False
        self.updated_at = now or _utcnow()

    def activate(self, now: datetime | None = None) -> None:
        if self.is_active:
            return

        self.is_active = True
        self.updated_at = now or _utcnow()
