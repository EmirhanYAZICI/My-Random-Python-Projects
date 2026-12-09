"""Tests for PhoneDirectoryService and CSV import/export."""

from pathlib import Path
import tempfile
import unittest

from phone_directory.directory import (
    ContactNotFoundError,
    DuplicateContactError,
    PhoneDirectoryService,
)
from phone_directory.io_utils import export_contacts_to_csv, import_contacts_from_csv


class DirectoryServiceTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmpdir.name) / "contacts.json"
        self.service = PhoneDirectoryService.from_path(self.db_path)

    def tearDown(self) -> None:
        self._tmpdir.cleanup()

    def test_add_and_prevent_duplicates(self) -> None:
        created = self.service.add_contact(
            name="Alice Carter",
            phone="+1 (415) 555-0142",
            address="742 Evergreen Terrace",
            category="work",
            favorite=True,
        )
        self.assertEqual(created.phone, "+14155550142")
        self.assertEqual(self.service.count, 1)

        with self.assertRaises(DuplicateContactError):
            self.service.add_contact("alice carter", "+19995550111", "Other St")

        with self.assertRaises(DuplicateContactError):
            self.service.add_contact("Bob Stone", "14155550142", "Other St")

    def test_search_update_and_delete_by_phone(self) -> None:
        self.service.add_contact("Alice Carter", "+14155550142", "Springfield")
        self.service.add_contact("Marcus Vance", "+12125550198", "New York", category="work")

        self.assertEqual(len(self.service.search_contacts("5550198")), 1)
        self.assertEqual(len(self.service.search_contacts("Springfield")), 1)

        updated = self.service.update_contact(
            "Alice Carter",
            address="100 Main St",
            email="alice@example.com",
        )
        self.assertEqual(updated.address, "100 Main St")
        self.assertEqual(updated.email, "alice@example.com")

        removed = self.service.delete_by_phone("+1 (212) 555-0198")
        self.assertEqual(removed.name, "Marcus Vance")
        self.assertEqual(self.service.count, 1)

        with self.assertRaises(ContactNotFoundError):
            self.service.delete_by_phone("0000000")

    def test_stats_and_csv_round_trip(self) -> None:
        self.service.add_contact("Alice Carter", "+14155550142", "Springfield", favorite=True)
        self.service.add_contact(
            "City Dispatch", "+18005550911", "Civic Plaza", category="emergency"
        )

        stats = self.service.get_stats()
        self.assertEqual(stats["total"], 2)
        self.assertEqual(stats["favorites"], 1)
        self.assertEqual(stats["by_category"]["emergency"], 1)

        csv_path = Path(self._tmpdir.name) / "export.csv"
        exported = export_contacts_to_csv(self.service, csv_path)
        self.assertEqual(exported, 2)

        fresh = PhoneDirectoryService.from_path(Path(self._tmpdir.name) / "fresh.json")
        report = import_contacts_from_csv(fresh, csv_path)
        self.assertEqual(report.imported, 2)
        self.assertEqual(report.skipped, 0)
        self.assertEqual(fresh.count, 2)

    def test_csv_import_reports_invalid_rows_without_aborting(self) -> None:
        csv_path = Path(self._tmpdir.name) / "mixed.csv"
        csv_path.write_text(
            "name,phone,address,email,category,favorite,notes\n"
            "Valid User,+14155550100,10 Oak Ave,valid@example.com,personal,yes,ok\n"
            "Bad123,+14155550101,11 Oak Ave,,personal,no,\n",
            encoding="utf-8",
        )
        report = import_contacts_from_csv(self.service, csv_path)
        self.assertEqual(report.imported, 1)
        self.assertEqual(report.skipped, 1)
        self.assertEqual(len(report.errors), 1)

    def test_filter_favorites_and_update_duplicate_guard(self) -> None:
        first = self.service.add_contact("Alice Carter", "+14155550142", "Springfield")
        self.service.add_contact(
            "Marcus Vance", "+12125550198", "New York", category="work"
        )
        self.service.set_favorite(first.contact_id, True)

        favorites = self.service.list_contacts(favorites_only=True)
        self.assertEqual([c.name for c in favorites], ["Alice Carter"])

        work_contacts = self.service.list_contacts(category="work")
        self.assertEqual([c.name for c in work_contacts], ["Marcus Vance"])

        with self.assertRaises(DuplicateContactError):
            self.service.update_contact(first.contact_id, phone="+12125550198")


if __name__ == "__main__":
    unittest.main()
