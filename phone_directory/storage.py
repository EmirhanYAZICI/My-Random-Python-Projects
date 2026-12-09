"""JSON persistence backend for the phone directory."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from phone_directory.models import Contact

DEFAULT_STORAGE_PATH = Path("data") / "contacts.json"


class StorageError(RuntimeError):
    """Raised when reading or writing contact storage fails."""


class JsonContactStorage:
    """Persists contacts to a UTF-8 JSON file using atomic writes."""

    def __init__(self, path: str | Path = DEFAULT_STORAGE_PATH) -> None:
        """Initialize storage bound to a JSON file path."""
        self.path = Path(path)

    def load(self) -> list[Contact]:
        """Load all contacts from disk, returning an empty list if none exist."""
        if not self.path.exists():
            return []

        try:
            raw_text = self.path.read_text(encoding="utf-8").strip()
        except OSError as exc:
            raise StorageError(f"Failed to read storage file '{self.path}': {exc}") from exc

        if not raw_text:
            return []

        try:
            payload = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            raise StorageError(f"Corrupted JSON in storage file '{self.path}': {exc}") from exc

        if isinstance(payload, dict) and "contacts" in payload:
            records = payload["contacts"]
        elif isinstance(payload, list):
            records = payload
        else:
            raise StorageError(f"Unexpected JSON structure in '{self.path}'.")

        if not isinstance(records, list):
            raise StorageError(f"Expected a list of contacts in '{self.path}'.")

        contacts: list[Contact] = []
        for index, item in enumerate(records):
            if not isinstance(item, dict):
                raise StorageError(f"Invalid contact entry at index {index} in '{self.path}'.")
            try:
                contacts.append(Contact.from_dict(item))
            except (KeyError, ValueError, TypeError) as exc:
                raise StorageError(
                    f"Malformed contact record at index {index} in '{self.path}': {exc}"
                ) from exc
        return contacts

    def save(self, contacts: list[Contact]) -> None:
        """Atomically persist all contacts to disk."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": 1,
            "count": len(contacts),
            "contacts": [contact.to_dict() for contact in contacts],
        }
        serialized = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"

        temp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.path.parent,
                prefix=f".{self.path.stem}_",
                suffix=".tmp",
                delete=False,
            ) as handle:
                handle.write(serialized)
                temp_path = Path(handle.name)
            os.replace(temp_path, self.path)
        except OSError as exc:
            if temp_path is not None and temp_path.exists():
                temp_path.unlink(missing_ok=True)
            raise StorageError(f"Failed to write storage file '{self.path}': {exc}") from exc
