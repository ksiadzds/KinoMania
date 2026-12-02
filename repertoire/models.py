from datetime import timedelta

from django.core.exceptions import NON_FIELD_ERRORS, ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from .constants import SCREENING_GAP_MINUTES


# [TODO] Omówić: model Hall (sala) i Screening (seans). Seans wybiera salę i od niej
# bierze pojemność.
class Hall(models.Model):
    """Sala kinowa z numerem i stałą pojemnością. Seans wybiera salę, pojemność bierze z niej."""

    # Zero nie jest numerem sali. Walidator działa przy zapisie formularza.
    # Numer sali: unikalny; MinValueValidator(1) odrzuca zero i liczby ujemne przy
    # zapisie formularza.
    number = models.IntegerField(
        "numer",
        unique=True,
        validators=[
            MinValueValidator(1, message="Numer sali musi wynosić co najmniej 1."),
        ],
    )
    # Pojemność sali: liczba miejsc, co najmniej 1.
    capacity = models.IntegerField(
        "pojemność",
        validators=[MinValueValidator(1)],
    )

    # Nazwy w panelu admina oraz sortowanie sal po numerze.
    class Meta:
        verbose_name = "sala"
        verbose_name_plural = "sale"
        ordering = ("number",)

    # Tekst sali, np. „Sala 1 (miejsc: 55)”, widoczny na liście wyboru w formularzu
    # seansu.
    def __str__(self):
        return f"Sala {self.number} (miejsc: {self.capacity})"


