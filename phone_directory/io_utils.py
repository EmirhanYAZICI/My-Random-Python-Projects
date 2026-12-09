"""CSV import and export utilities for the phone directory."""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path

from phone_directory.directory import DirectoryError, PhoneDirectoryService
from phone_directory.validators import ValidationError

CSV_FIELDNAMES = (
    "name",
    "phone",
    "address",
    "email",
    "category",
    "favorite",
    "notes",
)
REQUIRED_CSV_COLUMNS = {"name", "phone", "address"}


@dataclass
class ImportReport:
    """Summary of a CSV contact import operation."""

    imported: int = 0
    skipped: int = 0
    errors: list[str] = field(default_factory=list)


def _parse_bool(raw: str | None) -> bool:
    if raw is None:
        return False
    return raw.strip().lower() in {"1", "true", "yes", "y"}


def export_contacts_to_csv(
    service: PhoneDirectoryService,
    destination: str | Path,
) -> int:
    """Export all directory contacts to a UTF-8 CSV file."""
    output_path = Path(destination)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    contacts = service.list_contacts()

    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDNAMES)
        writer.writeheader()
        for contact in contacts:
            writer.writerow(
                {
                    "name": contact.name,
                    "phone": contact.phone,
                    "address": contact.address,
                    "email": contact.email,
                    "category": contact.category.value,
                    "favorite": "true" if contact.favorite else "false",
                    "notes": contact.notes,
                }
            )
    return len(contacts)


def import_contacts_from_csv(
    service: PhoneDirectoryService,
    source: str | Path,
) -> ImportReport:
    """Import contacts from a CSV file and return a detailed report."""
    source_path = Path(source)
    if not source_path.exists():
        raise FileNotFoundError(f"CSV file not found: '{source_path}'.")

    report = ImportReport()
    with source_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError("CSV file is empty or missing a header row.")

        header_set = {col.strip().lower() for col in reader.fieldnames if col}
        missing = sorted(REQUIRED_CSV_COLUMNS - header_set)
        if missing:
            raise ValueError(
                f"CSV file is missing required columns: {', '.join(missing)}."
            )

        for row_number, raw_row in enumerate(reader, start=2):
            normalized_row = {
                (key.strip().lower() if key else ""): (value or "").strip()
                for key, value in raw_row.items()
            }
            try:
                service.add_contact(
                    name=normalized_row.get("name", ""),
                    phone=normalized_row.get("phone", ""),
                    address=normalized_row.get("address", ""),
                    email=normalized_row.get("email", ""),
                    category=normalized_row.get("category") or "personal",
                    notes=normalized_row.get("notes", ""),
                    favorite=_parse_bool(normalized_row.get("favorite")),
                )
                report.imported += 1
            except (ValidationError, DirectoryError) as exc:
                report.skipped += 1
                report.errors.append(f"Row {row_number}: {exc}")

    return report
