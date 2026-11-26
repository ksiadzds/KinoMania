from django.shortcuts import get_object_or_404, render

from .models import Film


def home(request):
    """Strona główna: lista filmów z repertuaru (bez zarchiwizowanych).

    Gatunki pobieramy jednym dodatkowym zapytaniem (prefetch_related),
    żeby szablon nie robił osobnego zapytania dla każdego filmu (N+1).
    """
    films = (
        Film.objects.filter(is_archived=False)
        .prefetch_related("genres")
        .order_by("title")
    )

    return render(request, "catalog/film_list.html", {"films": films})


def film_detail(request, film_id):
    """Szczegóły filmu: opis, obsada, reżyser, gatunki i zwiastun.

    Zarchiwizowany film traktujemy jak nieistniejący (404), bo jest ukryty
    w repertuarze. Aktorzy, reżyserzy i gatunki są dostępne w szablonie
    przez film.actors.all, film.directors.all i film.genres.all.
    """
    film = get_object_or_404(Film, id=film_id, is_archived=False)

    return render(request, "catalog/film_detail.html", {"film": film})
