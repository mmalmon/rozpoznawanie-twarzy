"""Eksport ocen do LMS (CSV i pakiet SCORM 1.2).

DLA NAUCZYCIELA: raport z ``python -m projekt nauczyciel`` można zamienić
na pliki, które da się wgrać do Moodle, Google Classroom albo innego
dziennika elektronicznego::

    python -m projekt nauczyciel --lms-csv oceny_lms.csv
    python -m projekt nauczyciel --lms-scorm raport_scorm.zip

CSV to **szeroka tabela ocen**: pierwsza kolumna to identyfikator ucznia,
kolejne to quizy, a w komórkach średni procent. Taki plik najłatwiej
zaimportować jako kolumny ocen.

Pakiet SCORM 1.2 to ZIP z manifestem i statyczną stroną HTML z raportem.
Strona ma mały shim SCORM 1.2: jeśli zostanie otwarta w LMS, oznacza
aktywność jako **ukończoną**. Nie wysyła ocen uczniów do dziennika, bo
nauczycielski raport nie jest oceną. Pełne LTI wymaga serwera, kluczy
i tożsamości uczniów, więc świadomie go nie udajemy: lepiej mieć uczciwy
CSV niż obiecywać integrację, której nie ma.

DLA UCZNIÓW: eksport zawiera tylko identyfikator podany w quizie. Jeśli
nikt go nie podał, dane trafiają do grupy „(bez identyfikatora)”.
"""

from __future__ import annotations

import csv
import html
import io
import zipfile
from pathlib import Path

BEZ_IDENTYFIKATORA = "(bez identyfikatora)"

_NIEBEZPIECZNE_POCZATKI = ("=", "+", "-", "@", "\t", "\r")


def bezpieczna_komorka(wartosc: object) -> object:
    """Chroni CSV przed wykonaniem tekstu jako formuły w arkuszu.

    Komórka zaczynająca się od ``=``, ``+``, ``-``, ``@``, tabulatora lub
    powrotu karetki może zostać wykonana przez Excel/LibreOffice (OWASP:
    CSV injection). Poprzedzamy ją apostrofem, który arkusz traktuje jako
    tekst. Liczby i puste wartości zostają bez zmian.
    """

    if not isinstance(wartosc, str):
        return wartosc
    if wartosc.startswith(_NIEBEZPIECZNE_POCZATKI):
        return "'" + wartosc
    return wartosc

_NAGLOWEK_MANIFESTU = """<?xml version="1.0" encoding="UTF-8"?>
<manifest identifier="rozpoznawanie-twarzy-raport" version="1.2"
          xmlns="http://www.imsproject.org/xsd/imscp_rootv1p1p2"
          xmlns:adlcp="http://www.adlnet.org/xsd/adlcp_rootv1p2"
          xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
          xsi:schemaLocation="http://www.imsproject.org/xsd/imscp_rootv1p1p2 imscp_rootv1p1p2.xsd">
  <metadata>
    <schema>ADL SCORM</schema>
    <schemaversion>1.2</schemaversion>
  </metadata>
  <organizations default="ORG-1">
    <organization identifier="ORG-1">
      <title>Raport nauczyciela - rozpoznawanie twarzy</title>
      <item identifier="ITEM-1" identifierref="RES-1">
        <title>Raport nauczyciela</title>
      </item>
    </organization>
  </organizations>
  <resources>
    <resource identifier="RES-1" type="webcontent" adlcp:scormtype="sco"
              href="index.html">
      <file href="index.html"/>
      <file href="README.txt"/>
    </resource>
  </resources>
</manifest>
"""


def _quizy(raport: dict) -> list[str]:
    """Stała kolejność quizów: alfabetyczna po identyfikatorze."""

    return sorted(raport.get("quizy", {}).keys())


def eksport_ocen_csv(raport: dict) -> str:
    """Szeroki CSV: ``identyfikator, quiz_1, quiz_2, ...`` (średni procent).

    Jeśli raport zawiera wyniki laboratoriów, dochodzi kolumna
    ``lab_zaliczone`` z liczbą laboratoriów zaliczonych przez ucznia.
    """

    quizy = _quizy(raport)
    laby = (raport.get("laby") or {}).get("uczniowie") or {}
    identyfikatory = sorted(set(raport.get("osoby_quizy", {})) | set(laby))
    bufor = io.StringIO()
    zapis = csv.writer(bufor)
    naglowek = ["identyfikator", *quizy]
    if laby:
        naglowek.append("lab_zaliczone")
    zapis.writerow([bezpieczna_komorka(komorka) for komorka in naglowek])
    for identyfikator in identyfikatory:
        wyniki = raport.get("osoby_quizy", {}).get(identyfikator, {})
        wiersz = [identyfikator or BEZ_IDENTYFIKATORA]
        for quiz_id in quizy:
            stat = wyniki.get(quiz_id)
            wiersz.append("" if not stat else f"{stat['sredni_procent']:.1f}")
        if laby:
            wiersz.append(
                sum(
                    1
                    for wpis in laby.get(identyfikator, {}).values()
                    if wpis.get("ok") is True
                )
            )
        zapis.writerow([bezpieczna_komorka(komorka) for komorka in wiersz])
    return bufor.getvalue()


