from django.urls import path

from . import views

# Dołączane w config/urls.py pod prefiksem "" (strona główna to lista filmów).
urlpatterns = [
    path("", views.home, name="home"),
    path("filmy/<int:film_id>/", views.film_detail, name="film_detail"),
]
