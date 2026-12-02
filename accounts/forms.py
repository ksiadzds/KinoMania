from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User


# [TODO] Omówić: UserRegisterForm (rejestracja)
class UserRegisterForm(UserCreationForm):
    """Formularz rejestracji: login, e-mail i dwukrotnie hasło."""

    # User.email ma blank=True, więc pole z modelu byłoby opcjonalne.
    email = forms.EmailField(label="Adres e-mail", required=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ["username", "email", "password1", "password2"]
