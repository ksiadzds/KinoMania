from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from repertoire.models import Seans
from repertoire.zajetosc import seans_i_zajetosc_po_blokadzie
from reservations.models import Rezerwacja


def zarezerwuj(uzytkownik, seans_id, ilosc_miejsc) -> Rezerwacja:
    """Sprawdza dostępność i zapisuje rezerwację w jednej transakcji."""
    if uzytkownik is None or not uzytkownik.is_authenticated:
        raise ValidationError(
            "Zaloguj się, aby zarezerwować miejsca.", code="uzytkownik_niezalogowany"
        )
    if isinstance(ilosc_miejsc, bool) or not isinstance(ilosc_miejsc, int) or ilosc_miejsc < 1:
        raise ValidationError("Podaj liczbę miejsc większą od zera.", code="nieprawidlowa_liczba")

    with transaction.atomic():
        try:
            seans, zajete = seans_i_zajetosc_po_blokadzie(seans_id)
        except Seans.DoesNotExist as exc:
            raise ValidationError("Ten seans nie istnieje.", code="seans_nie_istnieje") from exc

        # Seans mógł się rozpocząć podczas oczekiwania na blokadę.
        if seans.czas_rozpoczecia <= timezone.now():
            raise ValidationError(
                "Ten seans już się rozpoczął. Rezerwacja nie jest możliwa.", code="seans_rozpoczety"
            )
        dostepne = seans.ilosc_miejsc - zajete
        if ilosc_miejsc > dostepne:
            raise ValidationError(
                "Brak wystarczającej liczby wolnych miejsc. Dostępne: %(dostepne)s.",
                code="brak_miejsc",
                params={"dostepne": dostepne},
            )
        rezerwacja = Rezerwacja(
            seans=seans,
            uzytkownik=uzytkownik,
            ilosc_miejsc=ilosc_miejsc,
            status=Rezerwacja.Status.POTWIERDZONA,
        )
        rezerwacja.full_clean()
        rezerwacja.save()
        return rezerwacja
