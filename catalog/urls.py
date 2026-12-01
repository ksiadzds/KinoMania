from django.urls import path

from . import views

# Dołączane w config/urls.py pod prefiksem "".
urlpatterns = [
    path("", views.home, name="home"),
    path("filmy/", views.film_list, name="film_list"),
    path("filmy/<int:film_id>/", views.film_detail, name="film_detail"),
    path("gwiazdy/", views.actors, name="actors"),
]
