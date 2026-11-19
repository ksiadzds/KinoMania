import re
from dataclasses import dataclass
from datetime import date

from repertoire.forms import NAJWIEKSZE_ID_GATUNKU, NAJWIEKSZY_CZAS_MINUT

# Te same komunikaty co w formularzu HTML repertuaru.
KOMUNIKAT_CZASU = "Podaj nieujemną liczbę całkowitą."
KOMUNIKAT_MIN_MAX = "Minimalny czas nie może być większy od maksymalnego."
KOMUNIKAT_GATUNKU = "Podaj dodatnie ID gatunku."
KOMUNIKAT_JEDNEGO_GATUNKU = "Wybierz jeden gatunek."
KOMUNIKAT_DATY = "Podaj datę w formacie RRRR-MM-DD."
KOMUNIKAT_ZAKRESU_DATY = "Podaj datę z lat 1900–2999."
KOMUNIKAT_DOSTEPNOSCI = "Dozwolona wartość to true albo false."
KOMUNIKAT_POWTORZENIA = "Podaj ten parametr tylko raz."
KOMUNIKAT_NUL = "Fraza wyszukiwania zawiera niedozwolony znak."
KOMUNIKAT_STRONY = "Podaj dodatni numer strony."
KOMUNIKAT_STRONY_POZA_ZAKRESEM = "Podaj numer istniejącej strony."

NAJWCZESNIEJSZA_DATA = date(1900, 1, 1)
NAJPOZNIEJSZA_DATA = date(2999, 12, 31)

# [0-9], nie \d: \d obejmuje cyfry spoza ASCII. fullmatch odrzuca też znak nowej linii.
WZOR_DATY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
WZOR_LICZBY = re.compile(r"[0-9]+")

_BRAK = object()
_WIELOKROTNIE = object()


@dataclass(frozen=True)
class FiltryListy:
    data: date | None
    fraza: str
    gatunek_id: int | None
    tylko_dostepne: bool
    min_minut: int | None
    max_minut: int | None
    pusty_wynik: bool


def odczytaj_filtry(parametry):
    """Zwraca filtry albo słownik błędów. Nie sięga do bazy."""
    bledy = {}
    data = _data(_jedna_wartosc(parametry, "date", bledy), bledy)
    fraza = _fraza(_jedna_wartosc(parametry, "search", bledy), bledy)
    gatunek = _gatunek(_jedna_wartosc(parametry, "genre", bledy), bledy)
    tylko_dostepne = _dostepnosc(
        _jedna_wartosc(parametry, "available_only", bledy),
        bledy,
    )
    minimum = _czas(
        "min_duration_minutes",
        _jedna_wartosc(parametry, "min_duration_minutes", bledy),
        bledy,
    )
    maximum = _czas(
        "max_duration_minutes",
        _jedna_wartosc(parametry, "max_duration_minutes", bledy),
        bledy,
    )
    _strona(_jedna_wartosc(parametry, "page", bledy), bledy)
    if (
        "min_duration_minutes" not in bledy
        and "max_duration_minutes" not in bledy
        and minimum is not None
        and maximum is not None
        and minimum > maximum
    ):
        bledy["min_duration_minutes"] = [KOMUNIKAT_MIN_MAX]
        bledy["max_duration_minutes"] = [KOMUNIKAT_MIN_MAX]
    if bledy:
        return None, bledy

    # Porównanie min > max jest już za nami. Wartość spoza kolumny nie jest
    # błędem zapytania: za duże minimum daje pusty wynik, za duże maksimum
    # zdejmuje górny próg. Do bazy idzie wtedy None.
    pusty_wynik = False
    if gatunek is not None and gatunek > NAJWIEKSZE_ID_GATUNKU:
        gatunek = None
        pusty_wynik = True
    if minimum is not None and minimum > NAJWIEKSZY_CZAS_MINUT:
        minimum = None
        pusty_wynik = True
    if maximum is not None and maximum > NAJWIEKSZY_CZAS_MINUT:
        maximum = None
    return (
        FiltryListy(
            data=data,
            fraza=fraza,
            gatunek_id=gatunek,
            tylko_dostepne=tylko_dostepne,
            min_minut=minimum,
            max_minut=maximum,
            pusty_wynik=pusty_wynik,
        ),
        {},
    )


def _jedna_wartosc(parametry, nazwa, bledy):
    wartosci = parametry.getlist(nazwa)
    if not wartosci:
        return _BRAK
    if len(wartosci) > 1:
        komunikat = KOMUNIKAT_JEDNEGO_GATUNKU if nazwa == "genre" else KOMUNIKAT_POWTORZENIA
        bledy[nazwa] = [komunikat]
        return _WIELOKROTNIE
    return wartosci[0]


def _data(wartosc, bledy):
    if wartosc is _BRAK or wartosc is _WIELOKROTNIE:
        return None
    if WZOR_DATY.fullmatch(wartosc) is None:
        bledy["date"] = [KOMUNIKAT_DATY]
        return None
    rok, miesiac, dzien = (int(czesc) for czesc in wartosc.split("-"))
    try:
        wynik = date(rok, miesiac, dzien)
    except ValueError:
        bledy["date"] = [KOMUNIKAT_DATY]
        return None
    if wynik < NAJWCZESNIEJSZA_DATA or wynik > NAJPOZNIEJSZA_DATA:
        bledy["date"] = [KOMUNIKAT_ZAKRESU_DATY]
        return None
    return wynik


def _fraza(wartosc, bledy):
    if wartosc is _BRAK or wartosc is _WIELOKROTNIE:
        return ""
    if "\x00" in wartosc:
        bledy["search"] = [KOMUNIKAT_NUL]
        return ""
    return wartosc.strip()


def _gatunek(wartosc, bledy):
    if wartosc is _BRAK or wartosc is _WIELOKROTNIE:
        return None
    liczba = _dopasuj_liczbe(wartosc)
    if liczba is None or liczba < 1:
        bledy["genre"] = [KOMUNIKAT_GATUNKU]
        return None
    return liczba


def _dostepnosc(wartosc, bledy):
    if wartosc is _BRAK or wartosc is _WIELOKROTNIE:
        return False
    if wartosc == "true":
        return True
    if wartosc == "false":
        return False
    bledy["available_only"] = [KOMUNIKAT_DOSTEPNOSCI]
    return False


def _czas(nazwa, wartosc, bledy):
    if wartosc is _BRAK or wartosc is _WIELOKROTNIE:
        return None
    liczba = _dopasuj_liczbe(wartosc)
    if liczba is None:
        bledy[nazwa] = [KOMUNIKAT_CZASU]
        return None
    return liczba


def _strona(wartosc, bledy):
    if wartosc is _BRAK or wartosc is _WIELOKROTNIE:
        return
    liczba = _dopasuj_liczbe(wartosc)
    if liczba is None or liczba < 1:
        bledy["page"] = [KOMUNIKAT_STRONY]


def _dopasuj_liczbe(wartosc):
    if WZOR_LICZBY.fullmatch(wartosc) is None:
        return None
    try:
        return int(wartosc)
    except ValueError:
        # Ciąg dłuższy niż limit konwersji int() nie może skończyć się kodem 500.
        return None
