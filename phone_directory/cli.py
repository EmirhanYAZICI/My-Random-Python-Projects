"""Interactive and command-line English interface for the phone directory."""

from __future__ import annotations

import argparse
from collections.abc import Callable, Sequence
from pathlib import Path
import sys

from phone_directory.directory import DirectoryError, PhoneDirectoryService
from phone_directory.io_utils import export_contacts_to_csv, import_contacts_from_csv
from phone_directory.models import Contact, ContactCategory
from phone_directory.storage import DEFAULT_STORAGE_PATH, StorageError
from phone_directory.validators import ValidationError

CATEGORIES_HINT = "/".join(category.value for category in ContactCategory)


def format_contacts_table(contacts: Sequence[Contact]) -> str:
    """Format a sequence of contacts as an aligned text table."""
    if not contacts:
        return "No contacts found."

    headers = ("ID", "Fav", "Name", "Phone", "Category", "Address", "Email")
    rows = [
        (
            contact.contact_id,
            "*" if contact.favorite else "-",
            contact.name,
            contact.phone,
            contact.category.value,
            contact.address,
            contact.email or "-",
        )
        for contact in contacts
    ]

    widths = [
        max(len(header), *(len(row[idx]) for row in rows))
        for idx, header in enumerate(headers)
    ]

    def render_row(values: Sequence[str]) -> str:
        return " | ".join(val.ljust(widths[idx]) for idx, val in enumerate(values))

    separator = "-+-".join("-" * width for width in widths)
    lines = [render_row(headers), separator]
    lines.extend(render_row(row) for row in rows)
    return "\n".join(lines)


def format_contact_card(contact: Contact) -> str:
    """Return a readable multi-line summary of a single contact."""
    star = " [Favorite]" if contact.favorite else ""
    lines = [
        f"ID:       {contact.contact_id}{star}",
        f"Name:     {contact.name}",
        f"Phone:    {contact.phone}",
        f"Address:  {contact.address}",
        f"Email:    {contact.email or '-'}",
        f"Category: {contact.category.value}",
        f"Notes:    {contact.notes or '-'}",
    ]
    return "\n".join(lines)


