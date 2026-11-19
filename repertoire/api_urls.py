from django.urls import path

from repertoire.api_views import ListaSeansow

app_name = "api_v1"

urlpatterns = [
    path("screenings/", ListaSeansow.as_view(), name="screenings"),
]
