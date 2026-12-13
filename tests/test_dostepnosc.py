"""Testy statycznego audytu dostępności (D2)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]


def _modul_audytu():
    sciezka = KORZEN / "scripts" / "audyt_dostepnosci.py"
    spec = importlib.util.spec_from_file_location("audyt_dostepnosci", sciezka)
    modul = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules["audyt_dostepnosci"] = modul
    spec.loader.exec_module(modul)
    return modul


HTML_DOBRY = """<!DOCTYPE html>
<html lang="pl">
<head><title>Test</title></head>
<body>
  <a class="skip-link" href="#trescGlowna">Przejdź do treści</a>
  <main id="trescGlowna" tabindex="-1">
    <div role="status" aria-live="polite"></div>
    <label for="imie">Imię</label>
    <input id="imie" type="text">
    <img src="x.png" alt="Opis obrazu">
  </main>
</body>
</html>
"""

CSS_DOBRY = """
:focus-visible { outline: 3px solid #ffbf47; }
@media (prefers-reduced-motion: reduce) { * { transition: none; } }
@media (prefers-contrast: more) { body { color: #000; } }
"""


def test_prawdziwy_panel_przechodzi_audyt():
    modul = _modul_audytu()
    ustalenia = modul.audyt(KORZEN)
    bledy = [u for u in ustalenia if u.poziom == "blad"]
    assert bledy == [], [u.opis for u in bledy]


def test_dobry_html_nie_ma_bledow():
    modul = _modul_audytu()
    assert modul.audyt_html(HTML_DOBRY) == []


def test_brak_lang_i_alt_i_etykiety_jest_bledem():
    modul = _modul_audytu()
    zly = """
    <html><body>
      <img src="x.png">
      <input id="pole" type="text">
    </body></html>
    """
    opisy = [u.opis for u in modul.audyt_html(zly) if u.poziom == "blad"]
    assert any("lang" in opis for opis in opisy)
    assert any("alt" in opis for opis in opisy)
    assert any("etykiety" in opis for opis in opisy)
    assert any("main" in opis for opis in opisy)
    assert any("Przejdź do treści" in opis for opis in opisy)


def test_skip_link_do_nieistniejacego_celu_jest_bledem():
    modul = _modul_audytu()
    zly = HTML_DOBRY.replace('href="#trescGlowna"', 'href="#nieMa"')
    opisy = [u.opis for u in modul.audyt_html(zly) if u.poziom == "blad"]
    assert any("nieistniejący" in opis for opis in opisy)


def test_tabindex_dodatni_to_ostrzezenie():
    modul = _modul_audytu()
    html = HTML_DOBRY.replace('tabindex="-1"', 'tabindex="3"')
    ustalenia = modul.audyt_html(html)
    assert any(
        u.poziom == "ostrzeżenie" and "tabindex" in u.opis for u in ustalenia
    )


def test_css_bez_fokusu_i_preferencji_jest_bledem():
    modul = _modul_audytu()
    opisy = [u.opis for u in modul.audyt_css("body { color: red; }")]
    assert any("focus-visible" in opis for opis in opisy)
    assert any("reduced-motion" in opis for opis in opisy)
    assert any("prefers-contrast" in opis for opis in opisy)


def test_dobry_css_nie_ma_bledow():
    modul = _modul_audytu()
    assert modul.audyt_css(CSS_DOBRY) == []


def test_brak_plikow_panelu_to_blad(tmp_path):
    modul = _modul_audytu()
    ustalenia = modul.audyt(tmp_path)
    assert [u.poziom for u in ustalenia] == ["blad", "blad"]


def test_cli_zwraca_jeden_gdy_brak_plikow(tmp_path, capsys):
    modul = _modul_audytu()
    assert modul.uruchom_audyt(["--katalog", str(tmp_path)]) == 1
    assert "WYNIK:" in capsys.readouterr().out
