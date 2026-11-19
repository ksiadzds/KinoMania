from datetime import UTC, timedelta

from django.core.exceptions import ValidationError
from django.db import connection, transaction
from django.utils import timezone

# Przykład wyścigu bez blokady: dwaj administratorzy jednocześnie dodają nakładające się pokazy
# do pustej sali. Oba sprawdzenia nie widzą kolizji, oba zapisy przechodzą. Z blokadą drugi
# zapis czeka, a po zatwierdzeniu pierwszego sprawdza już stan po nim i dostaje "kolizja_sali".
KLUCZ_BLOKADY_HARMONOGRAMU = 4_006_002


def zablokuj_harmonogram():
    """Czeka na blokadę harmonogramu. Zwalnia ją koniec transakcji.

    To blokada doradcza PostgreSQL (pg_advisory_xact_lock), jedna dla całego harmonogramu.
    Bez transakcji rzuca RuntimeError. Rezerwacje miejsc używają innego mechanizmu
    (select_for_update na wierszu seansu).
    """
    if not connection.in_atomic_block:
        raise RuntimeError("Blokadę harmonogramu wolno brać tylko w transakcji.")
    with connection.cursor() as kursor:
        kursor.execute("SELECT pg_advisory_xact_lock(%s)", [KLUCZ_BLOKADY_HARMONOGRAMU])


def koniec_pokazu(start, minuty):
    # Koniec = start + czas trwania filmu. Przedziały pokazów są półotwarte [start, koniec),
    # więc koniec jednego pokazu może być początkiem następnego.
    # Używane w:
    #  - znajdz_kolizje: koniec nowego pokazu i każdego pokazu w tej samej sali (wykrywanie nakładania),
    #  - sprawdz_seans: czy zakończył się pokaz archiwalnego filmu (czy wolno go edytować),
    #  - sprawdz_film: końce pokazów po zmianie długości filmu oraz czy pokaz jeszcze trwa
    #    (blokuje archiwizację),
    #  - _opis: godziny w komunikacie o kolizji,
    #  - Seans.czas_zakonczenia (models.py): pole czas_zakonczenia, z którego korzystają API (ends_at)
    #    i lista seansów w Adminie.
    trwanie = timedelta(minutes=minuty)
    if timezone.is_naive(start):
        return start + trwanie
    return (start.astimezone(UTC) + trwanie).astimezone(start.tzinfo)


def _opis(seans, minuty):
    start = timezone.localtime(seans.czas_rozpoczecia)
    koniec = timezone.localtime(koniec_pokazu(seans.czas_rozpoczecia, minuty))
    return (
        f"„{seans.film.tytul}” (sala {seans.numer_sali}, "
        f"{start:%d.%m.%Y %H:%M}–{koniec:%H:%M})"
    )


def znajdz_kolizje(film_id, start, numer_sali, minuty, wyklucz_pk=None, nadpisane=None):
    """Pokazy w tej samej sali nakładające się na przedział [start, koniec).

    Przedziały są półotwarte: koniec jednego pokazu może być początkiem
    następnego. `nadpisane` podmienia długość wskazanych filmów (id -> minuty).
    """
    from repertoire.models import Seans

    nadpisane = nadpisane or {}
    koniec = koniec_pokazu(start, minuty)
    kandydaci = Seans.objects.select_related("film").filter(
        numer_sali=numer_sali, czas_rozpoczecia__lt=koniec
    )
    if wyklucz_pk is not None:
        kandydaci = kandydaci.exclude(pk=wyklucz_pk)
    kolizje = []
    for inny in kandydaci:
        minuty_innego = nadpisane.get(inny.film_id, inny.film.czas_trwania_minut)
        if koniec_pokazu(inny.czas_rozpoczecia, minuty_innego) > start:
            kolizje.append((inny, minuty_innego))
    return kolizje


