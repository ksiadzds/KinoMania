from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from repertoire.kwoty import formatuj_kwote
from repertoire.models import Seans
from repertoire.zajetosc import wyrazenie_zajetych_miejsc

from .forms import FormularzRezerwacji
from .models import Rezerwacja
from .uslugi import zarezerwuj

STAN_ROZPOCZETY = "rozpoczety"
STAN_PELNY = "pelny"
STAN_DOSTEPNY = "dostepny"

KOMUNIKAT_ROZPOCZECIA = "Ten seans już się rozpoczął. Rezerwacja nie jest możliwa."
KOMUNIKAT_BRAK_MIEJSC = "Brak wolnych miejsc."
KOMUNIKAT_SUKCESU = "Rezerwacja potwierdzona."


def _pobierz_seans(seans_id):
    """Zwraca seans z filmem i liczbą zajętych miejsc (zajete_miejsca).

    Seans filmu z archiwum nie istnieje dla użytkownika: wynik to 404.
    """
    return get_object_or_404(
        Seans.objects.select_related("film")
        .filter(film__czy_archiwum=False)
        .annotate(zajete_miejsca=wyrazenie_zajetych_miejsc()),
        pk=seans_id,
    )


def _stan(seans):
    """Określa status seansu: rozpoczęty, pełny albo dostępny (w tej kolejności sprawdzania).

    Na tej podstawie szablon pokazuje formularz albo komunikat.
    """
    if seans.czas_rozpoczecia <= timezone.now():
        return STAN_ROZPOCZETY
    if seans.zajete_miejsca >= seans.ilosc_miejsc:
        return STAN_PELNY
    return STAN_DOSTEPNY


def _renderuj_formularz(request, seans, formularz):
    """Renderuje stronę rezerwacji.

    Przekazuje do szablonu stan seansu i komunikat (dla statusów "rozpoczety" i "pelny" - brak wolnych miejsc),
    cenę za miejsce i liczbę wolnych miejsc.
    """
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
    """Rezerwacja miejsc na seans (tylko zalogowani, gość trafia na logowanie).

    GET pokazuje pusty formularz. POST sprawdza format liczby w formularzu, a dostępność
    miejsc i czas seansu sprawdza dopiero zarezerwuj() w transakcji. Błąd z usługi wraca
    do formularza, a sukces kończy się komunikatem i przekierowaniem na potwierdzenie.
    Po nieudanym POST seans jest pobierany ponownie, żeby pokazać aktualną liczbę wolnych miejsc.
    """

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
    """Pokazuje potwierdzenie rezerwacji z kwotą.

    Widoczne tylko dla zalogowanego usera.
    """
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
