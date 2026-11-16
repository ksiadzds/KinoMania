from django import forms
from django.contrib import admin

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


class SeansAdminForm(forms.ModelForm):
    class Meta:
        model = Seans
        fields = "__all__"

    def clean(self):
        cleaned = super().clean()
        if self.instance.pk is None or "ilosc_miejsc" not in cleaned:
            return cleaned
        # Widok zmiany Admina otacza POST transakcją. Ta funkcja blokuje
        # wiersz wewnątrz niej, więc blokada trwa do zapisu albo odrzucenia.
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


@admin.register(Seans)
class SeansAdmin(admin.ModelAdmin):
    form = SeansAdminForm
    list_display = (
        "film",
        "czas_rozpoczecia",
        "koniec",
        "ilosc_miejsc",
        "zajete_miejsca",
        "cena",
    )
    list_filter = ("film", "czas_rozpoczecia")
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
        return f"{seans.cena_grosze} gr"
