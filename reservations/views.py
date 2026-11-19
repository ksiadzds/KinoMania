from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from repertoire.kwoty import formatuj_kwote
from repertoire.models import Seans
from repertoire.zajetosc import wyrazenie_zajetych_miejsc

from .forms import FormularzRezerwacji
from .models import Rezerwacja
from .uslugi import zarezerwuj

# Klucz główny Django to BigAutoField. Większa liczba w filtrze kończy się błędem bazy.
NAJWIEKSZE_ID = 9_223_372_036_854_775_807

STAN_ROZPOCZETY = "rozpoczety"
STAN_PELNY = "pelny"
STAN_DOSTEPNY = "dostepny"

KOMUNIKAT_ROZPOCZECIA = "Ten seans już się rozpoczął. Rezerwacja nie jest możliwa."
KOMUNIKAT_BRAK_MIEJSC = "Brak wolnych miejsc."
KOMUNIKAT_SUKCESU = "Rezerwacja potwierdzona."


def _pobierz_seans(seans_id):
    if seans_id > NAJWIEKSZE_ID:
        raise Http404
    return get_object_or_404(
        Seans.objects.select_related("film")
        .filter(film__czy_archiwum=False)
        .annotate(zajete_miejsca=wyrazenie_zajetych_miejsc()),
        pk=seans_id,
    )


def _stan(seans):
    if seans.czas_rozpoczecia <= timezone.now():
        return STAN_ROZPOCZETY
    if seans.zajete_miejsca >= seans.ilosc_miejsc:
        return STAN_PELNY
    return STAN_DOSTEPNY


def _renderuj_formularz(request, seans, formularz):
    stan = _stan(seans)
    komunikaty = {
        STAN_ROZPOCZETY: KOMUNIKAT_ROZPOCZECIA,
        STAN_PELNY: KOMUNIKAT_BRAK_MIEJSC,
    }
    return render(
        request,
        "reservations/rezerwuj.html",
        {
            "seans": seans,
            "formularz": formularz,
            "stan": stan,
            "komunikat_stanu": komunikaty.get(stan, ""),
            "cena": formatuj_kwote(seans.cena_grosze),
            "dostepne": seans.ilosc_miejsc - seans.zajete_miejsca,
        },
    )


@login_required
def rezerwuj(request, seans_id):
    seans = _pobierz_seans(seans_id)
    if request.method == "POST":
        formularz = FormularzRezerwacji(request.POST)
        if formularz.is_valid():
            try:
                # Widok nie powtarza kontroli miejsc ani czasu. Robi to zarezerwuj.
                rezerwacja = zarezerwuj(
                    request.user,
                    seans.pk,
                    formularz.cleaned_data["ilosc_miejsc"],
                )
            except ValidationError as wyjatek:
                formularz.add_error(None, wyjatek)
            else:
                messages.success(request, KOMUNIKAT_SUKCESU)
                return redirect("reservations:potwierdzenie", pk=rezerwacja.pk)
        seans = _pobierz_seans(seans_id)
    else:
        formularz = FormularzRezerwacji()
    return _renderuj_formularz(request, seans, formularz)


@login_required
def potwierdzenie(request, pk):
    if pk > NAJWIEKSZE_ID:
        raise Http404
    rezerwacja = get_object_or_404(
        Rezerwacja.objects.select_related("seans__film"),
        pk=pk,
        uzytkownik=request.user,
    )
    return render(
        request,
        "reservations/potwierdzenie.html",
        {
            "rezerwacja": rezerwacja,
            "kwota": formatuj_kwote(rezerwacja.kwota_grosze),
        },
    )
