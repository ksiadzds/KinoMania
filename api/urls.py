from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView

from .views import FilmViewSet, ReservationListCreateView, ScreeningViewSet

router = DefaultRouter()
router.register("films", FilmViewSet, basename="film")
router.register("screenings", ScreeningViewSet, basename="screening")

# Dołączane w config/urls.py pod prefiksem api/.
urlpatterns = [
    # Logowanie JWT: POST z username i password zwraca access i refresh.
    path("token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path(
        "reservations/",
        ReservationListCreateView.as_view(),
        name="api_reservations",
    ),
    path("", include(router.urls)),
]
