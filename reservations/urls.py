from django.urls import path

from . import views

# Dołączane w config/urls.py pod prefiksem "".
urlpatterns = [
    path(
        "seanse/<int:screening_id>/rezerwacja/",
        views.reserve,
        name="reserve",
    ),
]
