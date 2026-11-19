from django import forms
from django.contrib import admin
from django.core.exceptions import ValidationError

from repertoire.harmonogram import sprawdz_film, zablokuj_harmonogram

from .models import Aktor, Film, Rezyser


class _RelacjaFilmuInline(admin.TabularInline):
    extra = 1


class ObsadaInline(_RelacjaFilmuInline):
    model = Film.aktorzy.through
    verbose_name = "aktor"
    verbose_name_plural = "obsada"


class RezyserzyInline(_RelacjaFilmuInline):
    model = Film.rezyserzy.through
    verbose_name = "reżyser"
    verbose_name_plural = "reżyserzy"


class GatunkiInline(_RelacjaFilmuInline):
    model = Film.gatunki.through
    verbose_name = "gatunek"
    verbose_name_plural = "gatunki"


class FilmAdminForm(forms.ModelForm):
    class Meta:
        model = Film
        fields = "__all__"

    def clean(self):
        cleaned = super().clean()
        if self.instance.pk is None:
            # Nowy film nie ma jeszcze pokazów.
            return cleaned
        minuty = cleaned.get("czas_trwania_minut")
        archiwum = cleaned.get("czy_archiwum")
        if minuty is None or archiwum is None:
            return cleaned
        # Ta sama blokada co przy zapisie seansu. Transakcję zapewnia widok
        # Admina. Aktualny film czytamy dopiero po jej wzięciu.
        zablokuj_harmonogram()
        aktualny = Film.objects.filter(pk=self.instance.pk).first()
        if aktualny is None:
            self.add_error(None, "Ten film został już usunięty.")
            return cleaned
        if minuty == aktualny.czas_trwania_minut and archiwum == aktualny.czy_archiwum:
            return cleaned
        try:
            sprawdz_film(aktualny, minuty, archiwum)
        except ValidationError as blad:
            if blad.code == "film_ma_pokazy":
                self.add_error("czy_archiwum", blad)
            else:
                self.add_error("czas_trwania_minut", blad)
        return cleaned


@admin.register(Film)
class FilmAdmin(admin.ModelAdmin):
    form = FilmAdminForm
    list_display = ("tytul", "data_premiery", "czas_trwania", "czy_archiwum")
    list_per_page = 10
    list_filter = ("gatunki", "data_premiery", "czy_archiwum")
    search_fields = ("tytul",)
    # Relacje są edytowane w inline. Ten sam formularz nie pokazuje drugiego edytora.
    exclude = ("aktorzy", "rezyserzy", "gatunki")
    inlines = (ObsadaInline, RezyserzyInline, GatunkiInline)

    @admin.display(description="Czas trwania")
    def czas_trwania(self, film):
        return f"{film.czas_trwania_minut} min"


@admin.register(Aktor)
class AktorAdmin(admin.ModelAdmin):
    list_display = ("imie_nazwisko",)
    list_per_page = 10
    search_fields = ("imie_nazwisko",)


@admin.register(Rezyser)
class RezyserAdmin(admin.ModelAdmin):
    list_display = ("imie_nazwisko",)
    list_per_page = 10
    search_fields = ("imie_nazwisko",)
