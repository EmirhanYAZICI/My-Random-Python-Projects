"""Tests for interactive and argparse CLI entry points."""

from pathlib import Path
import tempfile
import unittest

from phone_directory.cli import PhoneDirectoryCLI, main
from phone_directory.directory import PhoneDirectoryService


class CliTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmpdir.name) / "cli_contacts.json"

    def tearDown(self) -> None:
        self._tmpdir.cleanup()

    def test_subcommands_end_to_end(self) -> None:
        outputs: list[str] = []
        errors: list[str] = []

        code = main(
            [
                "--data",
                str(self.db_path),
                "add",
                "--name",
                "Elena Rostova",
                "--phone",
                "+442079460958",
                "--address",
                "221B Baker Street",
                "--category",
                "work",
                "--favorite",
            ],
            output_fn=outputs.append,
            error_fn=errors.append,
        )
        self.assertEqual(code, 0)
        self.assertEqual(errors, [])

        outputs.clear()
        code = main(
            ["--data", str(self.db_path), "search", "Baker"],
            output_fn=outputs.append,
            error_fn=errors.append,
        )
        self.assertEqual(code, 0)
        self.assertIn("Elena Rostova", "\n".join(outputs))

        code = main(
            ["--data", str(self.db_path), "delete-phone", "442079460958"],
            output_fn=outputs.append,
            error_fn=errors.append,
        )
        self.assertEqual(code, 0)

        service = PhoneDirectoryService.from_path(self.db_path)
        self.assertEqual(service.count, 0)

    def test_interactive_add_list_delete_and_exit(self) -> None:
        scripted_inputs = iter(
            [
                "1",  # Add contact
                "David Kim",
                "+13105550174",
                "10800 Pico Blvd",
                "david@example.net",
                "family",
                "Cousin",
                "y",
                "2",  # List contacts
                "6",  # Delete by phone
                "+13105550174",
                "Y",
                "0",  # Exit
                "y",
            ]
        )
        outputs: list[str] = []
        service = PhoneDirectoryService.from_path(self.db_path)
        cli = PhoneDirectoryCLI(
            service,
            input_fn=lambda _prompt: next(scripted_inputs),
            output_fn=outputs.append,
        )
        exit_code = cli.run()
        self.assertEqual(exit_code, 0)

        joined = "\n".join(outputs)
        self.assertIn("Contact 'David Kim' added", joined)
        self.assertIn("Deleted 'David Kim'", joined)
        self.assertIn("Goodbye!", joined)
        self.assertEqual(service.count, 0)


if __name__ == "__main__":
    unittest.main()
