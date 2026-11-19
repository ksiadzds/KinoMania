from django.urls import path

from repertoire.api_views import ListaSeansow, SzczegolySeansu

app_name = "api_v1"

urlpatterns = [
    path("screenings/", ListaSeansow.as_view(), name="screenings"),
    path("screenings/<str:seans_id>/", SzczegolySeansu.as_view(), name="screening-detail"),
]
