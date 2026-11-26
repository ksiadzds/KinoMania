from datetime import timedelta

from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class Sala(models.Model):
    """Sala kinowa z numerem i stałą pojemnością. Seans wybiera salę, pojemność bierze z niej."""

    numer = models.IntegerField("numer", unique=True)
    pojemnosc = models.IntegerField(
        "pojemność",
        validators=[MinValueValidator(1)],
    )

    class Meta:
        verbose_name = "sala"
        verbose_name_plural = "sale"
        ordering = ("numer",)

    def __str__(self):
        return f"Sala {self.numer} (miejsc: {self.pojemnosc})"


class Seans(models.Model):
    """Pokaz filmu w wybranej sali o danej godzinie, z ceną w groszach.

    Pojemność seansu to pojemność jego sali. Koniec pokazu jest liczony we właściwości czas_zakonczenia.
    """

    # Seans blokuje usunięcie filmu także po zakończeniu pokazu.
    film = models.ForeignKey(
        "catalog.Film",
        on_delete=models.PROTECT,
        related_name="seanse",
        verbose_name="film",
    )
    czas_rozpoczecia = models.DateTimeField("czas rozpoczęcia")
    sala = models.ForeignKey(
        Sala,
        on_delete=models.PROTECT,
        related_name="seanse",
        verbose_name="sala",
    )
    # 0 oznacza bezpłatny pokaz. Kwota jest w groszach, np. 2499 to 24,99 zł.
    cena_grosze = models.IntegerField(
        "cena (grosze)",
        validators=[MinValueValidator(0)],
    )

    class Meta:
        verbose_name = "seans"
        verbose_name_plural = "seanse"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(cena_grosze__gte=0),
                name="repertoire_seans_cena_grosze_gte_0",
            ),
        ]

    def __str__(self):
        # Czas lokalny (TIME_ZONE), jak na stronach kina. Surowa wartość pola jest w UTC.
        if self.czas_rozpoczecia is None:
            return str(self.film)
        start = timezone.localtime(self.czas_rozpoczecia)
        return f"{self.film} ({start:%d.%m.%Y %H:%M}, sala {self.sala.numer})"

    @property
    def czas_zakonczenia(self):
        return self.czas_rozpoczecia + timedelta(minutes=self.film.czas_trwania_minut)
