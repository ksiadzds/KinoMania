from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.utils.dateparse import parse_date

from catalog.models import Film, Genre

from .models import Screening


def screening_list(request):
    """Seanse na wybrany dzień (parametr GET ?date=RRRR-MM-DD, domyślnie dziś).

    Błędna lub pusta data nie powoduje błędu, tylko pokazuje dzisiejszy dzień.
    Filtr start_time__date porównuje dzień w czasie lokalnym (TIME_ZONE),
    a nie w UTC. Film i salę pobieramy razem z seansem (select_related),
    żeby szablon nie robił osobnych zapytań dla każdego seansu.

    Z parametrem ?film=<id> pokazujemy zamiast tego nadchodzące seanse tego
    filmu ze wszystkich dni (data jest wtedy pomijana). Parametr, który nie
    jest liczbą, ignorujemy, a zarchiwizowany film daje 404.
    """
    film = None
    film_id = request.GET.get("film", "")
    if film_id.isdigit():
        film = get_object_or_404(Film, id=film_id, is_archived=False)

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
