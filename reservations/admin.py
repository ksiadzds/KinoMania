from django.contrib import admin

from .models import Reservation


# [TODO] Omówić: ReservationAdmin, panel rezerwacji z własną kolumną kwoty.
@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    # Kolumny listy; display_total_price to własna metoda.
    list_display = (
        "user",
        "screening",
        "seats_count",
        "status",
        "display_total_price",
        "created_at",
    )
    # Wyszukiwanie po nazwie użytkownika i tytule filmu.
    search_fields = ("user__username", "screening__film__title")
    # Filtry po statusie i dacie utworzenia.
    list_filter = ("status", "created_at")
    # Najnowsze rezerwacje na górze.
    ordering = ("-created_at",)
    # Użytkownik, film i sala są pobierane razem z rezerwacją.
    list_select_related = ("user", "screening__film", "screening__hall")
    # Czas utworzenia tylko do odczytu, bo ustawia go baza.
    readonly_fields = ("created_at",)

    # Własna kolumna z kwotą rezerwacji.
    @admin.display(description="Kwota (zł)")
    def display_total_price(self, obj):
        # Kwota to liczba miejsc razy cena seansu (właściwość modelu).
        return obj.total_price
