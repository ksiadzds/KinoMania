from django.shortcuts import get_object_or_404, render
from django.utils.timezone import now

from repertoire.kwoty import formatuj_kwote
from repertoire.zajetosc import wyrazenie_zajetych_miejsc

from .models import Film


def strona_glowna(request):
    return render(request, "catalog/strona_glowna.html")


def film(request, pk):
    filmy = Film.objects.filter(czy_archiwum=False).prefetch_related(
        "gatunki",
        "aktorzy",
        "rezyserzy",
    )
    wybrany_film = get_object_or_404(filmy, pk=pk)
    seanse = (
        wybrany_film.seanse.filter(czas_rozpoczecia__gt=now())
        .annotate(zajete_miejsca=wyrazenie_zajetych_miejsc())
        .order_by("czas_rozpoczecia", "pk")
    )
    for seans in seanse:
        seans.cena_do_wyswietlenia = formatuj_kwote(seans.cena_grosze)

    return render(
        request, "catalog/film.html", {"film": wybrany_film, "seanse": seanse}
    )
