from django.contrib import messages
from django.shortcuts import render
from django.utils import timezone
from django.utils.dateparse import parse_date

from catalog.models import Film, Genre
from catalog.views import NIEPOPRAWNA_DATA, get_by_query_id

from .models import Screening


# [TODO] Omówić: harmonogram seansów na wybrany dzień (?date=RRRR-MM-DD, domyślnie dziś)
# oraz seanse jednego filmu (?film=).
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
    # Opcjonalny film z parametru ?film=.
    film = get_by_query_id(
        Film,
        request.GET.get("film", ""),
        is_archived=False,
    )

    # Tekst daty z adresu.
    date_value = request.GET.get("date", "")

    # Domyślnie brak poprawnej daty.
    selected_date = None
    # Gdy podano datę.
    if date_value:
        try:
            # parse_date zwraca None dla złego formatu, a ValueError dla
            # poprawnego formatu z nieistniejącą datą (np. 2026-02-31).
            # Zamienia tekst na datę. Zły format daje None, a nieistniejąca data
            # ValueError.
            selected_date = parse_date(date_value)
        except ValueError:
            selected_date = None

    # Brak poprawnej daty oznacza dzisiaj.
    if selected_date is None:
        # Dzisiejsza data w czasie lokalnym.
        selected_date = timezone.localdate()
        # Przy wybranym filmie data i tak nie zawęża listy.
        if date_value and film is None:
            messages.warning(request, NIEPOPRAWNA_DATA)

    # Wybrany film: jego nadchodzące seanse ze wszystkich dni.
    if film is not None:
        # Seanse tego filmu od teraz (start_time__gte).
        screenings = Screening.objects.filter(
            film=film,
            start_time__gte=timezone.now(),
        )
    else:
        # Seanse wybranego dnia (start_time__date w czasie lokalnym), bez filmów w
        # archiwum.
        screenings = Screening.objects.filter(
            start_time__date=selected_date,
            film__is_archived=False,
        )
    # Dołącza film i salę jednym zapytaniem i sortuje po godzinie.
    screenings = screenings.select_related("film", "hall").order_by("start_time")

    # Szablon repertuaru.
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
