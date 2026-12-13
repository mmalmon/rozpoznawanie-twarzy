"""Testy dwujęzycznego interfejsu: spójność słowników PL/EN i szablonu."""

from __future__ import annotations

import json
import re
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]
I18N = KORZEN / "gui" / "static" / "i18n"
SZABLON = KORZEN / "gui" / "templates" / "index.html"
SKRYPT = KORZEN / "gui" / "static" / "js" / "i18n.js"


def _slownik(jezyk: str) -> dict[str, str]:
    return json.loads((I18N / f"{jezyk}.json").read_text(encoding="utf-8"))


def test_pl_i_en_maja_ten_sam_zestaw_kluczy():
    pl = _slownik("pl")
    en = _slownik("en")
    assert set(pl) == set(en)
    assert all(wartosc.strip() for wartosc in pl.values())
    assert all(wartosc.strip() for wartosc in en.values())


def test_widoki_z_nawigacji_maja_tytul_i_podtytul():
    html = SZABLON.read_text(encoding="utf-8")
    widoki = set(re.findall(r'data-view="([a-z-]+)"', html))
    assert len(widoki) >= 15

    for jezyk in ("pl", "en"):
        slownik = _slownik(jezyk)
        for widok in widoki:
            assert f"nav.{widok}" in slownik, f"brak nav.{widok} ({jezyk})"
            assert f"widok.{widok}.tytul" in slownik, f"brak tytułu {widok}"
            assert f"widok.{widok}.podtytul" in slownik, f"brak podtytułu {widok}"


def test_atrybuty_data_i18n_istnieja_w_slowniku():
    html = SZABLON.read_text(encoding="utf-8")
    klucze = set(re.findall(r'data-i18n="([^"]+)"', html))
    klucze |= set(re.findall(r'data-i18n-aria-label="([^"]+)"', html))
    assert klucze

    for jezyk in ("pl", "en"):
        slownik = _slownik(jezyk)
        brakujace = sorted(klucze - set(slownik))
        assert not brakujace, f"{jezyk}: brakuje {brakujace}"


def test_statusy_z_app_js_maja_tlumaczenia():
    app = (KORZEN / "gui" / "static" / "js" / "app.js").read_text(encoding="utf-8")
    blok = re.search(r"const OPIS_STANU = \{(.+?)\};", app, re.S)
    assert blok, "Nie znaleziono OPIS_STANU w app.js"
    stany = set(re.findall(r"([a-z_]+):", blok.group(1)))
    assert stany

    for jezyk in ("pl", "en"):
        slownik = _slownik(jezyk)
        for stan in stany:
            assert f"status.{stan}" in slownik


def test_szablon_laduje_i18n_przed_app_js():
    html = SZABLON.read_text(encoding="utf-8")
    assert "js/i18n.js" in html
    assert html.index("js/i18n.js") < html.index("js/app.js")


def test_skrypt_obsluguje_parametr_i_zapis_wyboru():
    kod = SKRYPT.read_text(encoding="utf-8")
    assert "?lang" in kod or "URLSearchParams" in kod
    assert "localStorage" in kod
    assert "zmiana-jezyka" in kod
    assert "data-i18n-aria-label" in kod


def test_przycisk_jezyka_ma_dostepna_nazwe():
    html = SZABLON.read_text(encoding="utf-8")
    assert 'id="btnJezyk"' in html
    assert 'data-i18n-aria-label="jezyk.zmien"' in html


def test_angielski_skrot_istnieje_i_linkuje_do_polskich_dokumentow():
    angielski = (KORZEN / "README.en.md").read_text(encoding="utf-8")
    assert "python -m projekt doctor" in angielski
    assert "docs/PILOTAZ.md" in angielski
    assert "docs/SANDBOX.md" in angielski
