from datetime import UTC, timedelta

from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class Seans(models.Model):
    # Seans blokuje usunięcie filmu także po zakończeniu pokazu.
    film = models.ForeignKey(
        "catalog.Film",
        on_delete=models.PROTECT,
        related_name="seanse",
        verbose_name="film",
    )
    czas_rozpoczecia = models.DateTimeField("czas rozpoczęcia")
    # Pojemność sali na ten seans, niezależna od liczby wolnych miejsc.
    ilosc_miejsc = models.IntegerField(
        "pojemność",
        validators=[MinValueValidator(1)],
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
                condition=models.Q(ilosc_miejsc__gte=1),
                name="repertoire_seans_ilosc_miejsc_gte_1",
            ),
            models.CheckConstraint(
                condition=models.Q(cena_grosze__gte=0),
                name="repertoire_seans_cena_grosze_gte_0",
            ),
        ]

    def __str__(self):
        return f"{self.film} ({self.czas_rozpoczecia})"

    @property
    def czas_zakonczenia(self):
        # Czas trwania to rzeczywiste minuty. Przy zmianie czasu lokalne
        # dodanie timedelta pomija albo powtarza godzinę.
        start = self.czas_rozpoczecia
        trwanie = timedelta(minutes=self.film.czas_trwania_minut)
        if timezone.is_naive(start):
            return start + trwanie
        return (start.astimezone(UTC) + trwanie).astimezone(start.tzinfo)
