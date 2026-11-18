from django.urls import path

from . import views

app_name = "catalog"
urlpatterns = [
    path("", views.strona_glowna, name="strona_glowna"),
    path("filmy/<int:pk>/", views.film, name="film"),
]
