from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from repertoire.harmonogram import koniec_pokazu


class Seans(models.Model):
    """Pokaz filmu w sali 1–3 o danej godzinie, z pojemnością i ceną w groszach.

    Koniec pokazu jest liczony (czas_zakonczenia), kolizje sal pilnuje harmonogram.py.
    """

    class Sala(models.IntegerChoices):
        PIERWSZA = 1, "Sala 1"
        DRUGA = 2, "Sala 2"
        TRZECIA = 3, "Sala 3"

    # Seans blokuje usunięcie filmu także po zakończeniu pokazu.
    film = models.ForeignKey(
        "catalog.Film",
        on_delete=models.PROTECT,
        related_name="seanse",
        verbose_name="film",
    )
    czas_rozpoczecia = models.DateTimeField("czas rozpoczęcia")
    # Stałe sale 1–3. Pojemność jest właściwością seansu, nie sali.
    numer_sali = models.IntegerField("numer sali", choices=Sala.choices)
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
            # Te same wartości co Sala. Ograniczenie działa także bez full_clean().
            models.CheckConstraint(
                condition=models.Q(numer_sali__in=[1, 2, 3]),
                name="repertoire_seans_numer_sali_dozwolony",
            ),
        ]

    def __str__(self):
        # Czas lokalny (TIME_ZONE), jak na stronach kina. Surowa wartość pola jest w UTC.
        if self.czas_rozpoczecia is None:
            return str(self.film)
        start = timezone.localtime(self.czas_rozpoczecia)
        return f"{self.film} ({start:%d.%m.%Y %H:%M}, sala {self.numer_sali})"

    @property
    def czas_zakonczenia(self):
        return koniec_pokazu(self.czas_rozpoczecia, self.film.czas_trwania_minut)
