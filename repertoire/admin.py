from decimal import Decimal

from django import forms
from django.contrib import admin
from django.core.exceptions import ValidationError

from catalog.models import Film
from repertoire.harmonogram import sprawdz_seans, zablokuj_harmonogram
from repertoire.kwoty import (
    NAJWIEKSZA_CENA_GROSZE,
    formatuj_kwote,
    grosze_na_zlote,
    zlote_na_grosze,
)
from repertoire.zajetosc import wyrazenie_zajetych_miejsc, zajete_miejsca_po_blokadzie

from .models import Seans


def _forma_miejsc(liczba):
    if liczba == 1:
        return "miejsce"
    dziesiatki = liczba % 100
    jednosci = liczba % 10
    if jednosci in (2, 3, 4) and dziesiatki not in (12, 13, 14):
        return "miejsca"
    return "miejsc"


def _etykieta_filmu(film):
    return f"{film} (archiwum)" if film.czy_archiwum else str(film)


class SeansAdminForm(forms.ModelForm):
    # Administrator wpisuje złote, baza zapisuje grosze (cena_grosze).
    cena_zl = forms.DecimalField(
        label="Cena (zł)",
        min_value=Decimal("0"),
        max_value=Decimal(NAJWIEKSZA_CENA_GROSZE) / 100,
        max_digits=10,
        decimal_places=2,
        localize=True,
        help_text="Np. 24,99. Wpisz 0,00 dla pokazu bezpłatnego (Free).",
    )

    class Meta:
        model = Seans
        fields = ("film", "czas_rozpoczecia", "numer_sali", "ilosc_miejsc")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        pole_filmu = self.fields.get("film")
        if pole_filmu is not None:
            # Filmy archiwalne na końcu listy i z dopiskiem; zapis i tak sprawdza sprawdz_seans.
            pole_filmu.queryset = pole_filmu.queryset.order_by("czy_archiwum", "tytul", "pk")
            pole_filmu.label_from_instance = _etykieta_filmu
        if self.instance.pk is not None:
            self.initial["cena_zl"] = grosze_na_zlote(self.instance.cena_grosze)

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("cena_zl") is not None:
            self.instance.cena_grosze = zlote_na_grosze(cleaned["cena_zl"])
        # Blokada harmonogramu jest pierwsza, potem wiersz seansu (K06).
        # Widok zmiany i dodawania Admina otacza POST transakcją, więc blokady
        # trwają do zapisu albo odrzucenia. Brak transakcji = błąd programisty.
        zablokuj_harmonogram()
        self._sprawdz_harmonogram(cleaned)
        if self.instance.pk is None or "ilosc_miejsc" not in cleaned:
            return cleaned
        # Seans mógł zniknąć po pobraniu obiektu, a przed tą blokadą.
        try:
            zajete = zajete_miejsca_po_blokadzie(self.instance.pk)
        except Seans.DoesNotExist:
            self.add_error(None, "Ten seans został już usunięty.")
            return cleaned
        pojemnosc = cleaned["ilosc_miejsc"]
        if pojemnosc < zajete:
            self.add_error(
                "ilosc_miejsc",
                (
                    f"Nie można ustawić pojemności na {pojemnosc}. "
                    f"Na ten seans zarezerwowano już {zajete} {_forma_miejsc(zajete)}."
                ),
            )
        return cleaned

    def _sprawdz_harmonogram(self, cleaned):
        pola = ("film", "czas_rozpoczecia", "numer_sali")
        if any(cleaned.get(p) is None for p in pola):
            return
        if self.instance.pk is not None and not any(
            p in self.changed_data for p in pola
        ):
            return
        # Film czytamy ponownie, już pod blokadą: wcześniejszy odczyt mógł
        # dostać starą długość albo flagę archiwum.
        film = Film.objects.filter(pk=cleaned["film"].pk).first()
        if film is None:
            self.add_error("film", "Ten film został już usunięty.")
            return
        try:
            sprawdz_seans(
                film,
                cleaned["czas_rozpoczecia"],
                cleaned["numer_sali"],
                seans_pk=self.instance.pk,
            )
        except ValidationError as blad:
            self.add_error(None, blad)


@admin.register(Seans)
class SeansAdmin(admin.ModelAdmin):
    form = SeansAdminForm
    list_display = (
        "film",
        "czas_rozpoczecia",
        "numer_sali",
        "koniec",
        "ilosc_miejsc",
        "zajete_miejsca",
        "cena",
    )
    list_per_page = 10
    list_filter = ("film", "czas_rozpoczecia", "numer_sali")
    search_fields = ("film__tytul",)
    ordering = ("pk",)

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related("film")
            .annotate(zajete_miejsca=wyrazenie_zajetych_miejsc())
        )

    @admin.display(description="Koniec")
    def koniec(self, seans):
        return seans.czas_zakonczenia

    @admin.display(description="Zajęte miejsca", ordering="zajete_miejsca")
    def zajete_miejsca(self, seans):
        return seans.zajete_miejsca

    @admin.display(description="Cena", ordering="cena_grosze")
    def cena(self, seans):
        return formatuj_kwote(seans.cena_grosze)
