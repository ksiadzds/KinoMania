from django.core.validators import MinValueValidator
from django.db import models

from .validators import validate_catalog_image


class Aktor(models.Model):
    imie_nazwisko = models.CharField(max_length=200)
    zdjecie = models.ImageField(
        upload_to="aktorzy/",
        blank=True,
        max_length=255,
        validators=[validate_catalog_image],
    )

    def __str__(self):
        return self.imie_nazwisko


class Rezyser(models.Model):
    imie_nazwisko = models.CharField(max_length=200)
    zdjecie = models.ImageField(
        upload_to="rezyserzy/",
        blank=True,
        max_length=255,
        validators=[validate_catalog_image],
    )

    def __str__(self):
        return self.imie_nazwisko


class Gatunek(models.Model):
    # Unikalność rozróżnia wielkość liter: „Dramat” i „dramat” mogą współistnieć.
    nazwa = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.nazwa


class Film(models.Model):
    tytul = models.CharField(max_length=200)
    # Zatwierdzone: pusty opis jest niedozwolony.
    opis = models.TextField(blank=False)
    data_premiery = models.DateField()
    # Dodatniość sprawdza full_clean(); baza nie dostaje ograniczenia CHECK.
    czas_trwania_minut = models.IntegerField(validators=[MinValueValidator(1)])
    plakat = models.ImageField(
        upload_to="plakaty/",
        max_length=255,
        validators=[validate_catalog_image],
    )
    zwiastun_url = models.URLField(blank=True)
    aktorzy = models.ManyToManyField(Aktor, blank=True, related_name="filmy")
    rezyserzy = models.ManyToManyField(Rezyser, blank=True, related_name="filmy")
    gatunki = models.ManyToManyField(Gatunek, blank=True, related_name="filmy")

    def __str__(self):
        return self.tytul
