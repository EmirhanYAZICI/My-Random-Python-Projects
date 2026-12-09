"""Tests for atomic JSON persistence."""

from pathlib import Path
import tempfile
import unittest

from phone_directory.models import Contact, ContactCategory
from phone_directory.storage import JsonContactStorage, StorageError


class StorageTestCase(unittest.TestCase):
    def test_load_missing_and_empty_file_returns_empty_list(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "contacts.json"
            storage = JsonContactStorage(path)
            self.assertEqual(storage.load(), [])

            path.write_text("", encoding="utf-8")
            self.assertEqual(storage.load(), [])

    def test_round_trip_save_and_load(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "nested" / "contacts.json"
            storage = JsonContactStorage(path)
            contact = Contact(
                name="Alice Carter",
                phone="+14155550142",
                address="742 Evergreen Terrace",
                email="alice@example.com",
                category=ContactCategory.WORK,
                notes="Team lead",
                favorite=True,
            )
            storage.save([contact])
            loaded = storage.load()
            self.assertEqual(len(loaded), 1)
            self.assertEqual(loaded[0].name, "Alice Carter")
            self.assertEqual(loaded[0].category, ContactCategory.WORK)
            self.assertTrue(loaded[0].favorite)

    def test_corrupt_json_raises_storage_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "bad.json"
            path.write_text("{not valid json", encoding="utf-8")
            storage = JsonContactStorage(path)
            with self.assertRaises(StorageError):
                storage.load()


if __name__ == "__main__":
    unittest.main()
