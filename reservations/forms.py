from django import forms


# [TODO] Omówić: ReservationForm, formularz bez modelu (forms.Form) z jednym polem.
class ReservationForm(forms.Form):
    """Formularz rezerwacji: użytkownik podaje tylko liczbę miejsc.

    Seans bierzemy z adresu URL, a użytkownika z request.user, więc nie ma
    ich w formularzu. Dostępność miejsc sprawdza widok, bo wymaga zapytania
    do bazy w tej samej transakcji, w której powstaje rezerwacja.
    """

    # Liczba całkowita; min_value=1 odrzuca zero i liczby ujemne, a label to podpis pola
    # na stronie.
    seats_count = forms.IntegerField(label="Liczba miejsc", min_value=1)
