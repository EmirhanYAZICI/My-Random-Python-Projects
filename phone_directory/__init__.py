"""English Phone Directory package."""

from phone_directory.directory import (
    ContactNotFoundError,
    DirectoryError,
    DuplicateContactError,
    PhoneDirectoryService,
)
from phone_directory.models import Contact, ContactCategory
from phone_directory.storage import JsonContactStorage, StorageError
from phone_directory.validators import ValidationError

__all__ = [
    "Contact",
    "ContactCategory",
    "ContactNotFoundError",
    "DirectoryError",
    "DuplicateContactError",
    "JsonContactStorage",
    "PhoneDirectoryService",
    "StorageError",
    "ValidationError",
]
__version__ = "2.0.0"
