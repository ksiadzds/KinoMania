from django.contrib import admin
from django.db.models import Sum

from reservations.models import Reservation

from .models import Hall, Screening


@admin.register(Hall)
class HallAdmin(admin.ModelAdmin):
    list_display = ("number", "capacity")


# [TODO] Omówić: ScreeningAdmin (własna metoda taken_seats)
# Dekorator rejestruje model Screening w panelu admina z ustawieniami z klasy niżej.
@admin.register(Screening)
class ScreeningAdmin(admin.ModelAdmin):
    # Kolumny listy seansów. "taken_seats" to nazwa własnej metody niżej, a nie pola.
    list_display = (
        "film",
        "start_time",
        "hall",
        "taken_seats",
        "price",
    )
    # Pole wyszukiwania: szuka po tytule filmu (film__title idzie przez relację).
    search_fields = ("film__title",)
    # Filtry z boku listy: po sali i po czasie rozpoczęcia.
    list_filter = ("hall", "start_time")
    # Domyślne sortowanie: od najnowszego seansu (minus oznacza malejąco).
    ordering = ("-start_time",)
    # Film i salę pobiera razem z seansem jednym zapytaniem, bez osobnego zapytania
    # o film i salę dla każdego wiersza listy.
    list_select_related = ("film", "hall")

    # Dekorator nadaje nagłówek kolumny "Zajęte miejsca" i pozwala użyć metody
    # w list_display.
    @admin.display(description="Zajęte miejsca")
    # Admin wywołuje metodę dla każdego seansu na liście (obj to jeden seans).
    def taken_seats(self, obj):
        # Zajęte miejsca: suma miejsc z potwierdzonych rezerwacji tego seansu
        # (obj.reservations to rezerwacje przez related_name z Reservation.screening).
        taken = (
            obj.reservations.filter(status=Reservation.Status.CONFIRMED).aggregate(
                total=Sum("seats_count")
            )["total"]
            # Gdy nie ma rezerwacji, Sum zwraca None, więc zamieniamy to na 0.
            or 0
        )
        # Tekst w kolumnie: zajęte/pojemność sali, np. "12/55".
        return f"{taken}/{obj.hall.capacity}"
