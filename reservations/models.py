from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Sum

from .constants import ERROR_MESSAGES, ERROR_NOT_ENOUGH_SEATS


# [TODO] Omówić: model Reservation. Rezerwacja łączy użytkownika z seansem i ma liczbę
# miejsc oraz status.
class Reservation(models.Model):
    """Rezerwacja miejsc użytkownika na seans, ze statusem potwierdzona/anulowana.

    Kwota jest liczona (total_price), nie zapisana. Zajęte miejsca seansu to suma
    potwierdzonych rezerwacji.
    """

    # Dozwolone statusy: wartość w bazie i czytelna etykieta.
    class Status(models.TextChoices):
        # Potwierdzona: zajmuje miejsca w sali.
        CONFIRMED = "confirmed", "Potwierdzona"
        # Anulowana: nie zajmuje miejsc.
        CANCELLED = "cancelled", "Anulowana"

    # CASCADE obejmuje oba statusy, także potwierdzoną rezerwację przyszłego seansu.
    # Seans rezerwacji: klucz obcy. CASCADE usuwa rezerwacje razem z seansem, a
    # related_name="reservations" daje screening.reservations.
    screening = models.ForeignKey(
        "repertoire.Screening",
        on_delete=models.CASCADE,
        related_name="reservations",
        verbose_name="seans",
    )
    # Użytkownik: klucz obcy do modelu użytkownika z ustawień (AUTH_USER_MODEL), usuwany
    # kaskadowo.
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reservations",
        verbose_name="użytkownik",
    )
    # Liczba zarezerwowanych miejsc, co najmniej 1.
    seats_count = models.IntegerField(
        "liczba miejsc",
        validators=[MinValueValidator(1)],
    )
    # Długość mieści obie wartości. Krótszy, nieznany status odrzuca CHECK, nie limit kolumny.
    # Status wybierany z listy; domyślnie potwierdzona.
    status = models.CharField(
        "status",
        max_length=12,
        choices=Status.choices,
        default=Status.CONFIRMED,
    )
    # Ustawiane przy pierwszym zapisie. Lista „Moje rezerwacje” sortuje po tym polu.
    # Czas utworzenia ustawiany automatycznie przy pierwszym zapisie (auto_now_add).
    created_at = models.DateTimeField("czas utworzenia", auto_now_add=True)

    # Nazwy w panelu admina i ograniczenia na poziomie bazy.
    class Meta:
        verbose_name = "rezerwacja"
        verbose_name_plural = "rezerwacje"
        # CheckConstraint chroni dane w bazie niezależnie od formularzy.
        constraints = [
            # Liczba miejsc nie może być mniejsza niż 1.
            models.CheckConstraint(
                condition=models.Q(seats_count__gte=1),
                name="reservations_reservation_seats_count_gte_1",
            ),
            # Te same wartości co Status. Ograniczenie działa także bez full_clean().
            # Status musi być jedną z dozwolonych wartości.
            models.CheckConstraint(
                condition=models.Q(status__in=["confirmed", "cancelled"]),
                name="reservations_reservation_status_allowed",
            ),
        ]

    # Tekst rezerwacji: użytkownik, seans i status.
    def __str__(self):
        return f"{self.user} — {self.screening} ({self.get_status_display()})"

    # [TODO] Omówić: Reservation.clean, sprawdzanie pojemności sali przy zapisie w
    # panelu admina.
    def clean(self):
        """Odrzuca potwierdzoną rezerwację, która nie mieści się w sali.

        Anulowana nie zajmuje miejsc. Dwa jednoczesne zapisy w adminie nie są
        tu blokowane (brak select_for_update). Front i API pilnują limitu
        w create_reservation.
        """
        # Anulowana rezerwacja nie zajmuje miejsc, więc nie sprawdzamy limitu.
        if self.status != self.Status.CONFIRMED:
            # Wychodzimy bez błędu.
            return
        # Bez seansu albo liczby miejsc nie da się liczyć. Brak pól zgłosi sam
        # formularz.
        if not self.screening_id or self.seats_count is None:
            # Wychodzimy bez błędu.
            return

        # Zajęte miejsca: suma potwierdzonych rezerwacji tego seansu, bez tej rezerwacji
        # (exclude), żeby edycja nie liczyła się podwójnie. None zamieniamy na 0.
        taken = (
            self.screening.reservations.filter(status=self.Status.CONFIRMED)
            .exclude(pk=self.pk)
            .aggregate(total=Sum("seats_count"))["total"]
            or 0
        )

        # Zajęte plus nowe miejsca nie mogą przekroczyć pojemności sali.
        if taken + self.seats_count > self.screening.hall.capacity:
            # Błąd przypisany do pola liczby miejsc, z tym samym tekstem co na stronie.
            raise ValidationError(
                {"seats_count": ERROR_MESSAGES[ERROR_NOT_ENOUGH_SEATS]}
            )

    # Kwotę liczymy na żądanie, nie jest zapisana w bazie.
    @property
    def total_price(self):
        # Kwota nie jest kolumną. Zmiana ceny seansu zmienia wynik.
        # Liczba miejsc razy cena seansu.
        return self.seats_count * self.screening.price
