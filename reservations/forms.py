from django import forms


# [TODO] Omówić: ReservationForm
class ReservationForm(forms.Form):
    """Formularz rezerwacji: użytkownik podaje tylko liczbę miejsc.

    Seans bierzemy z adresu URL, a użytkownika z request.user, więc nie ma
    ich w formularzu. Dostępność miejsc sprawdza widok, bo wymaga zapytania
    do bazy w tej samej transakcji, w której powstaje rezerwacja.
    """

    seats_count = forms.IntegerField(label="Liczba miejsc", min_value=1)
