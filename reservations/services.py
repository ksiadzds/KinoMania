from django.db import transaction
from django.db.models import Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone

from repertoire.models import Screening

from .constants import ERROR_NOT_ENOUGH_SEATS, ERROR_SCREENING_STARTED
from .models import Reservation


def get_available_seats(screening):
    """Wolne miejsca seansu: pojemność sali minus suma potwierdzonych miejsc.

    Anulowane rezerwacje nie zajmują miejsc. Gdy nie ma żadnej potwierdzonej
    rezerwacji, aggregate zwraca None, więc zamieniamy to na 0.
    """
    taken = screening.reservations.filter(
        status=Reservation.Status.CONFIRMED
    ).aggregate(total=Sum("seats_count"))["total"]

    return screening.hall.capacity - (taken or 0)


def create_reservation(screening_id, user, seats_count):
    """Tworzy rezerwację miejsc i zwraca parę (rezerwacja, kod_błędu).

    Wspólna logika widoku HTML i API, żeby obie ścieżki sprawdzały miejsca
    tak samo. Przy sukcesie kod błędu to None, a przy błędzie rezerwacja
    to None, a kod pochodzi z constants.py. Seans zarchiwizowanego filmu
    traktujemy jak nieistniejący (404).
    """
    reservation = None
    error_code = None

    # [UPROSZCZENIE] Lekcje pokazują zwykłe sprawdzenie "czy jest
    # miejsce" i create(), bez transakcji i blokady. Wtedy dwóch
    # użytkowników rezerwujących w tej samej chwili ostatnie miejsca
    # może przejść sprawdzenie jednocześnie i sala zostanie
    # przepełniona. Dlatego całość robimy w transaction.atomic()
    # (jest w notatkach do lekcji 22), a w niej blokujemy wiersz
    # seansu przez select_for_update (poza materiałami lekcji).
    # select_for_update działa tylko wewnątrz transakcji.
    with transaction.atomic():
        # of=("self",) blokuje tylko wiersz seansu, a nie film i salę.
        # Druga rezerwacja na ten sam seans czeka tu, aż pierwsza
        # skończy transakcję, i dopiero wtedy liczy wolne miejsca.
        screening = get_object_or_404(
            Screening.objects.select_for_update(of=("self",)),
            id=screening_id,
            film__is_archived=False,
        )

        if screening.start_time <= timezone.now():
            error_code = ERROR_SCREENING_STARTED
        elif seats_count > get_available_seats(screening):
            error_code = ERROR_NOT_ENOUGH_SEATS
        else:
            reservation = Reservation.objects.create(
                screening=screening,
                user=user,
                seats_count=seats_count,
            )

    return reservation, error_code
