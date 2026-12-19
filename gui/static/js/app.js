/* Logika panelu: widoki, API, strumień MJPEG i odświeżanie statystyk. */
(() => {
  'use strict';

  /* Tłumaczenia są opcjonalne: gdy ``i18n.js`` nie wczyta słownika,
   * zwracamy polski tekst zapasowy z tego pliku. */
  function tlumacz(klucz, zapas) {
    if (window.PanelI18n) {
      return window.PanelI18n.t(klucz, zapas);
    }
    return zapas;
  }

  const el = {
    badgeStatus: document.getElementById('badgeStatus'),
    statRow: document.getElementById('statRow'),
    statStatus: document.getElementById('statStatus'),
    statFps: document.getElementById('statFps'),
    statTwarze: document.getElementById('statTwarze'),
    statKamera: document.getElementById('statKamera'),
    ogloszenia: document.getElementById('ogloszenia'),

    sekcjaKamery: document.getElementById('sekcjaKamery'),
    trybBadge: document.getElementById('trybBadge'),
    videoWrap: document.getElementById('videoWrap'),
    video: document.getElementById('video'),
    placeholder: document.getElementById('placeholder'),
    placeholderSpinner: document.getElementById('placeholderSpinner'),
    placeholderTitle: document.getElementById('placeholderTitle'),
    placeholderText: document.getElementById('placeholderText'),

    btnStart: document.getElementById('btnStart'),
    btnStop: document.getElementById('btnStop'),
    statusText: document.getElementById('statusText'),
    kameraSelect: document.getElementById('kameraSelect'),
    btnOdswiezKamery: document.getElementById('btnOdswiezKamery'),

    panelDetekcja: document.getElementById('panelDetekcja'),
    prog: document.getElementById('prog'),
    progWartosc: document.getElementById('progWartosc'),
    proporcja: document.getElementById('proporcja'),
    proporcjaWartosc: document.getElementById('proporcjaWartosc'),

    panelRozpoznawanie: document.getElementById('panelRozpoznawanie'),
    modelBadge: document.getElementById('modelBadge'),
    modelInfo: document.getElementById('modelInfo'),
    przelacznikEmocji: document.getElementById('przelacznikEmocji'),
    korektaProgu: document.getElementById('korektaProgu'),
    korektaProguWartosc: document.getElementById('korektaProguWartosc'),
    listaOsobModelu: document.getElementById('listaOsobModelu'),
    badgeWyniku: document.getElementById('badgeWyniku'),
    wynikiRozpoznawania: document.getElementById('wynikiRozpoznawania'),
    xaiBadge: document.getElementById('xaiBadge'),
    xaiTwarz: document.getElementById('xaiTwarz'),
    btnWyjasnij: document.getElementById('btnWyjasnij'),
    xaiWynik: document.getElementById('xaiWynik'),

    panelDodawanie: document.getElementById('panelDodawanie'),
    osobaNazwa: document.getElementById('osobaNazwa'),
    celZdjec: document.getElementById('celZdjec'),
    testTrudnyZbieranie: document.getElementById('testTrudnyZbieranie'),
    licznikZdjec: document.getElementById('licznikZdjec'),
    pasekZbierania: document.getElementById('pasekZbierania'),
    wskazowkaZbierania: document.getElementById('wskazowkaZbierania'),

    panelAntyspoofing: document.getElementById('panelAntyspoofing'),
    badgeZycia: document.getElementById('badgeZycia'),
    wynikZycia: document.getElementById('wynikZycia'),
    pasekZycia: document.getElementById('pasekZycia'),
    decyzjaZycia: document.getElementById('decyzjaZycia'),
    powodyZycia: document.getElementById('powodyZycia'),
    cechyZycia: document.getElementById('cechyZycia'),
    progZycia: document.getElementById('progZycia'),
    progZyciaWartosc: document.getElementById('progZyciaWartosc'),
    razemProbekZycia: document.getElementById('razemProbekZycia'),
    probkiZywe: document.getElementById('probkiZywe'),
    probkiAtak: document.getElementById('probkiAtak'),
    grupaProbek: document.getElementById('grupaProbek'),
    grupyProbek: document.getElementById('grupyProbek'),
    alertGrupProbek: document.getElementById('alertGrupProbek'),
    btnZapiszZywa: document.getElementById('btnZapiszZywa'),
    btnZapiszAtak: document.getElementById('btnZapiszAtak'),
    badgeMetodyZycia: document.getElementById('badgeMetodyZycia'),
    metodaHeurystyka: document.getElementById('metodaHeurystyka'),
    metodaUczony: document.getElementById('metodaUczony'),
    metodaFuzja: document.getElementById('metodaFuzja'),
    opisMetodyZycia: document.getElementById('opisMetodyZycia'),
    statusModeluUczonego: document.getElementById('statusModeluUczonego'),
    alertMetodyZycia: document.getElementById('alertMetodyZycia'),
    badgeTreninguUczonego: document.getElementById('badgeTreninguUczonego'),
    etapTreninguUczonego: document.getElementById('etapTreninguUczonego'),
    procentTreninguUczonego: document.getElementById('procentTreninguUczonego'),
    pasekTreninguUczonego: document.getElementById('pasekTreninguUczonego'),
    btnTreningUczonyStart: document.getElementById('btnTreningUczonyStart'),
    btnTreningUczonyDemo: document.getElementById('btnTreningUczonyDemo'),
    btnTreningUczonyStop: document.getElementById('btnTreningUczonyStop'),
    alertTreninguUczonego: document.getElementById('alertTreninguUczonego'),
    logTreninguUczonego: document.getElementById('logTreninguUczonego'),
    badgeFuzji: document.getElementById('badgeFuzji'),
    statusFuzji: document.getElementById('statusFuzji'),
    etapFuzji: document.getElementById('etapFuzji'),
    procentFuzji: document.getElementById('procentFuzji'),
    pasekFuzji: document.getElementById('pasekFuzji'),
    btnFuzjaStart: document.getElementById('btnFuzjaStart'),
    btnFuzjaDemo: document.getElementById('btnFuzjaDemo'),
    btnFuzjaStop: document.getElementById('btnFuzjaStop'),
    alertFuzji: document.getElementById('alertFuzji'),
    logFuzji: document.getElementById('logFuzji'),
    presetAntyspoofingu: document.getElementById('presetAntyspoofingu'),
    iteracjeAntyspoofingu: document.getElementById('iteracjeAntyspoofingu'),
    alfaAntyspoofingu: document.getElementById('alfaAntyspoofingu'),
    tempoAntyspoofingu: document.getElementById('tempoAntyspoofingu'),
    augmentacjaAntyspoofingu: document.getElementById('augmentacjaAntyspoofingu'),
    seedAntyspoofingu: document.getElementById('seedAntyspoofingu'),
    bootstrapAntyspoofingu: document.getElementById('bootstrapAntyspoofingu'),
    opisPresetuAntyspoofingu: document.getElementById('opisPresetuAntyspoofingu'),

    panelTestZycia: document.getElementById('panelTestZycia'),
    badgeTestZycia: document.getElementById('badgeTestZycia'),
    instrukcjaTestZycia: document.getElementById('instrukcjaTestZycia'),
    pasekTestZycia: document.getElementById('pasekTestZycia'),
    etapTestZycia: document.getElementById('etapTestZycia'),
    cechyTestZycia: document.getElementById('cechyTestZycia'),
    decyzjaTestZycia: document.getElementById('decyzjaTestZycia'),
    alertTestZycia: document.getElementById('alertTestZycia'),
    btnResetTestZycia: document.getElementById('btnResetTestZycia'),
    progTestZycia: document.getElementById('progTestZycia'),
    progTestZyciaWartosc: document.getElementById('progTestZyciaWartosc'),

    panelKontrola: document.getElementById('panelKontrola'),
    badgeKontroli: document.getElementById('badgeKontroli'),
    decyzjaKontroli: document.getElementById('decyzjaKontroli'),
    szczegolyKontroli: document.getElementById('szczegolyKontroli'),
    listaDecyzjiKontroli: document.getElementById('listaDecyzjiKontroli'),
    badgePolitykiKontroli: document.getElementById('badgePolitykiKontroli'),
    metodaKontroliHeurystyka: document.getElementById('metodaKontroliHeurystyka'),
    metodaKontroliUczony: document.getElementById('metodaKontroliUczony'),
    metodaKontroliFuzja: document.getElementById('metodaKontroliFuzja'),
    wymagajZyciaKontroli: document.getElementById('wymagajZyciaKontroli'),
    progKontroli: document.getElementById('progKontroli'),
    progKontroliWartosc: document.getElementById('progKontroliWartosc'),
    minPodobienstwoKontroli: document.getElementById('minPodobienstwoKontroli'),
    minPodobienstwoKontroliWartosc: document.getElementById('minPodobienstwoKontroliWartosc'),
    btnZapiszPolitykeKontroli: document.getElementById('btnZapiszPolitykeKontroli'),
    statusPolitykiKontroli: document.getElementById('statusPolitykiKontroli'),
    alertKontroli: document.getElementById('alertKontroli'),
    badgeAudytuKontroli: document.getElementById('badgeAudytuKontroli'),
    audytKontroliInfo: document.getElementById('audytKontroliInfo'),
    audytKontroliStatystyki: document.getElementById('audytKontroliStatystyki'),
    tabelaAudytuKontroli: document.getElementById('tabelaAudytuKontroli'),
    btnOdswiezAudytKontroli: document.getElementById('btnOdswiezAudytKontroli'),
    poleWyczyscAudytKontroli: document.getElementById('poleWyczyscAudytKontroli'),
    btnWyczyscAudytKontroli: document.getElementById('btnWyczyscAudytKontroli'),

    viewStart: document.getElementById('viewStart'),
    viewLaboratoria: document.getElementById('viewLaboratoria'),
    ekspertToggle: document.querySelector('[data-ekspert-toggle]'),
    navEkspercka: document.getElementById('navEkspercka'),

    viewLekcja: document.getElementById('viewLekcja'),
    lekcjaPostep: document.getElementById('lekcjaPostep'),
    lekcjaOstrzezenie: document.getElementById('lekcjaOstrzezenie'),
    lekcjaPasek: document.getElementById('lekcjaPasek'),
    lekcjaPasekWypelnienie: document.getElementById('lekcjaPasekWypelnienie'),
    lekcjaStepper: document.getElementById('lekcjaStepper'),

    viewAntyspoofing: document.getElementById('viewAntyspoofing'),
    badgeOcenyZycia: document.getElementById('badgeOcenyZycia'),
    btnOcenZycie: document.getElementById('btnOcenZycie'),
    statusOcenyZycia: document.getElementById('statusOcenyZycia'),
    dataRaportuZycia: document.getElementById('dataRaportuZycia'),
    alertZycia: document.getElementById('alertZycia'),
    ostrzezeniaZycia: document.getElementById('ostrzezeniaZycia'),
    podsumowanieZycia: document.getElementById('podsumowanieZycia'),
    tabelaMetrykZycia: document.getElementById('tabelaMetrykZycia'),
    tabelaProgowZycia: document.getElementById('tabelaProgowZycia'),
    wykresyZycia: document.getElementById('wykresyZycia'),
    bledyZycia: document.getElementById('bledyZycia'),
    badgeBledowZycia: document.getElementById('badgeBledowZycia'),

    viewTrening: document.getElementById('viewTrening'),
    badgeTreningu: document.getElementById('badgeTreningu'),
    etapTreningu: document.getElementById('etapTreningu'),
    procentTreningu: document.getElementById('procentTreningu'),
    pasekTreningu: document.getElementById('pasekTreningu'),
    btnTreningStart: document.getElementById('btnTreningStart'),
    btnTreningStop: document.getElementById('btnTreningStop'),
    czasTreningu: document.getElementById('czasTreningu'),
    alertTreningu: document.getElementById('alertTreningu'),
    alertTreninguBlad: document.getElementById('alertTreninguBlad'),
    logTreningu: document.getElementById('logTreningu'),
    modelWTreningu: document.getElementById('modelWTreningu'),
    presetTreningu: document.getElementById('presetTreningu'),
    badgePresetuTreningu: document.getElementById('badgePresetuTreningu'),
    urzadzenieTreningu: document.getElementById('urzadzenieTreningu'),
    batchTreningu: document.getElementById('batchTreningu'),
    marginesTreningu: document.getElementById('marginesTreningu'),
    wariantyTreningu: document.getElementById('wariantyTreningu'),
    maksWzorcowTreningu: document.getElementById('maksWzorcowTreningu'),
    workersTreningu: document.getElementById('workersTreningu'),
    opisPresetuTreningu: document.getElementById('opisPresetuTreningu'),

    viewSandbox: document.getElementById('viewSandbox'),
    sandboxOsoby: document.getElementById('sandboxOsoby'),
    sandboxZdjec: document.getElementById('sandboxZdjec'),
    sandboxSeed: document.getElementById('sandboxSeed'),
    sandboxRozmiar: document.getElementById('sandboxRozmiar'),
    btnSandboxGeneruj: document.getElementById('btnSandboxGeneruj'),
    btnSandboxLab: document.getElementById('btnSandboxLab'),
    sandboxStatus: document.getElementById('sandboxStatus'),
    sandboxAlert: document.getElementById('sandboxAlert'),
    sandboxPodsumowanie: document.getElementById('sandboxPodsumowanie'),
    sandboxTabela: document.getElementById('sandboxTabela'),
    sandboxMacierz: document.getElementById('sandboxMacierz'),
    btnSandboxEmbeddingi: document.getElementById('btnSandboxEmbeddingi'),
    sandboxEmbeddingiStatus: document.getElementById('sandboxEmbeddingiStatus'),
    sandboxEmbeddingiTabela: document.getElementById('sandboxEmbeddingiTabela'),
    sandboxEmbeddingiObraz: document.getElementById('sandboxEmbeddingiObraz'),
    sandboxEmbeddingiOpis: document.getElementById('sandboxEmbeddingiOpis'),

    viewProg: document.getElementById('viewProg'),
    progSymulacji: document.getElementById('progSymulacji'),
    progSymulacjiWartosc: document.getElementById('progSymulacjiWartosc'),
    separacjaSymulacji: document.getElementById('separacjaSymulacji'),
    separacjaSymulacjiWartosc: document.getElementById('separacjaSymulacjiWartosc'),
    symFar: document.getElementById('symFar'),
    symFrr: document.getElementById('symFrr'),
    symAccuracy: document.getElementById('symAccuracy'),
    symEer: document.getElementById('symEer'),
    symTabela: document.getElementById('symTabela'),
    symOpis: document.getElementById('symOpis'),
    symCanvas: document.getElementById('symCanvas'),

    viewQuiz: document.getElementById('viewQuiz'),
    quizSelect: document.getElementById('quizSelect'),
    btnQuizStart: document.getElementById('btnQuizStart'),
    quizStatus: document.getElementById('quizStatus'),
    quizPostep: document.getElementById('quizPostep'),
    quizPytanie: document.getElementById('quizPytanie'),
    quizOdpowiedzi: document.getElementById('quizOdpowiedzi'),
    quizFeedback: document.getElementById('quizFeedback'),
    btnQuizNastepne: document.getElementById('btnQuizNastepne'),
    quizWynik: document.getElementById('quizWynik'),
    quizIdentyfikatorPole: document.getElementById('quizIdentyfikatorPole'),
    quizIdentyfikator: document.getElementById('quizIdentyfikator'),
    btnQuizZapisz: document.getElementById('btnQuizZapisz'),
    quizZapisStatus: document.getElementById('quizZapisStatus'),
    quizEksport: document.getElementById('quizEksport'),

    viewEwaluacja: document.getElementById('viewEwaluacja'),
    badgeEwaluacji: document.getElementById('badgeEwaluacji'),
    etapEwaluacji: document.getElementById('etapEwaluacji'),
    procentEwaluacji: document.getElementById('procentEwaluacji'),
    pasekEwaluacji: document.getElementById('pasekEwaluacji'),
    btnEwaluacjaStart: document.getElementById('btnEwaluacjaStart'),
    btnEwaluacjaStop: document.getElementById('btnEwaluacjaStop'),
    czasEwaluacji: document.getElementById('czasEwaluacji'),
    alertEwaluacji: document.getElementById('alertEwaluacji'),
    alertEwaluacjiBlad: document.getElementById('alertEwaluacjiBlad'),
    logEwaluacji: document.getElementById('logEwaluacji'),
    podsumowanieEwaluacji: document.getElementById('podsumowanieEwaluacji'),
    dataRaportu: document.getElementById('dataRaportu'),
    tabelaMetryk: document.getElementById('tabelaMetryk'),
    tabelaPorownania: document.getElementById('tabelaPorownania'),
    wykresyEwaluacji: document.getElementById('wykresyEwaluacji'),
    galeriaPomylek: document.getElementById('galeriaPomylek'),
    badgePomylek: document.getElementById('badgePomylek'),
    ostrzezeniaEwaluacji: document.getElementById('ostrzezeniaEwaluacji'),

    viewEksperymenty: document.getElementById('viewEksperymenty'),
    badgeEksperymentow: document.getElementById('badgeEksperymentow'),
    etapEksperymentow: document.getElementById('etapEksperymentow'),
    procentEksperymentow: document.getElementById('procentEksperymentow'),
    pasekEksperymentow: document.getElementById('pasekEksperymentow'),
    btnEksperymentyStart: document.getElementById('btnEksperymentyStart'),
    btnEksperymentyStop: document.getElementById('btnEksperymentyStop'),
    czasEksperymentow: document.getElementById('czasEksperymentow'),
    alertEksperymentow: document.getElementById('alertEksperymentow'),
    alertEksperymentowBlad: document.getElementById('alertEksperymentowBlad'),
    logEksperymentow: document.getElementById('logEksperymentow'),
    podsumowanieEksperymentow: document.getElementById('podsumowanieEksperymentow'),
    dataRaportuEksp: document.getElementById('dataRaportuEksp'),
    wnioskiEksperymentow: document.getElementById('wnioskiEksperymentow'),
    tabelaEksperymentow: document.getElementById('tabelaEksperymentow'),
    wykresyEksperymentow: document.getElementById('wykresyEksperymentow'),
    ostrzezeniaEksperymentow: document.getElementById('ostrzezeniaEksperymentow'),

    viewDziennik: document.getElementById('viewDziennik'),
    badgeDziennika: document.getElementById('badgeDziennika'),
    dziennikFolder: document.getElementById('dziennikFolder'),
    dziennikStatus: document.getElementById('dziennikStatus'),
    btnOdswiezDziennik: document.getElementById('btnOdswiezDziennik'),
    btnPorownajDziennik: document.getElementById('btnPorownajDziennik'),
    dziennikZaznaczone: document.getElementById('dziennikZaznaczone'),
    tabelaDziennika: document.getElementById('tabelaDziennika'),
    dziennikSzczegoly: document.getElementById('dziennikSzczegoly'),
    dziennikSzczegolyId: document.getElementById('dziennikSzczegolyId'),
    dziennikSzczegolyTresc: document.getElementById('dziennikSzczegolyTresc'),
    dziennikArtefakty: document.getElementById('dziennikArtefakty'),
    btnZamknijSzczegolyDziennika: document.getElementById('btnZamknijSzczegolyDziennika'),
    dziennikPorownanie: document.getElementById('dziennikPorownanie'),
    tabelaPorownaniaDziennika: document.getElementById('tabelaPorownaniaDziennika'),
    dziennikPorownanieOpis: document.getElementById('dziennikPorownanieOpis'),

    viewPorownanieModeli: document.getElementById('viewPorownanieModeli'),
    badgePorownaniaModeli: document.getElementById('badgePorownaniaModeli'),
    progPorownania: document.getElementById('progPorownania'),
    progPorownaniaWartosc: document.getElementById('progPorownaniaWartosc'),
    btnPorownajModele: document.getElementById('btnPorownajModele'),
    statusPorownaniaModeli: document.getElementById('statusPorownaniaModeli'),
    tabelaPorownaniaModeli: document.getElementById('tabelaPorownaniaModeli'),
    macierzePorownaniaModeli: document.getElementById('macierzePorownaniaModeli'),

    viewTestTrudny: document.getElementById('viewTestTrudny'),
    badgeTestTrudny: document.getElementById('badgeTestTrudny'),
    etapTestTrudny: document.getElementById('etapTestTrudny'),
    procentTestTrudny: document.getElementById('procentTestTrudny'),
    pasekTestTrudny: document.getElementById('pasekTestTrudny'),
    btnTestTrudnyStart: document.getElementById('btnTestTrudnyStart'),
    btnTestTrudnyStop: document.getElementById('btnTestTrudnyStop'),
    czasTestTrudny: document.getElementById('czasTestTrudny'),
    alertTestTrudny: document.getElementById('alertTestTrudny'),
    alertTestTrudnyBlad: document.getElementById('alertTestTrudnyBlad'),
    logTestTrudny: document.getElementById('logTestTrudny'),
    podsumowanieTestTrudny: document.getElementById('podsumowanieTestTrudny'),
    dataRaportuTestTrudny: document.getElementById('dataRaportuTestTrudny'),
    tabelaPorownaniaTrudny: document.getElementById('tabelaPorownaniaTrudny'),
    tabelaMetrykTrudny: document.getElementById('tabelaMetrykTrudny'),
    wykresyTestTrudny: document.getElementById('wykresyTestTrudny'),
    ostrzezeniaTestTrudny: document.getElementById('ostrzezeniaTestTrudny'),

    viewOdpornosc: document.getElementById('viewOdpornosc'),
    badgeOdpornosci: document.getElementById('badgeOdpornosci'),
    etapOdpornosci: document.getElementById('etapOdpornosci'),
    procentOdpornosci: document.getElementById('procentOdpornosci'),
    pasekOdpornosci: document.getElementById('pasekOdpornosci'),
    btnOdpornoscStart: document.getElementById('btnOdpornoscStart'),
    btnOdpornoscStop: document.getElementById('btnOdpornoscStop'),
    czasOdpornosci: document.getElementById('czasOdpornosci'),
    alertOdpornosc: document.getElementById('alertOdpornosc'),
    alertOdpornoscBlad: document.getElementById('alertOdpornoscBlad'),
    logOdpornosci: document.getElementById('logOdpornosci'),
    podsumowanieOdpornosci: document.getElementById('podsumowanieOdpornosci'),
    dataRaportuOdpornosc: document.getElementById('dataRaportuOdpornosc'),
    tabelaOdpornosci: document.getElementById('tabelaOdpornosci'),
    tabelaZyciaOdpornosci: document.getElementById('tabelaZyciaOdpornosci'),
    wnioskiOdpornosci: document.getElementById('wnioskiOdpornosci'),
    wykresyOdpornosci: document.getElementById('wykresyOdpornosci'),
    ostrzezeniaOdpornosc: document.getElementById('ostrzezeniaOdpornosc'),

    viewKartaModelu: document.getElementById('viewKartaModelu'),
    badgeKartyModelu: document.getElementById('badgeKartyModelu'),
    etapKartyModelu: document.getElementById('etapKartyModelu'),
    procentKartyModelu: document.getElementById('procentKartyModelu'),
    pasekKartyModelu: document.getElementById('pasekKartyModelu'),
    btnKartaModeluStart: document.getElementById('btnKartaModeluStart'),
    btnKartaModeluStop: document.getElementById('btnKartaModeluStop'),
    czasKartyModelu: document.getElementById('czasKartyModelu'),
    alertKartaModelu: document.getElementById('alertKartaModelu'),
    alertKartaModeluBlad: document.getElementById('alertKartaModeluBlad'),
    logKartyModelu: document.getElementById('logKartyModelu'),
    poziomKarty: document.getElementById('poziomKarty'),
    podsumowanieKartyModelu: document.getElementById('podsumowanieKartyModelu'),
    dataKartyModelu: document.getElementById('dataKartyModelu'),
    tabelaMetrykKarty: document.getElementById('tabelaMetrykKarty'),
    tabelaChecklistyKarty: document.getElementById('tabelaChecklistyKarty'),
    tabelaRyzykKarty: document.getElementById('tabelaRyzykKarty'),
    wnioskiKartyModelu: document.getElementById('wnioskiKartyModelu'),
    tabelaZrodelKarty: document.getElementById('tabelaZrodelKarty'),
    btnPobierzKarte: document.getElementById('btnPobierzKarte'),
    pokazMarkdownKarty: document.getElementById('pokazMarkdownKarty'),
    markdownKarty: document.getElementById('markdownKarty'),
    wykresyKartyModelu: document.getElementById('wykresyKartyModelu'),
    ostrzezeniaKartyModelu: document.getElementById('ostrzezeniaKartyModelu'),

    viewBaza: document.getElementById('viewBaza'),
    badgeBazy: document.getElementById('badgeBazy'),
    btnOdswiezBaze: document.getElementById('btnOdswiezBaze'),
    listaOsob: document.getElementById('listaOsob'),
    infoModeluBazy: document.getElementById('infoModeluBazy'),

    viewFrekwencja: document.getElementById('viewFrekwencja'),
    badgeFrekwencji: document.getElementById('badgeFrekwencji'),
    infoRejestru: document.getElementById('infoRejestru'),
    dataFrekwencji: document.getElementById('dataFrekwencji'),
    btnOdswiezFrekwencje: document.getElementById('btnOdswiezFrekwencje'),
    btnEksportFrekwencji: document.getElementById('btnEksportFrekwencji'),
    przelacznikRejestru: document.getElementById('przelacznikRejestru'),
    ostrzezenieRejestru: document.getElementById('ostrzezenieRejestru'),
    statObecni: document.getElementById('statObecni'),
    statNieobecni: document.getElementById('statNieobecni'),
    statRozpoznan: document.getElementById('statRozpoznan'),
    statWpisow: document.getElementById('statWpisow'),
    tabelaObecnych: document.getElementById('tabelaObecnych'),
    listaNieobecnych: document.getElementById('listaNieobecnych'),
    osobaDopisz: document.getElementById('osobaDopisz'),
    btnDopiszObecnosc: document.getElementById('btnDopiszObecnosc'),
    tabelaOstatnich: document.getElementById('tabelaOstatnich'),
    poleUsunDzien: document.getElementById('poleUsunDzien'),
    btnUsunDzien: document.getElementById('btnUsunDzien'),
    poleWyczysc: document.getElementById('poleWyczysc'),
    btnWyczyscRejestr: document.getElementById('btnWyczyscRejestr'),
    retencjaInfo: document.getElementById('retencjaInfo'),

    badgeWynikowNauki: document.getElementById('badgeWynikowNauki'),
    infoWynikowNauki: document.getElementById('infoWynikowNauki'),
    btnOdswiezWyniki: document.getElementById('btnOdswiezWyniki'),
    btnPobierzWynikiMd: document.getElementById('btnPobierzWynikiMd'),
    btnPobierzWynikiCsv: document.getElementById('btnPobierzWynikiCsv'),
    bladWynikowNauki: document.getElementById('bladWynikowNauki'),
    tabelaWynikowUczniow: document.getElementById('tabelaWynikowUczniow'),
    podsumowanieQuizow: document.getElementById('podsumowanieQuizow'),
    podsumowanieLabow: document.getElementById('podsumowanieLabow'),
    listaTypowychBledow: document.getElementById('listaTypowychBledow'),

    viewInfo: document.getElementById('viewInfo'),

    modalKamery: document.getElementById('modalKamery'),
    listaKamer: document.getElementById('listaKamer'),
    btnOdswiezKameryModal: document.getElementById('btnOdswiezKameryModal'),

    modalUsun: document.getElementById('modalUsun'),
    usunOsobaNazwa: document.getElementById('usunOsobaNazwa'),
    usunPrzetrenuj: document.getElementById('usunPrzetrenuj'),
    btnPotwierdzUsun: document.getElementById('btnPotwierdzUsun'),

    toastBlad: document.getElementById('toastBlad'),
    toastBladTresc: document.getElementById('toastBladTresc'),
    toastInfo: document.getElementById('toastInfo'),
    toastInfoTresc: document.getElementById('toastInfoTresc'),

    btnSidebar: document.getElementById('btnSidebar'),
    sidebarBackdrop: document.getElementById('sidebarBackdrop'),
    tytulWidoku: document.getElementById('tytulWidoku'),
    podtytulWidoku: document.getElementById('podtytulWidoku'),
  };

  const WIDOKI = {
    start: {
      tytul: 'Zacznij tutaj',
      podtytul: 'Wybierz, od czego chcesz zacząć — kamera nie jest wymagana',
      kamera: false,
    },
    laboratoria: {
      tytul: 'Laboratoria 1–6',
      podtytul: 'Krótkie ćwiczenia bez kamery i bez danych osobowych',
      kamera: false,
    },
    lekcja: {
      tytul: 'Tryb lekcji',
      podtytul: 'Cztery kroki: dane, laboratorium, quiz i wyniki',
      kamera: false,
    },
    detekcja: {
      tytul: 'Detekcja na żywo',
      podtytul: 'Ramki wokół twarzy i statystyki z kamery',
      tryb: 'detekcja',
      kamera: true,
      panel: el.panelDetekcja,
    },
    rozpoznawanie: {
      tytul: 'Rozpoznawanie osób',
      podtytul: 'Sprawdź, kto jest przed kamerą',
      tryb: 'rozpoznawanie',
      kamera: true,
      panel: el.panelRozpoznawanie,
    },
    dodawanie: {
      tytul: 'Dodaj twarz do bazy',
      podtytul: 'Zbierz zdjęcia nowej osoby z kamery',
      tryb: 'zbieranie',
      kamera: true,
      panel: el.panelDodawanie,
    },
    'zywa-twarz': {
      tytul: 'Żywa twarz (antyspoofing)',
      podtytul: 'Czy kamera widzi prawdziwą twarz, czy zdjęcie lub ekran?',
      tryb: 'antyspoofing',
      kamera: true,
      panel: el.panelAntyspoofing,
    },
    'test-zycia': {
      tytul: 'Aktywny test życia',
      podtytul: 'Mrugnięcie i obrót głowy — czy przed kamerą jest człowiek?',
      tryb: 'test_zycia',
      kamera: true,
      panel: el.panelTestZycia,
    },
    'kontrola-dostepu': {
      tytul: 'Kontrola dostępu',
      podtytul: 'Rozpoznanie + żywa twarz = jedna decyzja i audyt',
      tryb: 'kontrola',
      kamera: true,
      panel: el.panelKontrola,
    },
    sandbox: {
      tytul: 'Sandbox — syntetyczne twarze',
      podtytul: 'Dane bez kamery i bez osób rzeczywistych',
      kamera: false,
    },
    prog: {
      tytul: 'Próg decyzyjny (FAR/FRR)',
      podtytul: 'Jak próg zmienia fałszywe dopuszczenia i odrzucenia',
      kamera: false,
    },
    quiz: {
      tytul: 'Quiz',
      podtytul: 'Sprawdź zrozumienie pojęć i od razu zobacz wyjaśnienie',
      kamera: false,
    },
    trening: {
      tytul: 'Trening modelu',
      podtytul: 'Podział danych, embeddingi i kalibracja progów',
      kamera: false,
    },
    ewaluacja: {
      tytul: 'Ewaluacja modelu',
      podtytul: 'Accuracy, FAR/FRR, macierz pomyłek i porównanie metod',
      kamera: false,
    },
    eksperymenty: {
      tytul: 'Eksperymenty',
      podtytul: 'Wpływ liczby zdjęć, jasności, k w k-NN i progu decyzyjnego',
      kamera: false,
    },
    dziennik: {
      tytul: 'Dziennik eksperymentów',
      podtytul: 'Zapisane runy: konfiguracja, metryki, artefakty i porównanie',
      kamera: false,
    },
    'porownanie-modeli': {
      tytul: 'Porównanie modeli',
      podtytul: 'Trzy metody, macierze pomyłek i FAR/FRR przy wspólnym progu',
      kamera: false,
    },
    'test-trudny': {
      tytul: 'Test trudny',
      podtytul: 'Ten sam model na zdjęciach z innych warunków — czy wynik się utrzyma?',
      kamera: false,
    },
    odpornosc: {
      tytul: 'Test odporności',
      podtytul: 'Ciemno, jasno, rozmycie, szum, JPEG — jak szybko spada jakość?',
      kamera: false,
    },
    'karta-modelu': {
      tytul: 'Karta modelu i audyt AI',
      podtytul: 'Przeznaczenie, dane, metryki, ryzyka i checklista odpowiedzialnego AI',
      kamera: false,
    },
    baza: {
      tytul: 'Baza twarzy',
      podtytul: 'Podgląd i usuwanie zapisanych osób',
      kamera: false,
    },
    frekwencja: {
      tytul: 'Frekwencja',
      podtytul: 'Rejestr rozpoznań, obecność dnia i eksport CSV',
      kamera: false,
    },
    info: {
      tytul: 'O projekcie',
      podtytul: 'Jak korzystać z panelu i o czym pamiętać',
      kamera: false,
    },
  };

  const NAZWY_TRYBOW = {
    detekcja: 'Detekcja',
    rozpoznawanie: 'Rozpoznawanie',
    zbieranie: 'Zbieranie zdjęć',
    antyspoofing: 'Antyspoofing',
    test_zycia: 'Aktywny test życia',
    kontrola: 'Kontrola dostępu',
  };

  const OPIS_STANU = {
    zatrzymany: 'Zatrzymano',
    uruchamianie: 'Uruchamianie…',
    dziala: 'Działa',
    blad: 'Błąd',
  };

  const KLASA_STANU = {
    zatrzymany: 'text-bg-secondary',
    uruchamianie: 'text-bg-warning',
    dziala: 'text-bg-success',
    blad: 'text-bg-danger',
  };

  const OPIS_TRENINGU = {
    bezczynny: ['Bezczynny', 'text-bg-secondary'],
    dziala: ['Trwa trening', 'text-bg-warning'],
    gotowe: ['Gotowe', 'text-bg-success'],
    blad: ['Błąd', 'text-bg-danger'],
    przerwany: ['Przerwano', 'text-bg-secondary'],
  };

  const OPIS_EWALUACJI = {
    bezczynny: ['Bezczynna', 'text-bg-secondary'],
    dziala: ['Trwa ewaluacja', 'text-bg-warning'],
    gotowe: ['Gotowa', 'text-bg-success'],
    blad: ['Błąd', 'text-bg-danger'],
    przerwany: ['Przerwano', 'text-bg-secondary'],
  };

  const OPIS_EKSPERYMENTOW = {
    bezczynny: ['Bezczynne', 'text-bg-secondary'],
    dziala: ['Trwają eksperymenty', 'text-bg-warning'],
    gotowe: ['Gotowe', 'text-bg-success'],
    blad: ['Błąd', 'text-bg-danger'],
    przerwany: ['Przerwano', 'text-bg-secondary'],
  };

  const OPIS_TESTU_TRUDNEGO = {
    bezczynny: ['Bezczynny', 'text-bg-secondary'],
    dziala: ['Trwa test trudny', 'text-bg-warning'],
    gotowe: ['Gotowe', 'text-bg-success'],
    blad: ['Błąd', 'text-bg-danger'],
    przerwany: ['Przerwano', 'text-bg-secondary'],
  };

  const OPIS_ODPORNOSCI = {
    bezczynny: ['Bezczynny', 'text-bg-secondary'],
    dziala: ['Trwa test odporności', 'text-bg-warning'],
    gotowe: ['Gotowy', 'text-bg-success'],
    blad: ['Błąd', 'text-bg-danger'],
    przerwany: ['Przerwano', 'text-bg-secondary'],
  };

  const OPIS_KARTY = {
    bezczynny: ['Bezczynny', 'text-bg-secondary'],
    dziala: ['Trwa audyt', 'text-bg-warning'],
    gotowe: ['Gotowa', 'text-bg-success'],
    blad: ['Błąd', 'text-bg-danger'],
    przerwany: ['Przerwano', 'text-bg-secondary'],
  };

  const OPIS_STATUSU_CHECKLISTY = {
    spelnione: ['Spełnione', 'text-bg-success'],
    uwaga: ['Uwaga', 'text-bg-warning'],
    brak: ['Brak', 'text-bg-danger'],
    nie_dotyczy: ['Nie dotyczy', 'text-bg-secondary'],
  };

  const OPIS_POZIOMU_RYZYKA = {
    wysokie: 'text-bg-danger',
    średnie: 'text-bg-warning',
    niskie: 'text-bg-success',
  };

  const OPIS_WYKRESOW_EKSPERYMENTOW = {
    wplyw_liczby_zdjec: 'Wpływ liczby zdjęć treningowych',
    wplyw_jasnosci: 'Wpływ augmentacji jasności',
    wplyw_k: 'Wpływ liczby sąsiadów k w k-NN',
    prog_decyzyjny: 'Kompromis FAR / FRR przy różnych progach',
  };

  const OPIS_WYKRESOW_ODPORNOSCI = {
    metryki: 'Accuracy, FAR i FRR dla każdego zniekształcenia',
    spadek_accuracy: 'Spadek accuracy względem oryginału',
    zycie: 'Odporność testu życia (TPR / TNR)',
  };

  const OPIS_WYKRESOW = {
    macierz_pomylek: 'Macierz pomyłek',
    rozklad_podobienstw: 'Rozkład podobieństw: swoi vs obcy',
    krzywa_progu: 'Kompromis FAR / FRR',
    porownanie_metod: 'Porównanie metod',
    pca_embeddingi: 'Embeddingi w 2D (PCA)',
    przedzialy_ufnosci: 'Przedziały ufności (95%)',
  };

  const OPIS_WYKRESOW_TESTU_TRUDNEGO = {
    podsumowanie: 'Wynik testu trudnego z 95% przedziałem ufności',
    porownanie: 'Łatwy test vs trudny test',
    rozklad_podobienstw: 'Rozkład podobieństw: swoi vs obcy',
    macierz_pomylek: 'Macierz pomyłek',
  };

  const OPIS_WYKRESOW_ZYCIE = {
    rozklad_wynikow: 'Rozkład wyniku życia: żywe twarze vs ataki',
    podejrzenia: 'Które sygnały uruchamiają się dla żywych twarzy i ataków?',
  };

  const toastBlad = bootstrap.Toast.getOrCreateInstance(el.toastBlad, { delay: 9000 });
  const toastInfo = bootstrap.Toast.getOrCreateInstance(el.toastInfo, { delay: 6000 });
  const modalUsun = bootstrap.Modal.getOrCreateInstance(el.modalUsun);

  const stan = {
    widok: 'start',
    kameryZaladowane: false,
    status: null,
    model: null,
    maKamery: false,
    zajete: false,
    osobaDoUsuniecia: null,
    poprzednieZbieranie: 0,
    ostatniBlad: '',
    odswiezanie: false,
    raportEwaluacji: null,
    czasRaportu: null,
    raportEksperymentow: null,
    czasRaportuEksp: null,
    raportTestuTrudnego: null,
    czasRaportuTestTrudny: null,
    raportOdpornosci: null,
    czasRaportuOdpornosci: null,
    raportKartyModelu: null,
    czasRaportuKartyModelu: null,
    markdownKartyModelu: null,
    markdownKartyZaladowany: false,
    ostatnieWyniki: '',
    rejestr: null,
    raportNauki: null,
    xaiLiczy: false,
    xaiSygnatura: '',
    raportZycia: null,
    czasRaportuZycia: null,
    ocenaZycia: false,
    probkiZycia: null,
    ostatniWynikZycia: '',
    ostatniTestZycia: '',
    metodaZycia: 'heurystyka',
    statusModeluUczonego: null,
    statusFuzji: null,
    treningUczony: null,
    odswiezanieTreninguUczonego: false,
    ostatniStanTreninguUczonego: '',
    treningFuzji: null,
    odswiezanieTreninguFuzji: false,
    ostatniStanTreninguFuzji: '',
    presetyTreningu: null,
    presetyAntyspoofingu: null,
    quiz: {
      id: null,
      tytul: '',
      pytania: [],
      indeks: 0,
      poprawne: 0,
      odpowiedziano: false,
    },
    kontrolaPolityka: null,
    kontrolaAudyt: null,
    ostatniAudytKontroli: '',
  };

  // ------------------------------------------------------------- pomocnicze
  const formatuj = (wartosc, miejsca = 1) =>
    Number(wartosc || 0).toFixed(miejsca).replace('.', ',');

  const formatujProcent = (wartosc, miejsca = 1) =>
    wartosc === null || wartosc === undefined
      ? '—'
      : `${formatuj(wartosc * 100, miejsca)}%`;

  // Przedział ufności w krótkiej formie, np. "CI 97,1–100,0%".
  const formatujCI = (przedzial, procent = true) => {
    if (!przedzial || przedzial.length !== 2) {
      return 'brak CI';
    }
    const [dolny, gorny] = przedzial;
    return procent
      ? `CI ${formatuj(dolny * 100)}–${formatuj(gorny * 100)}%`
      : `CI ${formatuj(dolny, 3)}–${formatuj(gorny, 3)}`;
  };

  // Przedział ufności z raportu: obiekty mają go w różnych miejscach.
  const ciZRaportu = (zrodlo, klucz) => {
    if (!zrodlo) {
      return null;
    }
    const przedzialy = zrodlo.przedzialy_ufnosci || {};
    return (przedzialy.metryki || {})[klucz] || null;
  };

  const ogranicz = (wartosc, min = 0, max = 100) =>
    Math.min(max, Math.max(min, Number(wartosc) || 0));

  const escapeHtml = (tekst) =>
    String(tekst).replace(/[&<>"']/g, (znak) => ({
      '&': '&amp;',
      '<': '&lt;',
      '>': '&gt;',
      '"': '&quot;',
      "'": '&#39;',
    }[znak]));

  // Ustawia szerokość paska postępu i aktualizuje ARIA jego kontenera.
  function ustawPostep(element, procent) {
    if (!element) {
      return;
    }
    const wartosc = Math.round(ogranicz(procent));
    element.style.width = `${wartosc}%`;
    const pasek = element.closest('[role="progressbar"]');
    if (pasek) {
      pasek.setAttribute('aria-valuenow', String(wartosc));
    }
  }

  let timerOgloszenia = null;

  // Krótki komunikat dla czytników ekranu (#ogloszenia ma aria-live).
  function ogloszenie(tresc) {
    if (!el.ogloszenia || !tresc) {
      return;
    }
    clearTimeout(timerOgloszenia);
    el.ogloszenia.textContent = '';
    // Krótka pauza pozwala ogłosić ponownie ten sam komunikat.
    timerOgloszenia = setTimeout(() => {
      el.ogloszenia.textContent = tresc;
      timerOgloszenia = setTimeout(() => {
        el.ogloszenia.textContent = '';
      }, 4000);
    }, 50);
  }

  const stanyOgloszen = {};

  // Ogłasza zakończenie długiego zadania tylko raz na zmianę stanu.
  function oglaszajStanZadania(klucz, stanZadania, etykieta) {
    if (!stanZadania || stanyOgloszen[klucz] === stanZadania) {
      return;
    }
    const poprzedni = stanyOgloszen[klucz];
    stanyOgloszen[klucz] = stanZadania;
    if (poprzedni === undefined || stanZadania === 'dziala') {
      return;
    }
    if (stanZadania === 'gotowe') {
      ogloszenie(`${etykieta}: ${tlumacz('ogloszenia.zadanie.gotowe', 'zakończone')}`);
    } else if (stanZadania === 'blad' || stanZadania === 'przerwany') {
      ogloszenie(`${etykieta}: ${tlumacz('ogloszenia.zadanie.blad', 'zakończone z błędem')}`);
    }
  }

  async function sprawdzOdpowiedz(odpowiedz) {
    let dane = null;
    try {
      dane = await odpowiedz.json();
    } catch (_) {
      /* odpowiedź mogła nie mieć JSON-a */
    }
    if (!odpowiedz.ok) {
      throw new Error((dane && dane.komunikat) || `Błąd serwera (${odpowiedz.status}).`);
    }
    return dane;
  }

  const pobierz = (sciezka) =>
    fetch(sciezka, { cache: 'no-store' }).then(sprawdzOdpowiedz);

  const wyslij = (sciezka, dane) =>
    fetch(sciezka, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(dane || {}),
    }).then(sprawdzOdpowiedz);

  function pokazBlad(tresc) {
    if (!tresc || tresc === stan.ostatniBlad) {
      return;
    }
    stan.ostatniBlad = tresc;
    el.toastBladTresc.textContent = tresc;
    toastBlad.show();
    setTimeout(() => {
      if (stan.ostatniBlad === tresc) {
        stan.ostatniBlad = '';
      }
    }, 10000);
  }

  function pokazInfo(tresc) {
    el.toastInfoTresc.textContent = tresc;
    toastInfo.show();
  }

  // Polska odmiana: 1 zdjęcie, 2 zdjęcia, 5 zdjęć.
  function odmianaZdjęć(liczba) {
    const n = Math.abs(Number(liczba) || 0);
    const reszta10 = n % 10;
    const reszta100 = n % 100;
    if (n === 1) {
      return 'zdjęcie';
    }
    if (reszta10 >= 2 && reszta10 <= 4 && !(reszta100 >= 12 && reszta100 <= 14)) {
      return 'zdjęcia';
    }
    return 'zdjęć';
  }

  // ---------------------------------------------------------------- widoki
  function czyWidokKamery() {
    return Boolean(WIDOKI[stan.widok] && WIDOKI[stan.widok].kamera);
  }

  function opisZatrzymania() {
    if (stan.widok === 'rozpoznawanie') {
      if (stan.model && stan.model.blad) {
        return 'Nie udało się wczytać modelu — szczegóły w panelu obok.';
      }
      if (!stan.model || (!stan.model.gotowy && !stan.model.ladowanie)) {
        return 'Wczytywanie modelu… To może potrwać kilka sekund.';
      }
      if (stan.model.ladowanie) {
        return 'Wczytywanie modelu… To może potrwać kilka sekund.';
      }
      return 'Kliknij „Start”, aby rozpoznawać osoby.';
    }
    if (stan.widok === 'dodawanie') {
      return 'Wpisz nazwę osoby i kliknij „Start”.';
    }
    if (stan.widok === 'zywa-twarz') {
      return 'Kliknij „Start”, aby sprawdzić, czy twarz jest żywa.';
    }
    if (stan.widok === 'test-zycia') {
      return 'Kliknij „Start” i wykonaj dwa zadania: mrugnięcie oraz obrót głowy.';
    }
    if (stan.widok === 'kontrola-dostepu') {
      if (stan.model && stan.model.blad) {
        return 'Nie udało się wczytać modelu rozpoznawania — szczegóły w panelu obok.';
      }
      if (!stan.model || (!stan.model.gotowy && !stan.model.ladowanie)) {
        return 'Wczytywanie modelu… To może potrwać kilka sekund.';
      }
      if (stan.model.ladowanie) {
        return 'Wczytywanie modelu… To może potrwać kilka sekund.';
      }
      return 'Kliknij „Start”, aby sprawdzać tożsamość i żywotność twarzy.';
    }
    return 'Wybierz kamerę i kliknij „Start”.';
  }

  function pokazZatrzymany(tytul = 'Podgląd zatrzymany', tekst = null) {
    el.videoWrap.classList.remove('aktywne');
    el.video.removeAttribute('src');
    el.placeholderSpinner.classList.add('d-none');
    el.placeholderTitle.textContent = tytul;
    el.placeholderText.textContent = tekst === null ? opisZatrzymania() : tekst;
  }

  function pokazUruchamianie() {
    el.placeholderSpinner.classList.remove('d-none');
    el.placeholderTitle.textContent = 'Uruchamianie kamery…';
    el.placeholderText.textContent = 'To może potrwać kilka sekund.';
  }

  function pokazPodglad() {
    el.video.src = `/video?t=${Date.now()}`;
    el.videoWrap.classList.add('aktywne');
    el.placeholderSpinner.classList.add('d-none');
  }

  async function przelaczWidok(nazwa) {
    if (!WIDOKI[nazwa] || nazwa === stan.widok) {
      return;
    }

    // Zmiana widoku = inny tryb kamery albo praca bez kamery. Zwalniamy
    // urządzenie, żeby np. trening nie walczył o kamerę z podglądem.
    if (stan.status && stan.status.dziala) {
      await stop(false);
    }

    stan.widok = nazwa;
    const opis = WIDOKI[nazwa];

    document.querySelectorAll('.nav-link[data-view]').forEach((przycisk) => {
      const aktywny = przycisk.dataset.view === nazwa;
      przycisk.classList.toggle('active', aktywny);
      if (aktywny) {
        przycisk.setAttribute('aria-current', 'page');
      } else {
        przycisk.removeAttribute('aria-current');
      }
    });

    el.tytulWidoku.textContent = tlumacz(`widok.${nazwa}.tytul`, opis.tytul);
    el.podtytulWidoku.textContent = tlumacz(`widok.${nazwa}.podtytul`, opis.podtytul);
    el.trybBadge.textContent = NAZWY_TRYBOW[opis.tryb] || 'Panel';
    ogloszenie(`${tlumacz('ogloszenia.widok', 'Widok')}: ${el.tytulWidoku.textContent}`);

    el.sekcjaKamery.classList.toggle('d-none', !opis.kamera);
    el.statRow.classList.toggle('d-none', !opis.kamera);
    el.viewStart.classList.toggle('d-none', nazwa !== 'start');
    el.viewLaboratoria.classList.toggle('d-none', nazwa !== 'laboratoria');
    el.viewLekcja.classList.toggle('d-none', nazwa !== 'lekcja');
    el.viewSandbox.classList.toggle('d-none', nazwa !== 'sandbox');
    el.viewProg.classList.toggle('d-none', nazwa !== 'prog');
    el.viewQuiz.classList.toggle('d-none', nazwa !== 'quiz');
    el.viewTrening.classList.toggle('d-none', nazwa !== 'trening');
    el.viewEwaluacja.classList.toggle('d-none', nazwa !== 'ewaluacja');
    el.viewEksperymenty.classList.toggle('d-none', nazwa !== 'eksperymenty');
    el.viewDziennik.classList.toggle('d-none', nazwa !== 'dziennik');
    el.viewPorownanieModeli.classList.toggle('d-none', nazwa !== 'porownanie-modeli');
    el.viewTestTrudny.classList.toggle('d-none', nazwa !== 'test-trudny');
    el.viewOdpornosc.classList.toggle('d-none', nazwa !== 'odpornosc');
    el.viewKartaModelu.classList.toggle('d-none', nazwa !== 'karta-modelu');
    el.viewBaza.classList.toggle('d-none', nazwa !== 'baza');
    el.viewFrekwencja.classList.toggle('d-none', nazwa !== 'frekwencja');
    el.viewAntyspoofing.classList.toggle('d-none', nazwa !== 'zywa-twarz');
    el.viewInfo.classList.toggle('d-none', nazwa !== 'info');

    document.querySelectorAll('.panel-widoku').forEach((panel) => {
      panel.classList.add('d-none');
    });
    if (opis.panel) {
      opis.panel.classList.remove('d-none');
    }

    if (opis.kamera) {
      // Skanowanie kamer otwiera urządzenia, więc robimy je dopiero tutaj,
      // a nie na ekranie startowym.
      if (!stan.kameryZaladowane) {
        zaladujKamery();
      }
      pokazZatrzymany();
      el.statusText.textContent = 'Gotowe.';
    }

    if (nazwa === 'rozpoznawanie' || nazwa === 'kontrola-dostepu') {
      await zapewnijModel();
    } else if (nazwa === 'sandbox') {
      await odswiezSandbox();
    } else if (nazwa === 'prog') {
      await odswiezProg();
    } else if (nazwa === 'quiz') {
      await wczytajQuizy();
    } else if (nazwa === 'trening') {
      await wczytajPresetyTreningu();
      await odswiezTrening();
      await odswiezInfoModelu();
    } else if (nazwa === 'ewaluacja') {
      await odswiezEwaluacje();
      await odswiezRaportEwaluacji();
    } else if (nazwa === 'eksperymenty') {
      await odswiezEksperymenty();
      await odswiezRaportEksperymentow();
    } else if (nazwa === 'dziennik') {
      await odswiezDziennik();
    } else if (nazwa === 'porownanie-modeli') {
      await odswiezPorownanieModeli();
    } else if (nazwa === 'test-trudny') {
      await odswiezTestTrudny();
      await odswiezRaportTestuTrudnego();
    } else if (nazwa === 'odpornosc') {
      await odswiezOdpornosc();
      await odswiezRaportOdpornosci();
    } else if (nazwa === 'karta-modelu') {
      await odswiezKarteModelu();
      await odswiezRaportKartyModelu();
      await odswiezMarkdownKartyModelu();
    } else if (nazwa === 'baza') {
      await odswiezBaze();
    } else if (nazwa === 'frekwencja') {
      await odswiezFrekwencje();
      await odswiezWynikiNauki();
    } else if (nazwa === 'lekcja') {
      renderujLekcje();
    } else if (nazwa === 'zywa-twarz') {
      stan.ostatniWynikZycia = 'reset';
      await wczytajPresetyAntyspoofingu();
      await odswiezProbkiZycia();
      await odswiezRaportZycia();
      await odswiezTreningUczony();
      await odswiezTreningFuzji();
      await odswiezFuzje();
    } else if (nazwa === 'test-zycia') {
      stan.ostatniTestZycia = 'reset';
    } else if (nazwa === 'kontrola-dostepu') {
      await odswiezKontrole();
    }

    zastosujStatus(stan.status || {});
  }

  // ------------------------------------------------------------- kamery
  function renderujListeKamer(dane) {
    if (!dane.gotowe) {
      el.listaKamer.textContent = 'Skanowanie kamer…';
      return;
    }
    if (dane.blad) {
      el.listaKamer.textContent = `Nie udało się wykryć kamer: ${dane.blad}`;
      return;
    }
    if (!dane.lista || dane.lista.length === 0) {
      el.listaKamer.textContent = 'Nie znaleziono żadnej kamery.';
      return;
    }
    el.listaKamer.innerHTML = dane.lista
      .map(
        (kamera) =>
          `<div class="d-flex justify-content-between border rounded p-2">` +
          `<span>Kamera ${escapeHtml(kamera.indeks)}</span>` +
          `<span>${escapeHtml(kamera.szerokosc)}×${escapeHtml(kamera.wysokosc)}${kamera.cztery_k ? ' · 4K' : ''}</span>` +
          `</div>`,
      )
      .join('');
  }

  async function zaladujKamery(proba = 0) {
    try {
      const dane = await pobierz('/api/kamery');
      // Udane zapytanie: nie uruchamiamy kolejnych równoległych łańcuchów
      // odpytywania przy każdym wejściu w widok kamery.
      stan.kameryZaladowane = true;
      renderujListeKamer(dane);

      if (!dane.gotowe) {
        el.kameraSelect.innerHTML = '<option value="">Szukam kamer…</option>';
        el.kameraSelect.disabled = true;
        if (proba < 60) {
          setTimeout(() => zaladujKamery(proba + 1), 500);
        } else {
          // Po wyczerpaniu prób pozwalamy spróbować ponownie przy następnym
          // otwarciu widoku lub modala.
          stan.kameryZaladowane = false;
          el.kameraSelect.innerHTML = '<option value="">Nie udało się wykryć kamer</option>';
          el.listaKamer.textContent =
            'Nie udało się wykryć kamer (przekroczono czas oczekiwania). Użyj „Odśwież”.';
        }
        return;
      }

      if (dane.blad) {
        pokazBlad(`Nie udało się wykryć kamer: ${dane.blad}`);
      }

      const lista = dane.lista || [];
      stan.maKamery = lista.length > 0;

      if (!stan.maKamery) {
        el.kameraSelect.innerHTML = '<option value="">Brak kamer</option>';
        el.kameraSelect.disabled = true;
        return;
      }

      const wybrany = el.kameraSelect.value;
      el.kameraSelect.innerHTML = lista
        .map(
          (kamera) =>
            `<option value="${escapeHtml(kamera.indeks)}">` +
            `Kamera ${escapeHtml(kamera.indeks)} (${escapeHtml(kamera.szerokosc)}×${escapeHtml(kamera.wysokosc)})` +
            `${kamera.cztery_k ? ' — prawdopodobnie 4K' : ''}` +
            `</option>`,
        )
        .join('');
      if (wybrany && lista.some((kamera) => String(kamera.indeks) === wybrany)) {
        el.kameraSelect.value = wybrany;
      }
      el.kameraSelect.disabled = Boolean(stan.status && stan.status.dziala);
    } catch (blad) {
      // Błąd sieci/serwera: pozwalamy ponowić przy następnym wejściu w widok
      // kamery albo otwarciu modala, zamiast zostawiać wieczne „Szukam kamer…”.
      stan.kameryZaladowane = false;
      el.kameraSelect.innerHTML = '<option value="">Nie udało się wykryć kamer</option>';
      el.kameraSelect.disabled = true;
      if (el.listaKamer) {
        el.listaKamer.textContent = `Nie udało się wykryć kamer: ${blad.message}`;
      }
      pokazBlad(blad.message);
    }
  }

  async function odswiezKamery() {
    el.kameraSelect.innerHTML = '<option value="">Szukam kamer…</option>';
    el.kameraSelect.disabled = true;
    stan.maKamery = false;
    try {
      await wyslij('/api/kamery/odswiez');
      await zaladujKamery();
    } catch (blad) {
      pokazBlad(blad.message);
      await zaladujKamery();
    }
  }

  // -------------------------------------------------------------- status
  function zastosujStatus(dane) {
    const stanKamery = dane.stan || 'zatrzymany';
    const opis = tlumacz(`status.${stanKamery}`, OPIS_STANU[stanKamery] || stanKamery);
    const dziala = Boolean(dane.dziala);

    el.badgeStatus.textContent = opis;
    el.badgeStatus.className = `badge ${KLASA_STANU[stanKamery] || 'text-bg-secondary'}`;
    el.statStatus.textContent = opis;
    el.statFps.textContent = formatuj(dane.fps);
    el.statTwarze.textContent = dane.twarze ?? 0;
    el.statKamera.textContent = dziala
      ? `Kamera ${dane.kamera} · ${NAZWY_TRYBOW[dane.tryb] || ''}`
      : '—';

    // Start jest możliwy tylko, gdy znamy kamerę i (w trybie rozpoznawania)
    // model jest wczytany.
    let moznaStartowac = stan.maKamery && !dziala && !stan.zajete;
    const widokWymagaModelu =
      stan.widok === 'rozpoznawanie' || stan.widok === 'kontrola-dostepu';
    if (widokWymagaModelu && !(stan.model && stan.model.gotowy)) {
      moznaStartowac = false;
    }
    if (stan.widok === 'test-zycia' && dane.test_zycia_dostepny === false) {
      moznaStartowac = false;
    }
    el.btnStart.disabled = !moznaStartowac;
    el.btnStop.disabled = stan.zajete || !dziala;

    const blokada = dziala || !stan.maKamery;
    el.kameraSelect.disabled = blokada;
    el.prog.disabled = blokada;
    el.proporcja.disabled = blokada;
    el.osobaNazwa.disabled = dziala && dane.tryb === 'zbieranie';
    el.celZdjec.disabled = dziala && dane.tryb === 'zbieranie';
    el.testTrudnyZbieranie.disabled = dziala && dane.tryb === 'zbieranie';

    // Antyspoofing: zapis próbek tylko wtedy, gdy kamera działa w tym trybie.
    const zapisZyciaMozliwy = dziala && dane.tryb === 'antyspoofing';
    el.btnZapiszZywa.disabled = !zapisZyciaMozliwy;
    el.btnZapiszAtak.disabled = !zapisZyciaMozliwy;

    // Próg życia synchronizujemy z serwerem, ale nie podczas przeciągania
    // suwaka - inaczej wartość "walczyłaby" z ruchem użytkownika.
    if (
      dane.prog_zycia != null &&
      document.activeElement !== el.progZycia
    ) {
      const progZycia = Number(dane.prog_zycia);
      if (Math.abs(Number(el.progZycia.value) - progZycia) > 0.0001) {
        el.progZycia.value = String(progZycia);
        el.progZyciaWartosc.textContent = formatuj(progZycia, 2);
      }
    }
    if (dane.prog_zycia != null && document.activeElement !== el.progTestZycia) {
      const progTest = Number(dane.prog_zycia);
      if (Math.abs(Number(el.progTestZycia.value) - progTest) > 0.0001) {
        el.progTestZycia.value = String(progTest);
        el.progTestZyciaWartosc.textContent = formatuj(progTest, 2);
      }
    }
    // W kontroli dostępu suwak pokazuje aktualny próg tylko wtedy, gdy kamera
    // naprawdę działa w tym trybie. Po zatrzymaniu zostaje wartość z polityki.
    if (
      dziala &&
      dane.tryb === 'kontrola' &&
      dane.prog_zycia != null &&
      document.activeElement !== el.progKontroli
    ) {
      const progKontroli = Number(dane.prog_zycia);
      if (Math.abs(Number(el.progKontroli.value) - progKontroli) > 0.0001) {
        el.progKontroli.value = String(progKontroli);
        el.progKontroliWartosc.textContent = formatuj(progKontroli, 2);
      }
    }
    if (dziala && dane.tryb === 'kontrola' && dane.wymagaj_zycia != null) {
      el.wymagajZyciaKontroli.checked = Boolean(dane.wymagaj_zycia);
    }

    if (dane.metoda_zycia) {
      stan.metodaZycia = dane.metoda_zycia;
      const radio =
        dane.metoda_zycia === 'uczony'
          ? el.metodaUczony
          : dane.metoda_zycia === 'fuzja'
            ? el.metodaFuzja
            : el.metodaHeurystyka;
      if (radio && !radio.checked) {
        radio.checked = true;
      }
      renderMetodeZycia(dane);
    }

    if (dziala && !el.video.hasAttribute('src')) {
      pokazPodglad();
    }

    if (dane.tryb === 'zbieranie') {
      aktualizujLicznikZbierania(dane);
    }

    if (dziala && dane.tryb === 'zbieranie' && dane.cel > 0 && dane.zapisane >= dane.cel) {
      el.statusText.textContent = `Zebrano ${dane.zapisane} zdjęć. Zatrzymywanie…`;
    }

    if (stanKamery === 'blad' && dane.blad) {
      el.statusText.textContent = 'Błąd kamery.';
      pokazBlad(dane.blad);
      pokazZatrzymany('Błąd kamery', 'Sprawdź, czy kamera nie jest używana przez inny program.');
    }

    renderWynikiRozpoznawania(dane);
    renderZycie(dane);
    renderTestZycia(dane);
    renderKontrole(dane);
  }

  // ------------------------------------------- rozpoznawanie: TOP-3
  const NIEZNANA_OSOBA = 'Nieznana osoba';

  function renderWynikiRozpoznawania(dane) {
    const aktywne = Boolean(dane && dane.dziala && dane.tryb === 'rozpoznawanie');
    const wyniki =
      aktywne && dane.wyniki_aktualne && Array.isArray(dane.wyniki) ? dane.wyniki : [];

    aktualizujWyborXai(wyniki, aktywne);

    if (!wyniki.length) {
      if (stan.ostatnieWyniki === '') {
        return;
      }
      stan.ostatnieWyniki = '';
      el.badgeWyniku.textContent = aktywne ? 'Brak twarzy' : '—';
      el.badgeWyniku.className = 'badge text-bg-secondary ms-auto';
      el.wynikiRozpoznawania.innerHTML = aktywne
        ? '<p class="small text-muted mb-0">Nie widzę twarzy w kadrze. Ustaw twarz przodem do kamery.</p>'
        : '<p class="small text-muted mb-0">Uruchom podgląd w trybie Rozpoznawanie, aby zobaczyć TOP-3 kandydatów i porównanie z progiem.</p>';
      return;
    }

    const klucz = JSON.stringify(wyniki);
    if (klucz === stan.ostatnieWyniki) {
      return;
    }
    stan.ostatnieWyniki = klucz;

    const rozpoznano = wyniki.some(
      (wynik) => wynik.osoba && wynik.osoba !== NIEZNANA_OSOBA,
    );
    el.badgeWyniku.textContent = rozpoznano ? 'Rozpoznano' : 'Osoba nieznana';
    el.badgeWyniku.className = `badge ms-auto ${
      rozpoznano ? 'text-bg-success' : 'text-bg-danger'
    }`;

    el.wynikiRozpoznawania.innerHTML = wyniki
      .map((wynik, indeks) => {
        const rozpoznana = Boolean(wynik.osoba && wynik.osoba !== NIEZNANA_OSOBA);
        const kandydaci = Array.isArray(wynik.kandydaci)
          ? wynik.kandydaci.slice(0, 3)
          : [];

        const paski = kandydaci.length
          ? kandydaci
              .map((kandydat) => {
                const podobienstwo = Math.max(0, Number(kandydat.podobienstwo) || 0);
                const prog = Math.max(0, Number(kandydat.prog) || 0);
                const klasa = kandydat.akceptacja ? 'bg-success' : 'bg-secondary';
                return (
                  '<div class="kandydat">' +
                  '<div class="d-flex justify-content-between small mb-1 gap-2">' +
                  `<span class="${kandydat.akceptacja ? 'fw-semibold' : ''}">${escapeHtml(kandydat.osoba)}</span>` +
                  '<span class="text-mono text-nowrap">' +
                  `${formatujProcent(kandydat.podobienstwo)} ` +
                  `<span class="text-muted">/ próg ${formatujProcent(kandydat.prog)}</span>` +
                  '</span></div>' +
                  '<div class="podobienstwo-pasek">' +
                  `<div class="progress"><div class="progress-bar ${klasa}" style="width:${ogranicz(podobienstwo * 100)}%"></div></div>` +
                  `<span class="prog-znacznik" style="left:${ogranicz(prog * 100)}%" title="próg ${formatujProcent(kandydat.prog)}"></span>` +
                  '</div></div>'
                );
              })
              .join('')
          : '<div class="small text-muted">Brak listy kandydatów.</div>';

        const emocja = wynik.emocja
          ? `<div class="small text-muted mb-2">Emocja: ${escapeHtml(wynik.emocja)} ` +
            `(${formatujProcent(wynik.pewnosc_emocji)})</div>`
          : '';

        return (
          '<div class="mb-3">' +
          '<div class="d-flex align-items-center gap-2 mb-2">' +
          `<span class="fw-semibold">Twarz ${indeks + 1}</span>` +
          `<span class="badge ${rozpoznana ? 'text-bg-success' : 'text-bg-danger'}">` +
          `${rozpoznana ? escapeHtml(wynik.osoba) : 'Nieznana osoba'}</span>` +
          `<span class="small text-muted ms-auto text-mono">${formatujProcent(wynik.podobienstwo)}</span>` +
          '</div>' +
          emocja +
          paski +
          '</div>'
        );
      })
      .join('<hr class="my-2">');
  }

  // ------------------------------------------------------------------ XAI
  function aktualizujWyborXai(wyniki, aktywne) {
    const opcje = aktywne && Array.isArray(wyniki) ? wyniki : [];
    // Sygnatura zmienia się tylko wtedy, gdy zmienił się skład twarzy.
    // Dzięki temu lista nie jest przebudowywana co sekundę i nie gubi wyboru.
    const sygnatura = JSON.stringify(
      opcje.map((wynik) => wynik.osoba || NIEZNANA_OSOBA),
    );
    if (sygnatura === stan.xaiSygnatura) {
      return;
    }
    stan.xaiSygnatura = sygnatura;

    const poprzedni = el.xaiTwarz.value;
    el.xaiTwarz.innerHTML = opcje.length
      ? opcje
          .map((wynik, indeks) => {
            const osoba = wynik.osoba || NIEZNANA_OSOBA;
            const opis = `Twarz ${indeks + 1}: ${osoba}`;
            return `<option value="${indeks}">${escapeHtml(opis)}</option>`;
          })
          .join('')
      : '<option value="">Brak wyników</option>';

    if (poprzedni !== '' && Number(poprzedni) < opcje.length) {
      el.xaiTwarz.value = poprzedni;
    }

    const dostepne = opcje.length > 0;
    el.xaiTwarz.disabled = !dostepne || stan.xaiLiczy;
    el.btnWyjasnij.disabled = !dostepne || stan.xaiLiczy;
  }

  async function wyjasnijDecyzje() {
    if (stan.xaiLiczy) {
      return;
    }
    const indeks = Number(el.xaiTwarz.value);
    if (!Number.isInteger(indeks) || indeks < 0) {
      pokazBlad('Najpierw wybierz twarz do wyjaśnienia.');
      return;
    }

    stan.xaiLiczy = true;
    el.xaiTwarz.disabled = true;
    el.btnWyjasnij.disabled = true;
    el.btnWyjasnij.innerHTML =
      '<span class="spinner-border spinner-border-sm me-1" aria-hidden="true"></span>Liczę…';
    el.xaiBadge.textContent = 'liczę…';
    el.xaiBadge.className = 'badge text-bg-warning ms-auto';

    try {
      const dane = await wyslij('/api/xai/wyjasnij', { indeks });
      renderXai(dane);
    } catch (blad) {
      pokazBlad(blad.message);
      el.xaiBadge.textContent = 'błąd';
      el.xaiBadge.className = 'badge text-bg-danger ms-auto';
      el.xaiWynik.innerHTML =
        `<div class="alert alert-danger mb-0 py-2">${escapeHtml(blad.message)}</div>`;
    } finally {
      stan.xaiLiczy = false;
      el.btnWyjasnij.textContent = 'Wyjaśnij decyzję';
      const dostepne = el.xaiTwarz.value !== '';
      el.xaiTwarz.disabled = !dostepne;
      el.btnWyjasnij.disabled = !dostepne;
    }
  }

  function renderXai(dane) {
    const rozpoznana = Boolean(dane.rozpoznana);
    el.xaiBadge.textContent = rozpoznana ? 'rozpoznana' : 'poniżej progu';
    el.xaiBadge.className = `badge ms-auto ${
      rozpoznana ? 'text-bg-success' : 'text-bg-warning'
    }`;

    const kandydaci = Array.isArray(dane.kandydaci) ? dane.kandydaci.slice(0, 3) : [];
    const ranking = kandydaci.length
      ? kandydaci
          .map(
            (kandydat) =>
              `<span class="badge ${
                kandydat.akceptacja ? 'text-bg-success' : 'text-bg-light border'
              }">${escapeHtml(kandydat.osoba)} ${formatujProcent(kandydat.podobienstwo)}</span>`,
          )
          .join(' ')
      : '<span class="text-muted">brak rankingu</span>';

    const wzorce = Array.isArray(dane.wzorce) ? dane.wzorce : [];
    const miniatury = wzorce.length
      ? `<div class="xai-wzorce">${wzorce
          .map((wzorzec) => {
            const obraz = wzorzec.url
              ? `<img class="xai-wzorzec" src="${wzorzec.url}" alt="Wzorzec: ${escapeHtml(
                  wzorzec.osoba,
                )}" loading="lazy">`
              : '<div class="xai-wzorzec-brak">bez zdjęcia</div>';
            const jasnosc = Number(wzorzec.jasnosc);
            return (
              '<div class="xai-wzorzec-karta">' +
              obraz +
              `<div class="xai-wzorzec-opis">${escapeHtml(wzorzec.osoba)}</div>` +
              `<div class="xai-wzorzec-meta">${formatujProcent(wzorzec.podobienstwo)}` +
              (Number.isFinite(jasnosc) ? ` · jasność ${formatuj(jasnosc, 2)}` : '') +
              '</div></div>'
            );
          })
          .join('')}</div>`
      : '<p class="text-muted mb-0">Ten model nie ma zapisanych źródeł wzorców. Uruchom ponownie trening (krok 03), aby zobaczyć galerię zdjęć treningowych.</p>';

    const mapa = dane.obraz_url
      ? `<img class="xai-mapa" src="${dane.obraz_url}" alt="Mapa okluzji: oryginał i obszary ważne dla decyzji">`
      : '<p class="text-muted mb-0">Nie udało się zapisać wizualizacji mapy.</p>';

    const prog =
      dane.prog === null || dane.prog === undefined
        ? ''
        : ` / próg ${formatujProcent(dane.prog)}`;

    el.xaiWynik.innerHTML =
      '<div class="d-flex flex-wrap align-items-center gap-2 mb-2">' +
      `<span class="fw-semibold">${escapeHtml(dane.osoba)}</span>` +
      `<span class="text-mono">${formatujProcent(dane.podobienstwo)}${prog}</span>` +
      `<span class="text-muted ms-auto">${dane.liczba_wzorcow} prototypów · ${dane.czas_ms} ms</span>` +
      '</div>' +
      `<div class="mb-3">${ranking}</div>` +
      `<p class="mb-2">${escapeHtml(dane.opis)}. Największy spadek podobieństwa: ` +
      `<strong>${formatujProcent(dane.maks_spadek)}</strong>.</p>` +
      '<h6 class="mt-3">Najbliższe wzorce treningowe</h6>' +
      miniatury +
      '<h6 class="mt-3">Mapa okluzji</h6>' +
      mapa +
      '<p class="text-muted mt-2 mb-0">Wyjaśnienie dotyczy jednej, zapisanej ' +
      'klatki — nie aktualizuje się przy każdej zmianie kadru.</p>';
  }

  // ---------------------------------------------------------- żywa twarz
  function renderProbkiZycia(dane) {
    stan.probkiZycia = dane;
    const zywe = Number(dane && dane.zywe) || 0;
    const atak = Number(dane && dane.atak) || 0;
    const razem = Number(dane && dane.razem) || 0;

    const grupy = Number(dane && dane.grupy) || 0;
    const bezGrup = Number(dane && dane.bez_grup) || 0;

    el.probkiZywe.textContent = String(zywe);
    el.probkiAtak.textContent = String(atak);
    el.grupyProbek.textContent = String(grupy);
    el.razemProbekZycia.textContent = String(razem);

    const ostrzezenia = [];
    if (razem > 0 && grupy < 5) {
      ostrzezenia.push(
        `Za mało grup (${grupy}). Do uczciwego podziału potrzebne co najmniej 5, a najlepiej 10+.`,
      );
    }
    if (bezGrup > 0) {
      ostrzezenia.push(
        `${bezGrup} próbek nie ma nazwy grupy. Zapisuj je z polem „Grupa”, żeby ten sam atak nie trafił jednocześnie do treningu i testu.`,
      );
    }
    if (ostrzezenia.length) {
      el.alertGrupProbek.textContent = ostrzezenia.join(' ');
      el.alertGrupProbek.classList.remove('d-none');
    } else {
      el.alertGrupProbek.classList.add('d-none');
    }

    const gotowe = Boolean(dane && dane.gotowe);
    el.statusOcenyZycia.textContent = gotowe
      ? `Gotowe do oceny: ${zywe} żywych + ${atak} ataków.`
      : 'Potrzebne są próbki obu klas (żywe i ataki).';
    el.btnOcenZycie.disabled = !gotowe || stan.ocenaZycia;
  }

  async function odswiezProbkiZycia() {
    try {
      renderProbkiZycia(await pobierz('/api/antyspoofing/zbior'));
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  function renderStatusFuzji(fuzja) {
    if (!fuzja || fuzja.dostepny === false) {
      el.statusFuzji.innerHTML =
        '<span class="text-warning-emphasis">Brak reguły fuzji.</span> ' +
        'Najpierw wytrenuj model uczony, a potem skalibruj fuzję poniżej.';
      return;
    }
    const metryki = fuzja.metryki_test || {};
    const opis = [];
    if (metryki.accuracy != null) {
      opis.push(`accuracy ${formatujProcent(metryki.accuracy)}`);
    }
    if (metryki.far != null) {
      opis.push(`FAR ${formatujProcent(metryki.far)}`);
    }
    if (metryki.auc != null) {
      opis.push(`AUC ${formatuj(metryki.auc, 3)}`);
    }
    const kiedy = fuzja.wytrenowano
      ? fuzja.wytrenowano.replace('T', ' ')
      : '—';
    const waga = fuzja.waga_heurystyki;
    el.statusFuzji.innerHTML =
      `<div>Fuzja: ${opis.join(' · ') || 'brak metryk'}</div>` +
      `<div class="text-muted">Wytrenowano: ${escapeHtml(kiedy)}` +
      (waga != null
        ? ` · waga heurystyki ${formatuj(waga, 2)}, modelu ${formatuj(
            1 - waga,
            2,
          )}`
        : '') +
      (fuzja.prog != null ? ` · próg ${formatuj(fuzja.prog, 2)}` : '') +
      '</div>';
  }

  function renderMetodeZycia(dane) {
    const metoda = (dane && dane.metoda_zycia) || 'heurystyka';
    const model = (dane && dane.model_uczony) || {};
    const fuzja = (dane && dane.fuzja) || {};
    stan.statusModeluUczonego = model;
    stan.statusFuzji = fuzja;

    const etykiety = {
      heurystyka: 'Heurystyka',
      uczony: 'Model uczony',
      fuzja: 'Fuzja',
    };
    el.badgeMetodyZycia.textContent = etykiety[metoda] || metoda;
    el.badgeMetodyZycia.className = `badge ms-auto ${
      metoda === 'uczony'
        ? 'text-bg-primary'
        : metoda === 'fuzja'
          ? 'text-bg-info'
          : 'text-bg-secondary'
    }`;

    const opisy = {
      heurystyka:
        'Reguły z kroku 10: ostrość i piki widma. Działa bez treningu.',
      uczony:
        'Regresja logistyczna na 14 cechach. Próg i wagi pochodzą z treningu.',
      fuzja:
        'Połączenie heurystyki i modelu. Waga i próg są dobrane na walidacji.',
    };
    el.opisMetodyZycia.textContent = opisy[metoda] || opisy.heurystyka;

    renderStatusFuzji(fuzja);

    if (metoda === 'fuzja') {
      // Karta fuzji ma własny status; nie nadpisujemy go statusem modelu.
      if (!fuzja || fuzja.dostepny === false) {
        el.statusModeluUczonego.innerHTML =
          '<span class="text-warning-emphasis">Brak reguły fuzji.</span> ' +
          'Skalibruj fuzję poniżej, gdy model uczony jest gotowy.';
        return;
      }
      const metryki = fuzja.metryki_test || {};
      el.statusModeluUczonego.innerHTML =
        `<div>Fuzja: accuracy ${formatujProcent(metryki.accuracy)} · ` +
        `FAR ${formatujProcent(metryki.far)} · ` +
        `AUC ${formatuj(metryki.auc, 3)}</div>` +
        '<div class="text-muted">Reguła łączy oba sygnały według wag z walidacji.</div>';
      return;
    }

    if (!model || model.dostepny === false) {
      el.statusModeluUczonego.innerHTML =
        '<span class="text-warning-emphasis">Brak modelu uczonego.</span> ' +
        'Uruchom trening poniżej (na próbkach albo demo), aby go utworzyć.';
      return;
    }

    const metryki = model.metryki_test || {};
    const opis = [];
    if (model.zrodlo) {
      opis.push(
        model.zrodlo === 'demo'
          ? '<span class="badge text-bg-warning">dane demo</span>'
          : '<span class="badge text-bg-success">dane rzeczywiste</span>',
      );
    }
    if (metryki.accuracy != null) {
      opis.push(`accuracy ${formatujProcent(metryki.accuracy)}`);
    }
    if (metryki.far != null) {
      opis.push(`FAR ${formatujProcent(metryki.far)}`);
    }
    if (metryki.auc != null) {
      opis.push(`AUC ${formatuj(metryki.auc, 3)}`);
    }
    const kiedy = model.wytrenowano
      ? model.wytrenowano.replace('T', ' ')
      : '—';
    el.statusModeluUczonego.innerHTML =
      `<div>Model: ${opis.join(' · ') || 'brak metryk'}</div>` +
      `<div class="text-muted">Wytrenowano: ${escapeHtml(kiedy)}` +
      (model.prog != null ? ` · próg ${formatuj(model.prog, 2)}` : '') +
      '</div>';
  }

  async function zmienMetodeZycia(metoda) {
    try {
      const dane = await wyslij('/api/zycie/metoda', { metoda });
      stan.metodaZycia = dane.metoda_zycia;
      el.alertMetodyZycia.classList.add('d-none');
      const komunikaty = {
        uczony: 'Włączono model uczony.',
        fuzja: 'Włączono fuzję heurystyki i modelu.',
        heurystyka: 'Włączono heurystykę z kroku 10.',
      };
      pokazInfo(komunikaty[dane.metoda_zycia] || 'Zmieniono metodę oceny.');
    } catch (blad) {
      const poprzednia =
        stan.metodaZycia === 'uczony'
          ? el.metodaUczony
          : stan.metodaZycia === 'fuzja'
            ? el.metodaFuzja
            : el.metodaHeurystyka;
      if (poprzednia) {
        poprzednia.checked = true;
      }
      el.alertMetodyZycia.textContent = blad.message;
      el.alertMetodyZycia.classList.remove('d-none');
    }
  }

  function renderTreningUczony(dane) {
    stan.treningUczony = dane;
    const stanTreningu = (dane && dane.stan) || 'bezczynny';
    const dziala = stanTreningu === 'dziala';
    const gotowe = stanTreningu === 'gotowe';
    const blad = stanTreningu === 'blad';
    const przerwany = stanTreningu === 'przerwany';

    const etykiety = {
      bezczynny: 'Bezczynny',
      dziala: 'Trwa trening',
      gotowe: 'Gotowe',
      blad: 'Błąd',
      przerwany: 'Przerwano',
    };
    const klasy = {
      bezczynny: 'text-bg-secondary',
      dziala: 'text-bg-warning',
      gotowe: 'text-bg-success',
      blad: 'text-bg-danger',
      przerwany: 'text-bg-secondary',
    };
    el.badgeTreninguUczonego.textContent =
      etykiety[stanTreningu] || stanTreningu;
    el.badgeTreninguUczonego.className = `badge ms-auto ${
      klasy[stanTreningu] || 'text-bg-secondary'
    }`;

    const postep = ogranicz(Number(dane && dane.postep) || 0, 0, 100);
    el.procentTreninguUczonego.textContent = `${formatuj(postep, 0)}%`;
    ustawPostep(el.pasekTreninguUczonego, postep);
    el.pasekTreninguUczonego.className = `progress-bar ${
      blad ? 'bg-danger' : gotowe ? 'bg-success' : 'bg-primary'
    }`;

    el.etapTreninguUczonego.textContent =
      (dane && dane.etap) ||
      (dziala ? 'Przygotowanie…' : 'Gotowy do uruchomienia');

    el.btnTreningUczonyStart.disabled = dziala;
    el.btnTreningUczonyDemo.disabled = dziala;
    el.btnTreningUczonyStop.disabled = !dziala;
    ustawPolaAntyspoofinguAktywne(!dziala);

    if (dane && dane.blad) {
      el.alertTreninguUczonego.textContent = dane.blad;
      el.alertTreninguUczonego.classList.remove('d-none');
    } else {
      el.alertTreninguUczonego.classList.add('d-none');
    }

    const log = (dane && dane.log) || [];
    el.logTreninguUczonego.textContent = log.length
      ? log.join('\n')
      : 'Trening nie został jeszcze uruchomiony.';
    el.logTreninguUczonego.scrollTop = el.logTreninguUczonego.scrollHeight;

    // Po udanym treningu odświeżamy status, żeby nowy model pojawił się
    // w wyborze metody bez restartu panelu.
    if (
      gotowe &&
      stan.ostatniStanTreninguUczonego !== 'gotowe'
    ) {
      odswiezStatus();
    }
    oglaszajStanZadania('trening-uczony', stanTreningu, 'Trening antyspoofingu');
    stan.ostatniStanTreninguUczonego = stanTreningu;
  }

  async function odswiezTreningUczony() {
    if (stan.odswiezanieTreninguUczonego) {
      return;
    }
    stan.odswiezanieTreninguUczonego = true;
    try {
      renderTreningUczony(
        await pobierz('/api/antyspoofing/trening/status'),
      );
    } catch (_) {
      /* pojedyncze nieudane odświeżenie ignorujemy */
    } finally {
      stan.odswiezanieTreninguUczonego = false;
    }
  }

  async function startTreninguUczonego(demo) {
    try {
      const dane = await wyslij('/api/antyspoofing/trening/start', {
        demo,
        preset: el.presetAntyspoofingu.value,
        ustawienia: zbierzUstawieniaAntyspoofingu(),
      });
      renderTreningUczony(dane.status);
      pokazInfo(
        demo
          ? 'Uruchomiono trening demo. Ataki są syntetyczne — to nauka procesu.'
          : 'Uruchomiono trening na próbkach z data/liveness.',
      );
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  async function stopTreninguUczonego() {
    try {
      await wyslij('/api/antyspoofing/trening/stop');
      await odswiezTreningUczony();
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  function renderTreningFuzji(dane) {
    stan.treningFuzji = dane;
    const stanTreningu = (dane && dane.stan) || 'bezczynny';
    const dziala = stanTreningu === 'dziala';
    const gotowe = stanTreningu === 'gotowe';
    const blad = stanTreningu === 'blad';
    const przerwany = stanTreningu === 'przerwany';

    const etykiety = {
      bezczynny: 'Bezczynna',
      dziala: 'Trwa kalibracja',
      gotowe: 'Gotowe',
      blad: 'Błąd',
      przerwany: 'Przerwano',
    };
    const klasy = {
      bezczynny: 'text-bg-secondary',
      dziala: 'text-bg-warning',
      gotowe: 'text-bg-success',
      blad: 'text-bg-danger',
      przerwany: 'text-bg-secondary',
    };
    el.badgeFuzji.textContent = etykiety[stanTreningu] || stanTreningu;
    el.badgeFuzji.className = `badge ms-auto ${
      klasy[stanTreningu] || 'text-bg-secondary'
    }`;

    const postep = ogranicz(Number(dane && dane.postep) || 0, 0, 100);
    el.procentFuzji.textContent = `${formatuj(postep, 0)}%`;
    ustawPostep(el.pasekFuzji, postep);
    el.pasekFuzji.className = `progress-bar ${
      blad ? 'bg-danger' : gotowe ? 'bg-success' : 'bg-primary'
    }`;

    el.etapFuzji.textContent =
      (dane && dane.etap) ||
      (dziala ? 'Przygotowanie…' : 'Gotowa do uruchomienia');

    el.btnFuzjaStart.disabled = dziala;
    el.btnFuzjaDemo.disabled = dziala;
    el.btnFuzjaStop.disabled = !dziala;

    if (dane && dane.blad) {
      el.alertFuzji.textContent = dane.blad;
      el.alertFuzji.classList.remove('d-none');
    } else {
      el.alertFuzji.classList.add('d-none');
    }

    const log = (dane && dane.log) || [];
    el.logFuzji.textContent = log.length
      ? log.join('\n')
      : 'Kalibracja nie została jeszcze uruchomiona.';
    el.logFuzji.scrollTop = el.logFuzji.scrollHeight;

    if (gotowe && stan.ostatniStanTreninguFuzji !== 'gotowe') {
      odswiezStatus();
      odswiezFuzje();
    }
    oglaszajStanZadania('trening-fuzji', stanTreningu, 'Kalibracja fuzji');
    stan.ostatniStanTreninguFuzji = stanTreningu;
  }

  async function odswiezTreningFuzji() {
    if (stan.odswiezanieTreninguFuzji) {
      return;
    }
    stan.odswiezanieTreninguFuzji = true;
    try {
      renderTreningFuzji(
        await pobierz('/api/antyspoofing/fuzja/status'),
      );
    } catch (_) {
      /* pojedyncze nieudane odświeżenie ignorujemy */
    } finally {
      stan.odswiezanieTreninguFuzji = false;
    }
  }

  async function odswiezFuzje() {
    try {
      renderStatusFuzji(await pobierz('/api/antyspoofing/fuzja'));
    } catch (_) {
      /* status fuzji pojawi się przy następnym odświeżeniu */
    }
  }

  async function startTreninguFuzji(demo) {
    try {
      const dane = await wyslij('/api/antyspoofing/fuzja/start', { demo });
      renderTreningFuzji(dane.status);
      pokazInfo(
        demo
          ? 'Uruchomiono kalibrację fuzji na danych demo. To tylko ćwiczenie procesu.'
          : 'Uruchomiono kalibrację fuzji na próbkach z data/liveness.',
      );
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  async function stopTreninguFuzji() {
    try {
      await wyslij('/api/antyspoofing/fuzja/stop');
      await odswiezTreningFuzji();
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  function renderZycie(dane) {
    const aktywne = Boolean(dane && dane.dziala && dane.tryb === 'antyspoofing');
    const ocena = aktywne && dane.zycie_aktualne && dane.zycie ? dane.zycie : null;

    if (!ocena) {
      if (stan.ostatniWynikZycia === '') {
        return;
      }
      stan.ostatniWynikZycia = '';
      el.badgeZycia.textContent = aktywne ? 'Brak twarzy' : 'Czekam';
      el.badgeZycia.className = 'badge text-bg-secondary ms-auto';
      el.wynikZycia.textContent = '—';
      el.wynikZycia.className = 'zycie-wynik';
      ustawPostep(el.pasekZycia, 0);
      el.pasekZycia.className = 'progress-bar bg-secondary';
      el.decyzjaZycia.textContent = aktywne
        ? 'Nie widzę twarzy w kadrze. Ustaw twarz przodem do kamery.'
        : 'Uruchom podgląd, aby sprawdzić, czy twarz jest żywa.';
      el.powodyZycia.innerHTML = '';
      el.cechyZycia.innerHTML =
        '<div class="col-6 text-muted">Ostrość: —</div>' +
        '<div class="col-6 text-muted">Piki widma: —</div>';
      return;
    }

    const klucz = JSON.stringify(ocena);
    if (klucz === stan.ostatniWynikZycia) {
      return;
    }
    stan.ostatniWynikZycia = klucz;

    const wynik = ogranicz(Number(ocena.wynik) * 100, 0, 100);
    const zywa = Boolean(ocena.zywa);
    el.badgeZycia.textContent = zywa ? 'Żywa' : 'Podejrzana';
    el.badgeZycia.className = `badge ms-auto ${
      zywa ? 'text-bg-success' : 'text-bg-danger'
    }`;
    el.wynikZycia.textContent = `${formatuj(wynik)}%`;
    el.wynikZycia.className = `zycie-wynik ${zywa ? 'zywa' : 'podejrzana'}`;
    ustawPostep(el.pasekZycia, wynik);
    el.pasekZycia.className = `progress-bar ${zywa ? 'bg-success' : 'bg-danger'}`;

    const surowy = ocena.wynik_surowy;
    const metoda =
      ocena.metoda === 'uczony'
        ? 'model uczony'
        : ocena.metoda === 'fuzja'
          ? 'fuzja'
          : 'heurystyka';
    el.decyzjaZycia.textContent =
      `Wynik ${formatuj(wynik)}% przy progu ${formatuj(Number(ocena.prog) * 100)}%` +
      (surowy != null ? ` · ostatnia klatka: ${formatuj(surowy * 100)}%` : '') +
      ` · ${metoda} · ${ocena.czas_ms} ms`;

    el.powodyZycia.innerHTML = (ocena.powody || [])
      .map((powod) => `<div class="mb-1">• ${escapeHtml(powod)}</div>`)
      .join('');

    const cechy = ocena.cechy || {};
    const podejrzenia = ocena.podejrzenia || {};
    const wartosc = (liczba, miejsca = 1) =>
      liczba == null ? '—' : formatuj(liczba, miejsca);

    let pola;
    if (ocena.metoda === 'fuzja' && ocena.skladniki) {
      // Fuzja pokazuje oba składniki i wagi, żeby było widać, skąd wziął
      // się wynik końcowy.
      pola = [
        ['Heurystyka', formatujProcent(ocena.skladniki.heurystyka)],
        ['Model uczony', formatujProcent(ocena.skladniki.uczony)],
        ['Waga heurystyki', formatuj(ocena.waga_heurystyki, 2)],
        ['Waga modelu', formatuj(ocena.waga_uczonego, 2)],
        ['Wynik fuzji', formatujProcent(ocena.wynik_surowy)],
        ['Próg decyzji', formatujProcent(ocena.prog)],
      ];
    } else if (
      ocena.metoda === 'uczony' &&
      Array.isArray(ocena.wklady) &&
      ocena.wklady.length
    ) {
      // Model uczony pokazuje wkład cech: dodatni działa na „żywa”,
      // ujemny na „atak”. To prosty, czytelny odpowiednik XAI.
      pola = ocena.wklady.slice(0, 6).map((wpis) => [
        wpis.cecha,
        `${wpis.wklad >= 0 ? '+' : ''}${formatuj(wpis.wklad, 3)}`,
      ]);
    } else {
      pola = [
        ['Ostrość', wartosc(cechy.ostrosc, 1)],
        ['Piki widma', wartosc(cechy.piki, 2)],
        ['Najwyższy pik', wartosc(cechy.piki_max, 2)],
        ['Wysokie częst.', wartosc(cechy.szczegoly, 3)],
        ['Podejrzenie rozmycia', formatujProcent(podejrzenia.rozmycie)],
        ['Podejrzenie siatki', formatujProcent(podejrzenia.siatka)],
      ];
    }
    el.cechyZycia.innerHTML = pola
      .map(
        ([nazwa, wartoscPola]) =>
          '<div class="col-6"><div class="text-muted">' +
          `${escapeHtml(nazwa)}</div>` +
          `<div class="text-mono fw-semibold">${escapeHtml(wartoscPola)}</div></div>`,
      )
      .join('');
  }

  function renderTestZycia(dane) {
    const dostepny = Boolean(dane && dane.test_zycia_dostepny !== false);
    const aktywne = Boolean(dane && dane.dziala && dane.tryb === 'test_zycia');
    const test = aktywne && dane.test_zycia ? dane.test_zycia : null;
    const bladTestu =
      (test && test.blad) || (dane && dane.test_zycia_blad) || null;

    const klucz = JSON.stringify({ dostepny, aktywne, test, bladTestu });
    if (klucz === stan.ostatniTestZycia) {
      return;
    }
    stan.ostatniTestZycia = klucz;

    if (!dostepny) {
      el.alertTestZycia.textContent =
        'Brak modelu face_landmarker.task w common/modele. Pobierz go według instrukcji w README, aby uruchomić test.';
      el.alertTestZycia.className = 'alert alert-warning small mt-2';
    } else if (bladTestu) {
      el.alertTestZycia.textContent = bladTestu;
      el.alertTestZycia.className = 'alert alert-danger small mt-2';
    } else {
      el.alertTestZycia.classList.add('d-none');
    }

    if (!test) {
      el.badgeTestZycia.textContent = 'Czekam';
      el.badgeTestZycia.className = 'badge text-bg-secondary ms-auto';
      el.instrukcjaTestZycia.textContent = aktywne
        ? 'Ustaw twarz przodem do kamery.'
        : 'Uruchom podgląd, aby rozpocząć test.';
      ustawPostep(el.pasekTestZycia, 0);
      el.pasekTestZycia.className = 'progress-bar bg-secondary';
      el.etapTestZycia.textContent = 'Etap 0 z 3';
      el.cechyTestZycia.innerHTML =
        '<div class="col-6 text-muted">EAR: —</div>' +
        '<div class="col-6 text-muted">Obrót: —</div>';
      el.decyzjaTestZycia.textContent =
        'Test aktywny wymaga mrugnięcia i obrotu głowy.';
      el.btnResetTestZycia.disabled = !aktywne;
      return;
    }

    const gotowe = test.stan === 'gotowe';
    const nieudany = test.stan === 'nieudany';
    el.badgeTestZycia.textContent = gotowe
      ? 'Żywa'
      : nieudany
        ? 'Odrzucona'
        : test.etykieta || 'Test';
    el.badgeTestZycia.className = `badge ms-auto ${
      gotowe ? 'text-bg-success' : nieudany ? 'text-bg-danger' : 'text-bg-warning'
    }`;

    el.instrukcjaTestZycia.textContent = test.instrukcja || '';
    const procent = ogranicz(Number(test.postep) * 100, 0, 100);
    ustawPostep(el.pasekTestZycia, procent);
    el.pasekTestZycia.className = `progress-bar ${
      gotowe ? 'bg-success' : nieudany ? 'bg-danger' : 'bg-primary'
    }`;
    el.etapTestZycia.textContent = `Etap ${test.etap} z 3 · ${test.etykieta}`;

    const pasywna = test.pasywna || null;
    const lacznie = test.lacznie || null;
    const wartosc = (liczba, miejsca = 2) =>
      liczba === null || liczba === undefined ? '—' : formatuj(liczba, miejsca);
    const statusLaczny = lacznie
      ? lacznie.zywa
        ? 'żywa'
        : String(lacznie.status || '').split('_').join(' ')
      : '—';
    const pola = [
      ['EAR (oczy)', wartosc(test.ear)],
      ['Obrót głowy', wartosc(test.yaw)],
      ['Próg mrugnięcia', `${wartosc(test.ear_zamkniete)}–${wartosc(test.ear_otwarte)}`],
      ['Próg obrotu', wartosc(test.prog_obrotu)],
      ['Ocena pasywna', pasywna ? formatujProcent(pasywna.wynik) : '—'],
      ['Decyzja łączna', statusLaczny],
    ];
    el.cechyTestZycia.innerHTML = pola
      .map(
        ([nazwa, wartoscPola]) =>
          '<div class="col-6"><div class="text-muted">' +
          `${escapeHtml(nazwa)}</div>` +
          `<div class="text-mono fw-semibold">${escapeHtml(wartoscPola)}</div></div>`,
      )
      .join('');

    const opis = [];
    if (lacznie && lacznie.opis) {
      opis.push(lacznie.opis);
    }
    if (pasywna) {
      opis.push(
        `Pasywna heurystyka: ${pasywna.decyzja} (${formatujProcent(pasywna.wynik)}).`,
      );
    }
    if (test.czas_s != null) {
      opis.push(`Czas testu: ${formatuj(test.czas_s, 1)} s.`);
    }
    el.decyzjaTestZycia.textContent = opis.join(' ');
    el.btnResetTestZycia.disabled = !aktywne;
  }

  // ------------------------------------------------ kontrola dostępu (krok 14)
  function etykietaDecyzjiKontroli(decyzja) {
    if (decyzja && decyzja.etykieta) {
      return decyzja.etykieta;
    }
    return decyzja && decyzja.dostep ? 'DOSTĘP PRZYZNANY' : 'ODMOWA';
  }

  function renderKontrole(dane) {
    const aktywne = Boolean(dane && dane.dziala && dane.tryb === 'kontrola');
    const decyzje =
      aktywne && dane.decyzje_aktualne && Array.isArray(dane.decyzje)
        ? dane.decyzje
        : [];

    if (!aktywne) {
      el.badgeKontroli.textContent = '—';
      el.badgeKontroli.className = 'badge text-bg-secondary ms-auto';
      el.decyzjaKontroli.textContent = '—';
      el.decyzjaKontroli.className = 'kontrola-wynik';
      el.szczegolyKontroli.textContent =
        'Uruchom podgląd, aby zobaczyć decyzję dla każdej twarzy w kadrze.';
      el.listaDecyzjiKontroli.innerHTML = '';
      return;
    }

    if (!decyzje.length) {
      el.badgeKontroli.textContent = 'Brak twarzy';
      el.badgeKontroli.className = 'badge text-bg-secondary ms-auto';
      el.decyzjaKontroli.textContent = 'Czekam na twarz';
      el.decyzjaKontroli.className = 'kontrola-wynik';
      el.szczegolyKontroli.textContent =
        'Ustaw twarz przodem do kamery. Decyzja pojawi się po analizie klatki.';
      el.listaDecyzjiKontroli.innerHTML = '';
      return;
    }

    const pierwsza = decyzje[0];
    const dostep = Boolean(pierwsza.dostep);
    el.badgeKontroli.textContent = dostep ? 'Dostęp przyznany' : 'Odmowa';
    el.badgeKontroli.className = `badge ms-auto ${
      dostep ? 'text-bg-success' : 'text-bg-danger'
    }`;
    el.decyzjaKontroli.textContent = etykietaDecyzjiKontroli(pierwsza);
    el.decyzjaKontroli.className = `kontrola-wynik ${
      dostep ? 'przyznany' : 'odmowa'
    }`;

    const czesci = [];
    if (pierwsza.osoba) {
      czesci.push(`Osoba: ${pierwsza.osoba}`);
    }
    if (pierwsza.podobienstwo != null) {
      czesci.push(`podobieństwo ${formatujProcent(pierwsza.podobienstwo)}`);
    }
    if (pierwsza.zycie_wynik != null) {
      czesci.push(
        `życie ${formatujProcent(pierwsza.zycie_wynik)} ` +
          `(próg ${formatujProcent(pierwsza.zycie_prog)})`,
      );
    }
    el.szczegolyKontroli.textContent = czesci.join(' · ');

    el.listaDecyzjiKontroli.innerHTML = decyzje
      .map((decyzja, indeks) => {
        const klasa = decyzja.dostep ? 'przyznany' : 'odmowa';
        return (
          `<div class="kontrola-decyzja ${klasa}">` +
          `<strong>Twarz ${indeks + 1}: ${escapeHtml(decyzja.osoba || '?')}</strong> ` +
          `<span class="text-muted">${escapeHtml(etykietaDecyzjiKontroli(decyzja))}</span>` +
          `<div class="text-muted">${escapeHtml(decyzja.powod || '')}</div>` +
          '</div>'
        );
      })
      .join('');
  }

  function zastosujPolitykeKontroli(polityka) {
    if (!polityka || typeof polityka !== 'object') {
      return;
    }
    stan.kontrolaPolityka = polityka;
    const metoda = polityka.metoda_zycia || 'fuzja';
    const radia = {
      heurystyka: el.metodaKontroliHeurystyka,
      uczony: el.metodaKontroliUczony,
      fuzja: el.metodaKontroliFuzja,
    };
    if (radia[metoda]) {
      radia[metoda].checked = true;
    }

    el.wymagajZyciaKontroli.checked = polityka.wymagaj_zycia !== false;
    const prog = Number(polityka.prog_zycia ?? 0.55);
    el.progKontroli.value = String(prog);
    el.progKontroliWartosc.textContent = formatuj(prog, 2);
    const minPodobienstwo = Number(polityka.min_podobienstwo ?? 0.5);
    el.minPodobienstwoKontroli.value = String(minPodobienstwo);
    el.minPodobienstwoKontroliWartosc.textContent = formatuj(minPodobienstwo, 2);

    el.badgePolitykiKontroli.textContent =
      `${metoda} · próg ${formatuj(prog, 2)}`;
    el.statusPolitykiKontroli.textContent = polityka.zapisano
      ? `Zapisano: ${String(polityka.zapisano).replace('T', ' ')}.`
      : 'Wczytano politykę domyślną.';
  }

  async function wczytajPolitykeKontroli() {
    const dane = await pobierz('/api/kontrola/polityka');
    zastosujPolitykeKontroli(dane.polityka || {});
  }

  async function zapiszPolitykeKontroli() {
    const wybrana = document.querySelector(
      'input[name="metodaKontroli"]:checked',
    );
    const dane = {
      metoda_zycia: wybrana ? wybrana.value : 'fuzja',
      prog_zycia: Number.parseFloat(el.progKontroli.value),
      min_podobienstwo: Number.parseFloat(el.minPodobienstwoKontroli.value),
      wymagaj_zycia: el.wymagajZyciaKontroli.checked,
    };
    el.btnZapiszPolitykeKontroli.disabled = true;
    try {
      const odpowiedz = await wyslij('/api/kontrola/polityka', dane);
      zastosujPolitykeKontroli(odpowiedz.polityka || dane);
      pokazInfo('Zapisano politykę kontroli dostępu.');
    } catch (blad) {
      pokazBlad(blad.message);
    } finally {
      el.btnZapiszPolitykeKontroli.disabled = false;
    }
  }

  function renderAudytKontroli(dane) {
    stan.kontrolaAudyt = dane;
    if (!dane || dane.dostepny === false) {
      el.badgeAudytuKontroli.textContent = '0';
      el.audytKontroliInfo.textContent =
        (dane && dane.komunikat) || 'Audyt nie jest podłączony.';
      el.audytKontroliStatystyki.textContent = '—';
      el.tabelaAudytuKontroli.innerHTML =
        '<tr><td colspan="5" class="text-muted small">Brak wpisów.</td></tr>';
      return;
    }

    const status = dane.status || {};
    const wpisy = Array.isArray(dane.ostatnie) ? dane.ostatnie : [];
    el.badgeAudytuKontroli.textContent = String(status.liczba_wpisow ?? 0);
    el.audytKontroliInfo.textContent =
      `Plik: ${status.plik || '—'} · wpisy: ${status.liczba_wpisow ?? 0} ` +
      `(dzisiaj: ${status.liczba_dzis ?? 0}) · retencja: ${status.retencja_dni ?? 90} dni.`;
    const statystyki = status.statystyki_dzis || {};
    el.audytKontroliStatystyki.textContent =
      `Dzisiaj: przyznane=${statystyki.przyznane ?? 0}, ` +
      `nieznana=${statystyki.odrzucone_nieznana ?? 0}, ` +
      `atak=${statystyki.odrzucone_atak ?? 0}, ` +
      `niepewne=${statystyki.odrzucone_niepewne ?? 0}.`;

    if (!wpisy.length) {
      el.tabelaAudytuKontroli.innerHTML =
        '<tr><td colspan="5" class="text-muted small">Brak wpisów.</td></tr>';
      return;
    }

    el.tabelaAudytuKontroli.innerHTML = wpisy
      .map((wpis) => {
        const dostep = Boolean(wpis.dostep);
        const podobienstwo =
          wpis.podobienstwo == null
            ? '—'
            : formatujProcent(wpis.podobienstwo);
        const zycie =
          wpis.zycie_wynik == null ? '—' : formatujProcent(wpis.zycie_wynik);
        const etykieta =
          wpis.status === 'przyznany'
            ? 'Dostęp'
            : wpis.status === 'odrzucony_atak'
              ? 'Atak'
              : wpis.status === 'odrzucony_nieznana'
                ? 'Nieznana'
                : 'Niepewny';
        return (
          '<tr>' +
          `<td class="ps-3 text-nowrap">${escapeHtml(godzina(wpis.czas))}</td>` +
          `<td>${escapeHtml(wpis.osoba || '?')}</td>` +
          `<td><span class="badge ${dostep ? 'text-bg-success' : 'text-bg-danger'}">${etykieta}</span></td>` +
          `<td class="text-end">${podobienstwo}</td>` +
          `<td class="text-end">${zycie}</td>` +
          '</tr>'
        );
      })
      .join('');
  }

  async function odswiezAudytKontroli() {
    try {
      const dane = await pobierz('/api/kontrola/audyt?limit=20');
      renderAudytKontroli(dane);
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  async function odswiezKontrole() {
    try {
      const [polityka, audyt] = await Promise.all([
        pobierz('/api/kontrola/polityka'),
        pobierz('/api/kontrola/audyt?limit=20'),
      ]);
      zastosujPolitykeKontroli(polityka.polityka || {});
      renderAudytKontroli(audyt);
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  async function wyczyscAudytKontroli() {
    const potwierdzenie = el.poleWyczyscAudytKontroli.value.trim();
    if (!potwierdzenie) {
      pokazBlad('Wpisz WYCZYSC, aby potwierdzić usunięcie audytu.');
      return;
    }
    el.btnWyczyscAudytKontroli.disabled = true;
    try {
      const dane = await wyslij('/api/kontrola/audyt/wyczysc', {
        potwierdzenie,
      });
      el.poleWyczyscAudytKontroli.value = '';
      pokazInfo(`Usunięto ${dane.usunieto ?? 0} wpisów audytu.`);
      await odswiezAudytKontroli();
    } catch (blad) {
      pokazBlad(blad.message);
    } finally {
      el.btnWyczyscAudytKontroli.disabled = false;
    }
  }

  async function resetujTestZycia() {
    try {
      const dane = await wyslij('/api/test-zycia/reset', {});
      stan.ostatniTestZycia = 'reset';
      if (dane.status) {
        stan.status = dane.status;
        zastosujStatus(dane.status);
      }
      pokazInfo('Aktywny test życia zaczyna się od nowa.');
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  async function zapiszProbowkeZycia(klasa) {
    const grupa = el.grupaProbek ? el.grupaProbek.value.trim() : '';
    if (grupa) {
      try {
        localStorage.setItem('grupaProbek', grupa);
      } catch (blad) {
        // Prywatny tryb przeglądarki może blokować localStorage - nie szkodzi.
      }
    }
    try {
      const dane = await wyslij('/api/antyspoofing/zapisz', { klasa, grupa });
      renderProbkiZycia(dane.zbior);
      const opisGrupy = dane.probka && dane.probka.grupa
        ? ` (grupa: ${dane.probka.grupa})`
        : '';
      pokazInfo(
        klasa === 'zywe'
          ? `Zapisano próbkę żywej twarzy${opisGrupy}.`
          : `Zapisano próbkę ataku${opisGrupy}.`,
      );
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  async function ustawProgZycia() {
    const prog = Number.parseFloat(el.progZycia.value);
    if (Number.isNaN(prog)) {
      return;
    }
    el.progZyciaWartosc.textContent = formatuj(prog, 2);
    try {
      const dane = await wyslij('/api/antyspoofing/prog', { prog });
      el.progZyciaWartosc.textContent = formatuj(dane.prog_zycia, 2);
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  async function ustawProgTestZycia() {
    const prog = Number.parseFloat(el.progTestZycia.value);
    if (Number.isNaN(prog)) {
      return;
    }
    el.progTestZyciaWartosc.textContent = formatuj(prog, 2);
    try {
      const dane = await wyslij('/api/antyspoofing/prog', { prog });
      el.progTestZyciaWartosc.textContent = formatuj(dane.prog_zycia, 2);
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  async function ocenZbiorZycia() {
    if (stan.ocenaZycia) {
      return;
    }
    stan.ocenaZycia = true;
    el.btnOcenZycie.disabled = true;
    el.statusOcenyZycia.textContent =
      'Oceniam zbiór… To może potrwać kilka sekund (zależnie od liczby zdjęć).';
    el.alertZycia.classList.add('d-none');

    try {
      const dane = await wyslij('/api/antyspoofing/ocen', {
        prog: Number.parseFloat(el.progZycia.value),
      });
      renderRaportZycia(dane.raport);
      pokazInfo('Gotowe — raport i wykresy zapisano w models/antyspoofing.');
    } catch (blad) {
      el.alertZycia.textContent = blad.message;
      el.alertZycia.classList.remove('d-none');
    } finally {
      stan.ocenaZycia = false;
      await odswiezProbkiZycia();
    }
  }

  async function odswiezRaportZycia() {
    try {
      const dane = await pobierz('/api/antyspoofing/raport');
      const znacznik = `${dane.mtime || 0}:${dane.dostepny}`;
      if (znacznik === stan.czasRaportuZycia && stan.raportZycia) {
        return;
      }
      stan.czasRaportuZycia = znacznik;
      renderRaportZycia(dane);
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  function renderRaportZycia(dane) {
    if (!dane || !dane.dostepny) {
      stan.raportZycia = null;
      el.badgeOcenyZycia.textContent = 'Brak raportu';
      el.badgeOcenyZycia.className = 'badge text-bg-secondary ms-auto';
      el.dataRaportuZycia.textContent = '—';
      el.podsumowanieZycia.innerHTML =
        `<span class="text-muted">${escapeHtml(
          (dane && dane.komunikat) ||
            'Brak raportu — zbierz próbki i kliknij „Oceń zbiór”.',
        )}</span>`;
      el.tabelaMetrykZycia.innerHTML =
        '<tr><td colspan="3" class="text-muted small">Brak danych.</td></tr>';
      el.tabelaProgowZycia.innerHTML =
        '<tr><td colspan="4" class="text-muted small">Brak danych.</td></tr>';
      el.wykresyZycia.innerHTML =
        '<div class="col-12 text-muted small">Wykresy pojawią się po ocenie zbioru.</div>';
      el.bledyZycia.innerHTML =
        '<tr><td colspan="3" class="text-muted small">Brak danych.</td></tr>';
      el.badgeBledowZycia.textContent = '0';
      el.ostrzezeniaZycia.classList.add('d-none');
      return;
    }

    stan.raportZycia = dane;
    const metryki = dane.metryki || {};
    const informacje = dane.dane || {};
    const ci = (metryki.przedzialy_ufnosci || {}).metryki || {};
    const wersja = dane.mtime || Date.now();

    el.badgeOcenyZycia.textContent = 'Raport gotowy';
    el.badgeOcenyZycia.className = 'badge text-bg-success ms-auto';
    el.dataRaportuZycia.textContent = dane.wygenerowano
      ? dane.wygenerowano.replace('T', ' ')
      : '—';

    const karty = [
      ['Accuracy', formatujProcent(metryki.accuracy), formatujCI(ci.accuracy)],
      [
        'FAR',
        formatujProcent(metryki.far),
        `${metryki.zaakceptowane_ataki ?? '—'} ataków · ${formatujCI(ci.far)}`,
      ],
      [
        'FRR',
        formatujProcent(metryki.frr),
        `${metryki.odrzucone_zywe ?? '—'} żywych · ${formatujCI(ci.frr)}`,
      ],
      [
        'EER',
        formatujProcent(metryki.eer),
        `${metryki.prog_eer != null ? `próg ${formatuj(metryki.prog_eer, 2)}` : '—'} · ${formatujCI(ci.eer)}`,
      ],
      [
        'AUC',
        metryki.auc != null ? formatuj(metryki.auc, 3) : '—',
        formatujCI(ci.auc, false),
      ],
    ];

    el.podsumowanieZycia.innerHTML =
      '<div class="row g-2">' +
      karty
        .map(
          ([nazwa, wartosc, dopisek]) =>
            '<div class="col-6 col-xl-4"><div class="border rounded p-2 h-100">' +
            `<div class="text-muted text-uppercase" style="font-size:.65rem;">${nazwa}</div>` +
            `<div class="h5 mb-0 text-mono">${wartosc}</div>` +
            `<div class="text-muted" style="font-size:.7rem;">${dopisek}</div>` +
            '</div></div>',
        )
        .join('') +
      '</div>' +
      `<p class="small text-muted mt-2 mb-0">Próbki: ${informacje.zywe ?? '—'} żywych + ` +
      `${informacje.atak ?? '—'} ataków · próg ${formatuj(metryki.prog, 2)} · ` +
      `czas ${formatuj(dane.czas_s, 1)} s` +
      (informacje.pominiete && informacje.pominiete.length
        ? ` · pominięto ${informacje.pominiete.length} plików`
        : '') +
      '</p>';

    const wierszeMetryk = [
      ['Accuracy', formatujProcent(metryki.accuracy), formatujCI(ci.accuracy)],
      ['FAR (ataki przepuszczone)', formatujProcent(metryki.far), formatujCI(ci.far)],
      ['FRR (żywe odrzucone)', formatujProcent(metryki.frr), formatujCI(ci.frr)],
      ['EER', formatujProcent(metryki.eer), formatujCI(ci.eer)],
      [
        'AUC',
        metryki.auc != null ? formatuj(metryki.auc, 3) : '—',
        formatujCI(ci.auc, false),
      ],
    ];
    el.tabelaMetrykZycia.innerHTML = wierszeMetryk
      .map(
        ([nazwa, wartosc, przedzial]) =>
          '<tr>' +
          `<td class="fw-semibold">${escapeHtml(nazwa)}</td>` +
          `<td class="text-end text-mono">${wartosc}</td>` +
          `<td class="text-end text-muted small">${przedzial}</td>` +
          '</tr>',
      )
      .join('');

    const przebieg = dane.przebieg_progow || [];
    el.tabelaProgowZycia.innerHTML = przebieg.length
      ? przebieg
          .map((wpis) => {
            const aktywny =
              Math.abs(Number(wpis.prog) - Number(metryki.prog)) < 0.001;
            return (
              `<tr class="${aktywny ? 'table-active' : ''}">` +
              `<td class="text-mono">${formatuj(wpis.prog, 2)}</td>` +
              `<td class="text-end text-mono">${formatujProcent(wpis.far)}</td>` +
              `<td class="text-end text-mono">${formatujProcent(wpis.frr)}</td>` +
              `<td class="text-end text-mono">${formatujProcent(wpis.accuracy)}</td>` +
              '</tr>'
            );
          })
          .join('')
      : '<tr><td colspan="4" class="text-muted small">Brak danych.</td></tr>';

    const wykresy = Object.entries(dane.wykresy || {});
    el.wykresyZycia.innerHTML = wykresy.length
      ? wykresy
          .map(([klucz, plik]) => {
            const opis = OPIS_WYKRESOW_ZYCIE[klucz] || klucz;
            const adres = `/api/antyspoofing/wykres/${encodeURIComponent(plik)}?v=${wersja}`;
            return (
              '<div class="col-xl-6"><div class="card h-100 border">' +
              '<div class="card-body p-2">' +
              `<img class="wykres-ewaluacji" src="${adres}" alt="${escapeHtml(opis)}" loading="lazy">` +
              `<div class="small text-muted mt-2 text-center">${escapeHtml(opis)}</div>` +
              '</div></div></div>'
            );
          })
          .join('')
      : '<div class="col-12 text-muted small">Brak wykresów.</div>';

    const bledy = dane.bledy || [];
    el.badgeBledowZycia.textContent = String(bledy.length);
    el.bledyZycia.innerHTML = bledy.length
      ? bledy
          .map((wpis) => {
            const klasa =
              wpis.klasa === 'atak' ? 'text-bg-danger' : 'text-bg-warning';
            return (
              '<tr>' +
              `<td><span class="badge ${klasa}">${escapeHtml(wpis.typ)}</span></td>` +
              `<td class="text-end text-mono">${formatujProcent(wpis.wynik)}</td>` +
              `<td class="small text-truncate" style="max-width: 12rem;" title="${escapeHtml(wpis.plik)}">` +
              `${escapeHtml(wpis.plik)}</td>` +
              '</tr>'
            );
          })
          .join('')
      : '<tr><td colspan="3" class="text-muted small">Brak pomyłek przy tym progu.</td></tr>';

    const ostrzezenia = dane.ostrzezenia || [];
    if (ostrzezenia.length) {
      el.ostrzezeniaZycia.innerHTML =
        '<strong>O czym pamiętać:</strong><ul class="mb-0 ps-3">' +
        ostrzezenia.map((tekst) => `<li>${escapeHtml(tekst)}</li>`).join('') +
        '</ul>';
      el.ostrzezeniaZycia.classList.remove('d-none');
    } else {
      el.ostrzezeniaZycia.classList.add('d-none');
    }
  }

  async function odswiezStatus() {
    if (stan.odswiezanie) {
      return;
    }
    stan.odswiezanie = true;
    try {
      const dane = await pobierz('/api/status');
      const poprzedni = stan.status;
      stan.status = dane;
      zastosujStatus(dane);

      // Zakończone zbieranie: pokazujemy podsumowanie tylko raz.
      if (
        poprzedni &&
        poprzedni.dziala &&
        poprzedni.tryb === 'zbieranie' &&
        !dane.dziala &&
        dane.zapisane > stan.poprzednieZbieranie
      ) {
        stan.poprzednieZbieranie = dane.zapisane;
        if (dane.zapisane > 0) {
          pokazInfo(
            `Zebrano ${dane.zapisane} ${odmianaZdjęć(dane.zapisane)} osoby „${dane.osoba}”. ` +
              'Możesz uruchomić trening.',
          );
        }
      }
    } catch (_) {
      /* pojedyncze nieudane odświeżenie nie powinno zasypywać użytkownika */
    } finally {
      stan.odswiezanie = false;
    }
  }

  // ---------------------------------------------------------------- start
  function nazwaOsobyPoprawna(nazwa) {
    return /^[A-Za-z0-9_-]+$/.test(nazwa);
  }

  function aktualizujLicznikZbierania(dane) {
    const cel = dane.cel || 0;
    const zapisane = dane.zapisane || 0;
    el.licznikZdjec.textContent = cel ? `${zapisane} / ${cel}` : `${zapisane} / bez limitu`;
    const procent = cel > 0 ? Math.min(100, (zapisane / cel) * 100) : 0;
    ustawPostep(el.pasekZbierania, procent);
  }

  async function start() {
    const indeks = Number.parseInt(el.kameraSelect.value, 10);
    if (Number.isNaN(indeks)) {
      pokazBlad('Najpierw wybierz kamerę z listy.');
      return;
    }

    const widok = WIDOKI[stan.widok];
    if (!widok || !widok.kamera) {
      return;
    }

    let daneStartu = {
      kamera: indeks,
      prog: Number.parseFloat(el.prog.value),
      proporcja: Number.parseFloat(el.proporcja.value),
    };

    let adres = '/api/start';

    if (widok.tryb === 'rozpoznawanie') {
      if (!stan.model || !stan.model.gotowy) {
        pokazBlad('Model rozpoznawania jeszcze się wczytuje.');
        return;
      }
      daneStartu.tryb = 'rozpoznawanie';
      daneStartu.emocje = el.przelacznikEmocji.checked;
    } else if (widok.tryb === 'zbieranie') {
      const osoba = el.osobaNazwa.value.trim();
      if (!nazwaOsobyPoprawna(osoba)) {
        el.osobaNazwa.classList.add('is-invalid');
        pokazBlad('Podaj poprawną nazwę osoby (litery, cyfry, myślnik lub podkreślenie).');
        return;
      }
      el.osobaNazwa.classList.remove('is-invalid');

      const cel = Number.parseInt(el.celZdjec.value, 10) || 0;
      if (cel < 10) {
        el.celZdjec.classList.add('is-invalid');
        pokazBlad('Cel musi wynosić co najmniej 10 zdjęć.');
        return;
      }
      el.celZdjec.classList.remove('is-invalid');

      adres = '/api/zbieranie/start';
      daneStartu.osoba = osoba;
      daneStartu.cel = cel;
      daneStartu.test_trudny = el.testTrudnyZbieranie.checked;
    } else if (widok.tryb === 'antyspoofing') {
      daneStartu.tryb = 'antyspoofing';
      daneStartu.prog_zycia = Number.parseFloat(el.progZycia.value);
      const wybrana = document.querySelector(
        'input[name="metodaZycia"]:checked',
      );
      daneStartu.metoda_zycia = wybrana ? wybrana.value : 'heurystyka';
    } else if (widok.tryb === 'test_zycia') {
      daneStartu.tryb = 'test_zycia';
      daneStartu.prog_zycia = Number.parseFloat(el.progTestZycia.value);
    } else if (widok.tryb === 'kontrola') {
      if (!stan.model || !stan.model.gotowy) {
        pokazBlad('Model rozpoznawania jeszcze się wczytuje.');
        return;
      }
      const wybranaMetoda = document.querySelector(
        'input[name="metodaKontroli"]:checked',
      );
      daneStartu.tryb = 'kontrola';
      daneStartu.metoda_zycia = wybranaMetoda ? wybranaMetoda.value : 'fuzja';
      daneStartu.prog_zycia = Number.parseFloat(el.progKontroli.value);
      daneStartu.wymagaj_zycia = el.wymagajZyciaKontroli.checked;
    } else {
      daneStartu.tryb = 'detekcja';
    }

    stan.zajete = true;
    el.btnStart.disabled = true;
    el.btnStop.disabled = true;
    el.statusText.textContent = 'Uruchamianie kamery…';
    pokazUruchamianie();

    try {
      await wyslij(adres, daneStartu);
      pokazPodglad();
      el.statusText.textContent =
        widok.tryb === 'zbieranie' ? 'Zbieranie zdjęć…' : 'Podgląd działa.';
      stan.poprzednieZbieranie = 0;
      ogloszenie(tlumacz('ogloszenia.kamera.start', 'Kamera uruchomiona.'));
    } catch (blad) {
      pokazBlad(blad.message);
      el.statusText.textContent = 'Nie udało się uruchomić kamery.';
      pokazZatrzymany();
    } finally {
      stan.zajete = false;
      await odswiezStatus();
    }
  }

  async function stop(pokazKomunikat = true) {
    stan.zajete = true;
    el.btnStop.disabled = true;
    el.statusText.textContent = 'Zatrzymywanie…';
    try {
      await wyslij('/api/stop');
      if (pokazKomunikat) {
        el.statusText.textContent = 'Zatrzymano.';
        ogloszenie(tlumacz('ogloszenia.kamera.stop', 'Kamera zatrzymana.'));
      }
    } catch (blad) {
      pokazBlad(blad.message);
    } finally {
      stan.zajete = false;
      pokazZatrzymany();
      await odswiezStatus();
      if (czyWidokKamery() && !blokadaStartu()) {
        el.statusText.textContent = 'Gotowe.';
      }
    }
  }

  function blokadaStartu() {
    return (
      (stan.widok === 'rozpoznawanie' || stan.widok === 'kontrola-dostepu') &&
      !(stan.model && stan.model.gotowy)
    );
  }

  // ---------------------------------------------------------------- model
  function renderModel() {
    const model = stan.model;
    if (!model) {
      el.modelBadge.textContent = '—';
      el.modelBadge.className = 'badge text-bg-secondary';
      return;
    }

    if (model.ladowanie) {
      el.modelBadge.textContent = 'Wczytywanie…';
      el.modelBadge.className = 'badge text-bg-warning';
      el.modelInfo.textContent = 'Wczytywanie sieci i wzorców. To może potrwać kilka sekund.';
    } else if (model.gotowy) {
      el.modelBadge.textContent = 'Gotowy';
      el.modelBadge.className = 'badge text-bg-success';
      el.modelInfo.textContent =
        `Wzorce dla ${model.liczba_osob} ` +
        `${model.liczba_osob === 1 ? 'osoby' : 'osób'} · urządzenie: ${model.urzadzenie || 'cpu'}.`;
    } else if (model.blad) {
      el.modelBadge.textContent = 'Brak modelu';
      el.modelBadge.className = 'badge text-bg-danger';
      el.modelInfo.textContent = model.blad;
    } else {
      el.modelBadge.textContent = 'Nieaktywny';
      el.modelBadge.className = 'badge text-bg-secondary';
      el.modelInfo.textContent = 'Model nie został jeszcze wczytany.';
    }

    const osoby = model.osoby || [];
    el.listaOsobModelu.innerHTML = osoby.length
      ? osoby
          .map((osoba) => `<span class="badge text-bg-light border">${escapeHtml(osoba)}</span>`)
          .join('')
      : '<span class="text-muted">Brak wytrenowanych osób — uruchom trening.</span>';

    const emocjeDostepne = Boolean(model.emocje_dostepne);
    el.przelacznikEmocji.disabled = !emocjeDostepne;
    if (!emocjeDostepne) {
      el.przelacznikEmocji.checked = false;
      el.modelInfo.textContent += ' Model emocji nie jest dostępny.';
    } else {
      el.przelacznikEmocji.checked = Boolean(model.emocje_wlaczone);
    }

    el.korektaProgu.value = String(model.korekta_progu || 0);
    el.korektaProguWartosc.textContent = formatuj(el.korektaProgu.value, 2);

    // Gdy model właśnie się wczytał (albo zmienił stan), odświeżamy
    // podpowiedź na zatrzymanym podglądzie - inaczej zostałby tekst
    // "Wczytywanie modelu..." mimo gotowego silnika.
    if (
      stan.widok === 'rozpoznawanie' &&
      !(stan.status && stan.status.dziala) &&
      !el.video.hasAttribute('src')
    ) {
      el.placeholderText.textContent = opisZatrzymania();
    }
  }

  async function odswiezModel() {
    try {
      stan.model = await pobierz('/api/model');
      renderModel();
      zastosujStatus(stan.status || {});
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  async function zapewnijModel() {
    await odswiezModel();
    if (stan.model && !stan.model.gotowy && !stan.model.ladowanie) {
      try {
        await wyslij('/api/model/przygotuj');
      } catch (blad) {
        pokazBlad(blad.message);
      }
      await odswiezModel();
    }
  }

  async function przelaczEmocje() {
    const wlaczone = el.przelacznikEmocji.checked;
    try {
      const dane = await wyslij('/api/model/emocje', { wlaczone });
      stan.model = dane.status;
      renderModel();
      pokazInfo(wlaczone ? 'Włączono wykrywanie emocji.' : 'Wyłączono wykrywanie emocji.');
    } catch (blad) {
      el.przelacznikEmocji.checked = !wlaczone;
      pokazBlad(blad.message);
    }
  }

  async function ustawKorekte() {
    el.korektaProguWartosc.textContent = formatuj(el.korektaProgu.value, 2);
    try {
      const dane = await wyslij('/api/model/korekta', {
        korekta: Number.parseFloat(el.korektaProgu.value),
      });
      stan.model = dane.status;
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  // ------------------------------------------------------------- trening
  function opisCzasu(sekundy) {
    const s = Math.max(0, Math.round(Number(sekundy) || 0));
    const minuty = Math.floor(s / 60);
    const reszta = s % 60;
    return `${minuty}:${String(reszta).padStart(2, '0')}`;
  }

  const POLA_TRENINGU = [
    'urzadzenieTreningu',
    'batchTreningu',
    'marginesTreningu',
    'wariantyTreningu',
    'maksWzorcowTreningu',
    'workersTreningu',
  ];
  const NAZWY_PRESETOW_TRENINGU = {
    auto: 'Automatyczny',
    cpu: 'CPU',
    gpu: 'GPU',
    manual: 'Własny',
  };
  const POLA_ANTYSPOOFINGU = [
    'iteracjeAntyspoofingu',
    'alfaAntyspoofingu',
    'tempoAntyspoofingu',
    'augmentacjaAntyspoofingu',
    'seedAntyspoofingu',
    'bootstrapAntyspoofingu',
  ];
  const NAZWY_PRESETOW_ANTYSPOOFINGU = {
    domyslny: 'Domyślny',
    szybki: 'Szybki',
    dokladny: 'Dokładny',
    manual: 'Własny',
  };
  let ciszaUstawien = false;

  function numerCalkowity(wartosc) {
    return Number.parseInt(String(wartosc), 10);
  }

  function numerZmiennoprzecinkowy(wartosc) {
    return Number.parseFloat(String(wartosc).replace(',', '.'));
  }

  function zbierzUstawieniaTreningu() {
    return {
      urzadzenie: el.urzadzenieTreningu.value,
      batch_size: numerCalkowity(el.batchTreningu.value),
      margines_bezpieczenstwa: numerZmiennoprzecinkowy(el.marginesTreningu.value),
      warianty_jasnosci: el.wariantyTreningu.value,
      maks_wzorcow_na_jasnosc: numerCalkowity(el.maksWzorcowTreningu.value),
      liczba_workerow: numerCalkowity(el.workersTreningu.value),
    };
  }

  function wypelnijUstawieniaTreningu(ustawienia) {
    if (!ustawienia) {
      return;
    }
    ciszaUstawien = true;
    el.urzadzenieTreningu.value = ustawienia.urzadzenie || 'auto';
    el.batchTreningu.value = ustawienia.batch_size;
    el.marginesTreningu.value = ustawienia.margines_bezpieczenstwa;
    el.wariantyTreningu.value = (ustawienia.warianty_jasnosci || []).join(',');
    el.maksWzorcowTreningu.value = ustawienia.maks_wzorcow_na_jasnosc;
    el.workersTreningu.value = ustawienia.liczba_workerow;
    ciszaUstawien = false;
  }

  function oznaczPresetTreningu(nazwa, opis) {
    const etykieta = NAZWY_PRESETOW_TRENINGU[nazwa] || nazwa;
    el.badgePresetuTreningu.textContent = etykieta;
    el.badgePresetuTreningu.className =
      nazwa === 'manual'
        ? 'badge text-bg-secondary ms-auto'
        : 'badge text-bg-info ms-auto';
    if (opis) {
      el.opisPresetuTreningu.textContent = opis;
    }
  }

  function zastosujPresetTreningu(nazwa) {
    if (nazwa === 'manual') {
      el.presetTreningu.value = 'manual';
      oznaczPresetTreningu('manual', 'Własny: wszystkie wartości ustawiasz ręcznie.');
      return;
    }
    const preset =
      stan.presetyTreningu &&
      stan.presetyTreningu.presety &&
      stan.presetyTreningu.presety[nazwa];
    if (!preset) {
      return;
    }
    el.presetTreningu.value = nazwa;
    wypelnijUstawieniaTreningu(preset.ustawienia);
    oznaczPresetTreningu(nazwa, preset.opis);
  }

  function oznaczReczneUstawieniaTreningu() {
    if (ciszaUstawien) {
      return;
    }
    el.presetTreningu.value = 'manual';
    oznaczPresetTreningu('manual', 'Własny: wszystkie wartości ustawiasz ręcznie.');
  }

  async function wczytajPresetyTreningu() {
    if (stan.presetyTreningu) {
      return;
    }
    try {
      stan.presetyTreningu = await pobierz('/api/trening/ustawienia');
      const wybrany = el.presetTreningu.value || 'auto';
      if (wybrany !== 'manual') {
        zastosujPresetTreningu(wybrany);
      } else {
        oznaczPresetTreningu('manual', 'Własny: wszystkie wartości ustawiasz ręcznie.');
      }
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  function ustawPolaTreninguAktywne(aktywne) {
    el.presetTreningu.disabled = !aktywne;
    POLA_TRENINGU.forEach((klucz) => {
      if (el[klucz]) {
        el[klucz].disabled = !aktywne;
      }
    });
  }

  function zbierzUstawieniaAntyspoofingu() {
    return {
      iteracje: numerCalkowity(el.iteracjeAntyspoofingu.value),
      alfa: numerZmiennoprzecinkowy(el.alfaAntyspoofingu.value),
      tempo: numerZmiennoprzecinkowy(el.tempoAntyspoofingu.value),
      augmentacja: numerCalkowity(el.augmentacjaAntyspoofingu.value),
      seed: numerCalkowity(el.seedAntyspoofingu.value),
      n_bootstrap: numerCalkowity(el.bootstrapAntyspoofingu.value),
    };
  }

  function wypelnijUstawieniaAntyspoofingu(ustawienia) {
    if (!ustawienia) {
      return;
    }
    ciszaUstawien = true;
    el.iteracjeAntyspoofingu.value = ustawienia.iteracje;
    el.alfaAntyspoofingu.value = ustawienia.alfa;
    el.tempoAntyspoofingu.value = ustawienia.tempo;
    el.augmentacjaAntyspoofingu.value = ustawienia.augmentacja;
    el.seedAntyspoofingu.value = ustawienia.seed;
    el.bootstrapAntyspoofingu.value = ustawienia.n_bootstrap;
    ciszaUstawien = false;
  }

  function zastosujPresetAntyspoofingu(nazwa) {
    if (nazwa === 'manual') {
      el.presetAntyspoofingu.value = 'manual';
      el.opisPresetuAntyspoofingu.textContent =
        'Własny: wszystkie wartości ustawiasz ręcznie.';
      return;
    }
    const preset =
      stan.presetyAntyspoofingu &&
      stan.presetyAntyspoofingu.presety &&
      stan.presetyAntyspoofingu.presety[nazwa];
    if (!preset) {
      return;
    }
    el.presetAntyspoofingu.value = nazwa;
    wypelnijUstawieniaAntyspoofingu(preset.ustawienia);
    el.opisPresetuAntyspoofingu.textContent = preset.opis || '';
  }

  function oznaczReczneUstawieniaAntyspoofingu() {
    if (ciszaUstawien) {
      return;
    }
    el.presetAntyspoofingu.value = 'manual';
    el.opisPresetuAntyspoofingu.textContent =
      'Własny: wartości ustawione ręcznie.';
  }

  async function wczytajPresetyAntyspoofingu() {
    if (stan.presetyAntyspoofingu) {
      return;
    }
    try {
      stan.presetyAntyspoofingu = await pobierz(
        '/api/antyspoofing/trening/ustawienia',
      );
      const wybrany = el.presetAntyspoofingu.value || 'domyslny';
      if (wybrany !== 'manual') {
        zastosujPresetAntyspoofingu(wybrany);
      }
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  function ustawPolaAntyspoofinguAktywne(aktywne) {
    el.presetAntyspoofingu.disabled = !aktywne;
    POLA_ANTYSPOOFINGU.forEach((klucz) => {
      if (el[klucz]) {
        el[klucz].disabled = !aktywne;
      }
    });
  }

  // ------------------------------------------------------------- sandbox
  function renderSandboxStatus(dane) {
    if (!dane) {
      return;
    }
    const zdjecia = dane.liczba_zdjec || 0;
    const osoby = dane.liczba_osob || 0;
    el.sandboxStatus.textContent = zdjecia
      ? `Dane: ${zdjecia} zdjęć, ${osoby} syntetycznych osób. Katalog: ${dane.katalog || 'data/sandbox'}`
      : 'Brak wygenerowanych danych. Kliknij „Wygeneruj dane”.';
    if (dane.raport) {
      renderSandboxRaport(dane.raport);
    }
    if (dane.macierz) {
      el.sandboxMacierz.src = `/api/sandbox/macierz.png?t=${Date.now()}`;
      el.sandboxMacierz.classList.remove('d-none');
    } else {
      el.sandboxMacierz.classList.add('d-none');
      el.sandboxMacierz.removeAttribute('src');
    }
    if (dane.raport_embeddingi) {
      renderSandboxEmbeddingi(dane.raport_embeddingi);
    }
    if (dane.embeddingi_png) {
      el.sandboxEmbeddingiObraz.src = `/api/sandbox/embeddingi.png?t=${Date.now()}`;
      el.sandboxEmbeddingiObraz.classList.remove('d-none');
    } else {
      el.sandboxEmbeddingiObraz.classList.add('d-none');
      el.sandboxEmbeddingiObraz.removeAttribute('src');
    }
  }

  function renderSandboxEmbeddingi(raport) {
    if (!raport) {
      return;
    }
    el.sandboxEmbeddingiStatus.textContent =
      `Źródło: ${raport.zrodlo} · ${raport.liczba_zdjec} zdjęć, ` +
      `${raport.liczba_osob} osób`;
    const wiersze = [
      ['Metoda', String(raport.metoda || '').toUpperCase()],
      ['Accuracy 1-NN', formatujProcent(raport.accuracy_1nn_loo)],
      ['Pomyłki', raport.liczba_pomylek],
    ];
    el.sandboxEmbeddingiTabela.innerHTML = wiersze
      .map(
        ([nazwa, wartosc]) =>
          `<tr><th class="small text-muted fw-normal">${nazwa}</th>` +
          `<td class="text-end">${wartosc}</td></tr>`,
      )
      .join('');
    el.sandboxEmbeddingiOpis.textContent = raport.uwaga || '';
  }

  async function uruchomEmbeddingiSandbox() {
    el.btnSandboxEmbeddingi.disabled = true;
    try {
      const dane = await wyslij('/api/sandbox/lab3', {});
      renderSandboxStatus(dane.status);
      if (dane.raport) {
        renderSandboxEmbeddingi(dane.raport);
      }
      pokazInfo('Wizualizacja cech gotowa.');
    } catch (blad) {
      pokazBlad(blad.message);
    } finally {
      el.btnSandboxEmbeddingi.disabled = false;
    }
  }

  function renderSandboxRaport(raport) {
    if (!raport) {
      return;
    }
    el.sandboxPodsumowanie.textContent =
      `Accuracy ${formatujProcent(raport.accuracy)} · ` +
      `precyzja ${formatujProcent(raport.precision_okulary)} · ` +
      `recall ${formatujProcent(raport.recall_okulary)} · ` +
      `F1 ${formatujProcent(raport.f1_okulary)}`;
    const wiersze = [
      ['Podział', raport.podzial || '—'],
      ['Zdjęcia / osoby', `${raport.liczba_zdjec} / ${raport.liczba_osob}`],
      ['Train / test', `${raport.liczba_train} / ${raport.liczba_test}`],
      ['Accuracy', formatujProcent(raport.accuracy)],
      ['Precision (okulary)', formatujProcent(raport.precision_okulary)],
      ['Recall (okulary)', formatujProcent(raport.recall_okulary)],
      ['F1 (okulary)', formatujProcent(raport.f1_okulary)],
    ];
    el.sandboxTabela.innerHTML = wiersze
      .map(
        ([nazwa, wartosc]) =>
          `<tr><th class="small text-muted fw-normal">${nazwa}</th>` +
          `<td class="text-end">${wartosc}</td></tr>`,
      )
      .join('');
    if (raport.uwaga) {
      el.sandboxAlert.textContent = raport.uwaga;
    }
  }

  async function odswiezSandbox() {
    try {
      const dane = await pobierz('/api/sandbox/status');
      renderSandboxStatus(dane);
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  async function generujSandbox() {
    el.btnSandboxGeneruj.disabled = true;
    el.btnSandboxLab.disabled = true;
    try {
      const dane = await wyslij('/api/sandbox/generuj', {
        osoby: numerCalkowity(el.sandboxOsoby.value),
        zdjec_na_osobe: numerCalkowity(el.sandboxZdjec.value),
        seed: numerCalkowity(el.sandboxSeed.value),
        rozmiar: numerCalkowity(el.sandboxRozmiar.value),
      });
      renderSandboxStatus(dane.status);
      pokazInfo('Dane syntetyczne wygenerowane.');
    } catch (blad) {
      pokazBlad(blad.message);
    } finally {
      el.btnSandboxGeneruj.disabled = false;
      el.btnSandboxLab.disabled = false;
    }
  }

  async function uruchomLabSandbox() {
    el.btnSandboxGeneruj.disabled = true;
    el.btnSandboxLab.disabled = true;
    try {
      const dane = await wyslij('/api/sandbox/lab', {});
      renderSandboxStatus(dane.status);
      if (dane.raport) {
        renderSandboxRaport(dane.raport);
      }
      pokazInfo('Lab 01 zakończony.');
    } catch (blad) {
      pokazBlad(blad.message);
    } finally {
      el.btnSandboxGeneruj.disabled = false;
      el.btnSandboxLab.disabled = false;
    }
  }

  // ------------------------------------------------------ próg decyzyjny
  async function odswiezProg() {
    const prog = Number.parseFloat(el.progSymulacji.value);
    const separacja = Number.parseFloat(el.separacjaSymulacji.value);
    try {
      const dane = await pobierz(
        `/api/prog/symulacja?prog=${prog}&separacja=${separacja}&seed=42`,
      );
      renderProg(dane);
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  function renderProg(dane) {
    el.symFar.textContent = formatujProcent(dane.far);
    el.symFrr.textContent = formatujProcent(dane.frr);
    el.symAccuracy.textContent = formatujProcent(dane.accuracy);
    el.symEer.textContent = formatujProcent(dane.eer);
    const wiersze = [
      ['TP — swoi poprawnie wpuszczeni', dane.tp],
      ['FN — swoi odrzuceni (FRR)', dane.fn],
      ['FP — obcy wpuszczeni (FAR)', dane.fp],
      ['TN — obcy poprawnie odrzuceni', dane.tn],
      ['EER', formatujProcent(dane.eer)],
    ];
    el.symTabela.innerHTML = wiersze
      .map(
        ([nazwa, wartosc]) =>
          `<tr><th class="small text-muted fw-normal">${nazwa}</th>` +
          `<td class="text-end">${wartosc}</td></tr>`,
      )
      .join('');
    el.symOpis.textContent = dane.uwaga || '';
    rysujHistogram(dane);
  }

  function rysujHistogram(dane) {
    const canvas = el.symCanvas;
    if (!canvas || !canvas.getContext) {
      return;
    }
    const ctx = canvas.getContext('2d');
    const w = canvas.width;
    const h = canvas.height;
    const margines = 24;
    const plotW = w - 2 * margines;
    const plotH = h - 2 * margines;
    ctx.clearRect(0, 0, w, h);

    const swoi = dane.histogram.swoi;
    const obcy = dane.histogram.obcy;
    const maks = Math.max(1, ...swoi, ...obcy);

    ctx.strokeStyle = '#adb5bd';
    ctx.fillStyle = '#6c757d';
    ctx.font = '11px sans-serif';
    ctx.beginPath();
    ctx.moveTo(margines, margines);
    ctx.lineTo(margines, h - margines);
    ctx.lineTo(w - margines, h - margines);
    ctx.stroke();

    const n = swoi.length;
    const szerokoscKoszyka = plotW / n;
    const szerokoscSlupka = szerokoscKoszyka / 2;
    for (let i = 0; i < n; i += 1) {
      const x0 = margines + i * szerokoscKoszyka;
      const hs = (swoi[i] / maks) * plotH;
      const ho = (obcy[i] / maks) * plotH;
      ctx.fillStyle = 'rgba(25, 135, 84, 0.72)';
      ctx.fillRect(x0, h - margines - hs, szerokoscSlupka, hs);
      ctx.fillStyle = 'rgba(220, 53, 69, 0.62)';
      ctx.fillRect(x0 + szerokoscSlupka, h - margines - ho, szerokoscSlupka, ho);
    }

    const tx = margines + dane.prog * plotW;
    ctx.strokeStyle = '#0d6efd';
    ctx.lineWidth = 2;
    ctx.setLineDash([5, 4]);
    ctx.beginPath();
    ctx.moveTo(tx, margines);
    ctx.lineTo(tx, h - margines);
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = '#0d6efd';
    ctx.fillText(`próg ${Number(dane.prog).toFixed(2)}`, Math.min(tx + 4, w - 72), margines + 12);

    ctx.fillStyle = 'rgba(25, 135, 84, 0.9)';
    ctx.fillRect(w - 160, 10, 12, 12);
    ctx.fillStyle = '#212529';
    ctx.fillText('swoi', w - 142, 21);
    ctx.fillStyle = 'rgba(220, 53, 69, 0.9)';
    ctx.fillRect(w - 95, 10, 12, 12);
    ctx.fillStyle = '#212529';
    ctx.fillText('obcy', w - 77, 21);
  }

  // ---------------------------------------------------------------- quiz
  async function wczytajQuizy() {
    try {
      const dane = await pobierz('/api/quiz/lista');
      if (!dane.quizy || !dane.quizy.length) {
        el.quizStatus.textContent = 'Brak quizów.';
        return;
      }
      const wybrany = el.quizSelect.value;
      el.quizSelect.innerHTML = dane.quizy
        .map(
          (quiz) =>
            `<option value="${escapeHtml(quiz.id)}">${escapeHtml(quiz.tytul)} (${escapeHtml(quiz.liczba_pytan)} pytań)</option>`,
        )
        .join('');
      if (wybrany && dane.quizy.some((quiz) => quiz.id === wybrany)) {
        el.quizSelect.value = wybrany;
      }
      if (!stan.quiz.id) {
        el.quizStatus.textContent = 'Wybierz quiz i kliknij „Start”.';
      }
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  async function startQuiz() {
    const id = el.quizSelect.value;
    if (!id) {
      return;
    }
    el.btnQuizStart.disabled = true;
    try {
      const dane = await pobierz(`/api/quiz/${encodeURIComponent(id)}`);
      stan.quiz = {
        id: dane.id,
        tytul: dane.tytul,
        pytania: dane.pytania,
        indeks: 0,
        poprawne: 0,
        bledne: [],
        odpowiedziano: false,
      };
      el.quizStatus.textContent = `Quiz: ${dane.tytul}`;
      el.quizWynik.textContent = '';
      el.quizWynik.classList.add('d-none');
      el.quizIdentyfikator.value = '';
      el.quizIdentyfikatorPole.classList.add('d-none');
      el.btnQuizZapisz.classList.add('d-none');
      el.quizZapisStatus.textContent = '';
      el.quizEksport.classList.add('d-none');
      renderQuizPytanie();
    } catch (blad) {
      pokazBlad(blad.message);
    } finally {
      el.btnQuizStart.disabled = false;
    }
  }

  function renderQuizPytanie() {
    const quiz = stan.quiz;
    const pytanie = quiz.pytania[quiz.indeks];
    if (!pytanie) {
      renderQuizWynik();
      return;
    }
    quiz.odpowiedziano = false;
    el.quizPostep.textContent = `Pytanie ${quiz.indeks + 1} / ${quiz.pytania.length}`;
    el.quizPytanie.textContent = pytanie.pytanie;
    el.quizOdpowiedzi.innerHTML = Object.entries(pytanie.opcje)
      .map(
        ([litera, tekst]) =>
          `<button class="btn btn-outline-secondary btn-sm d-block w-100 text-start mb-2" type="button" data-wybor="${escapeHtml(litera)}"><strong>${escapeHtml(litera)}.</strong> ${escapeHtml(tekst)}</button>`,
      )
      .join('');
    el.quizOdpowiedzi.classList.remove('d-none');
    el.quizFeedback.className = 'alert d-none';
    el.quizFeedback.textContent = '';
    el.btnQuizNastepne.classList.add('d-none');
  }

  async function odpowiedzQuiz(wybor) {
    const quiz = stan.quiz;
    if (!quiz.id || quiz.odpowiedziano) {
      return;
    }
    const pytanie = quiz.pytania[quiz.indeks];
    quiz.odpowiedziano = true;
    try {
      const dane = await wyslij('/api/quiz/odpowiedz', {
        quiz_id: quiz.id,
        pytanie_id: pytanie.id,
        wybor,
      });
      if (dane.poprawna) {
        quiz.poprawne += 1;
      } else {
        quiz.bledne.push(pytanie.id);
      }
      el.quizOdpowiedzi.querySelectorAll('button[data-wybor]').forEach((przycisk) => {
        przycisk.disabled = true;
        if (przycisk.dataset.wybor === dane.poprawna_odpowiedz) {
          przycisk.classList.add('btn-success');
        } else if (przycisk.dataset.wybor === wybor) {
          przycisk.classList.add('btn-danger');
        }
      });
      el.quizFeedback.className = `alert ${
        dane.poprawna ? 'alert-success' : 'alert-danger'
      } mt-2`;
      el.quizFeedback.textContent =
        `${dane.poprawna ? 'Dobrze.' : 'Niepoprawnie.'} ` +
        `Poprawna odpowiedź: ${dane.poprawna_odpowiedz}. ` +
        `${dane.wyjasnienie || ''}`;
      el.btnQuizNastepne.classList.remove('d-none');
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  function nastepneQuizPytanie() {
    stan.quiz.indeks += 1;
    if (stan.quiz.indeks >= stan.quiz.pytania.length) {
      renderQuizWynik();
    } else {
      renderQuizPytanie();
    }
  }

  function renderQuizWynik() {
    const quiz = stan.quiz;
    const total = quiz.pytania.length;
    const procent = total ? Math.round((quiz.poprawne / total) * 100) : 0;
    el.quizPostep.textContent = 'Koniec quizu';
    el.quizPytanie.textContent = '';
    el.quizOdpowiedzi.classList.add('d-none');
    el.quizFeedback.className = 'alert d-none';
    el.btnQuizNastepne.classList.add('d-none');
    el.quizWynik.textContent = `Wynik: ${quiz.poprawne} / ${total} (${procent}%).`;
    el.quizWynik.classList.remove('d-none');
    el.quizIdentyfikatorPole.classList.remove('d-none');
    el.btnQuizZapisz.classList.remove('d-none');
    el.quizEksport.classList.remove('d-none');
    el.quizZapisStatus.textContent =
      'Możesz zapisać wynik lokalnie (identyfikator opcjonalny).';
  }

  async function zapiszQuiz() {
    const quiz = stan.quiz;
    if (!quiz.id) {
      return;
    }
    el.btnQuizZapisz.disabled = true;
    try {
      const dane = await wyslij('/api/quiz/zapisz', {
        quiz_id: quiz.id,
        wynik: quiz.poprawne,
        total: quiz.pytania.length,
        identyfikator: el.quizIdentyfikator.value,
        bledy: quiz.bledne,
      });
      el.quizZapisStatus.textContent =
        `Zapisano: ${dane.rekord.wynik}/${dane.rekord.total} ` +
        `(${dane.rekord.procent}%).`;
      el.btnQuizZapisz.classList.add('d-none');
      el.quizIdentyfikatorPole.classList.add('d-none');
      pokazInfo('Wynik quizu zapisany lokalnie.');
    } catch (blad) {
      pokazBlad(blad.message);
    } finally {
      el.btnQuizZapisz.disabled = false;
    }
  }

  function renderTrening(dane) {
    const [opis, klasa] = OPIS_TRENINGU[dane.stan] || OPIS_TRENINGU.bezczynny;
    el.badgeTreningu.textContent = opis;
    el.badgeTreningu.className = `badge ${klasa}`;
    el.etapTreningu.textContent = dane.etap || 'Gotowy do uruchomienia';
    el.procentTreningu.textContent = `${Math.round(dane.postep || 0)}%`;
    ustawPostep(el.pasekTreningu, dane.postep || 0);

    const trwa = dane.stan === 'dziala';
    el.btnTreningStart.disabled = trwa;
    el.btnTreningStop.disabled = !trwa;
    ustawPolaTreninguAktywne(!trwa);
    el.pasekTreningu.classList.toggle('progress-bar-animated', trwa);
    el.pasekTreningu.classList.toggle('progress-bar-striped', trwa);

    el.czasTreningu.textContent = dane.czas_s ? `Czas: ${opisCzasu(dane.czas_s)}` : '—';

    el.alertTreningu.classList.toggle('d-none', dane.stan !== 'gotowe');
    if (dane.stan === 'gotowe') {
      el.alertTreningu.textContent =
        'Trening zakończony. Wzorce zostały przeładowane — możesz przejść do Rozpoznawania.';
    }

    const bladWidoczny = dane.stan === 'blad' || dane.stan === 'przerwany';
    el.alertTreninguBlad.classList.toggle('d-none', !bladWidoczny);
    if (bladWidoczny) {
      el.alertTreninguBlad.textContent = dane.blad || 'Trening nie został ukończony.';
    }
    oglaszajStanZadania('trening', dane.stan, 'Trening');

    const log = (dane.log || []).join('\n');
    if (log && el.logTreningu.textContent !== log) {
      el.logTreningu.textContent = log;
      el.logTreningu.scrollTop = el.logTreningu.scrollHeight;
    }
  }

  async function odswiezTrening() {
    try {
      const dane = await pobierz('/api/trening/status');
      renderTrening(dane);
      if (dane.stan === 'gotowe') {
        await odswiezModel();
      }
      return dane;
    } catch (blad) {
      pokazBlad(blad.message);
      return null;
    }
  }

  async function startTreningu() {
    el.btnTreningStart.disabled = true;
    try {
      const dane = await wyslij('/api/trening/start', {
        preset: el.presetTreningu.value,
        ustawienia: zbierzUstawieniaTreningu(),
      });
      renderTrening(dane.status);
      el.logTreningu.textContent = 'Uruchamianie…';
      pokazInfo('Trening uruchomiony.');
      await odswiezTrening();
    } catch (blad) {
      pokazBlad(blad.message);
      el.btnTreningStart.disabled = false;
    }
  }

  async function stopTreningu() {
    el.btnTreningStop.disabled = true;
    try {
      await wyslij('/api/trening/stop');
      await odswiezTrening();
      pokazInfo('Trening przerwany.');
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  // ----------------------------------------------------------- ewaluacja
  function renderEwaluacja(dane) {
    const [opis, klasa] = OPIS_EWALUACJI[dane.stan] || OPIS_EWALUACJI.bezczynny;
    el.badgeEwaluacji.textContent = opis;
    el.badgeEwaluacji.className = `badge ms-auto ${klasa}`;
    el.etapEwaluacji.textContent = dane.etap || 'Gotowa do uruchomienia';
    el.procentEwaluacji.textContent = `${Math.round(dane.postep || 0)}%`;
    ustawPostep(el.pasekEwaluacji, dane.postep);

    const trwa = dane.stan === 'dziala';
    el.btnEwaluacjaStart.disabled = trwa;
    el.btnEwaluacjaStop.disabled = !trwa;
    el.pasekEwaluacji.classList.toggle('progress-bar-animated', trwa);
    el.pasekEwaluacji.classList.toggle('progress-bar-striped', trwa);

    el.czasEwaluacji.textContent = dane.czas_s ? `Czas: ${opisCzasu(dane.czas_s)}` : '—';

    el.alertEwaluacji.classList.toggle('d-none', dane.stan !== 'gotowe');
    if (dane.stan === 'gotowe') {
      el.alertEwaluacji.textContent =
        'Ewaluacja zakończona. Raport, wykresy i galeria pomyłek są gotowe.';
    }

    const bladWidoczny = dane.stan === 'blad' || dane.stan === 'przerwany';
    el.alertEwaluacjiBlad.classList.toggle('d-none', !bladWidoczny);
    if (bladWidoczny) {
      el.alertEwaluacjiBlad.textContent =
        dane.blad || 'Ewaluacja nie została ukończona.';
    }
    oglaszajStanZadania('ewaluacja', dane.stan, 'Ewaluacja');

    const log = (dane.log || []).join('\n');
    if (log && el.logEwaluacji.textContent !== log) {
      el.logEwaluacji.textContent = log;
      el.logEwaluacji.scrollTop = el.logEwaluacji.scrollHeight;
    }
  }

  async function odswiezEwaluacje() {
    try {
      const dane = await pobierz('/api/ewaluacja/status');
      renderEwaluacja(dane);
      if (dane.czas_raportu && dane.czas_raportu !== stan.czasRaportu) {
        stan.czasRaportu = dane.czas_raportu;
        await odswiezRaportEwaluacji();
      }
      return dane;
    } catch (blad) {
      pokazBlad(blad.message);
      return null;
    }
  }

  async function startEwaluacji() {
    el.btnEwaluacjaStart.disabled = true;
    try {
      await wyslij('/api/ewaluacja/start');
      el.logEwaluacji.textContent = 'Uruchamianie ewaluacji…';
      pokazInfo('Ewaluacja uruchomiona.');
      await odswiezEwaluacje();
    } catch (blad) {
      pokazBlad(blad.message);
      el.btnEwaluacjaStart.disabled = false;
    }
  }

  async function stopEwaluacji() {
    el.btnEwaluacjaStop.disabled = true;
    try {
      await wyslij('/api/ewaluacja/stop');
      await odswiezEwaluacje();
      pokazInfo('Ewaluacja przerwana.');
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  function renderRaportEwaluacji(dane) {
    if (!dane || !dane.dostepny) {
      el.dataRaportu.textContent = '—';
      el.podsumowanieEwaluacji.innerHTML =
        `<span class="text-muted">${escapeHtml(
          (dane && dane.komunikat) || 'Brak raportu — uruchom ewaluację.',
        )}</span>`;
      el.tabelaMetryk.innerHTML =
        '<tr><td colspan="5" class="text-muted small">Brak danych.</td></tr>';
      el.tabelaPorownania.innerHTML =
        '<tr><td colspan="7" class="text-muted small">Brak danych.</td></tr>';
      el.wykresyEwaluacji.innerHTML =
        '<div class="col-12 text-muted small">Wykresy pojawią się po ewaluacji.</div>';
      el.galeriaPomylek.innerHTML =
        '<div class="col-12 text-muted small">Brak zdjęć z błędami.</div>';
      el.badgePomylek.textContent = '0';
      return;
    }

    stan.raportEwaluacji = dane;
    const wersja = dane.mtime || Date.now();
    const prototypy = dane.prototypy || {};
    const metryki = prototypy.metryki || {};
    const ci = (prototypy.przedzialy_ufnosci || {}).metryki || {};
    const informacje = dane.dane || {};

    el.dataRaportu.textContent = dane.wygenerowano
      ? dane.wygenerowano.replace('T', ' ')
      : '—';

    const karty = [
      ['Accuracy', formatujProcent(metryki.accuracy), `${metryki.poprawne ?? '—'}/${metryki.liczba_znanych ?? '—'} · ${formatujCI(ci.accuracy)}`],
      ['FAR', formatujProcent(metryki.far), `${metryki.zaakceptowani_obcy ?? '—'} obcych · ${formatujCI(ci.far)}`],
      ['FRR', formatujProcent(metryki.frr), `${metryki.odrzucone_znane ?? '—'} odrzuconych · ${formatujCI(ci.frr)}`],
      ['EER', formatujProcent(prototypy.eer), `${prototypy.prog_eer != null ? `próg ${formatuj(prototypy.prog_eer, 2)}` : '—'} · ${formatujCI(ci.eer)}`],
      ['AUC', prototypy.auc != null ? formatuj(prototypy.auc, 3) : '—', formatujCI(ci.auc, false)],
    ];

    el.podsumowanieEwaluacji.innerHTML =
      '<div class="row g-2">' +
      karty
        .map(
          ([nazwa, wartosc, dopisek]) =>
            '<div class="col-6"><div class="border rounded p-2 h-100">' +
            `<div class="text-muted text-uppercase" style="font-size:.65rem;">${nazwa}</div>` +
            `<div class="h5 mb-0 text-mono">${wartosc}</div>` +
            `<div class="text-muted" style="font-size:.7rem;">${dopisek}</div>` +
            '</div></div>',
        )
        .join('') +
      '</div>' +
      `<p class="small text-muted mt-2 mb-0">Osoby: ${escapeHtml((informacje.osoby || []).join(', ') || '—')}` +
      ` · trening: ${informacje.trening ? informacje.trening.zdjecia : '—'} zdjęć` +
      ` · test: ${informacje.test ? informacje.test.zdjecia_znanych : '—'} zdjęć` +
      ` · obcy: ${informacje.obcy ? informacje.obcy.zdjecia : '—'} zdjęć</p>`;

    const naOsobe = Object.entries(prototypy.na_osobe || {});
    el.tabelaMetryk.innerHTML = naOsobe.length
      ? naOsobe
          .map(
            ([osoba, metryka]) =>
              '<tr>' +
              `<td class="fw-semibold">${escapeHtml(osoba)}</td>` +
              `<td class="text-end text-mono">${metryka.zdjecia}</td>` +
              `<td class="text-end text-mono">${formatujProcent(metryka.precision)}</td>` +
              `<td class="text-end text-mono">${formatujProcent(metryka.recall)}</td>` +
              `<td class="text-end text-mono">${formatujProcent(metryka.f1)}</td>` +
              '</tr>',
          )
          .join('')
      : '<tr><td colspan="5" class="text-muted small">Brak danych.</td></tr>';

    const porownanie = dane.porownanie || [];
    el.tabelaPorownania.innerHTML = porownanie.length
      ? porownanie
          .map(
            (wpis) =>
              '<tr>' +
              `<td class="fw-semibold">${escapeHtml(wpis.metoda)}</td>` +
              `<td class="text-end text-mono">${formatujProcent(wpis.accuracy_zamknieta)}</td>` +
              `<td class="text-end text-mono">${formatujProcent(wpis.far)}</td>` +
              `<td class="text-end text-mono">${formatujProcent(wpis.frr)}</td>` +
              `<td class="text-end text-mono">${formatujProcent(wpis.eer)}</td>` +
              `<td class="text-end text-mono">${wpis.auc != null ? formatuj(wpis.auc, 3) : '—'}</td>` +
              `<td class="text-end text-mono">${formatujCI(ciZRaportu(wpis, 'accuracy'))}</td>` +
              '</tr>',
          )
          .join('')
      : '<tr><td colspan="7" class="text-muted small">Brak danych.</td></tr>';

    const wykresy = Object.entries(dane.wykresy || {});
    el.wykresyEwaluacji.innerHTML = wykresy.length
      ? wykresy
          .map(([klucz, plik]) => {
            const opis = OPIS_WYKRESOW[klucz] || klucz;
            const adres = `/api/ewaluacja/wykres/${encodeURIComponent(plik)}?v=${wersja}`;
            return (
              '<div class="col-xl-6"><div class="card h-100 border">' +
              '<div class="card-body p-2">' +
              `<img class="wykres-ewaluacji" src="${adres}" alt="${escapeHtml(opis)}" loading="lazy">` +
              `<div class="small text-muted mt-2 text-center">${escapeHtml(opis)}</div>` +
              '</div></div></div>'
            );
          })
          .join('')
      : '<div class="col-12 text-muted small">Brak wykresów.</div>';

    const pomylki = dane.pomylki || [];
    el.badgePomylek.textContent = String(pomylki.length);
    el.galeriaPomylek.innerHTML = pomylki.length
      ? pomylki
          .map((wpis) => {
            if (!wpis.plik) {
              return '';
            }
            const opis = `${wpis.prawdziwa} → ${wpis.przewidziana}`;
            const typKlasy =
              wpis.typ === 'obcy zaakceptowany' ? 'text-bg-danger' : 'text-bg-warning';
            const adres = `/api/ewaluacja/pomylka/${encodeURIComponent(wpis.plik)}?v=${wersja}`;
            return (
              '<div class="col-6 col-md-4 col-xxl-3"><div class="card h-100 border">' +
              `<img class="pomylka-thumb" src="${adres}" alt="${escapeHtml(opis)}" loading="lazy">` +
              '<div class="card-body p-2 small">' +
              `<div class="fw-semibold text-truncate" title="${escapeHtml(opis)}">` +
              `${escapeHtml(wpis.prawdziwa)} → ${escapeHtml(wpis.przewidziana)}</div>` +
              '<div class="d-flex justify-content-between align-items-center mt-1 gap-1">' +
              `<span class="badge ${typKlasy}">${escapeHtml(wpis.typ)}</span>` +
              `<span class="text-mono text-muted">${formatujProcent(wpis.podobienstwo)}</span>` +
              '</div></div></div></div>'
            );
          })
          .join('')
      : '<div class="col-12 text-muted small">Model nie popełnił żadnych błędów (albo raport ich nie zawiera).</div>';

    const ostrzezenia = informacje.ostrzezenia || [];
    el.ostrzezeniaEwaluacji.innerHTML = ostrzezenia.length
      ? ostrzezenia
          .map(
            (tekst, indeks) =>
              `<p class="${indeks === ostrzezenia.length - 1 ? 'mb-0' : 'mb-1'}">${escapeHtml(tekst)}</p>`,
          )
          .join('')
      : 'Ewaluacja raportuje na zbiorze testowym — prog kalibrowano na walidacji.';
  }

  async function odswiezRaportEwaluacji() {
    try {
      const dane = await pobierz('/api/ewaluacja/raport');
      renderRaportEwaluacji(dane);
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  // -------------------------------------------------------- eksperymenty
  function renderEksperymenty(dane) {
    const [opis, klasa] = OPIS_EKSPERYMENTOW[dane.stan] || OPIS_EKSPERYMENTOW.bezczynny;
    el.badgeEksperymentow.textContent = opis;
    el.badgeEksperymentow.className = `badge ms-auto ${klasa}`;
    el.etapEksperymentow.textContent = dane.etap || 'Gotowe do uruchomienia';
    el.procentEksperymentow.textContent = `${Math.round(dane.postep || 0)}%`;
    ustawPostep(el.pasekEksperymentow, dane.postep);

    const trwa = dane.stan === 'dziala';
    el.btnEksperymentyStart.disabled = trwa;
    el.btnEksperymentyStop.disabled = !trwa;
    el.pasekEksperymentow.classList.toggle('progress-bar-animated', trwa);
    el.pasekEksperymentow.classList.toggle('progress-bar-striped', trwa);

    el.czasEksperymentow.textContent = dane.czas_s
      ? `Czas: ${opisCzasu(dane.czas_s)}`
      : '—';

    el.alertEksperymentow.classList.toggle('d-none', dane.stan !== 'gotowe');
    if (dane.stan === 'gotowe') {
      el.alertEksperymentow.textContent =
        'Eksperymenty zakończone. Raport, CSV i wykresy są gotowe.';
    }

    const bladWidoczny = dane.stan === 'blad' || dane.stan === 'przerwany';
    el.alertEksperymentowBlad.classList.toggle('d-none', !bladWidoczny);
    if (bladWidoczny) {
      el.alertEksperymentowBlad.textContent =
        dane.blad || 'Eksperymenty nie zostały ukończone.';
    }

    const log = (dane.log || []).join('\n');
    if (log && el.logEksperymentow.textContent !== log) {
      el.logEksperymentow.textContent = log;
      el.logEksperymentow.scrollTop = el.logEksperymentow.scrollHeight;
    }
  }

  async function odswiezEksperymenty() {
    try {
      const dane = await pobierz('/api/eksperymenty/status');
      renderEksperymenty(dane);
      if (dane.czas_raportu && dane.czas_raportu !== stan.czasRaportuEksp) {
        stan.czasRaportuEksp = dane.czas_raportu;
        await odswiezRaportEksperymentow();
      }
      return dane;
    } catch (blad) {
      pokazBlad(blad.message);
      return null;
    }
  }

  async function startEksperymentow() {
    el.btnEksperymentyStart.disabled = true;
    try {
      await wyslij('/api/eksperymenty/start');
      el.logEksperymentow.textContent = 'Uruchamianie eksperymentów…';
      pokazInfo('Eksperymenty uruchomione.');
      await odswiezEksperymenty();
    } catch (blad) {
      pokazBlad(blad.message);
      el.btnEksperymentyStart.disabled = false;
    }
  }

  async function stopEksperymentow() {
    el.btnEksperymentyStop.disabled = true;
    try {
      await wyslij('/api/eksperymenty/stop');
      await odswiezEksperymenty();
      pokazInfo('Eksperymenty przerwane.');
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  function renderRaportEksperymentow(dane) {
    if (!dane || !dane.dostepny) {
      el.dataRaportuEksp.textContent = '—';
      el.podsumowanieEksperymentow.innerHTML =
        `<span class="text-muted">${escapeHtml(
          (dane && dane.komunikat) || 'Brak raportu — uruchom eksperymenty.',
        )}</span>`;
      el.wnioskiEksperymentow.innerHTML =
        '<span class="text-muted">Wnioski pojawią się po eksperymentach.</span>';
      el.tabelaEksperymentow.innerHTML =
        '<tr><td colspan="10" class="text-muted small">Brak danych.</td></tr>';
      el.wykresyEksperymentow.innerHTML =
        '<div class="col-12 text-muted small">Wykresy pojawią się po eksperymentach.</div>';
      return;
    }

    stan.raportEksperymentow = dane;
    const wersja = dane.mtime || Date.now();
    const eksperymenty = dane.eksperymenty || {};
    const informacje = dane.dane || {};
    const rozmiary = eksperymenty.rozmiar_zbioru || [];
    const wzorzec =
      rozmiary.find((wpis) => wpis.etykieta === 'wszystkie') ||
      rozmiary[rozmiary.length - 1];
    const metryki = (wzorzec && wzorzec.metryki) || {};
    const ci = (metryki.przedzialy_ufnosci || {}).metryki || {};

    el.dataRaportuEksp.textContent = dane.wygenerowano
      ? dane.wygenerowano.replace('T', ' ')
      : '—';

    const karty = [
      ['Accuracy (zamk.)', formatujProcent(metryki.accuracy_zamknieta), `kogo-kim · ${formatujCI(ci.accuracy_zamknieta)}`],
      ['Accuracy (otw.)', formatujProcent(metryki.accuracy_otwarta), `z odrzucaniem obcych · ${formatujCI(ci.accuracy)}`],
      [
        'EER',
        formatujProcent(metryki.eer),
        `${metryki.prog_eer != null ? `próg ${formatuj(metryki.prog_eer, 2)}` : '—'} · ${formatujCI(ci.eer)}`,
      ],
      ['FAR', formatujProcent(metryki.far), `${metryki.zaakceptowani_obcy ?? '—'} obcych · ${formatujCI(ci.far)}`],
      ['FRR', formatujProcent(metryki.frr), `${metryki.odrzucone_znane ?? '—'} odrzuconych · ${formatujCI(ci.frr)}`],
      ['AUC', metryki.auc != null ? formatuj(metryki.auc, 3) : '—', formatujCI(ci.auc, false)],
    ];

    el.podsumowanieEksperymentow.innerHTML =
      '<div class="row g-2">' +
      karty
        .map(
          ([nazwa, wartosc, dopisek]) =>
            '<div class="col-6"><div class="border rounded p-2 h-100">' +
            `<div class="text-muted text-uppercase" style="font-size:.65rem;">${nazwa}</div>` +
            `<div class="h5 mb-0 text-mono">${wartosc}</div>` +
            `<div class="text-muted" style="font-size:.7rem;">${dopisek}</div>` +
            '</div></div>',
        )
        .join('') +
      '</div>' +
      `<p class="small text-muted mt-2 mb-0">Osoby: ${escapeHtml(
        (informacje.osoby || []).join(', ') || '—',
      )}` +
      ` · trening: ${informacje.zdjecia_treningowe_razem ?? '—'} zdjęć` +
      ` · test: ${informacje.test ? informacje.test.zdjecia_znanych : '—'} zdjęć` +
      ` · obcy: ${informacje.obcy ? informacje.obcy.zdjecia : '—'} zdjęć` +
      ` · czas: ${formatuj(dane.czas_s, 0)} s</p>`;

    const sekcje = [
      ['Liczba zdjęć', rozmiary, (wpis) => wpis.etykieta],
      ['Jasność', eksperymenty.jasnosc || [], (wpis) => wpis.etykieta],
      ['k-NN', eksperymenty.knn || [], (wpis) => `k = ${wpis.k}`],
      [
        'Próg decyzyjny',
        eksperymenty.prog_decyzyjny || [],
        (wpis) => (wpis.prog != null ? formatuj(wpis.prog, 2) : '—'),
      ],
    ];

    const wiersze = [];
    sekcje.forEach(([nazwa, lista, opisWariantu]) => {
      lista.forEach((wpis) => {
        const m = wpis.metryki || wpis;
        wiersze.push(
          '<tr>' +
            `<td class="fw-semibold">${escapeHtml(nazwa)}</td>` +
            `<td>${escapeHtml(opisWariantu(wpis))}</td>` +
            `<td class="text-end text-mono">${wpis.liczba_zdjec_treningowych ?? '—'}</td>` +
            `<td class="text-end text-mono">${formatujProcent(m.accuracy_zamknieta)}</td>` +
            `<td class="text-end text-mono">${formatujProcent(m.accuracy_otwarta ?? m.accuracy)}</td>` +
            `<td class="text-end text-mono">${formatujProcent(m.far)}</td>` +
            `<td class="text-end text-mono">${formatujProcent(m.frr)}</td>` +
            `<td class="text-end text-mono">${formatujProcent(m.eer)}</td>` +
            `<td class="text-end text-mono">${m.auc != null ? formatuj(m.auc, 3) : '—'}</td>` +
            `<td class="text-end text-mono">${formatujCI(ciZRaportu(m, 'accuracy'))}</td>` +
            '</tr>',
        );
      });
    });

    el.tabelaEksperymentow.innerHTML = wiersze.length
      ? wiersze.join('')
      : '<tr><td colspan="10" class="text-muted small">Brak danych.</td></tr>';

    const wnioski = dane.wnioski || [];
    el.wnioskiEksperymentow.innerHTML = wnioski.length
      ? `<ol class="mb-0 ps-3">${wnioski
          .map((tekst) => `<li class="mb-2">${escapeHtml(tekst)}</li>`)
          .join('')}</ol>`
      : '<span class="text-muted">Raport nie zawiera wniosków.</span>';

    const wykresy = Object.entries(dane.wykresy || {});
    el.wykresyEksperymentow.innerHTML = wykresy.length
      ? wykresy
          .map(([klucz, plik]) => {
            const opis = OPIS_WYKRESOW_EKSPERYMENTOW[klucz] || klucz;
            const adres = `/api/eksperymenty/wykres/${encodeURIComponent(plik)}?v=${wersja}`;
            return (
              '<div class="col-xl-6"><div class="card h-100 border">' +
              '<div class="card-body p-2">' +
              `<img class="wykres-ewaluacji" src="${adres}" alt="${escapeHtml(opis)}" loading="lazy">` +
              `<div class="small text-muted mt-2 text-center">${escapeHtml(opis)}</div>` +
              '</div></div></div>'
            );
          })
          .join('')
      : '<div class="col-12 text-muted small">Brak wykresów.</div>';

    const ostrzezenia = informacje.ostrzezenia || [];
    el.ostrzezeniaEksperymentow.innerHTML = ostrzezenia.length
      ? ostrzezenia
          .map(
            (tekst, indeks) =>
              `<p class="${indeks === ostrzezenia.length - 1 ? 'mb-0' : 'mb-1'}">${escapeHtml(tekst)}</p>`,
          )
          .join('')
      : 'Eksperymenty raportują na zbiorze testowym — próg wybrano na walidacji.';
  }

  async function odswiezRaportEksperymentow() {
    try {
      const dane = await pobierz('/api/eksperymenty/raport');
      renderRaportEksperymentow(dane);
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  // ---------------------------------------------------------- dziennik
  const KLUCZE_METRYK_DZIENNIKA = [
    'accuracy',
    'test_accuracy',
    'accuracy_1nn_loo',
    'precision_okulary',
    'recall_okulary',
    'f1_okulary',
    'auc',
    'eer',
    'far',
    'frr',
    'liczba_pomylek',
    'mse',
    'strata',
  ];

  function formatujWartoscDziennika(wartosc) {
    if (typeof wartosc === 'number') {
      return Number.isInteger(wartosc) ? String(wartosc) : wartosc.toFixed(3);
    }
    if (wartosc && typeof wartosc === 'object') {
      return JSON.stringify(wartosc);
    }
    return String(wartosc);
  }

  function opisMetrykDziennika(metryki) {
    const dane = metryki || {};
    const klucze = KLUCZE_METRYK_DZIENNIKA.filter((klucz) => klucz in dane);
    const wybrane = (klucze.length ? klucze : Object.keys(dane).slice(0, 3)).map(
      (klucz) => `${klucz}=${formatujWartoscDziennika(dane[klucz])}`,
    );
    return wybrane.length ? wybrane.join(', ') : '—';
  }

  function zaznaczoneRuny() {
    return Array.from(
      el.tabelaDziennika.querySelectorAll('input[data-run-zaznacz]:checked'),
    ).map((pole) => pole.dataset.runZaznacz);
  }

  function aktualizujZaznaczenieDziennika() {
    const wybrane = zaznaczoneRuny();
    el.btnPorownajDziennik.disabled = wybrane.length < 2;
    el.dziennikZaznaczone.textContent = wybrane.length
      ? `Zaznaczono ${wybrane.length}: ${wybrane.join(', ')}`
      : 'Zaznacz 2–6 runów.';
  }

  function renderujDziennik(dane) {
    const runy = dane.runs || [];
    el.badgeDziennika.textContent = String(runy.length);
    el.dziennikFolder.textContent = dane.folder || 'wyniki/runs';

    if (!runy.length) {
      el.tabelaDziennika.innerHTML =
        '<tr><td colspan="7" class="text-muted small">Brak zapisanych runów. ' +
        'Uruchom laboratorium z flagą <code>--zapisz-run</code>.</td></tr>';
      el.dziennikStatus.textContent = dane.dostepny
        ? 'Katalog dziennika jest pusty.'
        : 'Nie ma jeszcze katalogu wyniki/runs.';
    } else {
      el.tabelaDziennika.innerHTML = runy
        .map((run) => {
          const id = escapeHtml(String(run.id || ''));
          return (
            '<tr>' +
            `<td class="text-center"><input class="form-check-input" type="checkbox" data-run-zaznacz="${id}" aria-label="Zaznacz run ${id}"></td>` +
            `<td class="small text-mono">${id}</td>` +
            `<td class="small">${escapeHtml(String(run.czas || '—'))}</td>` +
            `<td class="small">${escapeHtml(String(run.nazwa || '—'))}</td>` +
            `<td class="small">${escapeHtml(opisMetrykDziennika(run.metryki))}</td>` +
            `<td class="small">${escapeHtml(String(run.git_commit || '—'))}</td>` +
            `<td class="text-end"><button class="btn btn-sm btn-outline-primary" type="button" data-run-pokaz="${id}">Pokaż</button></td>` +
            '</tr>'
          );
        })
        .join('');
      el.dziennikStatus.textContent = `Zapisane runy: ${runy.length}.`;
    }
    aktualizujZaznaczenieDziennika();
  }

  async function odswiezDziennik() {
    try {
      const dane = await pobierz('/api/dziennik/lista');
      renderujDziennik(dane);
    } catch (blad) {
      el.dziennikStatus.textContent = blad.message;
      pokazBlad(blad.message);
    }
  }

  function renderujArtefaktyDziennika(run) {
    const artefakty = run.artefakty || [];
    el.dziennikArtefakty.innerHTML = artefakty.length
      ? artefakty
          .map((nazwa) => {
            const adres = `/api/dziennik/artefakt/${encodeURIComponent(run.id)}/${encodeURIComponent(nazwa)}`;
            if (/\.(png|jpe?g|webp)$/i.test(nazwa)) {
              return (
                `<div class="col-12 col-md-6"><img class="img-fluid rounded border" src="${adres}" ` +
                `alt="Artefakt ${escapeHtml(nazwa)}" loading="lazy">` +
                `<div class="small text-muted text-truncate">${escapeHtml(nazwa)}</div></div>`
              );
            }
            return (
              `<div class="col-12 col-md-6"><a class="small" href="${adres}" ` +
              `target="_blank" rel="noopener">${escapeHtml(nazwa)}</a></div>`
            );
          })
          .join('')
      : '<div class="col-12 text-muted small">Ten run nie ma skopiowanych artefaktów.</div>';
  }

  async function pokazRunDziennika(runId) {
    try {
      const dane = await pobierz(`/api/dziennik/run/${encodeURIComponent(runId)}`);
      el.dziennikSzczegolyId.textContent = runId;
      el.dziennikSzczegolyTresc.textContent = dane.tekst || '';
      renderujArtefaktyDziennika(dane.run || {});
      el.dziennikSzczegoly.classList.remove('d-none');
      el.dziennikSzczegoly.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  function renderujPorownanieDziennika(runy) {
    const klucze = Array.from(
      new Set(runy.flatMap((run) => Object.keys(run.metryki || {}))),
    ).sort();
    if (!runy.length || !klucze.length) {
      el.tabelaPorownaniaDziennika.innerHTML =
        '<tr><td class="text-muted small">Wybrane runy nie mają metryk do porównania.</td></tr>';
      el.dziennikPorownanieOpis.textContent = '';
      return;
    }
    const naglowek = ['Metryka', ...runy.map((run) => String(run.id || '—'))];
    const wiersze = klucze.map((klucz) => [
      klucz,
      ...runy.map((run) =>
        formatujWartoscDziennika((run.metryki || {})[klucz] ?? '—'),
      ),
    ]);
    el.tabelaPorownaniaDziennika.innerHTML =
      `<tr>${naglowek
        .map((komorka) => `<th scope="col" class="small">${escapeHtml(komorka)}</th>`)
        .join('')}</tr>` +
      wiersze
        .map(
          (wiersz) =>
            `<tr>${wiersz
              .map(
                (komorka, indeks) =>
                  `<td class="${indeks === 0 ? 'small fw-semibold' : 'small text-mono'}">${escapeHtml(komorka)}</td>`,
              )
              .join('')}</tr>`,
        )
        .join('');
    el.dziennikPorownanieOpis.textContent = `Runy: ${runy
      .map((run) => run.id)
      .join(', ')}.`;
  }

  async function porownajRunyDziennika() {
    const ids = zaznaczoneRuny();
    if (ids.length < 2) {
      pokazBlad('Zaznacz co najmniej dwa runy.');
      return;
    }
    if (ids.length > 6) {
      pokazBlad('Porównuj najwyżej 6 runów naraz.');
      return;
    }
    el.btnPorownajDziennik.disabled = true;
    try {
      const dane = await pobierz(
        `/api/dziennik/porownaj?ids=${encodeURIComponent(ids.join(','))}`,
      );
      renderujPorownanieDziennika(dane.runy || []);
      el.dziennikPorownanie.classList.remove('d-none');
      el.dziennikPorownanie.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    } catch (blad) {
      pokazBlad(blad.message);
    } finally {
      aktualizujZaznaczenieDziennika();
    }
  }

  // --------------------------------------------------- porownanie modeli
  function renderujMacierzePorownania(wynik) {
    const metody = wynik.metody || [];
    const klasy = wynik.klasy || [];
    const skrot = (nazwa) => String(nazwa).replace(/^osoba_/, '');

    if (!metody.length || !klasy.length) {
      el.macierzePorownaniaModeli.innerHTML = '';
      return;
    }

    el.macierzePorownaniaModeli.innerHTML = metody
      .map((metoda) => {
        const naglowek = klasy
          .map(
            (klasa) =>
              `<th scope="col" class="small">${escapeHtml(skrot(klasa))}</th>`,
          )
          .join('');
        const wiersze = (metoda.macierz || [])
          .map(
            (wiersz, indeks) =>
              `<tr><th scope="row" class="small">${escapeHtml(
                skrot(klasy[indeks] || ''),
              )}</th>` +
              wiersz
                .map(
                  (wartosc) =>
                    `<td class="small text-mono">${Number(wartosc) || 0}</td>`,
                )
                .join('') +
              '</tr>',
          )
          .join('');
        return (
          '<div class="col-12 col-xl-4">' +
          '<div class="card app-card h-100">' +
          `<div class="card-header small fw-semibold">${escapeHtml(metoda.nazwa)}</div>` +
          '<div class="card-body table-responsive">' +
          '<table class="table table-sm table-bordered text-center mb-0">' +
          `<thead><tr><th scope="col" class="small">prawda \\ pred.</th>${naglowek}</tr></thead>` +
          `<tbody>${wiersze}</tbody></table>` +
          '<div class="small text-muted mt-2">Wiersze: prawdziwa osoba. Kolumny: predykcja modelu.</div>' +
          '</div></div></div>'
        );
      })
      .join('');
  }

  function renderujPorownanieModeli(wynik) {
    const metody = wynik.metody || [];
    el.tabelaPorownaniaModeli.innerHTML = metody.length
      ? metody
          .map(
            (metoda) =>
              `<tr>
                 <td class="small fw-semibold">${escapeHtml(metoda.nazwa)}</td>
                 <td class="small text-mono">${formatujProcent(metoda.accuracy)}</td>
                 <td class="small text-mono">${formatujProcent(metoda.f1_macro)}</td>
                 <td class="small text-mono">${formatujProcent(metoda.far)}</td>
                 <td class="small text-mono">${formatujProcent(metoda.frr)}</td>
               </tr>`,
          )
          .join('')
      : '<tr><td colspan="5" class="text-muted small">Brak wyników.</td></tr>';
    renderujMacierzePorownania(wynik);
  }

  async function odswiezPorownanieModeli() {
    const prog = Number(el.progPorownania.value) || 0.6;
    el.progPorownaniaWartosc.textContent = formatuj(prog, 2);
    el.badgePorownaniaModeli.textContent = 'Liczę…';
    el.badgePorownaniaModeli.className = 'badge text-bg-warning ms-auto';
    el.statusPorownaniaModeli.textContent =
      'Trenuję trzy metody na syntetycznych danych…';
    el.btnPorownajModele.disabled = true;
    try {
      const dane = await pobierz(
        `/api/porownanie-modeli?prog=${prog.toFixed(2)}`,
      );
      const wynik = dane.wynik || {};
      renderujPorownanieModeli(wynik);
      el.badgePorownaniaModeli.textContent = 'Gotowe';
      el.badgePorownaniaModeli.className = 'badge text-bg-success ms-auto';
      el.statusPorownaniaModeli.textContent =
        `${wynik.liczba_zdjec || 0} zdjęć, ` +
        `${wynik.liczba_klas || 0} klas, próg ${formatuj(prog, 2)}.`;
    } catch (blad) {
      el.badgePorownaniaModeli.textContent = 'Błąd';
      el.badgePorownaniaModeli.className = 'badge text-bg-danger ms-auto';
      el.statusPorownaniaModeli.textContent = blad.message;
      el.tabelaPorownaniaModeli.innerHTML =
        `<tr><td colspan="5" class="text-muted small">${escapeHtml(blad.message)}</td></tr>`;
      el.macierzePorownaniaModeli.innerHTML = '';
    } finally {
      el.btnPorownajModele.disabled = false;
    }
  }

  // -------------------------------------------------------- odpornosc
  function renderOdpornosc(dane) {
    const [opis, klasa] = OPIS_ODPORNOSCI[dane.stan] || OPIS_ODPORNOSCI.bezczynny;
    el.badgeOdpornosci.textContent = opis;
    el.badgeOdpornosci.className = `badge ms-auto ${klasa}`;
    el.etapOdpornosci.textContent = dane.etap || 'Gotowy do uruchomienia';
    el.procentOdpornosci.textContent = `${Math.round(dane.postep || 0)}%`;
    ustawPostep(el.pasekOdpornosci, dane.postep);

    const trwa = dane.stan === 'dziala';
    el.btnOdpornoscStart.disabled = trwa;
    el.btnOdpornoscStop.disabled = !trwa;
    el.pasekOdpornosci.classList.toggle('progress-bar-animated', trwa);
    el.pasekOdpornosci.classList.toggle('progress-bar-striped', trwa);

    el.czasOdpornosci.textContent = dane.czas_s
      ? `Czas: ${opisCzasu(dane.czas_s)}`
      : '—';

    el.alertOdpornosc.classList.toggle('d-none', dane.stan !== 'gotowe');
    if (dane.stan === 'gotowe') {
      el.alertOdpornosc.textContent =
        'Test odporności zakończony. Raport i wykresy są gotowe.';
    }

    const bladWidoczny = dane.stan === 'blad' || dane.stan === 'przerwany';
    el.alertOdpornoscBlad.classList.toggle('d-none', !bladWidoczny);
    if (bladWidoczny) {
      el.alertOdpornoscBlad.textContent =
        dane.blad || 'Test odporności nie został ukończony.';
    }

    const log = (dane.log || []).join('\n');
    if (log && el.logOdpornosci.textContent !== log) {
      el.logOdpornosci.textContent = log;
      el.logOdpornosci.scrollTop = el.logOdpornosci.scrollHeight;
    }
  }

  async function odswiezOdpornosc() {
    try {
      const dane = await pobierz('/api/odpornosc/status');
      renderOdpornosc(dane);
      if (dane.czas_raportu && dane.czas_raportu !== stan.czasRaportuOdpornosci) {
        stan.czasRaportuOdpornosci = dane.czas_raportu;
        await odswiezRaportOdpornosci();
      }
      return dane;
    } catch (blad) {
      pokazBlad(blad.message);
      return null;
    }
  }

  async function startOdpornosci() {
    el.btnOdpornoscStart.disabled = true;
    try {
      await wyslij('/api/odpornosc/start');
      el.logOdpornosci.textContent = 'Uruchamianie testu odporności…';
      pokazInfo('Test odporności uruchomiony.');
      await odswiezOdpornosc();
    } catch (blad) {
      pokazBlad(blad.message);
      el.btnOdpornoscStart.disabled = false;
    }
  }

  async function stopOdpornosci() {
    el.btnOdpornoscStop.disabled = true;
    try {
      await wyslij('/api/odpornosc/stop');
      await odswiezOdpornosc();
      pokazInfo('Test odporności przerwany.');
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  function renderRaportOdpornosci(dane) {
    if (!dane || !dane.dostepny) {
      el.dataRaportuOdpornosc.textContent = '—';
      el.podsumowanieOdpornosci.innerHTML =
        `<span class="text-muted">${escapeHtml(
          (dane && dane.komunikat) || 'Brak raportu — uruchom test odporności.',
        )}</span>`;
      el.tabelaOdpornosci.innerHTML =
        '<tr><td colspan="8" class="text-muted small">Brak danych.</td></tr>';
      el.tabelaZyciaOdpornosci.innerHTML =
        '<tr><td colspan="5" class="text-muted small">Brak danych.</td></tr>';
      el.wnioskiOdpornosci.innerHTML =
        '<span class="text-muted">Wnioski pojawią się po teście odporności.</span>';
      el.wykresyOdpornosci.innerHTML =
        '<div class="col-12 text-muted small">Wykresy pojawią się po teście odporności.</div>';
      return;
    }

    stan.raportOdpornosci = dane;
    const wersja = dane.mtime || Date.now();
    const informacje = dane.dane || {};
    const warianty = dane.warianty || [];
    const bazowy =
      warianty.find((wpis) => wpis.nazwa === 'oryginal') || warianty[0] || {};
    const metryki = bazowy.metryki || {};
    const ci = (metryki.przedzialy_ufnosci || {}).metryki || {};

    el.dataRaportuOdpornosc.textContent = dane.wygenerowano
      ? dane.wygenerowano.replace('T', ' ')
      : '—';

    const karty = [
      ['Accuracy (otw.)', formatujProcent(metryki.accuracy_otwarta), `oryginał · ${formatujCI(ci.accuracy)}`],
      ['FAR', formatujProcent(metryki.far), `${metryki.zaakceptowani_obcy ?? '—'} obcych · ${formatujCI(ci.far)}`],
      ['FRR', formatujProcent(metryki.frr), `${metryki.odrzucone_znane ?? '—'} odrzuconych · ${formatujCI(ci.frr)}`],
      ['EER', formatujProcent(metryki.eer), formatujCI(ci.eer)],
      ['AUC', metryki.auc != null ? formatuj(metryki.auc, 3) : '—', formatujCI(ci.auc, false)],
      ['Warianty', `${warianty.length}`, `zniekształceń · ${formatuj(dane.czas_s, 0)} s`],
    ];

    el.podsumowanieOdpornosci.innerHTML =
      '<div class="row g-2">' +
      karty
        .map(
          ([nazwa, wartosc, dopisek]) =>
            '<div class="col-6"><div class="border rounded p-2 h-100">' +
            `<div class="text-muted text-uppercase" style="font-size:.65rem;">${nazwa}</div>` +
            `<div class="h5 mb-0 text-mono">${wartosc}</div>` +
            `<div class="text-muted" style="font-size:.7rem;">${dopisek}</div>` +
            '</div></div>',
        )
        .join('') +
      '</div>' +
      `<p class="small text-muted mt-2 mb-0">Osoby: ${escapeHtml(
        (informacje.osoby || []).join(', ') || '—',
      )}` +
      ` · zdjęcia: ${informacje.zdjecia ?? '—'}` +
      ` (znani: ${informacje.zdjecia_znanych ?? '—'}, obcy: ${informacje.zdjecia_obcych ?? '—'})` +
      ` · progi: ${escapeHtml(
        Object.entries(informacje.progi || {})
          .map(([osoba, prog]) => `${osoba} ${formatuj(prog, 2)}`)
          .join(', ') || '—',
      )}</p>`;

    el.tabelaOdpornosci.innerHTML = warianty.length
      ? warianty
          .map((wpis) => {
            const m = wpis.metryki || {};
            const delta = (wpis.delta || {}).accuracy_otwarta;
            const klasaDelty =
              delta === null || delta === undefined
                ? 'text-muted'
                : delta < 0
                  ? 'text-danger'
                  : delta > 0
                    ? 'text-success'
                    : 'text-muted';
            const deltaTekst =
              delta === null || delta === undefined
                ? '—'
                : `${delta > 0 ? '+' : ''}${formatujProcent(delta)}`;
            return (
              '<tr>' +
              `<td class="fw-semibold">${escapeHtml(wpis.etykieta || wpis.nazwa || '—')}</td>` +
              `<td class="text-end text-mono">${formatujProcent(m.accuracy_zamknieta)}</td>` +
              `<td class="text-end text-mono">${formatujProcent(m.accuracy_otwarta)}</td>` +
              `<td class="text-end text-mono">${formatujProcent(m.far)}</td>` +
              `<td class="text-end text-mono">${formatujProcent(m.frr)}</td>` +
              `<td class="text-end text-mono">${formatujProcent(m.eer)}</td>` +
              `<td class="text-end text-mono">${m.auc != null ? formatuj(m.auc, 3) : '—'}</td>` +
              `<td class="text-end text-mono ${klasaDelty}">${deltaTekst}</td>` +
              '</tr>'
            );
          })
          .join('')
      : '<tr><td colspan="8" class="text-muted small">Brak danych.</td></tr>';

    const zycie = dane.zycie || {};
    if (!zycie.dostepne) {
      el.tabelaZyciaOdpornosci.innerHTML =
        `<tr><td colspan="5" class="text-muted small">${escapeHtml(
          zycie.powod || 'Brak próbek testu życia.',
        )}</td></tr>`;
    } else {
      const wariantyZycia = zycie.warianty || [];
      el.tabelaZyciaOdpornosci.innerHTML =
        wariantyZycia
          .map((wpis) => {
            const delta = wpis.delta_accuracy;
            const deltaTekst =
              delta === null || delta === undefined
                ? '—'
                : `${delta > 0 ? '+' : ''}${formatujProcent(delta)}`;
            return (
              '<tr>' +
              `<td class="fw-semibold">${escapeHtml(wpis.etykieta || wpis.nazwa || '—')}</td>` +
              `<td class="text-end text-mono">${formatujProcent(wpis.accuracy)}</td>` +
              `<td class="text-end text-mono">${formatujProcent(wpis.tpr)}</td>` +
              `<td class="text-end text-mono">${formatujProcent(wpis.tnr)}</td>` +
              `<td class="text-end text-mono">${deltaTekst}</td>` +
              '</tr>'
            );
          })
          .join('') +
        `<tr><td colspan="5" class="small text-muted">Źródło próbek: ${
          zycie.demo ? 'demo (przykład, nie prawdziwe dane)' : escapeHtml(zycie.zrodlo || '—')
        }</td></tr>`;
    }

    const wnioski = dane.wnioski || [];
    el.wnioskiOdpornosci.innerHTML = wnioski.length
      ? `<ol class="mb-0 ps-3">${wnioski
          .map((tekst) => `<li class="mb-2">${escapeHtml(tekst)}</li>`)
          .join('')}</ol>`
      : '<span class="text-muted">Raport nie zawiera wniosków.</span>';

    const wykresy = Object.entries(dane.wykresy || {});
    el.wykresyOdpornosci.innerHTML = wykresy.length
      ? wykresy
          .map(([klucz, plik]) => {
            const opis = OPIS_WYKRESOW_ODPORNOSCI[klucz] || klucz;
            const adres = `/api/odpornosc/wykres/${encodeURIComponent(plik)}?v=${wersja}`;
            return (
              '<div class="col-xl-6"><div class="card h-100 border">' +
              '<div class="card-body p-2">' +
              `<img class="wykres-ewaluacji" src="${adres}" alt="${escapeHtml(opis)}" loading="lazy">` +
              `<div class="small text-muted mt-2 text-center">${escapeHtml(opis)}</div>` +
              '</div></div></div>'
            );
          })
          .join('')
      : '<div class="col-12 text-muted small">Brak wykresów.</div>';

    const ostrzezenia = informacje.ostrzezenia || [];
    el.ostrzezeniaOdpornosc.innerHTML = ostrzezenia.length
      ? ostrzezenia
          .map(
            (tekst, indeks) =>
              `<p class="${indeks === ostrzezenia.length - 1 ? 'mb-0' : 'mb-1'}">${escapeHtml(tekst)}</p>`,
          )
          .join('')
      : 'Zniekształcenia są syntetyczne — to test wrażliwości, a nie zbiór trudnych zdjęć.';
  }

  async function odswiezRaportOdpornosci() {
    try {
      const dane = await pobierz('/api/odpornosc/raport');
      renderRaportOdpornosci(dane);
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  // -------------------------------------------------------- karta modelu
  function renderKarteModelu(dane) {
    const [opis, klasa] = OPIS_KARTY[dane.stan] || OPIS_KARTY.bezczynny;
    el.badgeKartyModelu.textContent = opis;
    el.badgeKartyModelu.className = `badge ms-auto ${klasa}`;
    el.etapKartyModelu.textContent = dane.etap || 'Gotowy do uruchomienia';
    el.procentKartyModelu.textContent = `${Math.round(dane.postep || 0)}%`;
    ustawPostep(el.pasekKartyModelu, dane.postep);

    const trwa = dane.stan === 'dziala';
    el.btnKartaModeluStart.disabled = trwa;
    el.btnKartaModeluStop.disabled = !trwa;
    el.pasekKartyModelu.classList.toggle('progress-bar-animated', trwa);
    el.pasekKartyModelu.classList.toggle('progress-bar-striped', trwa);

    el.czasKartyModelu.textContent = dane.czas_s
      ? `Czas: ${opisCzasu(dane.czas_s)}`
      : '—';

    el.alertKartaModelu.classList.toggle('d-none', dane.stan !== 'gotowe');
    if (dane.stan === 'gotowe') {
      el.alertKartaModelu.textContent =
        'Audyt zakończony. Karta JSON, Markdown i wykres są gotowe.';
    }

    const bladWidoczny = dane.stan === 'blad' || dane.stan === 'przerwany';
    el.alertKartaModeluBlad.classList.toggle('d-none', !bladWidoczny);
    if (bladWidoczny) {
      el.alertKartaModeluBlad.textContent =
        dane.blad || 'Audyt karty modelu nie został ukończony.';
    }

    const log = (dane.log || []).join('\n');
    if (log && el.logKartyModelu.textContent !== log) {
      el.logKartyModelu.textContent = log;
      el.logKartyModelu.scrollTop = el.logKartyModelu.scrollHeight;
    }
  }

  async function odswiezKarteModelu() {
    try {
      const dane = await pobierz('/api/karta-modelu/status');
      renderKarteModelu(dane);
      if (
        dane.czas_raportu &&
        dane.czas_raportu !== stan.czasRaportuKartyModelu
      ) {
        stan.czasRaportuKartyModelu = dane.czas_raportu;
        stan.markdownKartyZaladowany = false;
        await odswiezRaportKartyModelu();
        if (el.pokazMarkdownKarty.checked) {
          await odswiezMarkdownKartyModelu();
        }
      }
      return dane;
    } catch (blad) {
      pokazBlad(blad.message);
      return null;
    }
  }

  async function startKartyModelu() {
    el.btnKartaModeluStart.disabled = true;
    try {
      await wyslij('/api/karta-modelu/start');
      el.logKartyModelu.textContent = 'Uruchamianie audytu karty modelu…';
      pokazInfo('Audyt karty modelu uruchomiony.');
      await odswiezKarteModelu();
    } catch (blad) {
      pokazBlad(blad.message);
      el.btnKartaModeluStart.disabled = false;
    }
  }

  async function stopKartyModelu() {
    el.btnKartaModeluStop.disabled = true;
    try {
      await wyslij('/api/karta-modelu/stop');
      await odswiezKarteModelu();
      pokazInfo('Audyt karty modelu przerwany.');
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  function renderRaportKartyModelu(dane) {
    if (!dane || !dane.dostepny) {
      stan.raportKartyModelu = null;
      el.poziomKarty.textContent = '—';
      el.poziomKarty.className = 'badge ms-auto text-bg-secondary';
      el.dataKartyModelu.textContent = '—';
      el.podsumowanieKartyModelu.innerHTML =
        `<span class="text-muted">${escapeHtml(
          (dane && dane.komunikat) || 'Brak karty — uruchom audyt.',
        )}</span>`;
      el.tabelaMetrykKarty.innerHTML =
        '<tr><td colspan="8" class="text-muted small">Brak danych.</td></tr>';
      el.tabelaChecklistyKarty.innerHTML =
        '<tr><td colspan="4" class="text-muted small">Brak danych.</td></tr>';
      el.tabelaRyzykKarty.innerHTML =
        '<tr><td colspan="3" class="text-muted small">Brak danych.</td></tr>';
      el.tabelaZrodelKarty.innerHTML =
        '<tr><td colspan="4" class="text-muted small">Brak danych.</td></tr>';
      el.wnioskiKartyModelu.innerHTML =
        '<span class="text-muted">Wnioski pojawią się po audycie.</span>';
      el.wykresyKartyModelu.innerHTML =
        '<div class="text-muted small">Wykres pojawi się po audycie.</div>';
      el.ostrzezeniaKartyModelu.textContent =
        'Karta modelu to dokument edukacyjny — nie certyfikat i nie zgoda na wdrożenie systemu.';
      return;
    }

    stan.raportKartyModelu = dane;
    const wersja = dane.mtime || Date.now();
    const gotowosc = dane.gotowosc || {};
    const identyfikacja = dane.identyfikacja || {};
    const daneWej = dane.dane || {};
    const suma = daneWej.suma || {};
    const zrodla = dane.zrodla || [];
    const ryzyka = dane.ryzyka || [];
    const poziom = gotowosc.poziom || 'brak';
    const klasaPoziomu =
      poziom === 'dobra'
        ? 'text-bg-success'
        : poziom === 'średnia'
          ? 'text-bg-warning'
          : 'text-bg-danger';

    el.poziomKarty.textContent = `${formatuj(gotowosc.procent, 1)}% · ${poziom}`;
    el.poziomKarty.className = `badge ms-auto ${klasaPoziomu}`;
    el.dataKartyModelu.textContent = dane.wygenerowano
      ? dane.wygenerowano.replace('T', ' ')
      : '—';

    const karty = [
      [
        'Gotowość',
        `${formatuj(gotowosc.procent, 1)}%`,
        `${gotowosc.spelnione ?? 0} spełnionych · ${gotowosc.uwagi ?? 0} uwag`,
      ],
      [
        'Osoby',
        `${identyfikacja.liczba_osob ?? 0}`,
        (identyfikacja.osoby || []).join(', ') || '—',
      ],
      [
        'Zdjęcia testowe',
        `${identyfikacja.liczba_zdjec_test ?? 0}`,
        `train ${suma.train ?? 0} · val ${suma.val ?? 0}`,
      ],
      [
        'Ryzyka wysokie',
        `${ryzyka.filter((wpis) => wpis.poziom === 'wysokie').length}`,
        `${ryzyka.length} wszystkich`,
      ],
      [
        'Braki',
        `${gotowosc.braki ?? 0}`,
        `uwagi: ${gotowosc.uwagi ?? 0}`,
      ],
      [
        'Źródła',
        `${zrodla.filter((wpis) => wpis.dostepny).length}/${zrodla.length}`,
        `demo: ${zrodla.filter((wpis) => wpis.demo).length}`,
      ],
    ];

    el.podsumowanieKartyModelu.innerHTML =
      '<div class="row g-2">' +
      karty
        .map(
          ([nazwa, wartosc, dopisek]) =>
            '<div class="col-6"><div class="border rounded p-2 h-100">' +
            `<div class="text-muted text-uppercase" style="font-size:.65rem;">${nazwa}</div>` +
            `<div class="h5 mb-0 text-mono">${escapeHtml(wartosc)}</div>` +
            `<div class="text-muted" style="font-size:.7rem;">${escapeHtml(dopisek)}</div>` +
            '</div></div>',
        )
        .join('') +
      '</div>';

    const metryki = dane.metryki || [];
    el.tabelaMetrykKarty.innerHTML = metryki.length
      ? metryki
          .map((wpis) => {
            const demo = wpis.demo
              ? ' <span class="badge text-bg-secondary">demo</span>'
              : '';
            return (
              '<tr>' +
              `<td class="fw-semibold">${escapeHtml(wpis.zrodlo || '—')}${demo}</td>` +
              `<td class="small text-muted">${escapeHtml(
                (wpis.data || '—').replace('T', ' '),
              )}</td>` +
              `<td class="text-end text-mono">${formatujProcent(wpis.accuracy)}</td>` +
              `<td class="text-end text-mono">${formatujProcent(wpis.far)}</td>` +
              `<td class="text-end text-mono">${formatujProcent(wpis.frr)}</td>` +
              `<td class="text-end text-mono">${formatujProcent(wpis.eer)}</td>` +
              `<td class="text-end text-mono">${
                wpis.auc != null ? formatuj(wpis.auc, 3) : '—'
              }</td>` +
              `<td class="small text-muted">${escapeHtml(wpis.opis || '')}</td>` +
              '</tr>'
            );
          })
          .join('')
      : '<tr><td colspan="8" class="text-muted small">Brak raportów z metrykami.</td></tr>';

    const checklista = dane.checklista || [];
    el.tabelaChecklistyKarty.innerHTML = checklista.length
      ? checklista
          .map((pozycja) => {
            const [etykieta, klasa] =
              OPIS_STATUSU_CHECKLISTY[pozycja.status] ||
              OPIS_STATUSU_CHECKLISTY.brak;
            return (
              '<tr>' +
              `<td class="small text-muted">${escapeHtml(pozycja.kategoria || '—')}</td>` +
              `<td class="fw-semibold">${escapeHtml(pozycja.nazwa || '—')}</td>` +
              `<td><span class="badge ${klasa}">${etykieta}</span></td>` +
              `<td class="small">${escapeHtml(pozycja.opis || '')}</td>` +
              '</tr>'
            );
          })
          .join('')
      : '<tr><td colspan="4" class="text-muted small">Brak checklisty.</td></tr>';

    el.tabelaRyzykKarty.innerHTML = ryzyka.length
      ? ryzyka
          .map((wpis) => {
            const klasa =
              OPIS_POZIOMU_RYZYKA[wpis.poziom] || 'text-bg-secondary';
            return (
              '<tr>' +
              `<td class="fw-semibold">${escapeHtml(wpis.ryzyko || '—')}</td>` +
              `<td><span class="badge ${klasa}">${escapeHtml(
                wpis.poziom || '—',
              )}</span></td>` +
              `<td class="small">${escapeHtml(wpis.ograniczenie || '')}</td>` +
              '</tr>'
            );
          })
          .join('')
      : '<tr><td colspan="3" class="text-muted small">Brak ryzyk.</td></tr>';

    const wnioski = dane.wnioski || [];
    const rekomendacje = dane.rekomendacje || [];
    el.wnioskiKartyModelu.innerHTML =
      (wnioski.length
        ? `<div class="fw-semibold mb-1">Wnioski</div><ol class="mb-2 ps-3">${wnioski
            .map((tekst) => `<li class="mb-1">${escapeHtml(tekst)}</li>`)
            .join('')}</ol>`
        : '') +
      (rekomendacje.length
        ? `<div class="fw-semibold mb-1">Rekomendacje</div><ul class="mb-0 ps-3">${rekomendacje
            .map((tekst) => `<li class="mb-1">${escapeHtml(tekst)}</li>`)
            .join('')}</ul>`
        : '<span class="text-muted">Brak wniosków.</span>');

    el.tabelaZrodelKarty.innerHTML = zrodla.length
      ? zrodla
          .map((wpis) => {
            const status = wpis.dostepny
              ? wpis.demo
                ? '<span class="badge text-bg-warning">demo</span>'
                : '<span class="badge text-bg-success">dostępny</span>'
              : '<span class="badge text-bg-danger">brak</span>';
            return (
              '<tr>' +
              `<td class="fw-semibold">${escapeHtml(wpis.nazwa || '—')}</td>` +
              `<td class="small text-muted">${escapeHtml(
                wpis.wzgledna_sciezka || '—',
              )}</td>` +
              `<td class="small text-muted">${escapeHtml(
                (wpis.wygenerowano || '—').replace('T', ' '),
              )}</td>` +
              `<td>${status}${
                wpis.blad
                  ? `<div class="small text-danger">${escapeHtml(wpis.blad)}</div>`
                  : ''
              }</td>` +
              '</tr>'
            );
          })
          .join('')
      : '<tr><td colspan="4" class="text-muted small">Brak źródeł.</td></tr>';

    const wykresy = Object.entries(dane.wykresy || {});
    el.wykresyKartyModelu.innerHTML = wykresy.length
      ? wykresy
          .map(([klucz, plik]) => {
            const opis =
              klucz === 'gotowosc'
                ? 'Gotowość dokumentacyjna według kategorii'
                : klucz;
            const adres = `/api/karta-modelu/wykres/${encodeURIComponent(
              plik,
            )}?v=${wersja}`;
            return (
              '<img class="wykres-ewaluacji" src="' +
              adres +
              '" alt="' +
              escapeHtml(opis) +
              '" loading="lazy">' +
              `<div class="small text-muted mt-2 text-center">${escapeHtml(opis)}</div>`
            );
          })
          .join('')
      : '<div class="text-muted small">Brak wykresów.</div>';

    const ostrzezenia = dane.ostrzezenia || [];
    el.ostrzezeniaKartyModelu.innerHTML = ostrzezenia.length
      ? ostrzezenia
          .map(
            (tekst, indeks) =>
              `<p class="${indeks === ostrzezenia.length - 1 ? 'mb-0' : 'mb-1'}">${escapeHtml(tekst)}</p>`,
          )
          .join('')
      : 'Karta modelu to dokument edukacyjny — nie certyfikat i nie zgoda na wdrożenie systemu.';
  }

  async function odswiezRaportKartyModelu() {
    try {
      const dane = await pobierz('/api/karta-modelu/raport');
      renderRaportKartyModelu(dane);
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  async function odswiezMarkdownKartyModelu() {
    if (stan.markdownKartyZaladowany) {
      return;
    }
    try {
      const dane = await pobierz('/api/karta-modelu/markdown');
      if (dane && dane.dostepny) {
        stan.markdownKartyModelu = dane.tresc;
        stan.markdownKartyZaladowany = true;
        el.markdownKarty.textContent = dane.tresc;
      } else {
        el.markdownKarty.textContent =
          (dane && dane.komunikat) || 'Brak podglądu karty.';
      }
    } catch (blad) {
      el.markdownKarty.textContent = blad.message;
    }
  }

  // -------------------------------------------------------- test trudny
  function renderTestTrudny(dane) {
    const [opis, klasa] = OPIS_TESTU_TRUDNEGO[dane.stan] || OPIS_TESTU_TRUDNEGO.bezczynny;
    el.badgeTestTrudny.textContent = opis;
    el.badgeTestTrudny.className = `badge ms-auto ${klasa}`;
    el.etapTestTrudny.textContent = dane.etap || 'Gotowy do uruchomienia';
    el.procentTestTrudny.textContent = `${Math.round(dane.postep || 0)}%`;
    ustawPostep(el.pasekTestTrudny, dane.postep);

    const trwa = dane.stan === 'dziala';
    el.btnTestTrudnyStart.disabled = trwa;
    el.btnTestTrudnyStop.disabled = !trwa;
    el.pasekTestTrudny.classList.toggle('progress-bar-animated', trwa);
    el.pasekTestTrudny.classList.toggle('progress-bar-striped', trwa);

    el.czasTestTrudny.textContent = dane.czas_s ? `Czas: ${opisCzasu(dane.czas_s)}` : '—';

    el.alertTestTrudny.classList.toggle('d-none', dane.stan !== 'gotowe');
    if (dane.stan === 'gotowe') {
      el.alertTestTrudny.textContent =
        'Test trudny zakończony. Raport i wykresy są gotowe.';
    }

    const bladWidoczny = dane.stan === 'blad' || dane.stan === 'przerwany';
    el.alertTestTrudnyBlad.classList.toggle('d-none', !bladWidoczny);
    if (bladWidoczny) {
      el.alertTestTrudnyBlad.textContent =
        dane.blad || 'Test trudny nie został ukończony.';
    }

    const log = (dane.log || []).join('\n');
    if (log && el.logTestTrudny.textContent !== log) {
      el.logTestTrudny.textContent = log;
      el.logTestTrudny.scrollTop = el.logTestTrudny.scrollHeight;
    }
  }

  async function odswiezTestTrudny() {
    try {
      const dane = await pobierz('/api/test-trudny/status');
      renderTestTrudny(dane);
      if (dane.czas_raportu && dane.czas_raportu !== stan.czasRaportuTestTrudny) {
        stan.czasRaportuTestTrudny = dane.czas_raportu;
        await odswiezRaportTestuTrudnego();
      }
      return dane;
    } catch (blad) {
      pokazBlad(blad.message);
      return null;
    }
  }

  async function startTestuTrudnego() {
    el.btnTestTrudnyStart.disabled = true;
    try {
      await wyslij('/api/test-trudny/start');
      el.logTestTrudny.textContent = 'Uruchamianie testu trudnego…';
      pokazInfo('Test trudny uruchomiony.');
      await odswiezTestTrudny();
    } catch (blad) {
      pokazBlad(blad.message);
      el.btnTestTrudnyStart.disabled = false;
    }
  }

  async function stopTestuTrudnego() {
    el.btnTestTrudnyStop.disabled = true;
    try {
      await wyslij('/api/test-trudny/stop');
      await odswiezTestTrudny();
      pokazInfo('Test trudny przerwany.');
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  function renderRaportTestuTrudnego(dane) {
    if (!dane || !dane.dostepny) {
      el.dataRaportuTestTrudny.textContent = '—';
      el.podsumowanieTestTrudny.innerHTML =
        `<span class="text-muted">${escapeHtml(
          (dane && dane.komunikat) || 'Brak raportu — uruchom test trudny.',
        )}</span>`;
      el.tabelaPorownaniaTrudny.innerHTML =
        '<tr><td colspan="4" class="text-muted small">Brak danych.</td></tr>';
      el.tabelaMetrykTrudny.innerHTML =
        '<tr><td colspan="4" class="text-muted small">Brak danych.</td></tr>';
      el.wykresyTestTrudny.innerHTML =
        '<div class="col-12 text-muted small">Wykresy pojawią się po teście trudnym.</div>';
      return;
    }

    stan.raportTestuTrudnego = dane;
    const wersja = dane.mtime || Date.now();
    const prototypy = dane.prototypy || {};
    const metryki = prototypy.metryki || {};
    const ci = (prototypy.przedzialy_ufnosci || {}).metryki || {};
    const informacje = dane.dane || {};
    const porownanie = dane.porownanie_latwy_trudny || {};
    const latwy = porownanie.latwy || null;

    el.dataRaportuTestTrudny.textContent = dane.wygenerowano
      ? dane.wygenerowano.replace('T', ' ')
      : '—';

    const karty = [
      ['Accuracy', formatujProcent(metryki.accuracy), `${metryki.poprawne ?? '—'}/${metryki.liczba_znanych ?? '—'} · ${formatujCI(ci.accuracy)}`],
      ['FAR', formatujProcent(metryki.far), `${metryki.zaakceptowani_obcy ?? '—'} obcych · ${formatujCI(ci.far)}`],
      ['FRR', formatujProcent(metryki.frr), `${metryki.odrzucone_znane ?? '—'} odrzuconych · ${formatujCI(ci.frr)}`],
      ['EER', formatujProcent(prototypy.eer), `${prototypy.prog_eer != null ? `próg ${formatuj(prototypy.prog_eer, 2)}` : '—'} · ${formatujCI(ci.eer)}`],
      ['AUC', prototypy.auc != null ? formatuj(prototypy.auc, 3) : '—', formatujCI(ci.auc, false)],
    ];

    el.podsumowanieTestTrudny.innerHTML =
      '<div class="row g-2">' +
      karty
        .map(
          ([nazwa, wartosc, dopisek]) =>
            '<div class="col-6"><div class="border rounded p-2 h-100">' +
            `<div class="text-muted text-uppercase" style="font-size:.65rem;">${nazwa}</div>` +
            `<div class="h5 mb-0 text-mono">${wartosc}</div>` +
            `<div class="text-muted" style="font-size:.7rem;">${dopisek}</div>` +
            '</div></div>',
        )
        .join('') +
      '</div>' +
      `<p class="small text-muted mt-2 mb-0">Folder: ${escapeHtml(informacje.folder || '—')}` +
      ` · znani: ${informacje.zdjecia_znanych ?? '—'} zdjęć` +
      ` · obcy: ${informacje.zdjecia_obcych ?? '—'} zdjęć` +
      ` · czas: ${formatuj(dane.czas_s, 0)} s</p>` +
      ((informacje.brakujace_osoby || []).length
        ? `<p class="small text-warning-emphasis mb-0">Brak zdjęć osób: ${escapeHtml(
            informacje.brakujace_osoby.join(', '),
          )}</p>`
        : '');

    const pobierzWartosc = (zrodlo, klucz) => {
      if (!zrodlo) {
        return null;
      }
      if (klucz === 'eer' || klucz === 'auc') {
        return zrodlo[klucz] ?? null;
      }
      return (zrodlo.metryki || {})[klucz] ?? null;
    };

    const wiersze = [];
    const metrykiPorownania = [
      ['accuracy', 'Accuracy', true],
      ['far', 'FAR', true],
      ['frr', 'FRR', true],
      ['eer', 'EER', true],
      ['auc', 'AUC', false],
    ];
    metrykiPorownania.forEach(([klucz, nazwa, procent]) => {
      const stara = pobierzWartosc(latwy, klucz);
      const nowa = pobierzWartosc(prototypy, klucz);
      let roznica = '—';
      let klasa = '';
      let roznicaWartosc = null;
      if (stara != null && nowa != null) {
        roznicaWartosc = nowa - stara;
        // Dla FAR i EER mniej = lepiej, więc dodatnia różnica jest zła.
        const kierunek = klucz === 'far' || klucz === 'eer' ? -1 : 1;
        if (Math.abs(roznicaWartosc) > 1e-9) {
          klasa = roznicaWartosc * kierunek > 0 ? 'text-success' : 'text-danger';
        }
        roznica = procent
          ? `${roznicaWartosc >= 0 ? '+' : ''}${formatuj(roznicaWartosc * 100)} pkt proc.`
          : `${roznicaWartosc >= 0 ? '+' : ''}${formatuj(roznicaWartosc, 3)}`;
      }
      const sformatuj = (wartosc) =>
        wartosc == null ? '—' : procent ? formatujProcent(wartosc) : formatuj(wartosc, 3);
      wiersze.push(
        '<tr>' +
          `<td class="fw-semibold">${nazwa}</td>` +
          `<td class="text-end text-mono">${sformatuj(stara)}</td>` +
          `<td class="text-end text-mono">${sformatuj(nowa)}</td>` +
          `<td class="text-end text-mono ${klasa}">${escapeHtml(roznica)}</td>` +
          '</tr>',
      );
    });

    el.tabelaPorownaniaTrudny.innerHTML = wiersze.length
      ? wiersze.join('')
      : '<tr><td colspan="4" class="text-muted small">Brak danych z kroku 7.</td></tr>';

    const naOsobe = Object.entries(prototypy.na_osobe || {});
    el.tabelaMetrykTrudny.innerHTML = naOsobe.length
      ? naOsobe
          .map(
            ([osoba, metryka]) =>
              '<tr>' +
              `<td class="fw-semibold">${escapeHtml(osoba)}</td>` +
              `<td class="text-end text-mono">${metryka.zdjecia}</td>` +
              `<td class="text-end text-mono">${metryka.poprawne}</td>` +
              `<td class="text-end text-mono">${formatujProcent(metryka.recall)}</td>` +
              '</tr>',
          )
          .join('')
      : '<tr><td colspan="4" class="text-muted small">Brak danych.</td></tr>';

    const wykresy = Object.entries(dane.wykresy || {});
    el.wykresyTestTrudny.innerHTML = wykresy.length
      ? wykresy
          .map(([klucz, plik]) => {
            const opis = OPIS_WYKRESOW_TESTU_TRUDNEGO[klucz] || klucz;
            const adres = `/api/test-trudny/wykres/${encodeURIComponent(plik)}?v=${wersja}`;
            return (
              '<div class="col-xl-6"><div class="card h-100 border">' +
              '<div class="card-body p-2">' +
              `<img class="wykres-ewaluacji" src="${adres}" alt="${escapeHtml(opis)}" loading="lazy">` +
              `<div class="small text-muted mt-2 text-center">${escapeHtml(opis)}</div>` +
              '</div></div></div>'
            );
          })
          .join('')
      : '<div class="col-12 text-muted small">Brak wykresów.</div>';

    const ostrzezenia = informacje.ostrzezenia || [];
    el.ostrzezeniaTestTrudny.innerHTML = ostrzezenia.length
      ? ostrzezenia
          .map(
            (tekst, indeks) =>
              `<p class="${indeks === ostrzezenia.length - 1 ? 'mb-0' : 'mb-1'}">${escapeHtml(tekst)}</p>`,
          )
          .join('')
      : 'Trudny test mierzy model w innych warunkach niż trening.';
  }

  async function odswiezRaportTestuTrudnego() {
    try {
      const dane = await pobierz('/api/test-trudny/raport');
      renderRaportTestuTrudnego(dane);
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  // ----------------------------------------------------------- frekwencja
  const dzisiejszaData = () => {
    const teraz = new Date();
    const miesiac = String(teraz.getMonth() + 1).padStart(2, '0');
    const dzien = String(teraz.getDate()).padStart(2, '0');
    return `${teraz.getFullYear()}-${miesiac}-${dzien}`;
  };

  // Czas w bazie jest zapisany jako ISO, np. "2026-11-25T08:15:00".
  const godzina = (czas) =>
    typeof czas === 'string' && czas.length >= 19 ? czas.slice(11, 19) : '—';

  function renderRejestrStatus(dane) {
    stan.rejestr = dane;
    el.przelacznikRejestru.checked = Boolean(dane.wlaczony);
    el.statWpisow.textContent = String(dane.liczba_wpisow ?? 0);
    el.retencjaInfo.textContent = String(dane.retencja_dni ?? 90);

    const czesci = [];
    if (dane.plik) {
      czesci.push(`Baza: ${dane.plik}`);
    }
    if (dane.odstep_s) {
      czesci.push(`Zapis najwyżej co ${Math.round(dane.odstep_s / 60)} min`);
    }
    el.infoRejestru.textContent = czesci.join(' · ');

    if (dane.blad) {
      el.ostrzezenieRejestru.textContent = dane.blad;
      el.ostrzezenieRejestru.classList.remove('d-none');
    } else {
      el.ostrzezenieRejestru.classList.add('d-none');
    }
  }

  function renderDzienFrekwencji(dane) {
    const obecni = dane.obecni || [];
    const nieobecni = dane.nieobecni || [];
    const osoby = dane.osoby || [];

    el.statObecni.textContent = String(obecni.length);
    el.statNieobecni.textContent = String(nieobecni.length);
    el.statRozpoznan.textContent = String(dane.liczba_rozpoznan ?? 0);
    el.badgeFrekwencji.textContent = `${obecni.length}/${osoby.length}`;
    el.dataFrekwencji.value = dane.data || el.dataFrekwencji.value || dzisiejszaData();

    el.tabelaObecnych.innerHTML = obecni.length
      ? obecni
          .map(
            (wpis) =>
              '<tr>' +
              `<td class="ps-3">${escapeHtml(wpis.osoba)}</td>` +
              `<td>${godzina(wpis.pierwsze)}</td>` +
              `<td>${godzina(wpis.ostatnie)}</td>` +
              `<td class="text-end pe-3">${wpis.liczba}</td>` +
              '</tr>'
          )
          .join('')
      : '<tr><td colspan="4" class="text-muted small ps-3">Brak rozpoznań tego dnia.</td></tr>';

    el.listaNieobecnych.innerHTML = nieobecni.length
      ? nieobecni
          .map(
            (osoba) =>
              `<span class="badge text-bg-light border me-1 mb-1">${escapeHtml(osoba)}</span>`
          )
          .join('')
      : '<span class="text-muted">Brak listy osób — dodaj twarze i wytrenuj model.</span>';

    // Zachowujemy wybór użytkownika, bo lista jest przebudowywana przy
    // każdym odświeżeniu (co kilka sekund).
    const wybrana = el.osobaDopisz.value;
    el.osobaDopisz.innerHTML =
      '<option value="">Wybierz osobę…</option>' +
      osoby
        .map(
          (osoba) =>
            `<option value="${escapeHtml(osoba)}">${escapeHtml(osoba)}</option>`
        )
        .join('');
    if (osoby.includes(wybrana)) {
      el.osobaDopisz.value = wybrana;
    }
  }

  function renderOstatnieRejestru(wpisy) {
    el.tabelaOstatnich.innerHTML = wpisy.length
      ? wpisy
          .map((wpis) => {
            const podobienstwo =
              wpis.podobienstwo === null || wpis.podobienstwo === undefined
                ? '—'
                : `${formatuj(wpis.podobienstwo * 100)}%`;
            const zrodlo = wpis.zrodlo === 'recznie' ? 'ręcznie' : 'kamera';
            return (
              '<tr>' +
              `<td class="ps-3 text-nowrap">${escapeHtml(godzina(wpis.czas))}</td>` +
              `<td>${escapeHtml(wpis.osoba)}</td>` +
              `<td class="small text-muted">${zrodlo}</td>` +
              `<td class="text-end pe-3">${podobienstwo}</td>` +
              '</tr>'
            );
          })
          .join('')
      : '<tr><td colspan="4" class="text-muted small ps-3">Brak wpisów.</td></tr>';
  }

  async function odswiezFrekwencje() {
    const data = el.dataFrekwencji.value || dzisiejszaData();
    try {
      const [status, dzien, ostatnie] = await Promise.all([
        pobierz('/api/rejestr/status'),
        pobierz(`/api/rejestr/dzien?data=${encodeURIComponent(data)}`),
        pobierz('/api/rejestr/ostatnie?limit=20'),
      ]);
      renderRejestrStatus(status);
      renderDzienFrekwencji(dzien);
      renderOstatnieRejestru(ostatnie.wpisy || []);
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  async function przelaczRejestr() {
    const wlaczone = el.przelacznikRejestru.checked;
    try {
      const dane = await wyslij('/api/rejestr/wlacz', { wlaczone });
      renderRejestrStatus(dane.status || {});
      pokazInfo(
        wlaczone
          ? 'Rejestr włączony — rozpoznania będą zapisywane.'
          : 'Rejestr wyłączony — nowe rozpoznania nie będą zapisywane.'
      );
    } catch (blad) {
      el.przelacznikRejestru.checked = !wlaczone;
      pokazBlad(blad.message);
    }
  }

  async function dopiszObecnosc() {
    const osoba = el.osobaDopisz.value;
    const data = el.dataFrekwencji.value || dzisiejszaData();
    if (!osoba) {
      pokazBlad('Wybierz osobę do dopisania.');
      return;
    }
    el.btnDopiszObecnosc.disabled = true;
    try {
      await wyslij('/api/rejestr/dopisz', { osoba, data });
      pokazInfo(`Dopisano obecność: ${osoba}.`);
      await odswiezFrekwencje();
    } catch (blad) {
      pokazBlad(blad.message);
    } finally {
      el.btnDopiszObecnosc.disabled = false;
    }
  }

  async function eksportujFrekwencje() {
    const data = el.dataFrekwencji.value || dzisiejszaData();
    try {
      const odpowiedz = await fetch(
        `/api/rejestr/eksport?data=${encodeURIComponent(data)}`,
        { cache: 'no-store' }
      );
      if (!odpowiedz.ok) {
        let komunikat = 'Nie udało się wyeksportować CSV.';
        try {
          const dane = await odpowiedz.json();
          komunikat = dane.komunikat || komunikat;
        } catch (_) {
          /* odpowiedź mogła nie mieć JSON-a */
        }
        throw new Error(komunikat);
      }
      // Pobieramy plik jako blob, żeby pywebview nie opuszczał panelu.
      const blob = await odpowiedz.blob();
      const adres = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = adres;
      link.download = `frekwencja_${data}.csv`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(adres);
      pokazInfo(`Eksport CSV: frekwencja_${data}.csv`);
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  // ---------------------------------------------- wyniki nauki (nauczyciel)
  // Raport z quizów, laboratoriów i eksperymentów. Ten sam endpoint zasila
  // widok i eksporty, więc tabela zawsze zgadza się z pobranym plikiem.
  function renderWynikiNauki(raport) {
    stan.raportNauki = raport;
    const quizy = raport.quizy || {};
    const osoby = raport.osoby || {};
    const laby = (raport.laby && raport.laby.uczniowie) || {};
    const identyfikatory = Array.from(
      new Set([...Object.keys(osoby), ...Object.keys(laby)])
    ).sort((a, b) => a.localeCompare(b, 'pl'));

    el.badgeWynikowNauki.textContent = String(identyfikatory.length);
    el.infoWynikowNauki.textContent = raport.wygenerowano
      ? `${tlumacz('nauka.wygenerowano', 'Wygenerowano')}: ${raport.wygenerowano}`
      : '';

    el.tabelaWynikowUczniow.innerHTML = identyfikatory.length
      ? identyfikatory
          .map((identyfikator) => {
            const quiz = osoby[identyfikator] || {};
            const wpisyLabow = laby[identyfikator] || {};
            const wartosci = Object.values(wpisyLabow);
            const zaliczone = wartosci.filter(
              (wpis) => wpis && wpis.ok === true
            ).length;
            const srednia =
              quiz.sredni_procent === undefined
                ? '—'
                : `${formatuj(quiz.sredni_procent)}%`;
            return (
              '<tr>' +
              `<td class="ps-3">${escapeHtml(identyfikator)}</td>` +
              `<td class="text-end">${srednia}</td>` +
              `<td class="text-end">${quiz.liczba_wynikow ?? 0}</td>` +
              `<td class="text-end pe-3">${zaliczone}/${wartosci.length}</td>` +
              '</tr>'
            );
          })
          .join('')
      : `<tr><td colspan="4" class="text-muted small ps-3">${escapeHtml(
          tlumacz('nauka.brak', 'Brak wyników.')
        )}</td></tr>`;

    const quizyLista = Object.entries(quizy);
    el.podsumowanieQuizow.innerHTML = quizyLista.length
      ? quizyLista
          .map(
            ([quizId, stat]) =>
              '<div class="mb-1">' +
              `<span class="fw-semibold">${escapeHtml(stat.tytul || quizId)}</span>: ` +
              `${formatuj(stat.sredni_procent)}% ` +
              `<span class="text-muted">(${stat.liczba_wynikow} / ${stat.liczba_osob})</span>` +
              '</div>'
          )
          .join('')
      : `<span class="text-muted">${escapeHtml(
          tlumacz('nauka.brak.quizow', 'Brak wyników quizów.')
        )}</span>`;

    const podsumowanieLabow = Object.entries(
      (raport.laby && raport.laby.podsumowanie) || {}
    );
    el.podsumowanieLabow.innerHTML = podsumowanieLabow.length
      ? podsumowanieLabow
          .map(
            ([numer, stat]) =>
              '<div class="mb-1">' +
              `<span class="fw-semibold">Lab ${escapeHtml(numer)}</span> ` +
              `<span class="text-muted">${escapeHtml(stat.nazwa || '')}</span>: ` +
              `${stat.liczba_ok}/${stat.liczba_osob} OK` +
              '</div>'
          )
          .join('')
      : `<span class="text-muted">${escapeHtml(
          tlumacz('nauka.brak.labow', 'Brak wyników laboratoriów.')
        )}</span>`;

    const bledy = Object.entries(raport.typowe_bledy || {});
    el.listaTypowychBledow.innerHTML = bledy.length
      ? bledy
          .map(([quizId, pozycje]) => {
            const tytul = (quizy[quizId] && quizy[quizId].tytul) || quizId;
            const wpisy = (pozycje || [])
              .map(
                (pozycja) =>
                  `<li>${escapeHtml(pozycja.tresc || pozycja.id)} ` +
                  `<span class="text-muted">(${pozycja.liczba_bledow}×, ` +
                  `${formatuj(pozycja.odsetek)}%)</span></li>`
              )
              .join('');
            return (
              '<div class="mb-2">' +
              `<div class="fw-semibold">${escapeHtml(tytul)}</div>` +
              `<ul class="mb-0 ps-3">${wpisy}</ul>` +
              '</div>'
            );
          })
          .join('')
      : `<span class="text-muted">${escapeHtml(
          tlumacz('nauka.brak.bledow', 'Brak danych o błędach.')
        )}</span>`;
  }

  async function odswiezWynikiNauki() {
    el.infoWynikowNauki.textContent = tlumacz('nauka.ladowanie', 'Wczytywanie…');
    el.bladWynikowNauki.classList.add('d-none');
    try {
      const dane = await pobierz('/api/nauczyciel/raport');
      renderWynikiNauki(dane.raport || {});
    } catch (blad) {
      el.infoWynikowNauki.textContent = tlumacz(
        'nauka.blad',
        'Nie udało się wczytać wyników.'
      );
      el.bladWynikowNauki.textContent = blad.message;
      el.bladWynikowNauki.classList.remove('d-none');
      el.tabelaWynikowUczniow.innerHTML =
        `<tr><td colspan="4" class="text-muted small ps-3">` +
        `${escapeHtml(blad.message)}</td></tr>`;
    }
  }

  async function pobierzRaportNauki(format) {
    const rozszerzenie = format === 'csv' ? 'csv' : 'md';
    try {
      const odpowiedz = await fetch(
        `/api/nauczyciel/raport.${rozszerzenie}`,
        { cache: 'no-store' }
      );
      if (!odpowiedz.ok) {
        let komunikat = `Nie udało się pobrać raportu (${rozszerzenie.toUpperCase()}).`;
        try {
          const dane = await odpowiedz.json();
          komunikat = dane.komunikat || komunikat;
        } catch (_) {
          /* odpowiedź mogła nie mieć JSON-a */
        }
        throw new Error(komunikat);
      }
      // Pobieramy plik jako blob, żeby pywebview nie opuszczał panelu.
      const blob = await odpowiedz.blob();
      const adres = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = adres;
      link.download = `raport_nauczyciela.${rozszerzenie}`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(adres);
      pokazInfo(`Pobrano raport: raport_nauczyciela.${rozszerzenie}`);
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  async function usunDzienRejestru() {
    const data = el.poleUsunDzien.value.trim();
    if (!data) {
      pokazBlad('Wpisz datę, aby potwierdzić usunięcie.');
      return;
    }
    el.btnUsunDzien.disabled = true;
    try {
      const dane = await wyslij('/api/rejestr/usun-dzien', {
        data,
        potwierdzenie: data,
      });
      pokazInfo(`Usunięto wpisów z dnia ${data}: ${dane.usunieto}.`);
      el.poleUsunDzien.value = '';
      await odswiezFrekwencje();
    } catch (blad) {
      pokazBlad(blad.message);
    } finally {
      el.btnUsunDzien.disabled = false;
    }
  }

  async function wyczyscRejestr() {
    const potwierdzenie = el.poleWyczysc.value.trim();
    if (potwierdzenie !== 'WYCZYSC') {
      pokazBlad('Wpisz WYCZYSC, aby potwierdzić wyczyszczenie rejestru.');
      return;
    }
    el.btnWyczyscRejestr.disabled = true;
    try {
      const dane = await wyslij('/api/rejestr/wyczysc', { potwierdzenie });
      pokazInfo(`Wyczyszczono rejestr. Usunięto wpisów: ${dane.usunieto}.`);
      el.poleWyczysc.value = '';
      await odswiezFrekwencje();
    } catch (blad) {
      pokazBlad(blad.message);
    } finally {
      el.btnWyczyscRejestr.disabled = false;
    }
  }

  // ----------------------------------------------------------------- baza
  function renderBaza(dane) {
    const osoby = dane.osoby || [];
    el.badgeBazy.textContent = String(osoby.length);

    if (!osoby.length) {
      el.listaOsob.innerHTML =
        '<div class="col-12 text-center text-muted py-4">' +
        '<p class="mb-2">Baza jest pusta.</p>' +
        '<button class="btn btn-sm btn-primary" type="button" data-przejdz="dodawanie">Dodaj pierwszą twarz</button>' +
        '</div>';
    } else {
      el.listaOsob.innerHTML = osoby
        .map((osoba) => {
          const zdjecie = osoba.przyklady && osoba.przyklady[0];
          const miniatura = zdjecie
            ? `<img class="person-thumb" src="${zdjecie}" alt="Zdjęcie: ${escapeHtml(osoba.nazwa)}" loading="lazy">`
            : '<div class="person-thumb person-thumb-brak">brak</div>';
          return (
            '<div class="col-md-6 col-xxl-4">' +
            '<div class="card app-card h-100"><div class="row g-0">' +
            `<div class="col-4">${miniatura}</div>` +
            '<div class="col-8"><div class="card-body p-3 d-flex flex-column h-100">' +
            `<div class="fw-semibold text-truncate" title="${escapeHtml(osoba.nazwa)}">${escapeHtml(osoba.nazwa)}</div>` +
            `<div class="small text-muted mb-2">${osoba.zdjecia} ${odmianaZdjęć(osoba.zdjecia)}</div>` +
            '<button class="btn btn-sm btn-outline-danger mt-auto align-self-start" type="button" ' +
            `data-usun="${escapeHtml(osoba.nazwa)}">Usuń</button>` +
            '</div></div></div></div></div>'
          );
        })
        .join('');
    }

    const model = dane.model || {};
    const silnik = dane.silnik || {};
    const osobyModelu = model.osoby || [];
    if (model.blad) {
      el.infoModeluBazy.innerHTML = `<span class="text-danger">${escapeHtml(model.blad)}</span>`;
    } else if (!model.istnieje) {
      el.infoModeluBazy.innerHTML =
        'Brak wytrenowanego modelu. Dodaj twarze i uruchom <strong>Trening</strong>.';
    } else {
      el.infoModeluBazy.innerHTML =
        `<p class="mb-1"><strong>Osoby w modelu:</strong> ${
          osobyModelu.length ? osobyModelu.map(escapeHtml).join(', ') : '—'
        }</p>` +
        `<p class="mb-1"><strong>Wymiar cech:</strong> ${model.wymiar ?? '—'}</p>` +
        `<p class="mb-0"><strong>Silnik:</strong> ${
          silnik.gotowy ? `gotowy (${escapeHtml(silnik.urzadzenie || 'cpu')})` : 'nieaktywny'
        }</p>`;
    }
  }

  async function odswiezBaze() {
    try {
      const dane = await pobierz('/api/baza');
      renderBaza(dane);
      renderInfoModelu(dane.model || {}, dane.silnik || {});
    } catch (blad) {
      pokazBlad(blad.message);
    }
  }

  // Informacje o modelu są potrzebne w dwóch widokach (trening i baza).
  function renderInfoModelu(model, silnik) {
    const osoby = model.osoby || [];
    if (model.blad) {
      el.modelWTreningu.innerHTML = `<span class="text-danger">${escapeHtml(model.blad)}</span>`;
      return;
    }
    el.modelWTreningu.innerHTML = model.istnieje
      ? `<p class="mb-1"><strong>Osób:</strong> ${osoby.length}</p>` +
        `<p class="mb-1"><strong>Osoby:</strong> ${
          osoby.length ? osoby.map(escapeHtml).join(', ') : '—'
        }</p>` +
        `<p class="mb-1"><strong>Wymiar cech:</strong> ${model.wymiar ?? '—'}</p>` +
        `<p class="mb-0"><strong>Silnik:</strong> ${
          silnik.gotowy ? 'wczytany' : 'nieaktywny'
        }</p>`
      : '<span class="text-muted">Brak wytrenowanego modelu.</span>';
  }

  async function odswiezInfoModelu() {
    try {
      const dane = await pobierz('/api/baza');
      renderInfoModelu(dane.model || {}, dane.silnik || {});
    } catch (_) {
      /* widok treningu pokaże własny komunikat błędu */
    }
  }

  function otworzModalUsun(osoba) {
    stan.osobaDoUsuniecia = osoba;
    el.usunOsobaNazwa.textContent = osoba;
    el.usunPrzetrenuj.checked = true;
    modalUsun.show();
  }

  async function potwierdzUsuniecie() {
    const osoba = stan.osobaDoUsuniecia;
    if (!osoba) {
      return;
    }
    el.btnPotwierdzUsun.disabled = true;
    try {
      const dane = await wyslij('/api/baza/usun', {
        osoba,
        potwierdzenie: osoba,
        przetrenuj: el.usunPrzetrenuj.checked,
      });
      modalUsun.hide();
      pokazInfo(
        dane.przetrenowano
          ? `Usunięto „${osoba}”. Uruchomiono ponowny trening.`
          : `Usunięto „${osoba}”.`,
      );
      await odswiezBaze();
      if (dane.przetrenowano) {
        await odswiezTrening();
      }
    } catch (blad) {
      pokazBlad(blad.message);
    } finally {
      el.btnPotwierdzUsun.disabled = false;
      stan.osobaDoUsuniecia = null;
    }
  }

  // -------------------------------------------------------------- sidebar
  function synchronizujAriaSidebar() {
    const otwarty =
      window.innerWidth < 992
        ? document.body.classList.contains('sidebar-otwarty')
        : !document.body.classList.contains('sidebar-zwiniety');
    el.btnSidebar.setAttribute('aria-expanded', String(otwarty));
  }

  function zamknijSidebar() {
    document.body.classList.remove('sidebar-otwarty');
    synchronizujAriaSidebar();
  }

  function przelaczSidebar() {
    if (window.innerWidth < 992) {
      document.body.classList.toggle('sidebar-otwarty');
    } else {
      document.body.classList.toggle('sidebar-zwiniety');
    }
    synchronizujAriaSidebar();
  }

  function synchronizujSuwaki() {
    el.progWartosc.textContent = formatuj(el.prog.value, 2);
    el.proporcjaWartosc.textContent = formatuj(el.proporcja.value, 2);
    el.korektaProguWartosc.textContent = formatuj(el.korektaProgu.value, 2);
    el.progTestZyciaWartosc.textContent = formatuj(el.progTestZycia.value, 2);
  }

  function aktualizujWskazowkeZbierania() {
    if (stan.status && stan.status.dziala && stan.status.tryb === 'zbieranie') {
      return;
    }
    const cel = Number.parseInt(el.celZdjec.value, 10) || 0;
    el.licznikZdjec.textContent = `0 / ${cel || 'bez limitu'}`;
    ustawPostep(el.pasekZbierania, 0);
    el.wskazowkaZbierania.innerHTML = el.testTrudnyZbieranie.checked
      ? 'Tryb <strong>test trudny</strong>: zdjęcia trafią do <code>data/raw_test</code>. ' +
        'Zbierz je w innych warunkach niż trening (inny dzień, światło, kąt), ' +
        'żeby pomiar był uczciwy.'
      : 'Ustaw twarz w kadrze i kliknij <strong>Start</strong>. Zdjęcia zapisują ' +
        'się automatycznie co ok. 0,3 s. Zbierz różne kąty głowy, oświetlenie ' +
        'i wyraz twarzy (min. 150–300 zdjęć).';
  }

  // ------------------------------------------------------ tryb lekcji
  const LEKCJA_KLUCZ_UKONCZONE = 'projekt-lekcja-ukonczone';
  const LEKCJA_KROKI = 4;

  function czyLocalStorageDziala() {
    try {
      const proba = '__lekcja_test__';
      localStorage.setItem(proba, '1');
      localStorage.removeItem(proba);
      return true;
    } catch (blad) {
      return false;
    }
  }

  function wczytajUkonczoneLekcji() {
    try {
      const dane = JSON.parse(
        localStorage.getItem(LEKCJA_KLUCZ_UKONCZONE) || '[]'
      );
      if (!Array.isArray(dane)) {
        return [];
      }
      return dane
        .map(Number)
        .filter(
          (numer) =>
            Number.isInteger(numer) && numer >= 1 && numer <= LEKCJA_KROKI
        );
    } catch (blad) {
      return [];
    }
  }

  function zapiszUkonczoneLekcji(lista) {
    try {
      localStorage.setItem(LEKCJA_KLUCZ_UKONCZONE, JSON.stringify(lista));
      return true;
    } catch (blad) {
      return false;
    }
  }

  function renderujLekcje() {
    if (!el.lekcjaStepper) {
      return;
    }
    const ukonczone = new Set(wczytajUkonczoneLekcji());
    el.lekcjaStepper.querySelectorAll('[data-krok]').forEach((krok) => {
      const numer = Number(krok.dataset.krok);
      const zrobione = ukonczone.has(numer);
      krok.classList.toggle('lekcja-krok-zrobiony', zrobione);
      const status = krok.querySelector('.lekcja-krok-status');
      if (status) {
        status.textContent = zrobione
          ? tlumacz('lekcja.status.zrobione', 'Zrobione')
          : tlumacz('lekcja.status.do.zrobienia', 'Do zrobienia');
        status.className =
          'badge lekcja-krok-status ' +
          (zrobione ? 'text-bg-success' : 'text-bg-secondary');
      }
      const karta = document.querySelector(`[data-karta-kroku="${numer}"]`);
      if (karta) {
        karta.classList.toggle('lekcja-karta-zrobiona', zrobione);
      }
    });

    const liczba = ukonczone.size;
    el.lekcjaPostep.textContent = `${liczba}/${LEKCJA_KROKI}`;
    ustawPostep(el.lekcjaPasekWypelnienie, (100 * liczba) / LEKCJA_KROKI);
    // Pasek ma aria-valuemax=4, więc nadpisujemy procentową wartość z ustawPostep.
    el.lekcjaPasek.setAttribute('aria-valuenow', String(liczba));
    if (el.lekcjaOstrzezenie) {
      el.lekcjaOstrzezenie.classList.toggle('d-none', czyLocalStorageDziala());
    }
  }

  function oznaczKrokLekcji(numer) {
    if (!Number.isInteger(numer) || numer < 1 || numer > LEKCJA_KROKI) {
      return;
    }
    const ukonczone = wczytajUkonczoneLekcji();
    if (!ukonczone.includes(numer)) {
      ukonczone.push(numer);
      ukonczone.sort((a, b) => a - b);
      zapiszUkonczoneLekcji(ukonczone);
    }
    renderujLekcje();
    ogloszenie(`${tlumacz('lekcja.ogloszenie.zrobione', 'Krok zaliczony')}: ${numer}`);
  }

  function resetujLekcje() {
    zapiszUkonczoneLekcji([]);
    renderujLekcje();
    ogloszenie(tlumacz('lekcja.ogloszenie.reset', 'Postęp lekcji wyczyszczony'));
  }

  // ----------------------------------------------------------------- init
  function init() {
    try {
      const zapisanaGrupa = localStorage.getItem('grupaProbek');
      if (zapisanaGrupa && el.grupaProbek) {
        el.grupaProbek.value = zapisanaGrupa;
      }
    } catch (blad) {
      // Brak dostępu do localStorage nie blokuje panelu.
    }

    el.btnStart.addEventListener('click', start);
    el.btnStop.addEventListener('click', () => stop());

    el.prog.addEventListener('input', synchronizujSuwaki);
    el.proporcja.addEventListener('input', synchronizujSuwaki);
    el.korektaProgu.addEventListener('change', ustawKorekte);
    el.przelacznikEmocji.addEventListener('change', przelaczEmocje);
    el.btnWyjasnij.addEventListener('click', wyjasnijDecyzje);

    el.btnZapiszZywa.addEventListener('click', () => zapiszProbowkeZycia('zywe'));
    el.btnZapiszAtak.addEventListener('click', () => zapiszProbowkeZycia('atak'));
    el.progZycia.addEventListener('input', () => {
      el.progZyciaWartosc.textContent = formatuj(
        Number.parseFloat(el.progZycia.value),
        2,
      );
    });
    el.progZycia.addEventListener('change', ustawProgZycia);
    el.btnOcenZycie.addEventListener('click', ocenZbiorZycia);
    el.metodaHeurystyka.addEventListener('change', () => {
      if (el.metodaHeurystyka.checked) {
        zmienMetodeZycia('heurystyka');
      }
    });
    el.metodaUczony.addEventListener('change', () => {
      if (el.metodaUczony.checked) {
        zmienMetodeZycia('uczony');
      }
    });
    el.metodaFuzja.addEventListener('change', () => {
      if (el.metodaFuzja.checked) {
        zmienMetodeZycia('fuzja');
      }
    });
    el.btnTreningUczonyStart.addEventListener('click', () =>
      startTreninguUczonego(false),
    );
    el.btnTreningUczonyDemo.addEventListener('click', () =>
      startTreninguUczonego(true),
    );
    el.btnTreningUczonyStop.addEventListener('click', stopTreninguUczonego);
    el.btnFuzjaStart.addEventListener('click', () => startTreninguFuzji(false));
    el.btnFuzjaDemo.addEventListener('click', () => startTreninguFuzji(true));
    el.btnFuzjaStop.addEventListener('click', stopTreninguFuzji);

    el.progTestZycia.addEventListener('input', () => {
      el.progTestZyciaWartosc.textContent = formatuj(
        Number.parseFloat(el.progTestZycia.value),
        2,
      );
    });
    el.progTestZycia.addEventListener('change', ustawProgTestZycia);
    el.btnResetTestZycia.addEventListener('click', resetujTestZycia);

    el.progKontroli.addEventListener('input', () => {
      el.progKontroliWartosc.textContent = formatuj(
        Number.parseFloat(el.progKontroli.value),
        2,
      );
    });
    el.minPodobienstwoKontroli.addEventListener('input', () => {
      el.minPodobienstwoKontroliWartosc.textContent = formatuj(
        Number.parseFloat(el.minPodobienstwoKontroli.value),
        2,
      );
    });
    el.btnZapiszPolitykeKontroli.addEventListener('click', zapiszPolitykeKontroli);
    el.btnOdswiezAudytKontroli.addEventListener('click', odswiezAudytKontroli);
    el.btnWyczyscAudytKontroli.addEventListener('click', wyczyscAudytKontroli);

    el.btnOdswiezKamery.addEventListener('click', odswiezKamery);
    el.btnOdswiezKameryModal.addEventListener('click', odswiezKamery);

    el.progSymulacji.addEventListener('input', () => {
      el.progSymulacjiWartosc.textContent = Number.parseFloat(
        el.progSymulacji.value,
      ).toFixed(2);
    });
    el.progSymulacji.addEventListener('change', odswiezProg);
    el.separacjaSymulacji.addEventListener('input', () => {
      el.separacjaSymulacjiWartosc.textContent = Number.parseFloat(
        el.separacjaSymulacji.value,
      ).toFixed(1);
    });
    el.separacjaSymulacji.addEventListener('change', odswiezProg);
    el.btnSandboxGeneruj.addEventListener('click', generujSandbox);
    el.btnSandboxLab.addEventListener('click', uruchomLabSandbox);
    el.btnSandboxEmbeddingi.addEventListener('click', uruchomEmbeddingiSandbox);
    el.btnQuizStart.addEventListener('click', startQuiz);
    el.btnQuizNastepne.addEventListener('click', nastepneQuizPytanie);
    el.btnQuizZapisz.addEventListener('click', zapiszQuiz);
    el.quizOdpowiedzi.addEventListener('click', (zdarzenie) => {
      const przycisk = zdarzenie.target.closest('button[data-wybor]');
      if (przycisk) {
        odpowiedzQuiz(przycisk.dataset.wybor);
      }
    });
    el.btnTreningStart.addEventListener('click', startTreningu);
    el.btnTreningStop.addEventListener('click', stopTreningu);
    el.presetTreningu.addEventListener('change', () => {
      zastosujPresetTreningu(el.presetTreningu.value);
    });
    POLA_TRENINGU.forEach((klucz) => {
      if (!el[klucz]) {
        return;
      }
      el[klucz].addEventListener('input', oznaczReczneUstawieniaTreningu);
      el[klucz].addEventListener('change', oznaczReczneUstawieniaTreningu);
    });
    el.presetAntyspoofingu.addEventListener('change', () => {
      zastosujPresetAntyspoofingu(el.presetAntyspoofingu.value);
    });
    POLA_ANTYSPOOFINGU.forEach((klucz) => {
      if (!el[klucz]) {
        return;
      }
      el[klucz].addEventListener('input', oznaczReczneUstawieniaAntyspoofingu);
      el[klucz].addEventListener('change', oznaczReczneUstawieniaAntyspoofingu);
    });
    el.btnEwaluacjaStart.addEventListener('click', startEwaluacji);
    el.btnEwaluacjaStop.addEventListener('click', stopEwaluacji);
    el.btnEksperymentyStart.addEventListener('click', startEksperymentow);
    el.btnEksperymentyStop.addEventListener('click', stopEksperymentow);
    el.btnTestTrudnyStart.addEventListener('click', startTestuTrudnego);
    el.btnTestTrudnyStop.addEventListener('click', stopTestuTrudnego);
    el.btnOdpornoscStart.addEventListener('click', startOdpornosci);
    el.btnOdpornoscStop.addEventListener('click', stopOdpornosci);
    el.btnKartaModeluStart.addEventListener('click', startKartyModelu);
    el.btnKartaModeluStop.addEventListener('click', stopKartyModelu);
    el.pokazMarkdownKarty.addEventListener('change', async () => {
      el.markdownKarty.classList.toggle('d-none', !el.pokazMarkdownKarty.checked);
      if (el.pokazMarkdownKarty.checked) {
        stan.markdownKartyZaladowany = false;
        await odswiezMarkdownKartyModelu();
      }
    });
    el.btnOdswiezBaze.addEventListener('click', odswiezBaze);
    el.btnPotwierdzUsun.addEventListener('click', potwierdzUsuniecie);

    el.dataFrekwencji.value = dzisiejszaData();
    el.btnOdswiezFrekwencje.addEventListener('click', odswiezFrekwencje);
    el.dataFrekwencji.addEventListener('change', odswiezFrekwencje);
    el.btnEksportFrekwencji.addEventListener('click', eksportujFrekwencje);
    el.przelacznikRejestru.addEventListener('change', przelaczRejestr);
    el.btnDopiszObecnosc.addEventListener('click', dopiszObecnosc);
    el.btnUsunDzien.addEventListener('click', usunDzienRejestru);
    el.btnWyczyscRejestr.addEventListener('click', wyczyscRejestr);

    el.btnOdswiezWyniki.addEventListener('click', odswiezWynikiNauki);
    el.btnPobierzWynikiMd.addEventListener('click', () => pobierzRaportNauki('md'));
    el.btnPobierzWynikiCsv.addEventListener('click', () => pobierzRaportNauki('csv'));

    el.btnOdswiezDziennik.addEventListener('click', odswiezDziennik);
    el.btnPorownajDziennik.addEventListener('click', porownajRunyDziennika);
    el.btnZamknijSzczegolyDziennika.addEventListener('click', () => {
      el.dziennikSzczegoly.classList.add('d-none');
    });
    el.tabelaDziennika.addEventListener('change', (wydarzenie) => {
      if (wydarzenie.target.matches('input[data-run-zaznacz]')) {
        aktualizujZaznaczenieDziennika();
      }
    });
    el.tabelaDziennika.addEventListener('click', (wydarzenie) => {
      const przycisk = wydarzenie.target.closest('[data-run-pokaz]');
      if (przycisk) {
        pokazRunDziennika(przycisk.dataset.runPokaz);
      }
    });

    el.btnPorownajModele.addEventListener('click', odswiezPorownanieModeli);
    el.progPorownania.addEventListener('input', () => {
      el.progPorownaniaWartosc.textContent = formatuj(
        el.progPorownania.value,
        2,
      );
    });

    document.querySelectorAll('.nav-link[data-view]').forEach((przycisk) => {
      przycisk.addEventListener('click', () => {
        przelaczWidok(przycisk.dataset.view);
        zamknijSidebar();
      });
    });

    // Karty ekranu startowego i laboratoriów otwierają właściwe widoki.
    document.addEventListener('click', (zdarzenie) => {
      const cel = zdarzenie.target.closest('[data-przejdz-widok]');
      if (!cel) {
        return;
      }
      przelaczWidok(cel.dataset.przejdzWidok);
      zamknijSidebar();
    });

    // Tryb lekcji: oznaczanie kroków i reset postępu (localStorage).
    document.addEventListener('click', (zdarzenie) => {
      const zrobione = zdarzenie.target.closest('[data-lekcja-zrobione]');
      if (zrobione) {
        oznaczKrokLekcji(Number(zrobione.dataset.lekcjaZrobione));
        return;
      }
      if (zdarzenie.target.closest('[data-lekcja-reset]')) {
        resetujLekcje();
      }
    });

    // Tryb ekspercki: domyślnie zwinięty, przełącznik odsłania pełną nawigację.
    if (el.ekspertToggle && el.navEkspercka) {
      el.ekspertToggle.addEventListener('click', () => {
        const ukryj = el.navEkspercka.classList.toggle('d-none');
        el.ekspertToggle.setAttribute('aria-expanded', String(!ukryj));
      });
    }

    // Delegacja zdarzeń dla dynamicznie generowanej listy osób.
    el.listaOsob.addEventListener('click', (wydarzenie) => {
      const przyciskUsun = wydarzenie.target.closest('[data-usun]');
      if (przyciskUsun) {
        otworzModalUsun(przyciskUsun.dataset.usun);
        return;
      }
      const przyciskPrzejdz = wydarzenie.target.closest('[data-przejdz]');
      if (przyciskPrzejdz) {
        przelaczWidok(przyciskPrzejdz.dataset.przejdz);
      }
    });

    el.osobaNazwa.addEventListener('input', () => {
      const poprawna = nazwaOsobyPoprawna(el.osobaNazwa.value.trim());
      el.osobaNazwa.classList.toggle('is-invalid', Boolean(el.osobaNazwa.value) && !poprawna);
    });
    el.celZdjec.addEventListener('input', aktualizujWskazowkeZbierania);
    el.testTrudnyZbieranie.addEventListener('change', aktualizujWskazowkeZbierania);

    el.btnSidebar.addEventListener('click', przelaczSidebar);
    el.sidebarBackdrop.addEventListener('click', () => {
      zamknijSidebar();
    });

    document.addEventListener('keydown', (wydarzenie) => {
      if (wydarzenie.key === 'Escape') {
        zamknijSidebar();
      }
    });

    window.addEventListener('resize', () => {
      if (window.innerWidth >= 992) {
        zamknijSidebar();
      } else {
        // Przejście desktop → mobile: przycisk musi od razu wiedzieć,
        // że sidebar jest zamknięty.
        synchronizujAriaSidebar();
      }
    });

    el.modalKamery.addEventListener('show.bs.modal', () => {
      if (!stan.kameryZaladowane) {
        // Pierwsza próba nie powiodła się albo jeszcze trwa: ponawiamy.
        zaladujKamery();
        return;
      }
      pobierz('/api/kamery')
        .then(renderujListeKamer)
        .catch((blad) => {
          el.listaKamer.textContent = `Nie udało się wykryć kamer: ${blad.message}`;
        });
    });

    synchronizujSuwaki();
    synchronizujAriaSidebar();
    pokazZatrzymany();
    renderujLekcje();
    odswiezStatus();

    // Status kamery: co sekundę, ale tylko gdy karta jest widoczna.
    setInterval(() => {
      if (!document.hidden) {
        odswiezStatus();
      }
    }, 1000);
    document.addEventListener('visibilitychange', () => {
      if (!document.hidden) {
        odswiezStatus();
      }
    });

    // Model: dociągamy, gdy jesteśmy w Rozpoznawaniu i jeszcze się ładuje.
    setInterval(() => {
      if (
        (stan.widok === 'rozpoznawanie' || stan.widok === 'kontrola-dostepu') &&
        (!stan.model || stan.model.ladowanie)
      ) {
        odswiezModel();
      }
    }, 2000);

    // Trening: odświeżamy tylko na jego widoku (log bywa długi).
    setInterval(() => {
      if (stan.widok === 'trening') {
        odswiezTrening();
      }
    }, 1000);

    // Ewaluacja: log i wykresy pobieramy tylko, gdy użytkownik patrzy na widok.
    setInterval(() => {
      if (stan.widok === 'ewaluacja') {
        odswiezEwaluacje();
      }
    }, 1000);

    // Eksperymenty: tak samo — poller działa tylko na aktywnym widoku.
    setInterval(() => {
      if (stan.widok === 'eksperymenty') {
        odswiezEksperymenty();
      }
    }, 1000);

    // Test trudny: poller tylko na jego widoku.
    setInterval(() => {
      if (stan.widok === 'test-trudny') {
        odswiezTestTrudny();
      }
    }, 1000);

    // Test odporności: poller tylko na jego widoku.
    setInterval(() => {
      if (stan.widok === 'odpornosc') {
        odswiezOdpornosc();
      }
    }, 1000);

    // Karta modelu: poller tylko na jej widoku.
    setInterval(() => {
      if (stan.widok === 'karta-modelu') {
        odswiezKarteModelu();
      }
    }, 1000);

    // Frekwencja: odświeżamy rzadziej — wpisy zmieniają się co najwyżej
    // raz na kilka minut (cooldown), a każde odświeżenie czyta bazę.
    setInterval(() => {
      if (stan.widok === 'frekwencja') {
        odswiezFrekwencje();
      }
    }, 5000);

    // Kontrola dostępu: audyt zapisuje się z cooldownem (15 s na parę
    // osoba+status), więc odświeżanie co 5 s w zupełności wystarcza.
    setInterval(() => {
      if (stan.widok === 'kontrola-dostepu') {
        odswiezAudytKontroli();
      }
    }, 5000);

    // Trening antyspoofingu: gdy trwa, odświeżamy pasek co sekundę.
    setInterval(() => {
      if (
        stan.widok === 'zywa-twarz' &&
        stan.treningUczony &&
        stan.treningUczony.stan === 'dziala'
      ) {
        odswiezTreningUczony();
      }
    }, 1000);

    // Kalibracja fuzji: tak samo, tylko osobny menedżer i endpoint.
    setInterval(() => {
      if (
        stan.widok === 'zywa-twarz' &&
        stan.treningFuzji &&
        stan.treningFuzji.stan === 'dziala'
      ) {
        odswiezTreningFuzji();
      }
    }, 1000);

    // Żywa twarz: próbki mogą się zmienić po zapisie (obsłużonym od razu),
    // ale raport warto sprawdzić też po ręcznym uruchomieniu skryptu 12.
    setInterval(() => {
      if (stan.widok === 'zywa-twarz') {
        odswiezProbkiZycia();
        odswiezRaportZycia();
        odswiezTreningUczony();
        odswiezTreningFuzji();
        odswiezFuzje();
      }
    }, 5000);
  }

  function odswiezJezyk() {
    const opis = WIDOKI[stan.widok];
    if (opis) {
      el.tytulWidoku.textContent = tlumacz(`widok.${stan.widok}.tytul`, opis.tytul);
      el.podtytulWidoku.textContent = tlumacz(
        `widok.${stan.widok}.podtytul`,
        opis.podtytul,
      );
    }
    if (stan.status) {
      zastosujStatus(stan.status);
    }
  }

  document.addEventListener('zmiana-jezyka', odswiezJezyk);
  if (window.PanelI18n && window.PanelI18n.gotowe) {
    window.PanelI18n.gotowe.then(odswiezJezyk).catch(() => {});
  }

  init();
})();
