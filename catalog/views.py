from datetime import timedelta

from django.contrib import messages
from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.utils.dateparse import parse_date

from repertoire.models import Screening

from .models import Actor, Film, Genre

NIEPOPRAWNA_DATA = "Niepoprawna data, pokazuję dzisiejszy repertuar."


def get_by_query_id(model, raw_id, **lookups):
    """Obiekt po id z adresu. Puste id to brak filtra, a złe lub nieznane to 404."""
    if raw_id == "":
        return None
    try:
        return get_object_or_404(model, id=raw_id, **lookups)
    except ValueError:
        raise Http404


def home(request):
    """Strona główna: pasek „Teraz gramy”, repertuar wybranego dnia i trzy gwiazdy.

    Pasek pokazuje do 10 filmów, które mają jeszcze seans (od teraz).
    Repertuar działa na parametrach GET: ?date=RRRR-MM-DD (domyślnie dziś)
    i ?film=<id> (tylko ten film). Puste id filmu nie filtruje. Id, które nie
    jest liczbą, oraz nieistniejący lub zarchiwizowany film dają 404.
    Błędna data pokazuje dzień dzisiejszy i komunikat ostrzeżenia.
    Seanse grupujemy po filmie w widoku, żeby szablon tylko je wypisał.
    """
    now = timezone.now()
    today = timezone.localdate()

    strip_films = (
        Film.objects.filter(is_archived=False, screenings__start_time__gte=now)
        .distinct()
        .prefetch_related("genres")
        .order_by("title")[:10]
    )

    film = get_by_query_id(
        Film,
        request.GET.get("film", ""),
        is_archived=False,
    )

    date_value = request.GET.get("date", "")

    selected_date = None
    if date_value:
        try:
            # parse_date zwraca None dla złego formatu, a ValueError dla
            # poprawnego formatu z nieistniejącą datą (np. 2026-02-31).
            selected_date = parse_date(date_value)
        except ValueError:
            selected_date = None

    if selected_date is None:
        selected_date = today
        if date_value:
            messages.warning(request, NIEPOPRAWNA_DATA)

    screenings = Screening.objects.filter(
        start_time__date=selected_date,
        film__is_archived=False,
    )
    if film is not None:
        screenings = screenings.filter(film=film)
    screenings = (
        screenings.select_related("film", "hall")
        .prefetch_related("film__genres")
        .order_by("film__title", "film_id", "start_time")
    )

    # Seanse są posortowane po filmie, więc kolejne z tym samym filmem
    # trafiają do jednej grupy.
    film_groups = []
    for screening in screenings:
        if not film_groups or film_groups[-1]["film"] != screening.film:
            film_groups.append({"film": screening.film, "screenings": []})
        film_groups[-1]["screenings"].append(screening)

    return render(
        request,
        "catalog/home.html",
        {
            "strip_films": strip_films,
            "days": [today + timedelta(days=offset) for offset in range(7)],
            "today": today,
            "selected_date": selected_date,
            "film": film,
            "dropdown_films": Film.objects.filter(is_archived=False).order_by("title"),
            "film_groups": film_groups,
            "now": now,
            "actors": Actor.objects.order_by("full_name")[:3],
            "genres": Genre.objects.order_by("name"),
        },
    )


# [TODO] Omówić: lista filmów z filtrowaniem QuerySet po gatunku i aktorze.
def film_list(request):
    """Lista filmów z repertuaru (bez zarchiwizowanych).

    Parametry GET ?genre=<id> i ?actor=<id> zawężają listę do gatunku lub
    aktora (można je łączyć). Puste id nie filtruje. Id, które nie jest liczbą,
    oraz nieistniejący gatunek lub aktor dają 404. Gatunki filmów pobieramy
    jednym dodatkowym zapytaniem (prefetch_related), żeby szablon nie robił
    osobnego zapytania dla każdego filmu (N+1).
    """
    # Niezarchiwizowane filmy, gatunki pobrane z góry (prefetch_related), posortowane po
    # tytule.
    films = (
        Film.objects.filter(is_archived=False)
        .prefetch_related("genres")
        .order_by("title")
    )

    # Gatunek z parametru ?genre=. Zły lub nieistniejący id daje 404.
    genre = get_by_query_id(Genre, request.GET.get("genre", ""))
    # Jest filtr po gatunku.
    if genre is not None:
        # Zawęża listę do filmów z tym gatunkiem (relacja wiele do wielu).
        films = films.filter(genres=genre)

    # Aktor z parametru ?actor=.
    actor = get_by_query_id(Actor, request.GET.get("actor", ""))
    # Jest filtr po aktorze.
    if actor is not None:
        # Zawęża listę do filmów z tym aktorem.
        films = films.filter(actors=actor)

    # Strona listy filmów.
    return render(
        request,
        "catalog/film_list.html",
        {
            "films": films,
            "genre": genre,
            "actor": actor,
            "genres": Genre.objects.order_by("name"),
        },
    )


def actors(request):
    """Lista wszystkich aktorów (strona „Gwiazdy”), alfabetycznie.

    Każdy aktor prowadzi do listy swoich filmów (/filmy/?actor=<id>).
    """
    return render(
        request,
        "catalog/actor_list.html",
        {
            "actors": Actor.objects.order_by("full_name"),
            "genres": Genre.objects.order_by("name"),
        },
    )


# [TODO] Omówić: strona filmu z obsadą, reżyserią, opisem i zwiastunem. Dane relacji są
# w szablonie przez film.actors.all, film.directors.all i film.genres.all.
def film_detail(request, film_id):
    """Szczegóły filmu: opis, obsada, reżyser, gatunki i zwiastun.

    Zarchiwizowany film traktujemy jak nieistniejący (404), bo jest ukryty
    w repertuarze. Aktorzy, reżyserzy i gatunki są dostępne w szablonie
    przez film.actors.all, film.directors.all i film.genres.all.
    """
    # Film po id. Brak filmu albo film w archiwum daje 404.
    film = get_object_or_404(Film, id=film_id, is_archived=False)

    # Szablon templates/catalog/film_detail.html.
    return render(
        request,
        "catalog/film_detail.html",
        {"film": film, "genres": Genre.objects.order_by("name")},
    )
