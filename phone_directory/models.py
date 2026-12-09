"""Data models for the phone directory."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4


def utc_now_iso() -> str:
    """Return the current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def extract_digits(phone: str) -> str:
    """Return only the numeric digits from a phone string."""
    return "".join(ch for ch in phone if ch.isdigit())


class ContactCategory(str, Enum):
    """Supported contact group categories."""

    PERSONAL = "personal"
    WORK = "work"
    FAMILY = "family"
    EMERGENCY = "emergency"
    OTHER = "other"

    @classmethod
    def from_str(cls, raw: str | None) -> ContactCategory:
        """Parse a category string case-insensitively, defaulting to PERSONAL."""
        if raw is None or not raw.strip():
            return cls.PERSONAL
        normalized = raw.strip().lower()
        for member in cls:
            if member.value == normalized:
                return member
        valid = ", ".join(member.value for member in cls)
        raise ValueError(f"Unknown category '{raw}'. Expected one of: {valid}.")


@dataclass
class Contact:
    """Represents a single entry in the phone directory."""

    name: str
    phone: str
    address: str
    email: str = ""
    category: ContactCategory = ContactCategory.PERSONAL
    notes: str = ""
    favorite: bool = False
    contact_id: str = field(default_factory=lambda: uuid4().hex[:8])
    created_at: str = field(default_factory=utc_now_iso)
    updated_at: str = field(default_factory=utc_now_iso)

    def phone_digits(self) -> str:
        """Return only digits of the stored phone number for comparison."""
        return extract_digits(self.phone)

    def matches(self, query: str) -> bool:
        """Return True when the contact matches a search query."""
        term = query.strip().lower()
        if not term:
            return True

        searchable_fields = (
            self.contact_id.lower(),
            self.name.lower(),
            self.phone.lower(),
            self.address.lower(),
            self.email.lower(),
            self.category.value.lower(),
            self.notes.lower(),
        )
        if any(term in field_value for field_value in searchable_fields):
            return True

        query_digits = extract_digits(term)
        return bool(query_digits and query_digits in self.phone_digits())

    def to_dict(self) -> dict[str, Any]:
        """Serialize the contact into a JSON-compatible dictionary."""
        return {
            "contact_id": self.contact_id,
            "name": self.name,
            "phone": self.phone,
            "address": self.address,
            "email": self.email,
            "category": self.category.value,
            "notes": self.notes,
            "favorite": self.favorite,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Contact:
        """Deserialize a contact from a stored dictionary."""
        now = utc_now_iso()
        return cls(
            contact_id=str(data.get("contact_id") or uuid4().hex[:8]),
            name=str(data["name"]),
            phone=str(data["phone"]),
            address=str(data["address"]),
            email=str(data.get("email", "")),
            category=ContactCategory.from_str(str(data.get("category", "personal"))),
            notes=str(data.get("notes", "")),
            favorite=bool(data.get("favorite", False)),
            created_at=str(data.get("created_at") or now),
            updated_at=str(data.get("updated_at") or now),
        )
