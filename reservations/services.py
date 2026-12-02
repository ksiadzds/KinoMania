from django.db import transaction
from django.db.models import Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone

from repertoire.models import Screening

from .constants import ERROR_NOT_ENOUGH_SEATS, ERROR_SCREENING_STARTED
from .models import Reservation


# [TODO] Omówić: get_available_seats, czyli ile wolnych miejsc ma seans.
def get_available_seats(screening):
    """Wolne miejsca seansu: pojemność sali minus suma potwierdzonych miejsc.

    Anulowane rezerwacje nie zajmują miejsc. Gdy nie ma żadnej potwierdzonej
    rezerwacji, aggregate zwraca None, więc zamieniamy to na 0.
    """
    # Suma miejsc z potwierdzonych rezerwacji tego seansu (aggregate z Sum). Anulowane
    # pomijamy, bo nie zajmują miejsc.
    taken = screening.reservations.filter(
        status=Reservation.Status.CONFIRMED
    ).aggregate(total=Sum("seats_count"))["total"]

    # Wolne miejsca to pojemność sali minus zajęte. Gdy nie ma rezerwacji, aggregate
    # zwraca None, więc zamieniamy to na 0.
    return screening.hall.capacity - (taken or 0)


# [TODO] Omówić: create_reservation, wspólna logika rezerwacji dla strony i API. Zwraca
# parę (rezerwacja, kod_błędu), a jedno z nich jest zawsze None.
def create_reservation(screening_id, user, seats_count):
    """Tworzy rezerwację miejsc i zwraca parę (rezerwacja, kod_błędu).

    Wspólna logika widoku HTML i API, żeby obie ścieżki sprawdzały miejsca
    tak samo. Przy sukcesie kod błędu to None, a przy błędzie rezerwacja
    to None, a kod pochodzi z constants.py. Seans zarchiwizowanego filmu
    traktujemy jak nieistniejący (404).
    """
    # Wynik domyślny: jeszcze nie ma rezerwacji.
    reservation = None
    # Wynik domyślny: jeszcze nie ma błędu.
    error_code = None

    # Transakcja: wszystko w środku zapisze się razem albo wcale. Blokada
    # select_for_update działa tylko w transakcji i chroni salę przed przepełnieniem,
    # gdy dwie osoby rezerwują ostatnie miejsca w tej samej chwili.
    with transaction.atomic():
        # of=("self",) blokuje tylko wiersz seansu, a nie film i salę.
        # Druga rezerwacja na ten sam seans czeka tu, aż pierwsza
        # skończy transakcję, i dopiero wtedy liczy wolne miejsca.
        # Pobiera seans i blokuje jego wiersz (select_for_update), więc druga rezerwacja
        # czeka na koniec tej transakcji. Brak seansu albo film w archiwum daje 404.
        screening = get_object_or_404(
            Screening.objects.select_for_update(of=("self",)),
            id=screening_id,
            film__is_archived=False,
        )

        # Seans już trwa albo się skończył, więc nie można rezerwować.
        if screening.start_time <= timezone.now():
            # Kod błędu z constants.py. Widok zamieni go na komunikat dla użytkownika.
            error_code = ERROR_SCREENING_STARTED
        # Użytkownik chce więcej miejsc, niż zostało wolnych.
        elif seats_count > get_available_seats(screening):
            # Kod błędu z constants.py.
            error_code = ERROR_NOT_ENOUGH_SEATS
        else:
            # Wszystko w porządku: zapis rezerwacji w bazie (status domyślnie:
            # potwierdzona).
            reservation = Reservation.objects.create(
                screening=screening,
                user=user,
                seats_count=seats_count,
            )

    # Para wyniku: przy sukcesie (rezerwacja, None), przy błędzie (None, kod).
    return reservation, error_code