def _tabela_html(raport: dict) -> str:
    quizy = _quizy(raport)
    naglowki = "".join(
        f"<th scope=\"col\">{html.escape(str(raport['quizy'][q].get('tytul', q)))}"
        f"<br><span class=\"muted\">({html.escape(q)})</span></th>"
        for q in quizy
    )
    wiersze: list[str] = []
    for identyfikator, wyniki in sorted(raport.get("osoby_quizy", {}).items()):
        komorki = []
        for quiz_id in quizy:
            stat = wyniki.get(quiz_id)
            wartosc = "—" if not stat else f"{stat['sredni_procent']:.1f}%"
            komorki.append(f"<td>{html.escape(wartosc)}</td>")
        wiersze.append(
            "<tr><th scope=\"row\">"
            + html.escape(identyfikator or BEZ_IDENTYFIKATORA)
            + "</th>"
            + "".join(komorki)
            + "</tr>"
        )
    if not wiersze:
        wiersze.append(
            f"<tr><td colspan=\"{max(1, len(quizy) + 1)}\">"
            "Brak zapisanych wyników.</td></tr>"
        )
    return (
        "<table><caption>Średni procent w quizach</caption>"
        "<thead><tr><th scope=\"col\">Identyfikator</th>"
        f"{naglowki}</tr></thead><tbody>{''.join(wiersze)}</tbody></table>"
    )


def _tabela_labow_html(raport: dict) -> str:
    """Tabela uczniów × laboratoria; pusta, gdy raport nie ma sekcji ``laby``.

    Kolumny to uczeń, kolejne laboratoria (``OK``/``X``/``—``) i liczba
    zaliczonych. Nazwy uczniów i laboratoriów są escapowane, bo pochodzą
    z plików JSONL, które uczeń może edytować.
    """

    laby = raport.get("laby") or {}
    uczniowie = laby.get("uczniowie") or {}
    if not uczniowie:
        return ""

    numery: set[int] = set()
    for wpisy in uczniowie.values():
        for numer in wpisy:
            try:
                numery.add(int(numer))
            except (TypeError, ValueError):
                continue
    posortowane = sorted(numery)

    naglowek = "".join(
        f"<th scope=\"col\">Lab {numer}</th>" for numer in posortowane
    )
    wiersze: list[str] = []
    for uczen, wpisy in uczniowie.items():
        komorki: list[str] = []
        zaliczone = 0
        for numer in posortowane:
            wpis = wpisy.get(str(numer))
            if not wpis:
                komorki.append("<td>—</td>")
            elif wpis.get("ok") is True:
                komorki.append("<td>OK</td>")
                zaliczone += 1
            else:
                komorki.append("<td>X</td>")
        wiersze.append(
            "<tr><th scope=\"row\">"
            + html.escape(str(uczen))
            + "</th>"
            + "".join(komorki)
            + f"<td>{zaliczone}</td></tr>"
        )

    podsumowanie_html = ""
    podsumowanie = laby.get("podsumowanie") or {}
    if podsumowanie:
        pozycje = []
        for klucz, stat in podsumowanie.items():
            nazwa = html.escape(str(stat.get("nazwa") or f"Lab {klucz}"))
            pozycje.append(
                f"<li>Lab {html.escape(str(klucz))} ({nazwa}): "
                f"{int(stat.get('liczba_osob', 0))} osób, "
                f"{int(stat.get('liczba_ok', 0))} OK</li>"
            )
        podsumowanie_html = (
            "<h3>Podsumowanie laboratoriów</h3><ul>" + "".join(pozycje) + "</ul>"
        )

    return (
        "<h2>Laboratoria</h2>"
        "<table><caption>Wyniki sprawdzeń laboratoriów (OK = zaliczone)</caption>"
        "<thead><tr><th scope=\"col\">Uczeń</th>"
        f"{naglowek}<th scope=\"col\">Zaliczone</th></tr></thead>"
        f"<tbody>{''.join(wiersze)}</tbody></table>"
        f"{podsumowanie_html}"
    )


def _sekcja_bledow_html(raport: dict) -> str:
    """Lista typowych błędów (najwyżej 5 na quiz); pusta, gdy ich brak."""

    bledy = raport.get("typowe_bledy") or {}
    if not bledy:
        return ""
    czesci = ["<h2>Typowe błędy</h2>"]
    quizy = raport.get("quizy") or {}
    for quiz_id, pozycje in bledy.items():
        tytul = (quizy.get(quiz_id) or {}).get("tytul", quiz_id)
        czesci.append(f"<h3>{html.escape(str(tytul))}</h3>")
        if not pozycje:
            czesci.append("<p>Brak danych o błędnych pytaniach.</p>")
            continue
        elementy = []
        for pozycja in list(pozycje)[:5]:
            tresc = pozycja.get("tresc", pozycja.get("id", ""))
            try:
                liczba = int(pozycja.get("liczba_bledow", 0))
            except (TypeError, ValueError):
                liczba = 0
            try:
                odsetek = float(pozycja.get("odsetek", 0.0))
            except (TypeError, ValueError):
                odsetek = 0.0
            elementy.append(
                f"<li>{html.escape(str(tresc))} "
                f"({liczba} błędnych odpowiedzi, {odsetek:.1f}%)</li>"
            )
        czesci.append("<ul>" + "".join(elementy) + "</ul>")
    return "".join(czesci)


