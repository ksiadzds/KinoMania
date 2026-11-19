"""Generator stałego zestawu danych testowych dla `python manage.py seed_db` (K07).

Wszystkie zmienne wartości pochodzą z Fakera (`pl_PL`) ze stałym ziarnem, więc
każde uruchomienie buduje ten sam zestaw. Rekordy zestawu są rozpoznawane po
kluczach naturalnych (tytuł filmu, imię i nazwisko osoby, film + sala + godzina
seansu), dlatego powtórka niczego nie dubluje. Rekordy spoza zestawu, np.
dodane ręcznie w Adminie, zostają bez zmian.

Seanse i rezerwacje przechodzą przez tę samą logikę co Admin i strony kina:
`zapisz_seans_w_harmonogramie` (blokada, kolizje, archiwum) oraz `zarezerwuj`
(blokada wiersza, pojemność, seans rozpoczęty).

K08 woła ten sam `wypelnij_baze()` z `zresetuj_baze()` po usunięciu danych
domenowych. Gatunki, konta i pliki w MEDIA_ROOT zostają.
"""

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from io import BytesIO
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from faker import Faker
from PIL import Image, ImageDraw

from catalog.models import Aktor, Film, Gatunek, Rezyser
from catalog.validators import validate_catalog_image
from repertoire.harmonogram import (
    sprawdz_film,
    zablokuj_harmonogram,
    zapisz_seans_w_harmonogramie,
)
from repertoire.models import Seans
from repertoire.zajetosc import policz_zajete_miejsca, wyrazenie_zajetych_miejsc
from reservations.models import Rezerwacja
from reservations.uslugi import zarezerwuj

ZIARNO = 20261118
LOKALIZACJA = "pl_PL"
STREFA = ZoneInfo("Europe/Warsaw")

ZWIASTUN_DEMO = "https://www.youtube.com/watch?v=YL3wxMrKld0"
LICZBA_FILMOW = 16
LICZBA_ARCHIWALNYCH = 3
LICZBA_AKTOROW = 36
LICZBA_REZYSEROW = 10

# Okno przyszłych pokazów: od jutra przez DNI_HARMONOGRAMU dni. Sloty co 4 godziny
# mieszczą najdłuższy film (180 min), więc pokazy zestawu nie kolidują ze sobą.
DNI_HARMONOGRAMU = 5
GODZINY_POKAZOW = (time(11, 0), time(15, 0), time(19, 0))
SALE = (1, 2, 3)
SLOTY_NA_DZIEN = len(SALE) * len(GODZINY_POKAZOW)

# Zastępczy pokaz po ostatnim slocie dnia (19:00 + 180 min = 22:00).
GODZINA_ZASTEPCZA = time(22, 30)

# Pełne i częściowo zajęte pokazy wynikają z klucza slotu, więc decyzja dla
# danego pokazu jest zawsze ta sama, niezależnie od dnia uruchomienia.
DZIELNIK_PELNYCH = 11
DZIELNIK_CZESCIOWYCH = 7

CENY_GROSZE = (1990, 2190, 2490, 2650, 2990, 3250)
LOGIN_DEMO = "widz_demo"


class BladSeedera(Exception):
    """Błąd, który przerywa seed i wycofuje całą transakcję."""


@dataclass(frozen=True)
class OsobaSpec:
    imie_nazwisko: str
    format_zdjecia: str | None
    kolor: tuple


@dataclass(frozen=True)
class FilmSpec:
    tytul: str
    opis: str
    data_premiery: date
    czas_trwania_minut: int
    zwiastun_url: str
    format_plakatu: str | None
    kolor: tuple
    gatunki: tuple
    aktorzy: tuple
    rezyserzy: tuple
    archiwalny: bool
    darmowy: bool


@dataclass(frozen=True)
class Zestaw:
    aktorzy: tuple
    rezyserzy: tuple
    filmy: tuple


