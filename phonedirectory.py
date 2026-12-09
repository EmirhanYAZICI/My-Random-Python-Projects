"""Backward-compatible entry point for the English Phone Directory CLI."""

from __future__ import annotations

import sys

from phone_directory.cli import main

if __name__ == "__main__":
    sys.exit(main())
