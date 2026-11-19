from django.core.validators import MinValueValidator
from django.db import models

from .validators import validate_catalog_image


class Aktor(models.Model):
    """Aktor z opcjonalnym zdjęciem. Powiązany z filmami przez Film.aktorzy (wiele do wielu)."""

    imie_nazwisko = models.CharField("imię i nazwisko", max_length=200)
    zdjecie = models.ImageField(
        "zdjęcie",
        upload_to="aktorzy/",
        blank=True,
        max_length=255,
        validators=[validate_catalog_image],
    )

    class Meta:
        verbose_name = "aktor"
        verbose_name_plural = "aktorzy"

    def __str__(self):
        return self.imie_nazwisko


class Rezyser(models.Model):
    """Reżyser z opcjonalnym zdjęciem. Powiązany z filmami przez Film.rezyserzy (wiele do wielu)."""

    imie_nazwisko = models.CharField("imię i nazwisko", max_length=200)
    zdjecie = models.ImageField(
        "zdjęcie",
        upload_to="rezyserzy/",
        blank=True,
        max_length=255,
        validators=[validate_catalog_image],
    )

    class Meta:
        verbose_name = "reżyser"
        verbose_name_plural = "reżyserzy"

    def __str__(self):
        return self.imie_nazwisko


class Gatunek(models.Model):
    """ "Gatunek filmowy z unikalną nazwą (słownik wypełniany migracją). Film.gatunki (wiele do wielu)."""

    nazwa = models.CharField("nazwa", max_length=100, unique=True)

    class Meta:
        verbose_name = "gatunek"
        verbose_name_plural = "gatunki"

    def __str__(self):
        return self.nazwa


class Film(models.Model):
    """Film w katalogu. Powiązany wiele do wielu z aktorami, reżyserami i gatunkami.

    czy_archiwum ukrywa film w repertuarze i API, ale zostawia go w bazie.
    Film z seansami nie da się usunąć (Seans.film ma PROTECT).
    """

    tytul = models.CharField("tytuł", max_length=200)
    # Zatwierdzone: pusty opis jest niedozwolony.
    opis = models.TextField("opis", blank=False)
    data_premiery = models.DateField("data premiery")
    # Dodatniość sprawdza full_clean(); baza nie dostaje ograniczenia CHECK.
    czas_trwania_minut = models.IntegerField(
        "czas trwania (minuty)",
        validators=[MinValueValidator(1)],
    )
    plakat = models.ImageField(
        "plakat",
        upload_to="plakaty/",
        blank=True,
        max_length=255,
        validators=[validate_catalog_image],
    )
    zwiastun_url = models.URLField("adres zwiastuna", blank=True)
    aktorzy = models.ManyToManyField(
        Aktor,
        blank=True,
        related_name="filmy",
        verbose_name="aktorzy",
    )
    rezyserzy = models.ManyToManyField(
        Rezyser,
        blank=True,
        related_name="filmy",
        verbose_name="reżyserzy",
    )
    gatunki = models.ManyToManyField(
        Gatunek,
        blank=True,
        related_name="filmy",
        verbose_name="gatunki",
    )
    # Domyślnie film zostaje w repertuarze. Widoczność rekordu w ORM nie zależy od tej flagi.
    czy_archiwum = models.BooleanField("archiwum", default=False)

    class Meta:
        verbose_name = "film"
        verbose_name_plural = "filmy"

    def __str__(self):
        return self.tytul
