from django.contrib import messages
from django.shortcuts import render
from django.utils import timezone
from django.utils.dateparse import parse_date

from catalog.models import Film, Genre
from catalog.views import NIEPOPRAWNA_DATA, get_by_query_id

from .models import Screening


# [TODO] Omówić: screening_list (seanse na dzień, data i czas)
def screening_list(request):
    """Seanse na wybrany dzień (parametr GET ?date=RRRR-MM-DD, domyślnie dziś).

    Pusta data pokazuje dzień dzisiejszy. Błędna data też, i dodaje komunikat
    ostrzeżenia. Filtr start_time__date porównuje dzień w czasie lokalnym
    (TIME_ZONE), a nie w UTC. Film i salę pobieramy razem z seansem
    (select_related), żeby szablon nie robił osobnych zapytań dla każdego seansu.

    Z parametrem ?film=<id> pokazujemy zamiast tego nadchodzące seanse tego
    filmu ze wszystkich dni (data jest wtedy pomijana, także błędna). Puste id
    nie filtruje. Id, które nie jest liczbą, oraz zarchiwizowany film dają 404.
    """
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
        selected_date = timezone.localdate()
        # Przy wybranym filmie data i tak nie zawęża listy.
        if date_value and film is None:
            messages.warning(request, NIEPOPRAWNA_DATA)

    if film is not None:
        screenings = Screening.objects.filter(
            film=film,
            start_time__gte=timezone.now(),
        )
    else:
        screenings = Screening.objects.filter(
            start_time__date=selected_date,
            film__is_archived=False,
        )
    screenings = screenings.select_related("film", "hall").order_by("start_time")

    return render(
        request,
        "repertoire/screening_list.html",
        {
            "screenings": screenings,
            "film": film,
            "selected_date": selected_date,
            "now": timezone.now(),
            "genres": Genre.objects.order_by("name"),
        },
    )