@dataclass
class Statystyki:
    utworzone: dict = field(default_factory=dict)
    zaktualizowane: dict = field(default_factory=dict)
    pominiete_kolizje: int = 0
    ostrzezenia: list = field(default_factory=list)
    # Puste przy zwykłym seedzie. Reset wpisuje tu liczby usuniętych rekordów.
    usuniete: dict = field(default_factory=dict)

    def utworzono(self, rodzaj):
        self.utworzone[rodzaj] = self.utworzone.get(rodzaj, 0) + 1

    def zaktualizowano(self, rodzaj):
        self.zaktualizowane[rodzaj] = self.zaktualizowane.get(rodzaj, 0) + 1

    def podsumowanie(self):
        rodzaje = ("filmy", "aktorzy", "reżyserzy", "seanse", "rezerwacje", "konto demo")
        wiersze = []
        if self.usuniete:
            opis = ", ".join(f"{rodzaj} {liczba}" for rodzaj, liczba in self.usuniete.items())
            wiersze.append(f"Usunięto: {opis}")
        wiersze.extend(
            f"{rodzaj}: utworzono {self.utworzone.get(rodzaj, 0)}, "
            f"zaktualizowano {self.zaktualizowane.get(rodzaj, 0)}"
            for rodzaj in rodzaje
        )
        if self.pominiete_kolizje:
            wiersze.append(
                f"Pominięte pokazy z powodu kolizji z istniejącymi seansami: "
                f"{self.pominiete_kolizje}"
            )
        wiersze.extend(f"Uwaga: {tekst}" for tekst in self.ostrzezenia)
        return "\n".join(wiersze)


def _kolor(fake):
    return tuple(fake.random_int(min=40, max=200) for _ in range(3))


def przygotuj_zestaw(nazwy_gatunkow):
    """Buduje opis zestawu bez dotykania bazy. Ten sam wynik przy każdym wywołaniu."""
    nazwy_gatunkow = sorted(nazwy_gatunkow)
    fake = Faker(LOKALIZACJA)
    fake.seed_instance(ZIARNO)

    aktorzy = tuple(
        OsobaSpec(
            imie_nazwisko=fake.unique.name(),
            format_zdjecia="JPEG" if i % 6 == 0 else None,
            kolor=_kolor(fake),
        )
        for i in range(LICZBA_AKTOROW)
    )
    rezyserzy = tuple(
        OsobaSpec(
            imie_nazwisko=fake.unique.name(),
            format_zdjecia="PNG" if i % 4 == 0 else None,
            kolor=_kolor(fake),
        )
        for i in range(LICZBA_REZYSEROW)
    )
    nazwiska_aktorow = [a.imie_nazwisko for a in aktorzy]
    nazwiska_rezyserow = [r.imie_nazwisko for r in rezyserzy]

    filmy = []
    for i in range(LICZBA_FILMOW + LICZBA_ARCHIWALNYCH):
        tytul = fake.unique.sentence(nb_words=3).rstrip(".")
        opis = fake.paragraph(nb_sentences=4)
        data_premiery = fake.date_between_dates(
            date_start=date(1995, 1, 1), date_end=date(2026, 6, 30)
        )
        czas_trwania = fake.random_int(min=80, max=180)
        if i % 2 == 0:
            # Wywołanie zostaje, żeby nie zmienić ciągu losowych danych (stałe ziarno).
            fake.url()
            zwiastun = ZWIASTUN_DEMO
        else:
            zwiastun = ""
        kolor = _kolor(fake)
        gatunki = tuple(
            fake.random_elements(
                nazwy_gatunkow,
                length=min(fake.random_int(min=1, max=3), len(nazwy_gatunkow)),
                unique=True,
            )
        )
        obsada = tuple(
            fake.random_elements(
                nazwiska_aktorow, length=fake.random_int(min=3, max=5), unique=True
            )
        )
        rezyseria = tuple(
            fake.random_elements(
                nazwiska_rezyserow, length=fake.random_int(min=1, max=2), unique=True
            )
        )
        filmy.append(
            FilmSpec(
                tytul=tytul,
                opis=opis,
                data_premiery=data_premiery,
                czas_trwania_minut=czas_trwania,
                zwiastun_url=zwiastun,
                format_plakatu=("JPEG", "PNG", None)[i % 3],
                kolor=kolor,
                gatunki=gatunki,
                aktorzy=obsada,
                rezyserzy=rezyseria,
                archiwalny=i >= LICZBA_FILMOW,
                darmowy=i == 1,
            )
        )
    return Zestaw(aktorzy=aktorzy, rezyserzy=rezyserzy, filmy=tuple(filmy))


