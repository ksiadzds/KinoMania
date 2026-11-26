from django.shortcuts import render
from django.utils import timezone
from django.utils.dateparse import parse_date

from .models import Screening


def screening_list(request):
    """Seanse na wybrany dzień (parametr GET ?date=RRRR-MM-DD, domyślnie dziś).

    Błędna lub pusta data nie powoduje błędu, tylko pokazuje dzisiejszy dzień.
    Filtr start_time__date porównuje dzień w czasie lokalnym (TIME_ZONE),
    a nie w UTC. Film i salę pobieramy razem z seansem (select_related),
    żeby szablon nie robił osobnych zapytań dla każdego seansu.
    """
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

    screenings = (
        Screening.objects.filter(
            start_time__date=selected_date,
            film__is_archived=False,
        )
        .select_related("film", "hall")
        .order_by("start_time")
    )

    return render(
        request,
        "repertoire/screening_list.html",
        {
            "screenings": screenings,
            "selected_date": selected_date,
            "now": timezone.now(),
        },
    )
