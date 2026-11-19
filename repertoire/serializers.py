from django.templatetags.static import static
from rest_framework import serializers

SCIEZKA_GRAFIKI_ZASTEPCZEJ = "catalog/grafika-zastepcza.png"


class GatunekSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField(source="nazwa")


class FilmListySerializer(serializers.Serializer):
    id = serializers.IntegerField()
    title = serializers.CharField(source="tytul")
    poster_url = serializers.SerializerMethodField()
    genres = GatunekSerializer(source="gatunki", many=True)

    def get_poster_url(self, film):
        if film.plakat:
            sciezka = film.plakat.url
        else:
            sciezka = static(SCIEZKA_GRAFIKI_ZASTEPCZEJ)
        return self.context["request"].build_absolute_uri(sciezka)


class SeansListySerializer(serializers.Serializer):
    id = serializers.IntegerField()
    room_number = serializers.IntegerField(source="numer_sali")
    movie = FilmListySerializer(source="film")
    starts_at = serializers.DateTimeField(source="czas_rozpoczecia")
    ends_at = serializers.DateTimeField(source="czas_zakonczenia")
    duration_minutes = serializers.IntegerField(source="film.czas_trwania_minut")
    price_in_grosze = serializers.IntegerField(source="cena_grosze")
    currency = serializers.SerializerMethodField()
    capacity = serializers.IntegerField(source="ilosc_miejsc")
    available_seats = serializers.SerializerMethodField()
    bookable = serializers.SerializerMethodField()

    def get_currency(self, seans):
        return "PLN"

    def get_available_seats(self, seans):
        return max(0, seans.ilosc_miejsc - seans.zajete_miejsca)

    def get_bookable(self, seans):
        wolne = self.get_available_seats(seans)
        return seans.czas_rozpoczecia > self.context["teraz"] and wolne > 0
