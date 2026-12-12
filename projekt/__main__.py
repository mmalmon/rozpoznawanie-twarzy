"""Uruchomienie pakietu: ``python -m projekt doctor|demo``."""

from __future__ import annotations

import sys

from projekt.cli import main

if __name__ == "__main__":
    sys.exit(main())
