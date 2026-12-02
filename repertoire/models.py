from datetime import timedelta

from django.core.exceptions import NON_FIELD_ERRORS, ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from .constants import SCREENING_GAP_MINUTES


class Hall(models.Model):
    """Sala kinowa z numerem i stałą pojemnością. Seans wybiera salę, pojemność bierze z niej."""

    # Zero nie jest numerem sali. Walidator działa przy zapisie formularza.
    number = models.IntegerField(
        "numer",
        unique=True,
        validators=[
            MinValueValidator(1, message="Numer sali musi wynosić co najmniej 1."),
        ],
    )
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
    """Pokaz filmu w wybranej sali o danej godzinie, z ceną w złotych.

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
    # 0 oznacza bezpłatny pokaz. Cena w złotych, np. 24,99.
    price = models.DecimalField(
        "cena (zł)",
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )

    class Meta:
        verbose_name = "seans"
        verbose_name_plural = "seanse"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(price__gte=0),
                name="repertoire_screening_price_gte_0",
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

    # [TODO] Omówić: Screening.clean (walidacja seansu, kolizje)
    def clean(self):
        """Odrzuca nowy seans z przeszłości oraz kolizję w sali, gdy seans jest nowy
        albo zmieniły się godzina, sala lub film.

        Niezmieniony seans pomija kolizje: inline filmu waliduje wszystkie istniejące
        seanse, także stare pary, które już na siebie nachodzą. Nowy film w inline
        nie ma jeszcze film_id, więc kolizji jego seansów ten zapis nie sprawdza.
        """
        errors = {}
        is_new = self._state.adding or self.pk is None
        if self.start_time is not None and is_new and self.start_time <= timezone.now():
            errors["start_time"] = (
                "Czas rozpoczęcia nowego seansu nie może być w przeszłości."
            )

        # Bez filmu, sali albo godziny nie da się porównać przedziałów.
        if (
            self.film_id
            and self.hall_id
            and self.start_time is not None
            and (is_new or self._schedule_changed())
        ):
            collision = self._collision_message()
            if collision:
                errors[NON_FIELD_ERRORS] = collision

        if errors:
            raise ValidationError(errors)

    def _schedule_changed(self):
        """Czy godzina, sala albo film różnią się od zapisu w bazie.

        Jedno zapytanie. Zmiana filmu liczy się zawsze, bo zmienia czas trwania.
        """
        original = (
            Screening.objects.filter(pk=self.pk)
            .values("start_time", "hall_id", "film_id")
            .first()
        )
        if original is None:
            return True
        return (
            original["start_time"] != self.start_time
            or original["hall_id"] != self.hall_id
            or original["film_id"] != self.film_id
        )

    # [TODO] Omówić: _collision_message (szukanie kolidującego seansu)
    def _collision_message(self):
        """Tekst o pierwszym seansie tej sali, który nachodzi na ten (z przerwą)."""
        # Filmy są krótsze niż doba, więc seans poza tym oknem nie nachodzi na ten.
        # [ROZWIN] - komentarz linijka po linijce co robi kod ponizej
        window = timedelta(days=1)
        gap = timedelta(minutes=SCREENING_GAP_MINUTES)
        own_end = self.end_time
        candidates = (
            Screening.objects.filter(
                hall_id=self.hall_id,
                start_time__gte=self.start_time - window,
                start_time__lte=self.start_time + window,
            )
            .exclude(pk=self.pk)
            .select_related("film")
            .order_by("start_time")
        )
        for other in candidates:
            overlaps = (
                self.start_time < other.end_time + gap
                and other.start_time < own_end + gap
            )
            if overlaps:
                start = timezone.localtime(other.start_time)
                return (
                    f"Seans koliduje z filmem „{other.film}” "
                    f"({start:%d.%m.%Y %H:%M})."
                )
        return None
