# English Phone Directory (Python)

A clean, modular, zero-dependency English Phone Directory application built with pure Python 3.10+ standard library. It supports both an interactive terminal menu and scriptable `argparse` subcommands with atomic JSON persistence, CSV import/export, input validation, and full `unittest` coverage.

## Features

- **Interactive Menu & CLI Subcommands:** Run interactively (`python phonedirectory.py`) or automate tasks via `add`, `list`, `search`, `update`, `delete`, `delete-phone`, `stats`, `export-csv`, and `import-csv`.
- **Input Validation & Normalization:** Rejects digits in names, rejects digit-only or empty addresses, validates emails and categories (`personal`, `work`, `family`, `emergency`, `other`), and normalizes phone numbers (7-15 digits with optional leading `+`).
- **Duplicate Protection:** Prevents duplicate names (case-insensitive) and duplicate phone numbers across formatted variations.
- **Atomic JSON Persistence:** Safely persists contacts to `data/contacts.json` (or any custom `--data` path) via temporary file + atomic replace.
- **CSV Import & Export:** Bulk-import contacts from CSV with per-row error reporting, or export your entire directory to UTF-8 CSV.
- **Search & Favorites:** Filter by category or favorite flag, sort by `name`, `created`, `updated`, or `category`, and search across all contact fields.

## Project Structure

```text
My-Random-Python-Projects/
├── .github/workflows/ci.yml    # GitHub Actions unittest workflow (Python 3.10-3.12)
├── examples/
│   ├── sample_contacts.csv     # Sample CSV file for bulk import
│   └── sample_contacts.json    # Sample JSON database
├── phone_directory/
│   ├── __init__.py             # Package exports
│   ├── __main__.py             # Module entry point (`python -m phone_directory`)
│   ├── cli.py                  # Interactive menu and argparse CLI
│   ├── directory.py            # PhoneDirectoryService CRUD, search, and stats
│   ├── io_utils.py             # CSV import/export helpers
│   ├── models.py               # Contact dataclass and ContactCategory enum
│   ├── storage.py              # Atomic JSON storage backend
│   └── validators.py           # Field validation and normalization
├── tests/
│   ├── test_cli.py
│   ├── test_directory.py
│   ├── test_storage.py
│   └── test_validators.py
├── phonedirectory.py           # Top-level entry point script
├── pyproject.toml              # Package metadata and console script config
└── README.md
```

## Quick Start

Requires Python 3.10 or newer with no third-party dependencies.

### Run Interactive Mode

```bash
python phonedirectory.py
# or
python -m phone_directory
```

### Run CLI Subcommands

```bash
# Preview the bundled sample directory
python phonedirectory.py --data examples/sample_contacts.json list

# Add a new contact
python phonedirectory.py add --name "Sarah Jenkins" --phone "+14155550188" --address "500 Market St, San Francisco" --email "sarah@example.com" --category work --favorite

# Search contacts by name, phone digits, address, email, or category
python phonedirectory.py search "Market"

# Update an existing contact
python phonedirectory.py update "Sarah Jenkins" --notes "Product Manager"

# Delete a contact by phone number
python phonedirectory.py delete-phone "+14155550188"

# Import or export CSV
python phonedirectory.py import-csv examples/sample_contacts.csv
python phonedirectory.py export-csv contacts_backup.csv

# View directory statistics
python phonedirectory.py stats
```

## Running Tests

```bash
python -m unittest discover -s tests -v
```
