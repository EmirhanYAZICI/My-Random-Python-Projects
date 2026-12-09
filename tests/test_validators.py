"""Tests for input validation and normalization helpers."""

import unittest

from phone_directory.models import ContactCategory
from phone_directory.validators import (
    ValidationError,
    validate_address,
    validate_category,
    validate_email,
    validate_name,
    validate_notes,
    validate_phone,
)


class ValidatorsTestCase(unittest.TestCase):
    def test_validate_name_normalizes_whitespace(self) -> None:
        self.assertEqual(validate_name("  Alice   Carter  "), "Alice Carter")

    def test_validate_name_rejects_empty_and_digits(self) -> None:
        for invalid in ("", "   ", "A", "Alice123", "Bob 2"):
            with self.assertRaises(ValidationError):
                validate_name(invalid)

    def test_validate_phone_normalizes_formatted_numbers(self) -> None:
        self.assertEqual(validate_phone("+1 (415) 555-0142"), "+14155550142")
        self.assertEqual(validate_phone("555-123-4567"), "5551234567")

    def test_validate_phone_rejects_invalid_inputs(self) -> None:
        for invalid in ("", "12345", "abc-123-4567", "12+3456789", "1" * 20):
            with self.assertRaises(ValidationError):
                validate_phone(invalid)

    def test_validate_address_rules(self) -> None:
        self.assertEqual(
            validate_address("  742   Evergreen   Terrace "),
            "742 Evergreen Terrace",
        )
        with self.assertRaises(ValidationError):
            validate_address("")
        with self.assertRaises(ValidationError):
            validate_address("123456")

    def test_validate_email(self) -> None:
        self.assertEqual(validate_email(None), "")
        self.assertEqual(validate_email("  "), "")
        self.assertEqual(validate_email("User@Example.COM"), "user@example.com")
        with self.assertRaises(ValidationError):
            validate_email("invalid-email")

    def test_validate_category(self) -> None:
        self.assertEqual(validate_category("WORK"), ContactCategory.WORK)
        self.assertEqual(validate_category(None), ContactCategory.PERSONAL)
        with self.assertRaises(ValidationError):
            validate_category("unknown")

    def test_validate_notes_length_limit(self) -> None:
        self.assertEqual(validate_notes("  met   at conf "), "met at conf")
        with self.assertRaises(ValidationError):
            validate_notes("x" * 301)


if __name__ == "__main__":
    unittest.main()
