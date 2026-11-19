from django.templatetags.static import static
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

# [TODO] - Sie zapędził model i zamiast najprościej zrobić przez:
# request.query_params.ge albo przez forms.Form a tu mi logike zdublowało z repertoire/forms.py.


SCIEZKA_GRAFIKI_ZASTEPCZEJ = "catalog/grafika-zastepcza.png"

OPIS_SALI = "Numer sali. Liczba całkowita 1, 2 lub 3."
OPIS_CENY = "Cena w groszach. Liczba całkowita; 0 oznacza pokaz bezpłatny."
OPIS_PLAKATU = "Bezwzględny adres plakatu. Gdy pliku nie ma, wskazuje wspólną statyczną grafikę zastępczą."
OPIS_POCZATKU = "Początek seansu z przesunięciem strefy Europe/Warsaw."
OPIS_KONCA = "Koniec seansu z przesunięciem strefy Europe/Warsaw."
OPIS_WOLNYCH = "Liczba wolnych miejsc. Liczone są tylko rezerwacje potwierdzone."
OPIS_REZERWOWALNOSCI = "Fałsz, gdy seans już się rozpoczął albo nie ma wolnych miejsc."
OPIS_ZWIASTUNU = "Adres zwiastuna. Pusty zapis w bazie daje null."


class GatunekSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField(source="nazwa")


class OsobaSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField(source="imie_nazwisko")


class FilmListySerializer(serializers.Serializer):
    id = serializers.IntegerField()
    title = serializers.CharField(source="tytul")
    poster_url = serializers.SerializerMethodField(help_text=OPIS_PLAKATU)
    genres = GatunekSerializer(source="gatunki", many=True)

    @extend_schema_field(OpenApiTypes.URI)
    def get_poster_url(self, film):
        if film.plakat:
            sciezka = film.plakat.url
        else:
            sciezka = static(SCIEZKA_GRAFIKI_ZASTEPCZEJ)
        return self.context["request"].build_absolute_uri(sciezka)


class FilmSzczegolySerializer(FilmListySerializer):
    description = serializers.CharField(source="opis")
    release_date = serializers.DateField(source="data_premiery")
    actors = OsobaSerializer(source="aktorzy", many=True)
    directors = OsobaSerializer(source="rezyserzy", many=True)
    trailer_url = serializers.SerializerMethodField(help_text=OPIS_ZWIASTUNU)

    @extend_schema_field(
        {"type": "string", "format": "uri", "nullable": True},
    )
    def get_trailer_url(self, film):
        if film.zwiastun_url:
            return film.zwiastun_url
        return None


class SeansListySerializer(serializers.Serializer):
    """Seans na liście API. Serializer tylko prezentuje dane, nie filtruje.

    Filtry z zapytania (?date=, ?search=, ?genre=, ?available_only=,
    ?min_duration_minutes=, ?max_duration_minutes=, ?page=) są sprawdzane w
    api_filtry.odczytaj_filtry i stosowane w repertuar.seanse_repertuaru.
    Pola odpowiedzi, których te filtry dotyczą:
      - date                  -> starts_at (seanse z danego dnia; bez daty tylko przyszłe)
      - search                -> movie.title (fragment tytułu filmu)
      - genre                 -> movie.genres (jedno ID gatunku)
      - min/max_duration_minutes -> duration_minutes (czas trwania filmu)
      - available_only        -> available_seats i bookable (tylko przyszłe seanse
                                 z wolnym miejscem; bookable liczy to samo na wyjściu)
      - page                  -> brak pola; stronicowanie robi PaginacjaSeansow
    """

    id = serializers.IntegerField()
    room_number = serializers.IntegerField(source="numer_sali", help_text=OPIS_SALI)
    movie = FilmListySerializer(source="film")
    starts_at = serializers.DateTimeField(
        source="czas_rozpoczecia", help_text=OPIS_POCZATKU
    )
    ends_at = serializers.DateTimeField(source="czas_zakonczenia", help_text=OPIS_KONCA)
    duration_minutes = serializers.IntegerField(source="film.czas_trwania_minut")
    price_in_grosze = serializers.IntegerField(
        source="cena_grosze", help_text=OPIS_CENY
    )
    currency = serializers.SerializerMethodField()
    capacity = serializers.IntegerField(source="ilosc_miejsc")
    available_seats = serializers.SerializerMethodField(help_text=OPIS_WOLNYCH)
    bookable = serializers.SerializerMethodField(help_text=OPIS_REZERWOWALNOSCI)

    @extend_schema_field(OpenApiTypes.STR)
    def get_currency(self, seans):
        return "PLN"

    @extend_schema_field(OpenApiTypes.INT)
    def get_available_seats(self, seans):
        return max(0, seans.ilosc_miejsc - seans.zajete_miejsca)

    @extend_schema_field(OpenApiTypes.BOOL)
    def get_bookable(self, seans):
        wolne = self.get_available_seats(seans)
        return seans.czas_rozpoczecia > self.context["teraz"] and wolne > 0


class SeansSzczegolySerializer(SeansListySerializer):
    movie = FilmSzczegolySerializer(source="film")
