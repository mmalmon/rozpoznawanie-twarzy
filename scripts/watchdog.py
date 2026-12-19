"""Watchdog zasobów OpenCode dla projektu „Rozpoznawanie twarzy”.

Uruchamiany co 15 minut (automat „Watchdog komend i automacji”).
Sprawdza:

1. Uruchomione komendy shell w katalogu projektu (`/api/shell`).
2. Automaty, które wielokrotnie kończą się błędem
   (`/api/experimental/automation`).

Zasady bezpieczeństwa:

- Domyślnie działa w trybie **dry-run**; `--yes` wykonuje akcje.
- Zabija tylko komendy, które:
  - działają dłużej niż `--max-age-minutes`,
  - przez `--sample-seconds` nie zużyły CPU i nie powiększyły wyjścia,
  - nie pasują do listy dozwolonych długotrwałych zadań (trening, testy,
    serwery, instalacje).
- Automat pauzuje dopiero po 3 kolejnych nieudanych uruchomieniach.
- Wszystko trafia do `logs/watchdog.log`.

Użycie:

    python scripts/watchdog.py            # podgląd
    python scripts/watchdog.py --yes      # faktyczne akcje
    python scripts/watchdog.py --yes --max-age-minutes 20 --sample-seconds 5
"""

from __future__ import annotations

import argparse
import ctypes
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
LOGS = ROOT / "logs"
STATE_PATH = LOGS / "watchdog_state.json"
LOG_PATH = LOGS / "watchdog.log"

WATCHDOG_NAME = "Watchdog komend i automacji"

# Komendy, których nie ruszamy: to legitne, długotrwałe zadania.
DOZWOLONE = (
    "watchdog.py",
    "gui/main.py",
    "uruchom panel",
    "03_trenowanie_modelu.py",
    "04_rozpoznawanie_na_zywo.py",
    "07_ewaluacja.py",
    "08_eksperymenty.py",
    "09_test_trudny.py",
    "11_wyjasnij.py",
    "14_uczony_antyspoofing.py",
    "15_fuzja_zycia.py",
    "17_odpornosc.py",
    "18_karta_modelu.py",
    "pytest",
    "jupyter",
    "papermill",
    "nbmake",
    "http.server",
    "flask run",
    "uvicorn",
    "streamlit",
    "npm run",
    "bun run",
    "git clone",
    "git fetch",
    "pip install",
    "pip uninstall",
    "conda install",
    "winget install",
    "opencode-cli",
)


# W trybie --json stdout jest zarezerwowany na końcowy JSON, więc logi
# trafiają wtedy do pliku i na stderr, a nie na stdout.
_LOG_NA_STDERR = False


def _log(tekst: str) -> None:
    LOGS.mkdir(parents=True, exist_ok=True)
    linia = f"{datetime.now().isoformat(timespec='seconds')} {tekst}"
    if _LOG_NA_STDERR:
        print(linia, file=sys.stderr)
    else:
        print(linia)
    try:
        with LOG_PATH.open("a", encoding="utf-8") as plik:
            plik.write(linia + "\n")
    except OSError:
        pass


def _znajdz_cli() -> Path | None:
    """Znajduje opencode-cli.exe (desktop) albo opencode w PATH."""
    kandydaci: list[Path] = []
    appdata = os.environ.get("APPDATA")
    if appdata:
        kandydaci.extend(
            Path(appdata).glob("ai.opencode.desktop/cli/*/opencode-cli.exe")
        )
    for nazwa in ("opencode-cli", "opencode"):
        sciezka = shutil.which(nazwa)
        if sciezka:
            kandydaci.append(Path(sciezka))
    if not kandydaci:
        return None
    # Najnowszy plik wygrywa; sortowanie po mtime jest odporne na nazwy wersji.
    return max(kandydaci, key=lambda p: p.stat().st_mtime)