def sprawdz_seans(film, start, numer_sali, seans_pk=None, teraz=None):
    """Sprawdza stan seansu po proponowanym zapisie. Wywołuj pod blokadą.

    `film` musi być odczytany już po wzięciu blokady harmonogramu.
    """
    from repertoire.models import Seans

    kolizje = znajdz_kolizje(
        film.pk, start, numer_sali, film.czas_trwania_minut, wyklucz_pk=seans_pk
    )
    if kolizje:
        opisy = "; ".join(_opis(s, m) for s, m in kolizje)
        raise ValidationError(
            f"Pokaz w sali {numer_sali} koliduje z: {opisy}.",
            code="kolizja_sali",
        )
    if film.czy_archiwum:
        poprzedni_film = None
        if seans_pk is not None:
            poprzedni_film = (
                Seans.objects.filter(pk=seans_pk)
                .values_list("film_id", flat=True)
                .first()
            )
        teraz = teraz or timezone.now()
        koniec = koniec_pokazu(start, film.czas_trwania_minut)
        if poprzedni_film != film.pk or koniec > teraz:
            raise ValidationError(
                f"Film „{film.tytul}” jest w archiwum. "
                "Przywróć go, zanim zaplanujesz nowy pokaz.",
                code="film_archiwalny",
            )


def sprawdz_film(film, nowe_minuty, nowe_archiwum, teraz=None):
    """Sprawdza zmianę długości lub archiwum filmu. Wywołuj pod blokadą."""
    teraz = teraz or timezone.now()
    seanse = list(film.seanse.select_related("film"))
    if nowe_minuty != film.czas_trwania_minut and seanse:
        from repertoire.models import Seans

        nadpisane = {film.pk: nowe_minuty}
        koniec_najpozniejszy = max(
            koniec_pokazu(s.czas_rozpoczecia, nowe_minuty) for s in seanse
        )
        # Jedno zapytanie zamiast jednego na seans: blokada harmonogramu jest
        # globalna, więc nie wolno trzymać jej dłużej, niż trzeba.
        sasiednie = list(
            Seans.objects.select_related("film").filter(
                numer_sali__in={s.numer_sali for s in seanse},
                czas_rozpoczecia__lt=koniec_najpozniejszy,
            )
        )
        opisy = {}
        for seans in seanse:
            koniec = koniec_pokazu(seans.czas_rozpoczecia, nowe_minuty)
            for inny in sasiednie:
                if (
                    inny.pk == seans.pk
                    or inny.numer_sali != seans.numer_sali
                    or inny.czas_rozpoczecia >= koniec
                ):
                    continue
                minuty_innego = nadpisane.get(
                    inny.film_id, inny.film.czas_trwania_minut
                )
                if (
                    koniec_pokazu(inny.czas_rozpoczecia, minuty_innego)
                    <= seans.czas_rozpoczecia
                ):
                    continue
                para = frozenset((seans.pk, inny.pk))
                opisy[para] = (
                    f"{_opis(seans, nowe_minuty)} i {_opis(inny, minuty_innego)}"
                )
        if opisy:
            raise ValidationError(
                f"Nowy czas trwania ({nowe_minuty} min) powoduje kolizję pokazów: "
                + "; ".join(opisy.values())
                + ".",
                code="kolizja_sali",
            )
    if nowe_archiwum:
        # Koniec równy chwili sprawdzenia oznacza pokaz zakończony.
        aktywne = [
            s for s in seanse if koniec_pokazu(s.czas_rozpoczecia, nowe_minuty) > teraz
        ]
        if aktywne:
            opisy = "; ".join(_opis(s, nowe_minuty) for s in aktywne)
            raise ValidationError(
                f"Film ma trwające lub przyszłe pokazy: {opisy}.",
                code="film_ma_pokazy",
            )


def zapisz_seans_w_harmonogramie(seans):
    """Zapis seansu spoza Admina (np. generator K07) z tą samą ochroną.

    Jedna transakcja: blokada, odczyt filmu, kontrola kolizji i archiwum, zapis.
    Zgłasza ValidationError przy kolizji lub braku filmu. Pozostałe pola
    sprawdza full_clean().
    """
    from catalog.models import Film

    with transaction.atomic():
        zablokuj_harmonogram()
        # full_clean() odrzuca brak filmu jako ValidationError (pole "film").
        seans.full_clean()
        try:
            film = Film.objects.get(pk=seans.film_id)
        except Film.DoesNotExist:
            # Film mógł zniknąć między full_clean() a odczytem.
            raise ValidationError(
                {"film": "Ten film został już usunięty."}, code="film_usuniety"
            ) from None
        sprawdz_seans(film, seans.czas_rozpoczecia, seans.numer_sali, seans_pk=seans.pk)
        seans.save()
    return seans
