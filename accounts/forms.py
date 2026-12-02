from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User


# [TODO] Omówić: UserRegisterForm, rejestracja na gotowym UserCreationForm (login, hasło
# i jego powtórzenie, sprawdzanie siły hasła).
class UserRegisterForm(UserCreationForm):
    """Formularz rejestracji: login, e-mail i dwukrotnie hasło."""

    # User.email ma blank=True, więc pole z modelu byłoby opcjonalne.
    # Dodatkowe pole e-mail, wymagane (required=True).
    email = forms.EmailField(label="Adres e-mail", required=True)

    # Meta mówi, jaki model zapisuje formularz i które pola pokazuje.
    class Meta(UserCreationForm.Meta):
        # Zapis tworzy rekord w tabeli użytkowników Django.
        model = User
        # Kolejność pól: login, e-mail, hasło, powtórzenie hasła.
        fields = ["username", "email", "password1", "password2"]
