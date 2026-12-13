/* Dwujęzyczny interfejs panelu (PL/EN).
 *
 * DLA UCZNIÓW: to nie jest tłumaczenie całej aplikacji. Tłumaczymy
 * „kluczowe ścieżki”: nawigację, tytuły widoków, status i etykiety
 * statystyk. Komunikaty błędów i długie opisy pozostają po polsku,
 * bo są częścią materiału dydaktycznego.
 *
 * Język wybieramy parametrem ``?lang=en`` albo przyciskiem EN/PL.
 * Wybór zapisuje się w ``localStorage``; adres ma pierwszeństwo.
 */
(() => {
  'use strict';

  const KLUCZ_LS = 'panel-jezyk';
  const OBSLUGIWANE = ['pl', 'en'];
  const DOMYSLNY = 'pl';

  let teksty = {};
  let jezyk = wybierzJezyk();

  function wybierzJezyk() {
    try {
      const parametr = new URLSearchParams(window.location.search).get('lang');
      if (OBSLUGIWANE.includes(parametr)) {
        return parametr;
      }
      const zapisany = window.localStorage.getItem(KLUCZ_LS);
      if (OBSLUGIWANE.includes(zapisany)) {
        return zapisany;
      }
    } catch (blad) {
      // Prywatny tryb przeglądarki może blokować localStorage.
    }
    return DOMYSLNY;
  }

  /** Zwraca tłumaczenie albo zapasowy tekst (domyślnie polski z HTML). */
  function t(klucz, zapas = '') {
    const wartosc = teksty[klucz];
    return typeof wartosc === 'string' && wartosc ? wartosc : zapas;
  }

  /* Podmieniamy tylko ostatni węzeł tekstowy, żeby nie usunąć ikon SVG
   * ani elementów potomnych przycisku. */
  function ustawTekst(element, tekst) {
    if (!element || !tekst) {
      return;
    }
    const wezly = Array.from(element.childNodes);
    const tekstowy = wezly
      .reverse()
      .find((wezel) => wezel.nodeType === Node.TEXT_NODE && wezel.textContent.trim());
    if (tekstowy) {
      tekstowy.textContent = tekst;
    } else {
      element.appendChild(document.createTextNode(tekst));
    }
  }

  function zastosuj() {
    document.documentElement.lang = jezyk;

    document.querySelectorAll('[data-i18n]').forEach((element) => {
      ustawTekst(element, t(element.dataset.i18n));
    });

    document.querySelectorAll('[data-i18n-aria-label]').forEach((element) => {
      const tekst = t(element.dataset.i18nAriaLabel);
      if (tekst) {
        element.setAttribute('aria-label', tekst);
      }
    });

    // Etykiety nawigacji wynikają wprost z ``data-view``, więc nie trzeba
    // dublować ich w HTML.
    document.querySelectorAll('button[data-view]').forEach((element) => {
      ustawTekst(element, t(`nav.${element.dataset.view}`));
    });

    const tytul = t('tytul.strony');
    if (tytul) {
      document.title = tytul;
    }

    const przycisk = document.getElementById('btnJezyk');
    if (przycisk) {
      przycisk.textContent = jezyk === 'en' ? 'PL' : 'EN';
      przycisk.dataset.jezyk = jezyk;
    }
  }

  async function wczytaj(slowo) {
    const odpowiedz = await fetch(`/static/i18n/${slowo}.json`, {
      cache: 'no-store',
    });
    if (!odpowiedz.ok) {
      throw new Error(`Nie można wczytać tłumaczeń: ${slowo}`);
    }
    return odpowiedz.json();
  }

  async function ustaw(nowyJezyk, zapisz = true) {
    const docelowy = OBSLUGIWANE.includes(nowyJezyk) ? nowyJezyk : DOMYSLNY;
    teksty = await wczytaj(docelowy);
    jezyk = docelowy;
    if (zapisz) {
      try {
        window.localStorage.setItem(KLUCZ_LS, docelowy);
      } catch (blad) {
        // Brak localStorage nie blokuje przełączenia na czas sesji.
      }
    }
    zastosuj();
    document.dispatchEvent(
      new CustomEvent('zmiana-jezyka', { detail: { jezyk: docelowy } }),
    );
  }

  // Startujemy od razu; skrypt jest ładowany pod koniec <body>, więc
  // elementy interfejsu już istnieją.
  const gotowe = ustaw(jezyk).catch((blad) => {
    console.warn(blad);
  });

  window.PanelI18n = {
    t,
    ustaw,
    gotowe,
    jezyk: () => jezyk,
  };

  document.addEventListener('DOMContentLoaded', () => {
    const przycisk = document.getElementById('btnJezyk');
    if (!przycisk) {
      return;
    }
    przycisk.addEventListener('click', () => {
      ustaw(jezyk === 'en' ? 'pl' : 'en');
    });
  });
})();
