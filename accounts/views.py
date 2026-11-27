from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from catalog.models import Genre
from reservations.models import Reservation

from .forms import UserRegisterForm


def register(request):
    """Rejestruje nowego użytkownika i od razu go loguje."""
    if request.method == "POST":
        form = UserRegisterForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(
                request,
                f"Konto dla {user.username} zostało utworzone. "
                "Zostałeś automatycznie zalogowany.",
            )
            return redirect("home")
    else:
        form = UserRegisterForm()

    return render(
        request,
        "accounts/register.html",
        {"form": form, "genres": Genre.objects.order_by("name")},
    )


@login_required
def my_reservations(request):
    """Lista rezerwacji zalogowanego użytkownika, od najnowszej.

    Dekorator @login_required odsyła anonimowego użytkownika na LOGIN_URL
    z parametrem next, więc po zalogowaniu wraca na tę stronę.
    """
    reservations = (
        Reservation.objects.filter(user=request.user)
        .select_related("screening__film", "screening__hall")
        .order_by("-created_at")
    )

    return render(
        request,
        "accounts/my_reservations.html",
        {"reservations": reservations, "genres": Genre.objects.order_by("name")},
    )
