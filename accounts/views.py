from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods

from repertoire.kwoty import formatuj_kwote
from reservations.models import Rezerwacja

KOMUNIKAT_REJESTRACJI = "Konto zostało utworzone. Zaloguj się, aby korzystać z serwisu."


# [TODO][REJESTRACJA] wystarczyłby zwykły widok z UserCreationForm, bez dekoratorów.
# sensitive_post_parameters ukrywa hasła w raportach błędów, never_cache wyłącza cache strony.
@sensitive_post_parameters()
@never_cache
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


# [TODO][CSRF] Kod 405 "Method Not Allowed": adres istnieje, ale ta metoda HTTP jest niedozwolona.
# Widok przyjmuje tylko GET i HEAD (rezerwacje tylko do przeglądania), reszta dostaje 405.
# przykład: curl -i -X POST http://127.0.0.1:8000/konto/rezerwacje/ -> 405, nagłówek Allow: GET, HEAD. zamiast 305 dla niezalogowanego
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
