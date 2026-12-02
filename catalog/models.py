from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models

from .validators import validate_catalog_image


class Actor(models.Model):
    """Aktor z opcjonalnym zdjęciem. Powiązany z filmami przez Film.actors (wiele do wielu)."""

    full_name = models.CharField("imię i nazwisko", max_length=200)
    photo = models.ImageField(
        "zdjęcie",
        upload_to="actors/",
        blank=True,
        max_length=255,
        validators=[validate_catalog_image],
    )

    class Meta:
        verbose_name = "aktor"
        verbose_name_plural = "aktorzy"

    def __str__(self):
        return self.full_name


class Director(models.Model):
    """Reżyser z opcjonalnym zdjęciem. Powiązany z filmami przez Film.directors (wiele do wielu)."""

    full_name = models.CharField("imię i nazwisko", max_length=200)
    photo = models.ImageField(
        "zdjęcie",
        upload_to="directors/",
        blank=True,
        max_length=255,
        validators=[validate_catalog_image],
    )

    class Meta:
        verbose_name = "reżyser"
        verbose_name_plural = "reżyserzy"

    def __str__(self):
        return self.full_name


class Genre(models.Model):
    """ "Gatunek filmowy z unikalną nazwą (słownik wypełniany migracją). Film.genres (wiele do wielu)."""

    name = models.CharField("nazwa", max_length=100, unique=True)

    class Meta:
        verbose_name = "gatunek"
        verbose_name_plural = "gatunki"

    def __str__(self):
        return self.name

    def clean(self):
        """Odrzuca nazwę, która różni się od istniejącej tylko wielkością liter.

        Ograniczenie unique w bazie porównuje wielkość liter, więc „Akcja”
        i „akcja” przeszłyby zapis bez tego sprawdzenia.
        """
        super().clean()
        if not self.name:
            return
        same_name = Genre.objects.filter(name__iexact=self.name)
        if self.pk is not None:
            same_name = same_name.exclude(pk=self.pk)
        if same_name.exists():
            raise ValidationError(
                {
                    "name": (
                        "Gatunek o tej nazwie już istnieje "
                        "(wielkość liter nie ma znaczenia)."
                    )
                }
            )


class Film(models.Model):
    """Film w katalogu. Powiązany wiele do wielu z aktorami, reżyserami i gatunkami.

    is_archived ukrywa film w repertuarze i API, ale zostawia go w bazie.
    Film z seansami nie da się usunąć (Screening.film ma PROTECT).
    """

    title = models.CharField("tytuł", max_length=200)
    # Zatwierdzone: pusty opis jest niedozwolony.
    description = models.TextField("opis", blank=False)
    release_date = models.DateField("data premiery")
    # Dodatniość sprawdza full_clean(); baza nie dostaje ograniczenia CHECK.
    duration_minutes = models.IntegerField(
        "czas trwania (minuty)",
        validators=[MinValueValidator(1)],
    )
    poster = models.ImageField(
        "plakat",
        upload_to="posters/",
        blank=True,
        max_length=255,
        validators=[validate_catalog_image],
    )
    trailer_url = models.URLField("adres zwiastuna", blank=True)
    actors = models.ManyToManyField(
        Actor,
        blank=True,
        related_name="films",
        verbose_name="aktorzy",
    )
    directors = models.ManyToManyField(
        Director,
        blank=True,
        related_name="films",
        verbose_name="reżyserzy",
    )
    genres = models.ManyToManyField(
        Genre,
        blank=True,
        related_name="films",
        verbose_name="gatunki",
    )
    # Domyślnie film zostaje w repertuarze. Widoczność rekordu w ORM nie zależy od tej flagi.
    is_archived = models.BooleanField("archiwum", default=False)

    class Meta:
        verbose_name = "film"
        verbose_name_plural = "filmy"

    def __str__(self):
        return self.title
