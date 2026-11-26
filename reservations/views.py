from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from repertoire.models import Screening

from .constants import (
    ERROR_MESSAGES,
    ERROR_NOT_ENOUGH_SEATS,
    ERROR_SCREENING_STARTED,
)
from .forms import ReservationForm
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


@login_required
def reserve(request, screening_id):
    """Rezerwacja miejsc na seans, tylko dla zalogowanych.

    Dekorator @login_required odsyła anonimowego użytkownika na LOGIN_URL
    z parametrem next, więc po zalogowaniu wraca na tę stronę.
    """
    # Seans zarchiwizowanego filmu traktujemy jak nieistniejący (404).
    screening = get_object_or_404(
        Screening.objects.select_related("film", "hall"),
        id=screening_id,
        film__is_archived=False,
    )

    if request.method == "POST":
        form = ReservationForm(request.POST)

        if form.is_valid():
            seats_count = form.cleaned_data["seats_count"]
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
                )

                if screening.start_time <= timezone.now():
                    error_code = ERROR_SCREENING_STARTED
                elif seats_count > get_available_seats(screening):
                    error_code = ERROR_NOT_ENOUGH_SEATS
                else:
                    Reservation.objects.create(
                        screening=screening,
                        user=request.user,
                        seats_count=seats_count,
                    )

            if error_code is None:
                messages.success(
                    request,
                    f"Zarezerwowano miejsca: {seats_count}. "
                    f"Seans: {screening}.",
                )
                return redirect("my_reservations")

            messages.error(request, ERROR_MESSAGES[error_code])
    else:
        form = ReservationForm()

    return render(
        request,
        "reservations/reserve.html",
        {
            "screening": screening,
            "form": form,
            "available_seats": get_available_seats(screening),
            "has_started": screening.start_time <= timezone.now(),
        },
    )
