from django.urls import path

from . import views

app_name = "reservations"

urlpatterns = [
    path("seans/<int:seans_id>/", views.rezerwuj, name="rezerwuj"),
    path("<int:pk>/potwierdzenie/", views.potwierdzenie, name="potwierdzenie"),
]
