from django.urls import path

from . import views

app_name = "repertoire"

urlpatterns = [
    path("", views.repertuar, name="repertuar"),
]
