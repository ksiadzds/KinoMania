from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.db.models import F, Min, Prefetch, Q

from catalog.models import Aktor, Film, Gatunek, Rezyser
from repertoire.models import Seans
from repertoire.zajetosc import wyrazenie_zajetych_miejsc

# Północ liczona w tej strefie, nie jako stałe 24 godziny od UTC.
STREFA_REPERTUARU = ZoneInfo("Europe/Warsaw")


def _granice_dnia(dzien):
    # Doba zmiany czasu ma 23 albo 25 godzin, więc koniec to następna północ.
    poczatek = datetime.combine(dzien, time.min, tzinfo=STREFA_REPERTUARU)
    koniec = datetime.combine(dzien + timedelta(days=1), time.min, tzinfo=STREFA_REPERTUARU)
    return poczatek, koniec


def filmy_spoza_archiwum():
    return Film.objects.filter(czy_archiwum=False)


def seanse_z_zajetoscia():
    return Seans.objects.annotate(zajete_miejsca=wyrazenie_zajetych_miejsc())


def seans_publiczny(identyfikator):
    """Seans filmu spoza archiwum, z zajętością i osobami, albo None.

    Nie ogranicza wyniku do przyszłych pokazów.
    """
    return (
        seanse_z_zajetoscia()
        .filter(pk=identyfikator, film__in=filmy_spoza_archiwum())
        .select_related("film")
        .prefetch_related(
            Prefetch("film__gatunki", queryset=Gatunek.objects.order_by("nazwa")),
            Prefetch(
                "film__aktorzy",
                queryset=Aktor.objects.order_by("imie_nazwisko", "pk"),
            ),
            Prefetch(
                "film__rezyserzy",
                queryset=Rezyser.objects.order_by("imie_nazwisko", "pk"),
            ),
        )
        .first()
    )


def seanse_repertuaru(*, data, fraza, gatunek_id, tylko_dostepne, min_minut, max_minut, teraz):
    """Zwraca seanse repertuaru dla już sprawdzonych filtrów.

    Pusta fraza, brak ID gatunku i puste granice czasu nie zawężają wyniku.
    ``data`` równa None oznacza seanse późniejsze niż ``teraz``.
    """
    # Filtry filmu idą podzapytaniem. Join gatunku przy Sumie rezerwacji
    # zwielokrotniłby zajęte miejsca.
    filmy = filmy_spoza_archiwum()
    if fraza:
        filmy = filmy.filter(tytul__icontains=fraza)
    if gatunek_id is not None:
        filmy = filmy.filter(gatunki__pk=gatunek_id)
    if min_minut is not None:
        filmy = filmy.filter(czas_trwania_minut__gte=min_minut)
    if max_minut is not None:
        filmy = filmy.filter(czas_trwania_minut__lte=max_minut)

    seanse = Seans.objects.filter(film__in=filmy)
    if data is None:
        seanse = seanse.filter(czas_rozpoczecia__gt=teraz)
    else:
        poczatek, koniec = _granice_dnia(data)
        seanse = seanse.filter(czas_rozpoczecia__gte=poczatek, czas_rozpoczecia__lt=koniec)

    seanse = seanse.annotate(zajete_miejsca=wyrazenie_zajetych_miejsc())
    if tylko_dostepne:
        seanse = seanse.filter(
            czas_rozpoczecia__gt=teraz,
            zajete_miejsca__lt=F("ilosc_miejsc"),
        )
    return seanse.order_by("czas_rozpoczecia", "pk")


def filmy_repertuaru(seanse):
    """Jedna karta na film, po najwcześniejszym pasującym seansie, remis po pk."""
    # values("pk") zostawia grupowanie po seansie. values("film_id") na tym
    # samym querysetcie złożyłoby zajętość ze wszystkich pokazów filmu.
    klucze = seanse.order_by().values("pk")
    identyfikatory = Seans.objects.filter(pk__in=klucze).values("film_id")
    return (
        Film.objects.filter(pk__in=identyfikatory)
        .annotate(
            najwczesniejszy=Min(
                "seanse__czas_rozpoczecia",
                filter=Q(seanse__pk__in=klucze),
            )
        )
        .order_by("najwczesniejszy", "pk")
        .prefetch_related(
            Prefetch("gatunki", queryset=Gatunek.objects.order_by("nazwa")),
            Prefetch(
                "seanse",
                queryset=seanse.order_by("czas_rozpoczecia", "pk"),
                to_attr="pasujace_seanse",
            ),
        )
    )
