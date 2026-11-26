from rest_framework import serializers

from catalog.models import Film
from repertoire.models import Screening
from reservations.models import Reservation


class FilmSerializer(serializers.ModelSerializer):
    # StringRelatedField pokazuje powiązane obiekty jako tekst (z __str__),
    # a many=True jest potrzebne, bo to relacje wiele do wielu.
    actors = serializers.StringRelatedField(many=True)
    directors = serializers.StringRelatedField(many=True)
    genres = serializers.StringRelatedField(many=True)

    class Meta:
        model = Film
        fields = [
            "id",
            "title",
            "description",
            "release_date",
            "duration_minutes",
            "poster",
            "trailer_url",
            "actors",
            "directors",
            "genres",
        ]


class ScreeningSerializer(serializers.ModelSerializer):
    # Zamiast numerów id film i sala są pokazane jako tekst.
    film = serializers.StringRelatedField()
    hall = serializers.StringRelatedField()

    class Meta:
        model = Screening
        fields = [
            "id",
            "film",
            "hall",
            "start_time",
            "price",
        ]


class ReservationSerializer(serializers.ModelSerializer):
    # Seans w odpowiedzi jako tekst, a przy POST podajemy jego id
    # w polu screening_id (ten sam wzorzec co author i author_id).
    screening = serializers.StringRelatedField()
    screening_id = serializers.PrimaryKeyRelatedField(
        queryset=Screening.objects.all(),
        source="screening",
        write_only=True,
    )

    class Meta:
        model = Reservation
        # created_at DRF sam traktuje jako tylko do odczytu (auto_now_add).
        fields = [
            "id",
            "screening",
            "screening_id",
            "seats_count",
            "status",
            "created_at",
        ]
