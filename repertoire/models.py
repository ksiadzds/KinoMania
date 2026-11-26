from datetime import timedelta

from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class Hall(models.Model):
    """Sala kinowa z numerem i stałą pojemnością. Seans wybiera salę, pojemność bierze z niej."""

    number = models.IntegerField("numer", unique=True)
    capacity = models.IntegerField(
        "pojemność",
        validators=[MinValueValidator(1)],
    )

    class Meta:
        verbose_name = "sala"
        verbose_name_plural = "sale"
        ordering = ("number",)

    def __str__(self):
        return f"Sala {self.number} (miejsc: {self.capacity})"


class Screening(models.Model):
    """Pokaz filmu w wybranej sali o danej godzinie, z ceną w groszach.

    Pojemność seansu to pojemność jego sali. Koniec pokazu jest liczony we właściwości end_time.
    """

    # Seans blokuje usunięcie filmu także po zakończeniu pokazu.
    film = models.ForeignKey(
        "catalog.Film",
        on_delete=models.PROTECT,
        related_name="screenings",
        verbose_name="film",
    )
    start_time = models.DateTimeField("czas rozpoczęcia")
    hall = models.ForeignKey(
        Hall,
        on_delete=models.PROTECT,
        related_name="screenings",
        verbose_name="sala",
    )
    # 0 oznacza bezpłatny pokaz. Kwota jest w groszach, np. 2499 to 24,99 zł.
    price_grosze = models.IntegerField(
        "cena (grosze)",
        validators=[MinValueValidator(0)],
    )

    class Meta:
        verbose_name = "seans"
        verbose_name_plural = "seanse"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(price_grosze__gte=0),
                name="repertoire_screening_price_grosze_gte_0",
            ),
        ]

    def __str__(self):
        # Czas lokalny (TIME_ZONE), jak na stronach kina. Surowa wartość pola jest w UTC.
        if self.start_time is None:
            return str(self.film)
        start = timezone.localtime(self.start_time)
        return f"{self.film} ({start:%d.%m.%Y %H:%M}, sala {self.hall.number})"

    @property
    def end_time(self):
        return self.start_time + timedelta(minutes=self.film.duration_minutes)
