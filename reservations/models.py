from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Sum

from .constants import ERROR_MESSAGES, ERROR_NOT_ENOUGH_SEATS


class Reservation(models.Model):
    """Rezerwacja miejsc użytkownika na seans, ze statusem potwierdzona/anulowana.

    Kwota jest liczona (total_price), nie zapisana. Zajęte miejsca seansu to suma
    potwierdzonych rezerwacji.
    """

    class Status(models.TextChoices):
        CONFIRMED = "confirmed", "Potwierdzona"
        CANCELLED = "cancelled", "Anulowana"

    # CASCADE obejmuje oba statusy, także potwierdzoną rezerwację przyszłego seansu.
    screening = models.ForeignKey(
        "repertoire.Screening",
        on_delete=models.CASCADE,
        related_name="reservations",
        verbose_name="seans",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reservations",
        verbose_name="użytkownik",
    )
    seats_count = models.IntegerField(
        "liczba miejsc",
        validators=[MinValueValidator(1)],
    )
    # Długość mieści obie wartości. Krótszy, nieznany status odrzuca CHECK, nie limit kolumny.
    status = models.CharField(
        "status",
        max_length=12,
        choices=Status.choices,
        default=Status.CONFIRMED,
    )
    # Ustawiane przy pierwszym zapisie. Lista „Moje rezerwacje” sortuje po tym polu.
    created_at = models.DateTimeField("czas utworzenia", auto_now_add=True)

    class Meta:
        verbose_name = "rezerwacja"
        verbose_name_plural = "rezerwacje"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(seats_count__gte=1),
                name="reservations_reservation_seats_count_gte_1",
            ),
            # Te same wartości co Status. Ograniczenie działa także bez full_clean().
            models.CheckConstraint(
                condition=models.Q(status__in=["confirmed", "cancelled"]),
                name="reservations_reservation_status_allowed",
            ),
        ]

    def __str__(self):
        return f"{self.user} — {self.screening} ({self.get_status_display()})"

    def clean(self):
        """Odrzuca potwierdzoną rezerwację, która nie mieści się w sali.

        Anulowana nie zajmuje miejsc. Dwa jednoczesne zapisy w adminie nie są
        tu blokowane (brak select_for_update). Front i API pilnują limitu
        w create_reservation.
        """
        if self.status != self.Status.CONFIRMED:
            return
        if not self.screening_id or self.seats_count is None:
            return

        taken = (
            self.screening.reservations.filter(status=self.Status.CONFIRMED)
            .exclude(pk=self.pk)
            .aggregate(total=Sum("seats_count"))["total"]
            or 0
        )

        if taken + self.seats_count > self.screening.hall.capacity:
            raise ValidationError(
                {"seats_count": ERROR_MESSAGES[ERROR_NOT_ENOUGH_SEATS]}
            )

    @property
    def total_price(self):
        # Kwota nie jest kolumną. Zmiana ceny seansu zmienia wynik.
        return self.seats_count * self.screening.price