def _bajty_obrazu(kolor, format_pliku, rozmiar):
    obraz = Image.new("RGB", rozmiar, kolor)
    rysunek = ImageDraw.Draw(obraz)
    szerokosc, wysokosc = rozmiar
    # Prosty wzór bez tekstu: domyślna czcionka Pillow nie musi mieć polskich znaków.
    jasny = tuple(min(255, c + 50) for c in kolor)
    rysunek.rectangle(
        (szerokosc // 8, wysokosc // 8, szerokosc * 7 // 8, wysokosc * 7 // 8),
        outline=jasny,
        width=6,
    )
    bufor = BytesIO()
    if format_pliku == "JPEG":
        obraz.save(bufor, "JPEG", quality=85)
    else:
        obraz.save(bufor, "PNG")
    return bufor.getvalue()


def _przypisz_obraz(obiekt, nazwa_pola, nazwa_pliku, kolor, format_pliku, rozmiar):
    plik = getattr(obiekt, nazwa_pola)
    sciezka = f"{obiekt._meta.get_field(nazwa_pola).upload_to}{nazwa_pliku}"
    if plik.name == sciezka and plik.storage.exists(sciezka):
        return
    if plik.storage.exists(sciezka):
        # Plik z wcześniejszego uruchomienia. Nie tworzymy kopii z dopiskiem.
        setattr(obiekt, nazwa_pola, sciezka)
        return
    tresc = ContentFile(_bajty_obrazu(kolor, format_pliku, rozmiar), name=nazwa_pliku)
    validate_catalog_image(tresc)
    plik.save(nazwa_pliku, tresc, save=False)


def _rozszerzenie(format_pliku):
    return "jpg" if format_pliku == "JPEG" else "png"


def _konto_demo(stat):
    model = get_user_model()
    konto, nowe = model.objects.get_or_create(username=LOGIN_DEMO)
    konto.is_active = True
    konto.is_staff = False
    konto.is_superuser = False
    konto.set_unusable_password()
    konto.save()
    if nowe:
        stat.utworzono("konto demo")
    else:
        stat.zaktualizowano("konto demo")
    return konto


def _osoby(model, specyfikacje, przedrostek, rodzaj, stat):
    wynik = {}
    for i, spec in enumerate(specyfikacje):
        osoba = (
            model.objects.filter(imie_nazwisko=spec.imie_nazwisko).order_by("pk").first()
        )
        nowa = osoba is None
        if nowa:
            osoba = model(imie_nazwisko=spec.imie_nazwisko)
        if spec.format_zdjecia:
            _przypisz_obraz(
                osoba,
                "zdjecie",
                f"seed-{przedrostek}-{i:02d}.{_rozszerzenie(spec.format_zdjecia)}",
                spec.kolor,
                spec.format_zdjecia,
                (240, 240),
            )
        osoba.full_clean()
        osoba.save()
        if nowa:
            stat.utworzono(rodzaj)
        else:
            stat.zaktualizowano(rodzaj)
        wynik[spec.imie_nazwisko] = osoba
    return wynik


def _film(i, spec, gatunki, aktorzy, rezyserzy, teraz, stat):
    film = Film.objects.filter(tytul=spec.tytul).order_by("pk").first()
    nowy = film is None
    if nowy:
        film = Film(tytul=spec.tytul)
    else:
        # Film archiwalny z zestawu zachowuje bieżący stan. Archiwizację
        # i przywracanie wykonuje krok harmonogramu archiwum.
        docelowe_archiwum = film.czy_archiwum if spec.archiwalny else False
        if (
            film.czas_trwania_minut != spec.czas_trwania_minut
            or film.czy_archiwum != docelowe_archiwum
        ):
            try:
                sprawdz_film(film, spec.czas_trwania_minut, docelowe_archiwum, teraz=teraz)
            except ValidationError as blad:
                raise BladSeedera(
                    f"Nie można zaktualizować filmu „{spec.tytul}”: {' '.join(blad.messages)}"
                ) from blad
        film.czy_archiwum = docelowe_archiwum

    film.opis = spec.opis
    film.data_premiery = spec.data_premiery
    film.czas_trwania_minut = spec.czas_trwania_minut
    film.zwiastun_url = spec.zwiastun_url
    if spec.format_plakatu:
        _przypisz_obraz(
            film,
            "plakat",
            f"seed-film-{i:02d}.{_rozszerzenie(spec.format_plakatu)}",
            spec.kolor,
            spec.format_plakatu,
            (300, 450),
        )
    film.full_clean()
    film.save()
    film.gatunki.set([gatunki[nazwa] for nazwa in spec.gatunki])
    film.aktorzy.set([aktorzy[nazwa] for nazwa in spec.aktorzy])
    film.rezyserzy.set([rezyserzy[nazwa] for nazwa in spec.rezyserzy])
    if nowy:
        stat.utworzono("filmy")
    else:
        stat.zaktualizowano("filmy")
    return film


class _Harmonogram:
    def __init__(self, darmowe_filmy, demo, stat):
        self.darmowe_filmy = darmowe_filmy
        self.demo = demo
        self.stat = stat
        self.fake = Faker(LOKALIZACJA)

    def seans(self, film, sala, start, klucz):
        """Zwraca istniejący albo nowy seans zestawu. None przy kolizji."""
        istniejacy = Seans.objects.filter(
            film=film, numer_sali=sala, czas_rozpoczecia=start
        ).first()
        if istniejacy is not None:
            return istniejacy
        self.fake.seed_instance(ZIARNO + klucz)
        cena = 0 if film.pk in self.darmowe_filmy else self.fake.random_element(CENY_GROSZE)
        seans = Seans(
            film=film,
            numer_sali=sala,
            czas_rozpoczecia=start,
            ilosc_miejsc=self.fake.random_int(min=20, max=90),
            cena_grosze=cena,
        )
        try:
            zapisz_seans_w_harmonogramie(seans)
        except ValidationError:
            self.stat.pominiete_kolizje += 1
            return None
        self.stat.utworzono("seanse")
        return seans

    def zajmij_miejsca(self, seans, klucz):
        if klucz % DZIELNIK_PELNYCH == 0:
            cel = "pelny"
        elif klucz % DZIELNIK_CZESCIOWYCH == 0:
            cel = "czesciowy"
        else:
            return
        # zarezerwuj() sprawdza zegar rzeczywisty, nie parametr `teraz`.
        if seans.czas_rozpoczecia <= timezone.now():
            return
        if seans.rezerwacje.filter(uzytkownik=self.demo).exists():
            return
        wolne = seans.ilosc_miejsc - policz_zajete_miejsca(seans.pk)
        if cel == "pelny":
            ile = wolne
        else:
            ile = max(1, seans.ilosc_miejsc // 3)
            if ile >= wolne:
                return
        if ile < 1:
            return
        try:
            zarezerwuj(self.demo, seans.pk, ile)
        except ValidationError:
            return
        self.stat.utworzono("rezerwacje")


def _klucz_slotu(dzien, indeks_sali, indeks_godziny):
    return dzien.toordinal() * SLOTY_NA_DZIEN + indeks_sali * len(GODZINY_POKAZOW) + indeks_godziny


def _przyszle_pokazy(harmonogram, filmy, teraz):
    dzisiaj = timezone.localtime(teraz, STREFA).date()
    for przesuniecie in range(1, DNI_HARMONOGRAMU + 1):
        dzien = dzisiaj + timedelta(days=przesuniecie)
        for indeks_sali, sala in enumerate(SALE):
            for indeks_godziny, godzina in enumerate(GODZINY_POKAZOW):
                klucz = _klucz_slotu(dzien, indeks_sali, indeks_godziny)
                # Film zależy od daty kalendarzowej slotu, nie od dnia uruchomienia,
                # więc kolejne dni trafiają w te same pokazy zamiast tworzyć nowe.
                film = filmy[klucz % len(filmy)]
                start = datetime.combine(dzien, godzina, tzinfo=STREFA)
                seans = harmonogram.seans(film, sala, start, klucz)
                if seans is not None:
                    harmonogram.zajmij_miejsca(seans, klucz)


def _ma_wolny_przyszly_pokaz(filmy, teraz):
    return (
        Seans.objects.filter(film__in=filmy, czas_rozpoczecia__gt=teraz)
        .annotate(zajete=wyrazenie_zajetych_miejsc())
        .filter(zajete__lt=F("ilosc_miejsc"))
        .exists()
    )


def _pokaz_zastepczy(harmonogram, filmy, teraz):
    """Gdy wszystkie przyszłe pokazy zestawu są pełne, dodaje jeden zastępczy.

    Zastępczy pokaz ma stały termin (jutro, po ostatnim slocie), więc kolejne
    uruchomienie tego samego dnia używa go zamiast tworzyć następny.
    """
    if _ma_wolny_przyszly_pokaz(filmy, teraz):
        return
    jutro = timezone.localtime(teraz, STREFA).date() + timedelta(days=1)
    start = datetime.combine(jutro, GODZINA_ZASTEPCZA, tzinfo=STREFA)
    film = filmy[0]
    for indeks_sali, sala in reversed(list(enumerate(SALE))):
        klucz = -_klucz_slotu(jutro, indeks_sali, 0)
        seans = harmonogram.seans(film, sala, start, klucz)
        if seans is not None and policz_zajete_miejsca(seans.pk) < seans.ilosc_miejsc:
            return
    harmonogram.stat.ostrzezenia.append(
        "Nie udało się dodać zastępczego pokazu z wolnymi miejscami."
    )


def _archiwum(harmonogram, filmy_archiwalne, teraz, stat):
    for j, film in enumerate(filmy_archiwalne):
        # Stałe terminy w 2025 r. są zawsze zakończone przed `teraz`.
        terminy = (
            (datetime.combine(date(2025, 3, 10 + j), time(15, 0), tzinfo=STREFA), SALE[j % 3]),
            (datetime.combine(date(2025, 4, 10 + j), time(19, 0), tzinfo=STREFA), SALE[(j + 1) % 3]),
        )
        brakujace = [
            (start, sala)
            for start, sala in terminy
            if not Seans.objects.filter(
                film=film, numer_sali=sala, czas_rozpoczecia=start
            ).exists()
        ]
        if brakujace and film.czy_archiwum:
            # Przywrócenie jest zawsze dozwolone. Nowy pokaz wymaga filmu spoza archiwum.
            film.czy_archiwum = False
            film.save(update_fields=["czy_archiwum"])
        for k, (start, sala) in enumerate(brakujace):
            harmonogram.seans(film, sala, start, 1_000_000 + j * 10 + k)
        if film.czy_archiwum:
            continue
        film.refresh_from_db()
        try:
            sprawdz_film(film, film.czas_trwania_minut, True, teraz=teraz)
        except ValidationError:
            stat.ostrzezenia.append(
                f"Film „{film.tytul}” ma trwające lub przyszłe pokazy i nie trafił do archiwum."
            )
            continue
        film.czy_archiwum = True
        film.save(update_fields=["czy_archiwum"])


def wypelnij_baze(teraz=None):
    """Tworzy albo aktualizuje stały zestaw danych. Zwraca statystyki.

    `teraz` ustala okno harmonogramu i kontrolę archiwum (testy podają własną
    wartość). Rezerwacje sprawdzają zegar rzeczywisty w `zarezerwuj`.
    """
    teraz = teraz or timezone.now()
    stat = Statystyki()
    with transaction.atomic():
        # Jedna blokada harmonogramu na cały seed. Zapisy seansów biorą ją ponownie,
        # co w tej samej sesji PostgreSQL jest dozwolone.
        zablokuj_harmonogram()
        gatunki = {g.nazwa: g for g in Gatunek.objects.all()}
        if not gatunki:
            raise BladSeedera(
                "Brak słownika gatunków. Uruchom najpierw `python manage.py migrate`."
            )
        zestaw = przygotuj_zestaw(gatunki.keys())

        demo = _konto_demo(stat)
        aktorzy = _osoby(Aktor, zestaw.aktorzy, "aktor", "aktorzy", stat)
        rezyserzy = _osoby(Rezyser, zestaw.rezyserzy, "rezyser", "reżyserzy", stat)
        filmy = [
            (spec, _film(i, spec, gatunki, aktorzy, rezyserzy, teraz, stat))
            for i, spec in enumerate(zestaw.filmy)
        ]
        widoczne = [film for spec, film in filmy if not spec.archiwalny]
        archiwalne = [film for spec, film in filmy if spec.archiwalny]
        darmowe = {film.pk for spec, film in filmy if spec.darmowy}

        harmonogram = _Harmonogram(darmowe, demo, stat)
        _przyszle_pokazy(harmonogram, widoczne, teraz)
        _pokaz_zastepczy(harmonogram, widoczne, teraz)
        _archiwum(harmonogram, archiwalne, teraz, stat)
    return stat


def usun_dane_domenowe():
    """Usuwa rezerwacje, seanse, filmy, aktorów i reżyserów.

    Kolejność omija PROTECT na `Seans.film`. Liczymy przed `delete()`,
    bo wynik `delete()` wlicza tabele łącznikowe ManyToMany.
    """
    modele = (
        ("rezerwacje", Rezerwacja),
        ("seanse", Seans),
        ("filmy", Film),
        ("aktorzy", Aktor),
        ("reżyserzy", Rezyser),
    )
    usuniete = {}
    for nazwa, model in modele:
        usuniete[nazwa] = model.objects.count()
        model.objects.all().delete()
    return usuniete


def zresetuj_baze(teraz=None):
    """Usuwa dane domenowe i odtwarza zestaw w jednej transakcji.

    Brak słownika gatunków przerywa reset przed usunięciem. Błąd odtwarzania
    wycofuje także usunięcie. Konta, gatunki i pliki w MEDIA_ROOT zostają.
    Sekwencje identyfikatorów nie są zerowane.
    """
    with transaction.atomic():
        zablokuj_harmonogram()
        if not Gatunek.objects.exists():
            raise BladSeedera(
                "Brak słownika gatunków. Uruchom najpierw `python manage.py migrate`."
            )
        usuniete = usun_dane_domenowe()
        stat = wypelnij_baze(teraz)
        stat.usuniete = usuniete
    return stat
