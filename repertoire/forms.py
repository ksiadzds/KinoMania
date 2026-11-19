from datetime import date

from django import forms
from django.core.exceptions import ValidationError

# Górne granice kolumn. Większa liczba w filtrze skończyłaby się błędem bazy.
NAJWIEKSZY_CZAS_MINUT = 2_147_483_647
NAJWIEKSZE_ID_GATUNKU = 9_223_372_036_854_775_807

KOMUNIKAT_CZASU = "Podaj nieujemną liczbę całkowitą."
KOMUNIKAT_ZAKRESU_CZASU = "Podaj liczbę całkowitą z dozwolonego zakresu."
KOMUNIKAT_MIN_MAX = "Minimalny czas nie może być większy od maksymalnego."
KOMUNIKAT_GATUNKU = "Podaj dodatnie ID gatunku."
KOMUNIKAT_JEDNEGO_GATUNKU = "Wybierz jeden gatunek."
KOMUNIKAT_DATY = "Podaj datę w formacie RRRR-MM-DD."
KOMUNIKAT_ZAKRESU_DATY = "Podaj datę z lat 1900–2999."
KOMUNIKAT_DOSTEPNOSCI = "Dozwolona wartość to true albo false."

# Następna północ po 9999-12-31 nie mieści się w date.max.
NAJWCZESNIEJSZA_DATA = date(1900, 1, 1)
NAJPOZNIEJSZA_DATA = date(2999, 12, 31)


def waliduj_zakres_daty(wartosc):
    """Odrzuca daty spoza zakresu 1900–2999 (górna granica wynika z liczenia następnej północy)."""
    if wartosc < NAJWCZESNIEJSZA_DATA or wartosc > NAJPOZNIEJSZA_DATA:
        raise ValidationError(KOMUNIKAT_ZAKRESU_DATY)


# [TODO] mozna bylo użyć forms.BooleanFiel
class FiltrDostepnosci(forms.CharField):
    """Pole „tylko z wolnymi miejscami”: puste to False, "true" to True, "false" to False, reszta błąd."""

    def clean(self, value):
        value = super().clean(value)
        if value in ("", None):
            return False
        if value == "true":
            return True
        if value == "false":
            return False
        raise ValidationError(KOMUNIKAT_DOSTEPNOSCI)


# [TODO] Prościej -> forms.Form/html
class RepertuarFiltrForm(forms.Form):
    """Filtry repertuaru z GET: data, tytuł, gatunek, dostępność i zakres czasu trwania. Wszystkie opcjonalne."""

    # Puste pole GET oznacza brak filtra. API w K15 odrzuca pustą wartość,
    # więc to parsowanie zostaje przy formularzu HTML.
    date = forms.DateField(
        required=False,
        label="Data",
        input_formats=["%Y-%m-%d"],
        widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
        validators=[waliduj_zakres_daty],
        error_messages={"invalid": KOMUNIKAT_DATY},
    )
    search = forms.CharField(
        required=False,
        label="Szukaj w tytule",
        widget=forms.TextInput(attrs={"type": "search"}),
    )
    genre = forms.IntegerField(
        required=False,
        label="Gatunek",
        min_value=1,
        max_value=NAJWIEKSZE_ID_GATUNKU,
        error_messages={
            "invalid": KOMUNIKAT_GATUNKU,
            "min_value": KOMUNIKAT_GATUNKU,
            "max_value": KOMUNIKAT_GATUNKU,
        },
    )
    available_only = FiltrDostepnosci(
        required=False,
        label="Tylko z wolnymi miejscami",
    )
    min_duration_minutes = forms.IntegerField(
        required=False,
        label="Minimalny czas trwania (min)",
        min_value=0,
        max_value=NAJWIEKSZY_CZAS_MINUT,
        widget=forms.NumberInput(attrs={"step": 1}),
        error_messages={
            "invalid": KOMUNIKAT_CZASU,
            "min_value": KOMUNIKAT_CZASU,
            "max_value": KOMUNIKAT_ZAKRESU_CZASU,
        },
    )
    max_duration_minutes = forms.IntegerField(
        required=False,
        label="Maksymalny czas trwania (min)",
        min_value=0,
        max_value=NAJWIEKSZY_CZAS_MINUT,
        widget=forms.NumberInput(attrs={"step": 1}),
        error_messages={
            "invalid": KOMUNIKAT_CZASU,
            "min_value": KOMUNIKAT_CZASU,
            "max_value": KOMUNIKAT_ZAKRESU_CZASU,
        },
    )

    def clean_genre(self):
        """Odrzuca powtórzony parametr genre (dozwolony jeden gatunek).
        np: /repertuar/?genre=1&genre=2"""
        if hasattr(self.data, "getlist") and len(self.data.getlist("genre")) > 1:
            raise ValidationError(KOMUNIKAT_JEDNEGO_GATUNKU)
        return self.cleaned_data["genre"]

    def clean(self):
        cleaned = super().clean()
        minimum = cleaned.get("min_duration_minutes")
        maximum = cleaned.get("max_duration_minutes")
        if minimum is not None and maximum is not None and minimum > maximum:
            self.add_error("min_duration_minutes", KOMUNIKAT_MIN_MAX)
            self.add_error("max_duration_minutes", KOMUNIKAT_MIN_MAX)
        return cleaned
