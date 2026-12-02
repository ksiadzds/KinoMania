from django.contrib import admin
from django.db.models import Sum

from reservations.models import Reservation

from .models import Hall, Screening


@admin.register(Hall)
class HallAdmin(admin.ModelAdmin):
    list_display = ("number", "capacity")


# [TODO] Omówić: ScreeningAdmin, panel seansów: kolumny, wyszukiwanie, filtry i własna
# metoda taken_seats.
@admin.register(Screening)
class ScreeningAdmin(admin.ModelAdmin):
    # Kolumny listy: film, godzina, sala, zajęte miejsca (własna metoda) i cena.
    list_display = (
        "film",
        "start_time",
        "hall",
        "taken_seats",
        "price",
    )
    # Wyszukiwanie po tytule filmu (przez relację).
    search_fields = ("film__title",)
    # Filtry po sali i czasie rozpoczęcia.
    list_filter = ("hall", "start_time")
    # Najnowsze seanse na górze.
    ordering = ("-start_time",)
    # Film i sala są pobierane razem z seansem, bez osobnego zapytania na każdy wiersz.
    list_select_related = ("film", "hall")

    # Własna kolumna: ile miejsc zajętych z pojemności sali.
    @admin.display(description="Zajęte miejsca")
    def taken_seats(self, obj):
        # Suma miejsc potwierdzonych rezerwacji tego seansu; None zamieniamy na 0.
        taken = obj.reservations.filter(
            status=Reservation.Status.CONFIRMED
        ).aggregate(total=Sum("seats_count"))["total"] or 0
        # Tekst w formie „zajęte/pojemność”.
        return f"{taken}/{obj.hall.capacity}"
