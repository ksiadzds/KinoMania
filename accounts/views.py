from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt, csrf_protect
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods

from repertoire.kwoty import formatuj_kwote
from reservations.models import Rezerwacja

KOMUNIKAT_REJESTRACJI = (
    "Konto zostało utworzone. Zaloguj się, aby korzystać z serwisu."
)


@sensitive_post_parameters()
@never_cache
@csrf_protect
def register(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, KOMUNIKAT_REJESTRACJI)
            return redirect("accounts:login")
    else:
        form = UserCreationForm()
    return render(request, "accounts/register.html", {"form": form})


# Zwolnienie CSRF jest potrzebne, żeby widok zwracał 405 dla POST także przy włączonym sprawdzaniu CSRF; jeśli ktoś doda do tego widoku metodę POST, musi usunąć zwolnienie.
@csrf_exempt
@require_http_methods(["GET", "HEAD"])
@login_required
def moje_rezerwacje(request):
    # Właściciel widzi też rezerwacje filmu zarchiwizowanego później.
    rezerwacje = list(
        Rezerwacja.objects.filter(uzytkownik=request.user)
        .select_related("seans__film")
        .order_by("-czas_utworzenia", "-pk")
    )
    for rezerwacja in rezerwacje:
        rezerwacja.kwota = formatuj_kwote(rezerwacja.kwota_grosze)
    return render(
        request,
        "accounts/moje_rezerwacje.html",
        {"rezerwacje": rezerwacje},
    )
