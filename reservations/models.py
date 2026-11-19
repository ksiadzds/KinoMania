from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Rezerwacja(models.Model):
    """Rezerwacja miejsc użytkownika na seans, ze statusem potwierdzona/anulowana.

    Kwota jest liczona (kwota_grosze), nie zapisana. Zajęte miejsca seansu to suma
    potwierdzonych rezerwacji.
    """

    class Status(models.TextChoices):
        POTWIERDZONA = "potwierdzona"
        ANULOWANA = "anulowana"

    # CASCADE obejmuje oba statusy, także potwierdzoną rezerwację przyszłego seansu.
    seans = models.ForeignKey(
        "repertoire.Seans",
        on_delete=models.CASCADE,
        related_name="rezerwacje",
        verbose_name="seans",
    )
    uzytkownik = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="rezerwacje",
        verbose_name="użytkownik",
    )
    ilosc_miejsc = models.IntegerField(
        "liczba miejsc",
        validators=[MinValueValidator(1)],
    )
    # Długość mieści obie wartości. Krótszy, nieznany status odrzuca CHECK, nie limit kolumny.
    status = models.CharField(
        "status",
        max_length=12,
        choices=Status.choices,
        default=Status.POTWIERDZONA,
    )
    # Ustawiane przy pierwszym zapisie. Lista „Moje rezerwacje” sortuje po tym polu.
    czas_utworzenia = models.DateTimeField("czas utworzenia", auto_now_add=True)

    class Meta:
        verbose_name = "rezerwacja"
        verbose_name_plural = "rezerwacje"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(ilosc_miejsc__gte=1),
                name="reservations_rezerwacja_ilosc_miejsc_gte_1",
            ),
            # Te same wartości co Status. Ograniczenie działa także bez full_clean().
            models.CheckConstraint(
                condition=models.Q(status__in=["potwierdzona", "anulowana"]),
                name="reservations_rezerwacja_status_dozwolony",
            ),
        ]

    def __str__(self):
        return f"{self.uzytkownik} — {self.seans} ({self.status})"

    @property
    def kwota_grosze(self):
        # Kwota nie jest kolumną. Zmiana ceny seansu zmienia wynik.
        return self.ilosc_miejsc * self.seans.cena_grosze
