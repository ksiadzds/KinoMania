from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from catalog.models import Genre
from repertoire.models import Screening

from .constants import ERROR_MESSAGES
from .forms import ReservationForm
from .services import create_reservation, get_available_seats


# [TODO] Omówić: reserve (rezerwacja, tylko zalogowani)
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
            reservation, error_code = create_reservation(
                screening_id, request.user, seats_count
            )

            if reservation is not None:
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
            "genres": Genre.objects.order_by("name"),
        },
    )
