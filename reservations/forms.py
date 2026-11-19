from django import forms

# Kolumna liczby miejsc to IntegerField. Większa wartość skończyłaby się błędem bazy.
NAJWIEKSZA_LICZBA_MIEJSC = 2_147_483_647

KOMUNIKAT_LICZBY = "Podaj liczbę całkowitą."
KOMUNIKAT_DODATNIEJ_LICZBY = "Podaj liczbę miejsc większą od zera."
KOMUNIKAT_ZAKRESU_LICZBY = "Podaj liczbę miejsc z dozwolonego zakresu."
KOMUNIKAT_WYMAGANEJ_LICZBY = "Podaj liczbę miejsc."


class FormularzRezerwacji(forms.Form):
    """Zamienia tekst na int. Dostępności i czasu seansu nie sprawdza."""

    ilosc_miejsc = forms.IntegerField(
        label="Liczba miejsc",
        min_value=1,
        max_value=NAJWIEKSZA_LICZBA_MIEJSC,
        initial=1,
        error_messages={
            "required": KOMUNIKAT_WYMAGANEJ_LICZBY,
            "invalid": KOMUNIKAT_LICZBY,
            "min_value": KOMUNIKAT_DODATNIEJ_LICZBY,
            "max_value": KOMUNIKAT_ZAKRESU_LICZBY,
        },
    )
