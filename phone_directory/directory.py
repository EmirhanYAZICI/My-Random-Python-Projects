"""Core service layer for managing phone directory contacts."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import Any

from phone_directory.models import Contact, ContactCategory, extract_digits, utc_now_iso
from phone_directory.storage import DEFAULT_STORAGE_PATH, JsonContactStorage
from phone_directory.validators import (
    ValidationError,
    validate_address,
    validate_category,
    validate_email,
    validate_name,
    validate_notes,
    validate_phone,
)

_SORT_KEYS: dict[str, Callable[[Contact], Any]] = {
    "name": lambda c: (not c.favorite, c.name.lower()),
    "created": lambda c: c.created_at,
    "updated": lambda c: c.updated_at,
    "category": lambda c: (c.category.value, c.name.lower()),
}


class DirectoryError(Exception):
    """Base exception for phone directory service operations."""


class DuplicateContactError(DirectoryError):
    """Raised when attempting to create or update a conflicting contact."""


class ContactNotFoundError(DirectoryError):
    """Raised when a target contact cannot be located."""


class PhoneDirectoryService:
    """High-level CRUD, search, and statistics API for contacts."""

    def __init__(self, storage: JsonContactStorage | None = None) -> None:
        """Initialize the service and load persisted contacts."""
        self.storage = storage or JsonContactStorage(DEFAULT_STORAGE_PATH)
        self._contacts: list[Contact] = self.storage.load()

    @classmethod
    def from_path(cls, path: str | Path) -> PhoneDirectoryService:
        """Construct a service backed by a JSON file at ``path``."""
        return cls(JsonContactStorage(path))

    @property
    def count(self) -> int:
        """Return total number of contacts in the directory."""
        return len(self._contacts)

    def _save(self) -> None:
        self.storage.save(self._contacts)

    def _ensure_unique(
        self,
        name: str,
        phone: str,
        *,
        exclude_id: str | None = None,
    ) -> None:
        target_name = name.lower()
        target_digits = extract_digits(phone)
        for existing in self._contacts:
            if exclude_id is not None and existing.contact_id == exclude_id:
                continue
            if existing.name.lower() == target_name:
                raise DuplicateContactError(
                    f"A contact named '{existing.name}' already exists."
                )
            if existing.phone_digits() == target_digits:
                raise DuplicateContactError(
                    f"Phone number '{phone}' is already assigned to '{existing.name}'."
                )

    def add_contact(
        self,
        name: str,
        phone: str,
        address: str,
        *,
        email: str = "",
        category: str | ContactCategory = ContactCategory.PERSONAL,
        notes: str = "",
        favorite: bool = False,
    ) -> Contact:
        """Validate, add, and persist a new contact."""
        clean_name = validate_name(name)
        clean_phone = validate_phone(phone)
        clean_address = validate_address(address)
        clean_email = validate_email(email)
        clean_category = validate_category(category)
        clean_notes = validate_notes(notes)

        self._ensure_unique(clean_name, clean_phone)

        contact = Contact(
            name=clean_name,
            phone=clean_phone,
            address=clean_address,
            email=clean_email,
            category=clean_category,
            notes=clean_notes,
            favorite=bool(favorite),
        )
        self._contacts.append(contact)
        self._save()
        return contact

    def list_contacts(
        self,
        *,
        sort_by: str = "name",
        category: str | ContactCategory | None = None,
        favorites_only: bool = False,
    ) -> list[Contact]:
        """Return contacts filtered and sorted according to criteria."""
        key_fn = _SORT_KEYS.get(sort_by.lower())
        if key_fn is None:
            valid = ", ".join(_SORT_KEYS)
            raise ValidationError(f"Unsupported sort key '{sort_by}'. Choose from: {valid}.")

        results = list(self._contacts)
        if category is not None:
            parsed_category = validate_category(category)
            results = [c for c in results if c.category == parsed_category]
        if favorites_only:
            results = [c for c in results if c.favorite]

        return sorted(results, key=key_fn)

    def search_contacts(self, query: str) -> list[Contact]:
        """Search contacts by name, phone, address, email, category, or notes."""
        term = query.strip()
        if not term:
            return self.list_contacts()
        return sorted(
            [contact for contact in self._contacts if contact.matches(term)],
            key=_SORT_KEYS["name"],
        )

    def find_by_id(self, contact_id: str) -> Contact | None:
        """Return the contact with the given short ID, or None."""
        target = contact_id.strip().lower()
        for contact in self._contacts:
            if contact.contact_id.lower() == target:
                return contact
        return None

    def find_by_name(self, name: str) -> Contact | None:
        """Return the contact matching ``name`` case-insensitively, or None."""
        target = " ".join(name.strip().split()).lower()
        if not target:
            return None
        for contact in self._contacts:
            if contact.name.lower() == target:
                return contact
        return None

    def find_by_phone(self, phone: str) -> Contact | None:
        """Return the contact matching ``phone`` digits, or None."""
        digits = extract_digits(phone)
        if not digits:
            return None
        for contact in self._contacts:
            if contact.phone_digits() == digits:
                return contact
        return None

    def resolve_contact(self, identifier: str) -> Contact:
        """Locate a contact by ID, exact name, or phone number."""
        cleaned = identifier.strip()
        if not cleaned:
            raise ContactNotFoundError("Please provide a contact ID, name, or phone number.")

        contact = (
            self.find_by_id(cleaned)
            or self.find_by_name(cleaned)
            or self.find_by_phone(cleaned)
        )
        if contact is None:
            raise ContactNotFoundError(f"No contact found matching '{identifier}'.")
        return contact

    def update_contact(
        self,
        identifier: str,
        *,
        name: str | None = None,
        phone: str | None = None,
        address: str | None = None,
        email: str | None = None,
        category: str | ContactCategory | None = None,
        notes: str | None = None,
        favorite: bool | None = None,
    ) -> Contact:
        """Update selected fields on an existing contact and persist changes."""
        contact = self.resolve_contact(identifier)

        new_name = validate_name(name) if name is not None else contact.name
        new_phone = validate_phone(phone) if phone is not None else contact.phone
        new_address = validate_address(address) if address is not None else contact.address
        new_email = validate_email(email) if email is not None else contact.email
        new_category = (
            validate_category(category) if category is not None else contact.category
        )
        new_notes = validate_notes(notes) if notes is not None else contact.notes
        new_favorite = contact.favorite if favorite is None else bool(favorite)

        self._ensure_unique(new_name, new_phone, exclude_id=contact.contact_id)

        contact.name = new_name
        contact.phone = new_phone
        contact.address = new_address
        contact.email = new_email
        contact.category = new_category
        contact.notes = new_notes
        contact.favorite = new_favorite
        contact.updated_at = utc_now_iso()

        self._save()
        return contact

    def delete_by_name(self, name: str) -> Contact:
        """Delete a contact by exact case-insensitive name."""
        contact = self.find_by_name(name)
        if contact is None:
            raise ContactNotFoundError(f"No contact found with name '{name}'.")
        self._contacts.remove(contact)
        self._save()
        return contact

    def delete_by_phone(self, phone: str) -> Contact:
        """Delete a contact by phone number."""
        contact = self.find_by_phone(phone)
        if contact is None:
            raise ContactNotFoundError(f"No contact found with phone number '{phone}'.")
        self._contacts.remove(contact)
        self._save()
        return contact

    def delete_contact(self, identifier: str) -> Contact:
        """Delete a contact resolved by ID, name, or phone number."""
        contact = self.resolve_contact(identifier)
        self._contacts.remove(contact)
        self._save()
        return contact

    def set_favorite(self, identifier: str, favorite: bool) -> Contact:
        """Mark or unmark a contact as favorite."""
        return self.update_contact(identifier, favorite=favorite)

    def clear_all(self) -> int:
        """Remove all contacts from the directory and return how many were removed."""
        removed = len(self._contacts)
        if removed:
            self._contacts.clear()
            self._save()
        return removed

    def get_stats(self) -> dict[str, Any]:
        """Return summary statistics for the directory."""
        counts = Counter(contact.category.value for contact in self._contacts)
        return {
            "total": len(self._contacts),
            "favorites": sum(1 for contact in self._contacts if contact.favorite),
            "by_category": {
                category.value: counts.get(category.value, 0)
                for category in ContactCategory
            },
        }
