from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from catalog.models import Genre
from reservations.models import Reservation

from .forms import UserRegisterForm


# [TODO] Omówić: rejestracja (django.contrib.auth). Formularz tworzy użytkownika i od
# razu go loguje.
def register(request):
    """Rejestruje nowego użytkownika i od razu go loguje.

    Zalogowany użytkownik nie widzi formularza, tylko wraca na stronę główną.
    """
    # Zalogowany nie potrzebuje rejestracji.
    if request.user.is_authenticated:
        # Wracamy na stronę główną.
        return redirect("home")

    # POST oznacza, że formularz został wysłany.
    if request.method == "POST":
        # Formularz z danymi z żądania.
        form = UserRegisterForm(request.POST)

        # Sprawdza login, e-mail oraz zgodność i siłę haseł.
        if form.is_valid():
            # Zapis użytkownika; hasło trafia do bazy jako hash.
            user = form.save()
            # Logowanie od razu po rejestracji (sesja).
            login(request, user)
            # Komunikat o utworzeniu konta.
            messages.success(
                request,
                f"Konto dla {user.username} zostało utworzone. "
                "Zostałeś automatycznie zalogowany.",
            )
            # Przekierowanie po sukcesie.
            return redirect("home")
    else:
        # GET: pusty formularz.
        form = UserRegisterForm()

    # Strona rejestracji z formularzem.
    return render(
        request,
        "accounts/register.html",
        {"form": form, "genres": Genre.objects.order_by("name")},
    )


@require_POST
def logout_view(request):
    """Wylogowuje i wraca na logowanie z komunikatem."""
    logout(request)
    messages.info(request, "Zostałeś wylogowany.")
    return redirect("login")


# [TODO] Omówić: panel użytkownika z listą jego rezerwacji. Dekorator odsyła
# niezalogowanego na logowanie.
@login_required
def my_reservations(request):
    """Lista rezerwacji zalogowanego użytkownika, od najnowszej.

    Dekorator @login_required odsyła anonimowego użytkownika na LOGIN_URL
    z parametrem next, więc po zalogowaniu wraca na tę stronę.
    """
    # Tylko rezerwacje zalogowanego (filter po request.user), seans z filmem i salą w
    # jednym zapytaniu (select_related), od najnowszej.
    reservations = (
        Reservation.objects.filter(user=request.user)
        .select_related("screening__film", "screening__hall")
        .order_by("-created_at")
    )

    # Szablon z listą rezerwacji.
    return render(
        request,
        "accounts/my_reservations.html",
        {"reservations": reservations, "genres": Genre.objects.order_by("name")},
    )
