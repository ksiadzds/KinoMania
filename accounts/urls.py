from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

from accounts.views import moje_rezerwacje, register

app_name = "accounts"

urlpatterns = [
    path("rejestracja/", register, name="register"),
    path("rezerwacje/", moje_rezerwacje, name="moje_rezerwacje"),
    path(
        "logowanie/",
        LoginView.as_view(
            template_name="accounts/login.html",
            redirect_authenticated_user=False,
        ),
        name="login",
    ),
    path(
        "wylogowanie/",
        LogoutView.as_view(template_name="accounts/logged_out.html"),
        name="logout",
    ),
]