class PhoneDirectoryCLI:
    """Interactive menu controller for the English Phone Directory."""

    def __init__(
        self,
        service: PhoneDirectoryService,
        *,
        input_fn: Callable[[str], str] = input,
        output_fn: Callable[[str], None] = print,
    ) -> None:
        """Bind the CLI to a service and customizable I/O callbacks."""
        self.service = service
        self._input = input_fn
        self._output = output_fn
        self._menu_actions: dict[str, tuple[str, Callable[[], bool]]] = {
            "1": ("Add a new contact", self._action_add),
            "2": ("List all contacts", self._action_list),
            "3": ("Search contacts", self._action_search),
            "4": ("Update a contact", self._action_update),
            "5": ("Delete a contact (by name or ID)", self._action_delete_by_name),
            "6": ("Delete a contact (by phone number)", self._action_delete_by_phone),
            "7": ("Toggle favorite status", self._action_toggle_favorite),
            "8": ("Import or export CSV", self._action_csv_menu),
            "9": ("View directory statistics", self._action_stats),
            "0": ("Exit", self._action_exit),
        }

    def _prompt(self, label: str) -> str:
        return self._input(label).strip()

    def _confirm(self, question: str) -> bool:
        while True:
            answer = self._prompt(f"{question} (y/n): ").lower()
            if answer in {"y", "yes"}:
                return True
            if answer in {"n", "no"}:
                return False
            self._output("Invalid choice. Please enter 'y' or 'n'.")

    def _print_header(self) -> None:
        self._output("\n=== English Phone Directory ===")
        for key, (label, _) in self._menu_actions.items():
            self._output(f"  {key}. {label}")

    def run(self) -> int:
        """Start the interactive menu loop and return process exit code."""
        self._output("Welcome to the English Phone Directory!")
        while True:
            self._print_header()
            try:
                choice = self._prompt("Select an option (0-9): ")
            except EOFError:
                self._output("\nInput stream closed. Exiting.")
                return 0

            action_entry = self._menu_actions.get(choice)
            if action_entry is None:
                self._output("Invalid selection. Please enter a number from 0 to 9.")
                continue

            _, handler = action_entry
            try:
                should_continue = handler()
            except EOFError:
                self._output("\nInput cancelled. Returning to main menu.")
                return 0
            if not should_continue:
                return 0

    def _action_add(self) -> bool:
        self._output("\n--- Add New Contact (type 'q' at Name to cancel) ---")
        name = self._prompt("Full name: ")
        if name.lower() == "q":
            self._output("Cancelled.")
            return True
        phone = self._prompt("Phone number (e.g., +14155550142): ")
        address = self._prompt("Address: ")
        email = self._prompt("Email (optional): ")
        category = self._prompt(f"Category [{CATEGORIES_HINT}] (default: personal): ")
        notes = self._prompt("Notes (optional): ")
        favorite = self._confirm("Mark as favorite?")

        try:
            contact = self.service.add_contact(
                name=name,
                phone=phone,
                address=address,
                email=email,
                category=category or "personal",
                notes=notes,
                favorite=favorite,
            )
            self._output(f"\nContact '{contact.name}' added (ID: {contact.contact_id}).")
        except (ValidationError, DirectoryError, StorageError) as exc:
            self._output(f"Error: {exc}")
        return True

    def _action_list(self) -> bool:
        contacts = self.service.list_contacts()
        self._output(f"\n--- Phone Directory ({len(contacts)} total) ---")
        self._output(format_contacts_table(contacts))
        return True

    def _action_search(self) -> bool:
        query = self._prompt("\nSearch by name, phone, address, email, or category: ")
        results = self.service.search_contacts(query)
        self._output(f"\nFound {len(results)} matching contact(s):")
        self._output(format_contacts_table(results))
        return True

    def _action_update(self) -> bool:
        identifier = self._prompt("\nEnter contact ID, exact name, or phone (or 'q' to cancel): ")
        if identifier.lower() == "q":
            return True
        try:
            current = self.service.resolve_contact(identifier)
        except DirectoryError as exc:
            self._output(f"Error: {exc}")
            return True

        self._output("\nCurrent details (leave blank to keep existing value):")
        self._output(format_contact_card(current))

        new_name = self._prompt(f"New name [{current.name}]: ")
        new_phone = self._prompt(f"New phone [{current.phone}]: ")
        new_address = self._prompt(f"New address [{current.address}]: ")
        new_email = self._prompt(f"New email [{current.email or '-'}]: ")
        new_category = self._prompt(
            f"New category [{current.category.value}] ({CATEGORIES_HINT}): "
        )
        new_notes = self._prompt(f"New notes [{current.notes or '-'}]: ")

        try:
            updated = self.service.update_contact(
                current.contact_id,
                name=new_name or None,
                phone=new_phone or None,
                address=new_address or None,
                email=new_email if new_email else None,
                category=new_category or None,
                notes=new_notes if new_notes else None,
            )
            self._output(f"\nUpdated contact '{updated.name}' successfully.")
        except (ValidationError, DirectoryError, StorageError) as exc:
            self._output(f"Error: {exc}")
        return True

    def _delete_with_confirmation(self, contact: Contact) -> None:
        self._output("\nContact to delete:")
        self._output(format_contact_card(contact))
        if self._confirm("Are you sure you want to delete this contact?"):
            removed = self.service.delete_contact(contact.contact_id)
            self._output(f"Deleted '{removed.name}' ({removed.phone}).")
        else:
            self._output("Deletion cancelled.")

    def _action_delete_by_name(self) -> bool:
        target = self._prompt("\nEnter contact name or ID to delete (or 'q' to cancel): ")
        if target.lower() == "q":
            return True
        contact = self.service.find_by_id(target) or self.service.find_by_name(target)
        if contact is None:
            self._output(f"Error: No contact found with name or ID '{target}'.")
            return True
        self._delete_with_confirmation(contact)
        return True

    def _action_delete_by_phone(self) -> bool:
        phone = self._prompt("\nEnter phone number to delete (or 'q' to cancel): ")
        if phone.lower() == "q":
            return True
        contact = self.service.find_by_phone(phone)
        if contact is None:
            self._output(f"Error: No contact found with phone number '{phone}'.")
            return True
        self._delete_with_confirmation(contact)
        return True

    def _action_toggle_favorite(self) -> bool:
        identifier = self._prompt("\nEnter contact ID, name, or phone: ")
        try:
            contact = self.service.resolve_contact(identifier)
            updated = self.service.set_favorite(contact.contact_id, not contact.favorite)
            state = "marked as favorite" if updated.favorite else "removed from favorites"
            self._output(f"Contact '{updated.name}' {state}.")
        except DirectoryError as exc:
            self._output(f"Error: {exc}")
        return True

    def _action_csv_menu(self) -> bool:
        mode = self._prompt("\nChoose action - (i)mport or (e)xport CSV (or 'q' to cancel): ").lower()
        if mode == "q":
            return True
        if mode in {"e", "export"}:
            dest = self._prompt("Destination CSV path (default: contacts_export.csv): ")
            count = export_contacts_to_csv(self.service, dest or "contacts_export.csv")
            self._output(f"Exported {count} contact(s) to '{dest or 'contacts_export.csv'}'.")
        elif mode in {"i", "import"}:
            src = self._prompt("Source CSV path (e.g., examples/sample_contacts.csv): ")
            try:
                report = import_contacts_from_csv(self.service, src)
                self._output(
                    f"Import finished: {report.imported} imported, {report.skipped} skipped."
                )
                for err in report.errors:
                    self._output(f"  - {err}")
            except (OSError, ValueError, StorageError) as exc:
                self._output(f"Error: {exc}")
        else:
            self._output("Invalid CSV option. Please enter 'i' or 'e'.")
        return True

    def _action_stats(self) -> bool:
        stats = self.service.get_stats()
        self._output("\n--- Directory Statistics ---")
        self._output(f"Total contacts: {stats['total']}")
        self._output(f"Favorites:      {stats['favorites']}")
        self._output("By category:")
        for category, count in stats["by_category"].items():
            self._output(f"  - {category.capitalize():10s}: {count}")
        return True

    def _action_exit(self) -> bool:
        if self._confirm("\nAre you sure you want to exit?"):
            self._output("Goodbye!")
            return False
        self._output("Returning to main menu...")
        return True


