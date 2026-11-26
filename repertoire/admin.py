from django.contrib import admin
from django.db.models import Sum

from reservations.models import Rezerwacja

from .models import Sala, Seans


@admin.register(Sala)
class SalaAdmin(admin.ModelAdmin):
    list_display = ("numer", "pojemnosc")


@admin.register(Seans)
class SeansAdmin(admin.ModelAdmin):
    list_display = (
        "film",
        "czas_rozpoczecia",
        "sala",
        "zajete_miejsca",
        "cena_grosze",
    )
    search_fields = ("film__tytul",)
    list_filter = ("sala", "czas_rozpoczecia")
    ordering = ("-czas_rozpoczecia",)
    list_select_related = ("film", "sala")

    @admin.display(description="Zajęte miejsca")
    def zajete_miejsca(self, obj):
        zajete = obj.rezerwacje.filter(
            status=Rezerwacja.Status.POTWIERDZONA
        ).aggregate(suma=Sum("ilosc_miejsc"))["suma"] or 0
        return f"{zajete}/{obj.sala.pojemnosc}"
