"""Validation and normalization helpers for phone directory inputs."""

from __future__ import annotations

import re

from phone_directory.models import ContactCategory, extract_digits

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_ALLOWED_PHONE_CHARS = re.compile(r"^[+\d\s\-().]+$")

MIN_NAME_LENGTH = 2
MAX_NAME_LENGTH = 80
MIN_PHONE_DIGITS = 7
MAX_PHONE_DIGITS = 15
MAX_NOTES_LENGTH = 300


class ValidationError(ValueError):
    """Raised when a contact field fails validation."""


def validate_name(raw_name: str) -> str:
    """Validate and normalize a contact's full name."""
    cleaned = " ".join(raw_name.strip().split())
    if not cleaned:
        raise ValidationError("Contact name cannot be empty.")
    if any(ch.isdigit() for ch in cleaned):
        raise ValidationError("Contact name cannot contain digits.")
    if len(cleaned) < MIN_NAME_LENGTH or len(cleaned) > MAX_NAME_LENGTH:
        raise ValidationError(
            f"Contact name must be between {MIN_NAME_LENGTH} and {MAX_NAME_LENGTH} characters."
        )
    return cleaned


def validate_phone(raw_phone: str) -> str:
    """Validate and normalize a phone number string."""
    cleaned = " ".join(raw_phone.strip().split())
    if not cleaned:
        raise ValidationError("Phone number cannot be empty.")
    if not _ALLOWED_PHONE_CHARS.match(cleaned):
        raise ValidationError(
            "Phone number may only contain digits, spaces, '+', '-', and parentheses."
        )
    if "+" in cleaned[1:]:
        raise ValidationError("'+' may only appear at the beginning of a phone number.")

    digits = extract_digits(cleaned)
    if len(digits) < MIN_PHONE_DIGITS or len(digits) > MAX_PHONE_DIGITS:
        raise ValidationError(
            f"Phone number must contain between {MIN_PHONE_DIGITS} and {MAX_PHONE_DIGITS} digits."
        )

    prefix = "+" if cleaned.startswith("+") else ""
    return f"{prefix}{digits}"


def validate_address(raw_address: str) -> str:
    """Validate and normalize a contact's street or city address."""
    cleaned = " ".join(raw_address.strip().split())
    if not cleaned:
        raise ValidationError("Address cannot be empty.")
    if cleaned.isdigit():
        raise ValidationError("Address cannot consist solely of digits.")
    return cleaned


def validate_email(raw_email: str | None) -> str:
    """Validate an optional email address."""
    if raw_email is None:
        return ""
    cleaned = raw_email.strip().lower()
    if not cleaned:
        return ""
    if not _EMAIL_PATTERN.match(cleaned):
        raise ValidationError("Email address format is invalid (e.g., alex@example.com).")
    return cleaned


def validate_category(raw_category: str | ContactCategory | None) -> ContactCategory:
    """Validate and convert a contact category."""
    if isinstance(raw_category, ContactCategory):
        return raw_category
    try:
        return ContactCategory.from_str(raw_category)
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc


def validate_notes(raw_notes: str | None) -> str:
    """Validate optional contact notes."""
    if raw_notes is None:
        return ""
    cleaned = " ".join(raw_notes.strip().split())
    if len(cleaned) > MAX_NOTES_LENGTH:
        raise ValidationError(f"Notes cannot exceed {MAX_NOTES_LENGTH} characters.")
    return cleaned