#: Minimalny shim SCORM 1.2. Otwiera się w LMS i oznacza aktywność jako
#: ukończoną; poza LMS (zwykłe otwarcie HTML) nic nie robi i nie rzuca błędów.
_SHIM_SCORM = """
(function () {
  function znajdzAPI(start) {
    var okno = start;
    for (var i = 0; i < 500 && okno; i++) {
      try {
        if (okno.API) { return okno.API; }
      } catch (e) {
        return null;
      }
      try {
        if (!okno.parent || okno.parent === okno) { break; }
        okno = okno.parent;
      } catch (e) {
        break;
      }
    }
    return null;
  }
  var api = null;
  try { api = znajdzAPI(window.parent); } catch (e) { api = null; }
  if (!api) {
    try { api = znajdzAPI(window.opener); } catch (e) { api = null; }
  }
  if (!api) { return; }
  try {
    if (api.LMSInitialize("") === "true") {
      // Raport nauczyciela nie jest oceną, więc nie ustawiamy punktów.
      api.LMSSetValue("cmi.core.lesson_status", "completed");
      api.LMSCommit("");
      api.LMSFinish("");
    }
  } catch (e) {
    // Brak LMS albo zepsute API nie może psuć samego raportu.
  }
})();
"""


def html_raportu(raport: dict) -> str:
    """Statyczna strona HTML do pakietu SCORM."""

    runy = raport.get("runy") or []
    return f"""<!DOCTYPE html>
<html lang="pl">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Raport nauczyciela - rozpoznawanie twarzy</title>
  <style>
    body {{ font-family: system-ui, sans-serif; margin: 2rem; color: #212529; }}
    table {{ border-collapse: collapse; width: 100%; margin-top: 1rem; }}
    caption {{ text-align: left; font-weight: 600; margin-bottom: .5rem; }}
    th, td {{ border: 1px solid #adb5bd; padding: .45rem .6rem; text-align: left; }}
    th {{ background: #f1f3f5; }}
    td {{ text-align: right; }}
    .muted {{ font-weight: 400; color: #495057; }}
  </style>
</head>
<body>
  <h1>Raport nauczyciela</h1>
  <p>Wygenerowano: {html.escape(str(raport.get("wygenerowano", "")))}</p>
  <p>Wyników quizów: <strong>{int(raport.get("liczba_wynikow", 0))}</strong>,
     uczestników: <strong>{int(raport.get("liczba_osob", 0))}</strong>.</p>
  {_tabela_html(raport)}
  {_tabela_labow_html(raport)}
  {_sekcja_bledow_html(raport)}
  <p>Zapisanych eksperymentów: <strong>{len(runy)}</strong>.</p>
  <h2>Prywatność</h2>
  <p>Raport powstał lokalnie. Identyfikator w quizie jest opcjonalny.
     Nie publikuj raportu z imionami uczniów bez zgody.</p>
  <p><small>Pakiet informacyjny SCORM 1.2: oznacza aktywność jako ukończoną
     w LMS, ale nie wysyła ocen uczniów do dziennika.</small></p>
  <script>{_SHIM_SCORM}</script>
</body>
</html>
"""


def pakiet_scorm(raport: dict, sciezka: Path) -> Path:
    """Zapisuje ZIP zgodny z SCORM 1.2 (manifest + statyczny HTML)."""

    sciezka = Path(sciezka)
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(sciezka, "w", compression=zipfile.ZIP_DEFLATED) as pakiet:
        pakiet.writestr("imsmanifest.xml", _NAGLOWEK_MANIFESTU)
        pakiet.writestr("index.html", html_raportu(raport))
        pakiet.writestr(
            "README.txt",
            "Pakiet informacyjny SCORM 1.2 z raportem nauczyciela.\n"
            "Pokazuje wyniki quizów, ale nie raportuje oceny do dziennika.\n"
            "Wgraj ZIP w Moodle: Dodaj aktywność -> Pakiet SCORM.\n",
        )
    return sciezka


def eksport_lms(raport: dict, plik_csv: Path | None, plik_scorm: Path | None) -> list[str]:
    """Zapisuje wybrane formaty i zwraca listę komunikatów."""

    komunikaty: list[str] = []
    if plik_csv:
        cel = Path(plik_csv)
        cel.parent.mkdir(parents=True, exist_ok=True)
        cel.write_text(eksport_ocen_csv(raport), encoding="utf-8", newline="")
        komunikaty.append(f"[lms] Zapisano CSV ocen: {cel}")
    if plik_scorm:
        cel = pakiet_scorm(raport, Path(plik_scorm))
        komunikaty.append(f"[lms] Zapisano pakiet SCORM: {cel}")
    return komunikaty