def build_parser() -> argparse.ArgumentParser:
    """Create the top-level CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="phonedirectory",
        description="Interactive and command-line English Phone Directory.",
    )
    parser.add_argument(
        "--data",
        default=str(DEFAULT_STORAGE_PATH),
        help="Path to the JSON contacts file (default: data/contacts.json).",
    )

    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("interactive", help="Launch the interactive menu.")

    add_parser = subparsers.add_parser("add", help="Add a new contact.")
    add_parser.add_argument("--name", required=True, help="Contact full name.")
    add_parser.add_argument("--phone", required=True, help="Contact phone number.")
    add_parser.add_argument("--address", required=True, help="Contact street or city address.")
    add_parser.add_argument("--email", default="", help="Optional email address.")
    add_parser.add_argument(
        "--category",
        default="personal",
        choices=[c.value for c in ContactCategory],
        help="Contact category.",
    )
    add_parser.add_argument("--notes", default="", help="Optional notes.")
    add_parser.add_argument("--favorite", action="store_true", help="Mark contact as favorite.")

    list_parser = subparsers.add_parser("list", help="List stored contacts.")
    list_parser.add_argument(
        "--category",
        choices=[c.value for c in ContactCategory],
        help="Filter by category.",
    )
    list_parser.add_argument("--favorites", action="store_true", help="Show favorites only.")
    list_parser.add_argument(
        "--sort",
        default="name",
        choices=["name", "created", "updated", "category"],
        help="Sort order.",
    )

    search_parser = subparsers.add_parser("search", help="Search contacts by keyword.")
    search_parser.add_argument("query", help="Search term (name, phone, address, email, notes).")

    update_parser = subparsers.add_parser("update", help="Update an existing contact.")
    update_parser.add_argument("identifier", help="Contact ID, exact name, or phone number.")
    update_parser.add_argument("--name", help="Updated full name.")
    update_parser.add_argument("--phone", help="Updated phone number.")
    update_parser.add_argument("--address", help="Updated address.")
    update_parser.add_argument("--email", help="Updated email.")
    update_parser.add_argument(
        "--category",
        choices=[c.value for c in ContactCategory],
        help="Updated category.",
    )
    update_parser.add_argument("--notes", help="Updated notes.")
    fav_group = update_parser.add_mutually_exclusive_group()
    fav_group.add_argument("--favorite", action="store_true", help="Mark as favorite.")
    fav_group.add_argument("--unfavorite", action="store_true", help="Unmark as favorite.")

    delete_parser = subparsers.add_parser("delete", help="Delete contact by ID, name, or phone.")
    delete_parser.add_argument("identifier", help="Contact ID, exact name, or phone number.")

    delete_phone_parser = subparsers.add_parser(
        "delete-phone", help="Delete a contact by phone number."
    )
    delete_phone_parser.add_argument("phone", help="Phone number to remove.")

    subparsers.add_parser("stats", help="Display directory summary statistics.")

    export_parser = subparsers.add_parser("export-csv", help="Export contacts to a CSV file.")
    export_parser.add_argument("destination", help="Output CSV file path.")

    import_parser = subparsers.add_parser("import-csv", help="Import contacts from a CSV file.")
    import_parser.add_argument("source", help="Input CSV file path.")

    return parser


def _dispatch_subcommand(
    args: argparse.Namespace,
    service: PhoneDirectoryService,
    output_fn: Callable[[str], None],
) -> int:
    if args.command == "add":
        contact = service.add_contact(
            name=args.name,
            phone=args.phone,
            address=args.address,
            email=args.email,
            category=args.category,
            notes=args.notes,
            favorite=args.favorite,
        )
        output_fn(f"Added contact '{contact.name}' (ID: {contact.contact_id}).")
        return 0

    if args.command == "list":
        contacts = service.list_contacts(
            sort_by=args.sort,
            category=args.category,
            favorites_only=args.favorites,
        )
        output_fn(format_contacts_table(contacts))
        return 0

    if args.command == "search":
        results = service.search_contacts(args.query)
        output_fn(format_contacts_table(results))
        return 0

    if args.command == "update":
        favorite: bool | None = None
        if args.favorite:
            favorite = True
        elif args.unfavorite:
            favorite = False
        updated = service.update_contact(
            args.identifier,
            name=args.name,
            phone=args.phone,
            address=args.address,
            email=args.email,
            category=args.category,
            notes=args.notes,
            favorite=favorite,
        )
        output_fn(f"Updated contact '{updated.name}' (ID: {updated.contact_id}).")
        return 0

    if args.command == "delete":
        removed = service.delete_contact(args.identifier)
        output_fn(f"Deleted contact '{removed.name}' ({removed.phone}).")
        return 0

    if args.command == "delete-phone":
        removed = service.delete_by_phone(args.phone)
        output_fn(f"Deleted contact '{removed.name}' ({removed.phone}).")
        return 0

    if args.command == "stats":
        stats = service.get_stats()
        output_fn(f"Total: {stats['total']} | Favorites: {stats['favorites']}")
        for category, count in stats["by_category"].items():
            output_fn(f"  {category}: {count}")
        return 0

    if args.command == "export-csv":
        count = export_contacts_to_csv(service, Path(args.destination))
        output_fn(f"Exported {count} contact(s) to '{args.destination}'.")
        return 0

    if args.command == "import-csv":
        report = import_contacts_from_csv(service, Path(args.source))
        output_fn(f"Imported {report.imported} contact(s); skipped {report.skipped}.")
        for err in report.errors:
            output_fn(f"  {err}")
        return 0

    return 1


def main(
    argv: Sequence[str] | None = None,
    *,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
    error_fn: Callable[[str], None] = lambda msg: print(msg, file=sys.stderr),
) -> int:
    """Parse arguments and execute either interactive mode or a subcommand."""
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)

    try:
        service = PhoneDirectoryService.from_path(args.data)
        if args.command in (None, "interactive"):
            return PhoneDirectoryCLI(
                service, input_fn=input_fn, output_fn=output_fn
            ).run()
        return _dispatch_subcommand(args, service, output_fn)
    except (ValidationError, DirectoryError, StorageError, OSError, ValueError) as exc:
        error_fn(f"Error: {exc}")
        return 1
