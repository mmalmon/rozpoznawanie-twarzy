"""Wspólna konfiguracja testów.

DLA UCZNIÓW: pytest sam znajduje pliki ``test_*.py``, ale zanim zaimportuje
moduły projektu (``common``, ``gui``), musi wiedzieć, gdzie jest katalog
główny. Dopisujemy go do ``sys.path``, żeby testy działały również wtedy,
gdy uruchomisz je z innego katalogu.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]
if str(KORZEN) not in sys.path:
    sys.path.insert(0, str(KORZEN))

# Wykresy w testach nie mogą próbować otwierać okna. Ustawiamy backend Agg
# przez zmienną środowiskową, żeby nie wymagać importu matplotlib w testach,
# które go nie używają (np. w lekkim CI).
os.environ.setdefault("MPLBACKEND", "Agg")
