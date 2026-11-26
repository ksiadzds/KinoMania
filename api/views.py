from django.utils import timezone
from django.utils.dateparse import parse_date
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import serializers, viewsets
from rest_framework.generics import ListCreateAPIView
from rest_framework.permissions import IsAuthenticated

from catalog.models import Film
from repertoire.models import Screening
from reservations.constants import ERROR_MESSAGES
from reservations.models import Reservation
from reservations.services import create_reservation

from .serializers import (
    FilmSerializer,
    ReservationSerializer,
    ScreeningSerializer,
)


class FilmViewSet(viewsets.ReadOnlyModelViewSet):
    """Lista filmów w repertuarze i szczegóły filmu (bez zarchiwizowanych)."""

    queryset = (
        Film.objects.filter(is_archived=False)
        .prefetch_related("actors", "directors", "genres")
        .order_by("title")
    )
    serializer_class = FilmSerializer


class ScreeningViewSet(viewsets.ReadOnlyModelViewSet):
    """Seanse na wybrany dzień (?date=RRRR-MM-DD, domyślnie dziś)."""

    serializer_class = ScreeningSerializer

    # Opis parametru ?date dla Swaggera (biblioteka nie widzi query_params w kodzie).
    @extend_schema(
        summary="Lista seansów na dzień",
        description="Zwraca seanse na wybrany dzień, posortowane po godzinie startu.",
        parameters=[
            OpenApiParameter(
                name="date",
                description="Dzień w formacie RRRR-MM-DD; błędna lub pusta data oznacza dziś",
                required=False,
                type=OpenApiTypes.STR,
            ),
        ],
        tags=["Seanse"],
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    def get_queryset(self):
        # [UPROSZCZENIE] Lekcje pokazują get_queryset z query_params i tak jest
        # tutaj. Ten sam filtr po dacie obowiązuje też szczegóły seansu, więc
        # /api/screenings/<id>/ dla seansu z innego dnia niż dziś zwraca 404,
        # chyba że dodamy ?date=. Filtr tylko dla listy wymagałby sprawdzania
        # self.action, czego w materiałach nie ma.
        # Tak samo jak w widoku HTML: błędna lub pusta data oznacza dziś.
        date_value = self.request.query_params.get("date", "")

        selected_date = None
        if date_value:
            try:
                selected_date = parse_date(date_value)
            except ValueError:
                selected_date = None

        if selected_date is None:
            selected_date = timezone.localdate()

        return (
            Screening.objects.filter(
                start_time__date=selected_date,
                film__is_archived=False,
            )
            .select_related("film", "hall")
            .order_by("start_time")
        )


class ReservationListCreateView(ListCreateAPIView):
    """Moje rezerwacje (GET) i rezerwacja miejsc na seans (POST).

    Wymaga tokenu JWT (nagłówek Authorization: Bearer <access>).
    """

    serializer_class = ReservationSerializer
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Moje rezerwacje",
        description="Zwraca rezerwacje zalogowanego użytkownika, od najnowszej.",
        responses={
            200: OpenApiResponse(
                description="Lista rezerwacji użytkownika",
                response=ReservationSerializer,
            ),
            401: OpenApiResponse(description="Brak lub nieprawidłowy token JWT"),
        },
        tags=["Rezerwacje"],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(
        summary="Zarezerwuj miejsca na seans",
        description="Tworzy rezerwację: podaj screening_id i seats_count.",
        responses={
            201: OpenApiResponse(
                description="Rezerwacja została utworzona",
                response=ReservationSerializer,
            ),
            400: OpenApiResponse(
                description="Błędne dane lub rezerwacja niemożliwa (np. brak wolnych miejsc)"
            ),
            401: OpenApiResponse(description="Brak lub nieprawidłowy token JWT"),
        },
        tags=["Rezerwacje"],
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)

    def get_queryset(self):
        # Użytkownik widzi tylko swoje rezerwacje.
        return (
            Reservation.objects.filter(user=self.request.user)
            .select_related("screening__film", "screening__hall")
            .order_by("-created_at")
        )

    def perform_create(self, serializer):
        # Rezerwację tworzy wspólna funkcja z reservations/services.py
        # (transakcja, blokada seansu, sprawdzenie miejsc), a nie serializer.save().
        reservation, error_code = create_reservation(
            serializer.validated_data["screening"].id,
            self.request.user,
            serializer.validated_data["seats_count"],
        )

        if reservation is None:
            raise serializers.ValidationError(ERROR_MESSAGES[error_code])

        # Odpowiedź (201) pokazuje utworzoną rezerwację.
        serializer.instance = reservation
