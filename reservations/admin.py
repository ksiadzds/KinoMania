from django.contrib import admin

from .models import Reservation


# [TODO] Omówić: ReservationAdmin (własna metoda display_total_price)
@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "screening",
        "seats_count",
        "status",
        "display_total_price",
        "created_at",
    )
    search_fields = ("user__username", "screening__film__title")
    list_filter = ("status", "created_at")
    ordering = ("-created_at",)
    list_select_related = ("user", "screening__film", "screening__hall")
    readonly_fields = ("created_at",)

    @admin.display(description="Kwota (zł)")
    def display_total_price(self, obj):
        return obj.total_price