def _api(cli: Path, metoda: str, sciezka: str) -> dict | None:
    try:
        wynik = subprocess.run(
            [str(cli), "api", metoda, sciezka],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as blad:
        _log(f"[uwaga] API {metoda} {sciezka}: {blad}")
        return None
    if wynik.returncode != 0:
        _log(
            f"[uwaga] API {metoda} {sciezka} -> kod {wynik.returncode}: "
            f"{(wynik.stderr or wynik.stdout).strip()[:300]}"
        )
        return None
    tekst = (wynik.stdout or "").strip()
    if not tekst:
        return {}
    try:
        return json.loads(tekst)
    except json.JSONDecodeError:
        _log(f"[uwaga] API {metoda} {sciezka}: nie-JSON {tekst[:200]!r}")
        return None


def _lokacja(katalog: Path) -> str:
    return "location%5Bdirectory%5D=" + quote(str(katalog), safe="")


def _shell_lista(cli: Path, katalog: Path) -> list[dict]:
    dane = _api(cli, "get", f"/api/shell?{_lokacja(katalog)}")
    if not dane:
        return []
    return [x for x in dane.get("data", []) if isinstance(x, dict)]


def _automation_lista(cli: Path, katalog: Path) -> list[dict]:
    katalog_q = quote(str(katalog), safe="")
    dane = _api(cli, "get", f"/api/experimental/automation?directory={katalog_q}")
    if not dane:
        return []
    return [x for x in dane.get("data", []) if isinstance(x, dict)]


def _shell_usun(cli: Path, shell_id: str, katalog: Path) -> bool:
    wynik = _api(cli, "delete", f"/api/shell/{shell_id}?{_lokacja(katalog)}")
    return wynik is not None


def _automation_pauza(cli: Path, automation_id: str) -> bool:
    wynik = _api(cli, "post", f"/api/experimental/automation/{automation_id}/pause")
    return wynik is not None


def _cpu_czas(pid: int) -> float | None:
    """Czas CPU procesu w sekundach (Windows) albo None."""
    if os.name != "nt":
        return None
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    kernel32 = ctypes.windll.kernel32
    uchwyt = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not uchwyt:
        return None

    class FILETIME(ctypes.Structure):
        _fields_ = [
            ("dwLowDateTime", ctypes.c_uint32),
            ("dwHighDateTime", ctypes.c_uint32),
        ]

    stworzenie = FILETIME()
    wyjscie = FILETIME()
    jadro = FILETIME()
    uzytkownik = FILETIME()
    try:
        ok = kernel32.GetProcessTimes(
            uchwyt,
            ctypes.byref(stworzenie),
            ctypes.byref(wyjscie),
            ctypes.byref(jadro),
            ctypes.byref(uzytkownik),
        )
        if not ok:
            return None

        def na_sekundy(ft: FILETIME) -> float:
            return ((ft.dwHighDateTime << 32) | ft.dwLowDateTime) / 10_000_000

        return na_sekundy(jadro) + na_sekundy(uzytkownik)
    finally:
        kernel32.CloseHandle(uchwyt)


def _rozmiar_pliku(sciezka: str | None) -> int | None:
    if not sciezka:
        return None
    try:
        return Path(sciezka).stat().st_size
    except OSError:
        return None


def _dozwolona(komenda: str) -> bool:
    tekst = (komenda or "").lower()
    return any(wzorzec in tekst for wzorzec in DOZWOLONE)


def _wiek_s(started_ms: int | float | None) -> float:
    if not started_ms:
        return 0.0
    return max(0.0, time.time() - float(started_ms) / 1000.0)


def _idle(pid: int, plik: str | None, sample_s: float) -> tuple[bool, str]:
    cpu1 = _cpu_czas(pid)
    rozmiar1 = _rozmiar_pliku(plik)
    time.sleep(sample_s)
    cpu2 = _cpu_czas(pid)
    rozmiar2 = _rozmiar_pliku(plik)

    if cpu1 is None and cpu2 is None:
        return True, "proces nie istnieje"
    if cpu2 is not None and cpu1 is not None and cpu2 > cpu1:
        return False, f"CPU rośnie ({cpu2 - cpu1:.2f}s)"
    if rozmiar1 is not None and rozmiar2 is not None and rozmiar2 > rozmiar1:
        return False, f"wyjście rośnie (+{rozmiar2 - rozmiar1} B)"
    return True, "brak zużycia CPU i brak nowego wyjścia"


def _wczytaj_stan() -> dict:
    try:
        return json.loads(STATE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"automation_failures": {}}


def _zapisz_stan(stan: dict) -> None:
    LOGS.mkdir(parents=True, exist_ok=True)
    tmp = STATE_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(stan, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(STATE_PATH)


def _sprawdz_automaty(
    cli: Path, katalog: Path, wykonaj: bool, stan: dict
) -> tuple[int, int]:
    automaty = _automation_lista(cli, katalog)
    if not automaty:
        return 0, 0
    awarie = stan.setdefault("automation_failures", {})
    zatrzymane = 0
    for automat in automaty:
        if automat.get("name") == WATCHDOG_NAME:
            continue
        if automat.get("status") != "active":
            continue
        ident = str(automat.get("id", ""))
        if not ident:
            continue
        wpis = awarie.setdefault(ident, {"count": 0, "lastRunAt": None})
        ostatni = automat.get("lastRunAt")
        wynik = automat.get("lastOutcome")
        if ostatni and ostatni != wpis.get("lastRunAt"):
            wpis["lastRunAt"] = ostatni
            if wynik == "failed":
                wpis["count"] = int(wpis.get("count", 0)) + 1
            else:
                wpis["count"] = 0
        if int(wpis.get("count", 0)) >= 3:
            nazwa = automat.get("name", ident)
            if wykonaj:
                if _automation_pauza(cli, ident):
                    _log(f"[stop] automat „{nazwa}” ({ident}) wstrzymany po 3 błędach")
                    wpis["count"] = 0
                    zatrzymane += 1
                else:
                    _log(f"[uwaga] nie udało się wstrzymać automatu „{nazwa}”")
            else:
                _log(f"[dry-run] automat „{nazwa}” ({ident}) do wstrzymania (3 błędy)")
    return len(automaty), zatrzymane


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--directory", default=str(ROOT), help="Katalog projektu")
    parser.add_argument("--max-age-minutes", type=float, default=30.0)
    parser.add_argument("--sample-seconds", type=float, default=5.0)
    parser.add_argument("--yes", action="store_true", help="Wykonaj akcje")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Tylko pokaż kandydatów (domyślne zachowanie)",
    )
    parser.add_argument("--json", action="store_true", help="Wypisz JSON")
    argumenty = parser.parse_args(argv)

    global _LOG_NA_STDERR
    _LOG_NA_STDERR = bool(argumenty.json)

    if os.name != "nt":
        _log("watchdog: ten skrypt jest przeznaczony dla Windows; pomijam.")
        if argumenty.json:
            print(
                json.dumps(
                    {"blad": "watchdog jest przeznaczony dla Windows"},
                    ensure_ascii=False,
                    indent=2,
                )
            )
        return 0

    cli = _znajdz_cli()
    if cli is None:
        _log("[uwaga] nie znaleziono opencode-cli.exe; pomijam watchdog.")
        if argumenty.json:
            print(
                json.dumps(
                    {"blad": "nie znaleziono opencode-cli.exe"},
                    ensure_ascii=False,
                    indent=2,
                )
            )
        return 0

    katalog = Path(argumenty.directory).resolve()
    max_age_s = max(1.0, argumenty.max_age_minutes * 60.0)
    sample_s = max(1.0, argumenty.sample_seconds)
    wykonaj = bool(argumenty.yes) and not bool(argumenty.dry_run)

    _log(
        f"[start] katalog={katalog} max_age={argumenty.max_age_minutes} min "
        f"sample={sample_s}s tryb={'wykonaj' if wykonaj else 'dry-run'}"
    )

    shell_lista = _shell_lista(cli, katalog)
    kandydaci: list[dict] = []
    zabite = 0
    for shell in shell_lista:
        komenda = str(shell.get("command", ""))
        ident = str(shell.get("id", ""))
        pid = shell.get("pid")
        if not ident or not isinstance(pid, int):
            continue
        if _dozwolona(komenda):
            continue
        wiek = _wiek_s((shell.get("time") or {}).get("started"))
        if wiek < max_age_s:
            continue
        bezczynny, powod = _idle(pid, shell.get("file"), sample_s)
        if not bezczynny:
            continue
        kandydaci.append(
            {
                "id": ident,
                "pid": pid,
                "wiek_s": round(wiek, 1),
                "powod": powod,
                "komenda": komenda[:300],
                "sesja": (shell.get("metadata") or {}).get("sessionID"),
            }
        )
        if wykonaj:
            if _shell_usun(cli, ident, katalog):
                _log(
                    f"[stop] shell {ident} pid={pid} wiek={wiek:.0f}s "
                    f"powod={powod} komenda={komenda[:160]!r}"
                )
                zabite += 1
            else:
                _log(f"[uwaga] nie udało się usunąć shell {ident} (pid={pid})")
        else:
            _log(
                f"[dry-run] shell {ident} pid={pid} wiek={wiek:.0f}s "
                f"powod={powod} komenda={komenda[:160]!r}"
            )

    stan = _wczytaj_stan()
    liczba_automatow, zatrzymane_automaty = _sprawdz_automaty(
        cli, katalog, wykonaj, stan
    )
    _zapisz_stan(stan)

    podsumowanie = {
        "katalog": str(katalog),
        "tryb": "wykonaj" if wykonaj else "dry-run",
        "shells": len(shell_lista),
        "kandydaci": kandydaci,
        "zabite": zabite,
        "automaty": liczba_automatow,
        "zatrzymane_automaty": zatrzymane_automaty,
    }
    if argumenty.json:
        print(json.dumps(podsumowanie, ensure_ascii=False, indent=2))
    else:
        _log(
            f"[koniec] shells={len(shell_lista)} kandydaci={len(kandydaci)} "
            f"zabite={zabite} automaty={liczba_automatow} "
            f"zatrzymane_automaty={zatrzymane_automaty}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
