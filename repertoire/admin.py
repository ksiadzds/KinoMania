from django.contrib import admin
from django.db.models import Sum

from reservations.models import Reservation

from .models import Hall, Screening


@admin.register(Hall)
class HallAdmin(admin.ModelAdmin):
    list_display = ("number", "capacity")


# [TODO] Omówić: ScreeningAdmin (własna metoda taken_seats)
# [ROZWIN] daj komentarze co robi kod poniej
@admin.register(Screening)
class ScreeningAdmin(admin.ModelAdmin):
    list_display = (
        "film",
        "start_time",
        "hall",
        "taken_seats",
        "price",
    )
    search_fields = ("film__title",)
    list_filter = ("hall", "start_time")
    ordering = ("-start_time",)
    list_select_related = ("film", "hall")

    @admin.display(description="Zajęte miejsca")
    def taken_seats(self, obj):
        taken = (
            obj.reservations.filter(status=Reservation.Status.CONFIRMED).aggregate(
                total=Sum("seats_count")
            )["total"]
            or 0
        )
        return f"{taken}/{obj.hall.capacity}"
