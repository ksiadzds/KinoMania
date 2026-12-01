from django.urls import path

from . import views

# Dołączane w config/urls.py pod prefiksem konto/.
urlpatterns = [
    path("rejestracja/", views.register, name="register"),
    path("rezerwacje/", views.my_reservations, name="my_reservations"),
]
