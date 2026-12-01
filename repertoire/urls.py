from django.urls import path

from . import views

# Dołączane w config/urls.py pod prefiksem "".
urlpatterns = [
    path("repertuar/", views.screening_list, name="screening_list"),
]
