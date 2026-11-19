from django.core.paginator import EmptyPage, Paginator
from django.http import Http404
from django.shortcuts import render
from django.utils.timezone import now

from catalog.models import Gatunek

from .forms import RepertuarFiltrForm
from .repertuar import filmy_repertuaru, seanse_repertuaru

KART_NA_STRONE = 12


# [TODO][PAGINACJA] mogło być paginator.get_page(request.GET.get("page"))
def _strona(paginator, raw):
    """Zamienia numer strony z adresu na stronę paginatora.

    Brak parametru daje stronę 1. Tekst, numer mniejszy od 1 albo nieistniejąca strona to 404.
    """
    if raw in (None, ""):
        numer = 1
    else:
        try:
            numer = int(raw)
        except (TypeError, ValueError):
            raise Http404("Nie ma takiej strony repertuaru.") from None
        if numer < 1:
            raise Http404("Nie ma takiej strony repertuaru.")
    try:
        return paginator.page(numer)
    except EmptyPage:
        raise Http404("Nie ma takiej strony repertuaru.") from None


def repertuar(request):
    """Lista repertuaru: filmy z pasującymi seansami, filtrowane parametrami GET.

    Formularz filtrów czyta GET. Gdy dane są poprawne, buduje seanse i dzieli filmy na strony
    po KART_NA_STRONE. Gdy nie, szablon pokazuje błędy formularza zamiast listy.
    parametry_filtrow (bez page) służą do linków stronicowania.
    """
    # Jedno „teraz” na żądanie, żeby filtr i etykiety liczyły ten sam moment.
    teraz = now()
    formularz = RepertuarFiltrForm(request.GET)
    strona = None
    if formularz.is_valid():
        dane = formularz.cleaned_data
        seanse = seanse_repertuaru(
            data=dane["date"],
            fraza=dane["search"],
            gatunek_id=dane["genre"],
            tylko_dostepne=dane["available_only"],
            min_minut=dane["min_duration_minutes"],
            max_minut=dane["max_duration_minutes"],
            teraz=teraz,
        )
        strona = _strona(
            Paginator(filmy_repertuaru(seanse), KART_NA_STRONE), request.GET.get("page")
        )
    parametry = request.GET.copy()
    parametry.pop("page", None)
    return render(
        request,
        "repertoire/repertuar.html",
        {
            "form": formularz,
            "gatunki": Gatunek.objects.order_by("nazwa"),
            "strona": strona,
            "teraz": teraz,
            "parametry_filtrow": parametry.urlencode(),
        },
    )
