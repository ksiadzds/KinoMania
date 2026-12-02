from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from catalog.models import Genre
from repertoire.models import Screening

from .constants import ERROR_MESSAGES
from .forms import ReservationForm
from .services import create_reservation, get_available_seats


# [TODO] Omówić: widok reserve, czyli proces rezerwacji po stronie przeglądarki.
# Dekorator odsyła niezalogowanego na LOGIN_URL z parametrem next.
@login_required
# Widok dostaje request i id seansu z adresu URL.
def reserve(request, screening_id):
    """Rezerwacja miejsc na seans, tylko dla zalogowanych.

    Dekorator @login_required odsyła anonimowego użytkownika na LOGIN_URL
    z parametrem next, więc po zalogowaniu wraca na tę stronę.
    """
    # Seans zarchiwizowanego filmu traktujemy jak nieistniejący (404).
    # Pobiera seans razem z filmem i salą jednym zapytaniem (select_related). Brak
    # seansu albo film w archiwum daje 404.
    screening = get_object_or_404(
        Screening.objects.select_related("film", "hall"),
        id=screening_id,
        film__is_archived=False,
    )

    # POST oznacza, że użytkownik wysłał formularz.
    if request.method == "POST":
        # Formularz wypełniony danymi z żądania.
        form = ReservationForm(request.POST)

        # Walidacja pola: liczba całkowita, co najmniej 1.
        if form.is_valid():
            # Zwalidowana liczba miejsc.
            seats_count = form.cleaned_data["seats_count"]
            # Cała logika (miejsca, blokada, zapis) jest w serwisie. Zwraca rezerwację
            # albo kod błędu.
            reservation, error_code = create_reservation(
                screening_id, request.user, seats_count
            )

            # Rezerwacja powstała.
            if reservation is not None:
                # Komunikat o powodzeniu, widoczny na następnej stronie.
                messages.success(
                    request,
                    f"Zarezerwowano miejsca: {seats_count}. "
                    f"Seans: {screening}.",
                )
                # Po sukcesie przekierowanie na listę „Moje rezerwacje”.
                return redirect("my_reservations")

            # Seans rozpoczęty albo brak miejsc: komunikat z constants.py, a formularz
            # zostaje na ekranie.
            messages.error(request, ERROR_MESSAGES[error_code])
    else:
        # GET: pusty formularz do wypełnienia.
        form = ReservationForm()

    # Strona rezerwacji: seans, formularz, liczba wolnych miejsc i informacja, czy seans
    # już się rozpoczął.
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