# Seans: pokaz filmu w wybranej sali o danej godzinie, z ceną w złotych.
class Screening(models.Model):
    """Pokaz filmu w wybranej sali o danej godzinie, z ceną w złotych.

    Pojemność seansu to pojemność jego sali. Koniec pokazu jest liczony we właściwości end_time.
    """

    # Seans blokuje usunięcie filmu także po zakończeniu pokazu.
    # Film seansu: klucz obcy. PROTECT blokuje usunięcie filmu, który ma seanse, a
    # related_name="screenings" daje film.screenings.
    film = models.ForeignKey(
        "catalog.Film",
        on_delete=models.PROTECT,
        related_name="screenings",
        verbose_name="film",
    )
    # Czas rozpoczęcia (data i godzina); w bazie w UTC, na stronach pokazywany w czasie
    # lokalnym.
    start_time = models.DateTimeField("czas rozpoczęcia")
    # Sala seansu: klucz obcy z PROTECT. Pojemność seansu to pojemność tej sali.
    hall = models.ForeignKey(
        Hall,
        on_delete=models.PROTECT,
        related_name="screenings",
        verbose_name="sala",
    )
    # 0 oznacza bezpłatny pokaz. Cena w złotych, np. 24,99.
    # Cena biletu w złotych: do 8 cyfr, w tym 2 po przecinku. Wartość 0 oznacza
    # bezpłatny pokaz.
    price = models.DecimalField(
        "cena (zł)",
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )

    # Nazwy w panelu admina i ograniczenie na poziomie bazy.
    class Meta:
        verbose_name = "seans"
        verbose_name_plural = "seanse"
        # CheckConstraint: baza nie przyjmie ceny poniżej 0, także przy zapisie z
        # pominięciem formularza.
        constraints = [
            models.CheckConstraint(
                condition=models.Q(price__gte=0),
                name="repertoire_screening_price_gte_0",
            ),
        ]

    # Tekst seansu: film, data, godzina i numer sali, w czasie lokalnym.
    def __str__(self):
        # Czas lokalny (TIME_ZONE), jak na stronach kina. Surowa wartość pola jest w UTC.
        if self.start_time is None:
            return str(self.film)
        start = timezone.localtime(self.start_time)
        return f"{self.film} ({start:%d.%m.%Y %H:%M}, sala {self.hall.number})"

    # Koniec seansu liczymy na żądanie, nie jest zapisany w bazie.
    @property
    def end_time(self):
        # Koniec to start plus czas trwania filmu w minutach.
        return self.start_time + timedelta(minutes=self.film.duration_minutes)

    # [TODO] Omówić: Screening.clean, walidacja seansu w panelu admina. Odrzuca nowy
    # seans z przeszłości i kolizję w sali.
    def clean(self):
        """Odrzuca nowy seans z przeszłości oraz kolizję w sali, gdy seans jest nowy
        albo zmieniły się godzina, sala lub film.

        Niezmieniony seans pomija kolizje: inline filmu waliduje wszystkie istniejące
        seanse, także stare pary, które już na siebie nachodzą. Nowy film w inline
        nie ma jeszcze film_id, więc kolizji jego seansów ten zapis nie sprawdza.
        """
        # Słownik błędów: klucz to pole, wartość to komunikat.
        errors = {}
        # Czy seans jest nowy, czyli jeszcze nie zapisany w bazie.
        is_new = self._state.adding or self.pk is None
        # Nowy seans z godziną startu w przeszłości jest odrzucany.
        if (
            self.start_time is not None
            and is_new
            and self.start_time <= timezone.now()
        ):
            # Komunikat zostaje przypisany do pola czasu rozpoczęcia.
            errors["start_time"] = (
                "Czas rozpoczęcia nowego seansu nie może być w przeszłości."
            )

        # Bez filmu, sali albo godziny nie da się porównać przedziałów.
        # Kolizje sprawdzamy tylko dla nowego seansu albo gdy zmieniła się godzina, sala
        # lub film.
        if self.film_id and self.hall_id and self.start_time is not None and (
            is_new or self._schedule_changed()
        ):
            # Szuka pierwszego seansu w tej samej sali, który nachodzi na ten.
            collision = self._collision_message()
            # Znaleziono kolizję.
            if collision:
                # Błąd ogólny (niezwiązany z jednym polem) pokaże się u góry formularza.
                errors[NON_FIELD_ERRORS] = collision

        # Jeśli są jakiekolwiek błędy, zgłaszamy je wszystkie naraz.
        if errors:
            # Admin pokaże komunikaty przy polach i formularzu zamiast zapisać seans.
            raise ValidationError(errors)

    # [TODO] Omówić: _schedule_changed, czyli czy godzina, sala albo film różnią się od
    # zapisu w bazie.
    def _schedule_changed(self):
        """Czy godzina, sala albo film różnią się od zapisu w bazie.

        Jedno zapytanie. Zmiana filmu liczy się zawsze, bo zmienia czas trwania.
        """
        # Pobiera zapisane wartości tego seansu jednym zapytaniem (values zwraca
        # słownik).
        original = (
            Screening.objects.filter(pk=self.pk)
            .values("start_time", "hall_id", "film_id")
            .first()
        )
        # Brak zapisu w bazie oznacza nowy seans.
        if original is None:
            # Nowy seans traktujemy jak zmieniony.
            return True
        # Porównanie trzech pól: wystarczy jedna różnica, żeby wynik był prawdziwy.
        return (
            original["start_time"] != self.start_time
            or original["hall_id"] != self.hall_id
            or original["film_id"] != self.film_id
        )

    # [TODO] Omówić: _collision_message, czyli szukanie seansu w tej samej sali, który
    # nachodzi na ten, z przerwą 15 minut.
    def _collision_message(self):
        """Tekst o pierwszym seansie tej sali, który nachodzi na ten (z przerwą)."""
        # Filmy są krótsze niż doba, więc seans poza tym oknem nie nachodzi na ten.
        # Okno wyszukiwania: seanse od doby wcześniej do doby później.
        window = timedelta(days=1)
        # Wymagana przerwa między seansami (stała w constants.py).
        gap = timedelta(minutes=SCREENING_GAP_MINUTES)
        # Koniec tego seansu.
        own_end = self.end_time
        # Kandydaci: seanse tej samej sali w oknie czasowym, bez tego samego seansu
        # (exclude), z filmem pobranym razem z seansem (select_related), od
        # najwcześniejszego.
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
        # Sprawdzamy kolejnych kandydatów.
        for other in candidates:
            # Przedziały nachodzą, gdy każdy zaczyna się przed końcem drugiego (z
            # doliczoną przerwą).
            overlaps = (
                self.start_time < other.end_time + gap
                and other.start_time < own_end + gap
            )
            # Pierwsza znaleziona kolizja kończy sprawdzanie.
            if overlaps:
                # Godzina kolidującego seansu w czasie lokalnym, do komunikatu.
                start = timezone.localtime(other.start_time)
                # Komunikat z tytułem filmu i godziną kolidującego seansu.
                return (
                    f"Seans koliduje z filmem „{other.film}” "
                    f"({start:%d.%m.%Y %H:%M})."
                )
        # Brak kolizji.
        return None
