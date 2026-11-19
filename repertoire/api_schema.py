from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiParameter,
    OpenApiResponse,
    extend_schema,
)
from rest_framework import serializers

from repertoire.api_bledy import (
    KOMUNIKAT_METODY,
    KOMUNIKAT_NIE_ZNALEZIONO,
    KOMUNIKAT_SERWERA,
    KOMUNIKAT_ZAPYTANIA,
)
from repertoire.serializers import SeansListySerializer, SeansSzczegolySerializer

# [TODO][API] wystarczyłoby extend_schema z parameters/responses i jeden ErrorSerializer.

OPIS_404 = (
    "Seans nie istnieje, identyfikator ma niepoprawny format albo film jest w archiwum."
)
OPIS_405 = "Inne metody niż GET, także HEAD i OPTIONS, są odrzucane."


def przygotuj_sciezki(endpoints, **kwargs):
    """W schemacie parametr ścieżki nazywa się id, w Django zostaje seans_id."""
    return [
        (
            sciezka.replace("{seans_id}", "{id}"),
            regex.replace("seans_id", "id"),
            metoda,
            widok,
        )
        for sciezka, regex, metoda, widok in endpoints
    ]


class _KodInvalidQuery(serializers.ChoiceField):
    """Pole code dla błędu 400: enum z jedną wartością "invalid_query".

    Służy tylko do dokumentacji OpenAPI. Dzięki jednej dozwolonej wartości Swagger
    pokazuje dokładny kod błędu zamiast dowolnego tekstu. Pozostałe klasy _Kod*
    działają tak samo, każda dla innego statusu (not_found, method_not_allowed,
    internal_error).
    """

    def __init__(self, **kwargs):
        super().__init__(choices=["invalid_query"], **kwargs)


class _KodNotFound(serializers.ChoiceField):
    def __init__(self, **kwargs):
        super().__init__(choices=["not_found"], **kwargs)


class _KodMethodNotAllowed(serializers.ChoiceField):
    def __init__(self, **kwargs):
        super().__init__(choices=["method_not_allowed"], **kwargs)


class _KodInternalError(serializers.ChoiceField):
    def __init__(self, **kwargs):
        super().__init__(choices=["internal_error"], **kwargs)


class TrescInvalidQuerySerializer(serializers.Serializer):
    """Zawartość obiektu "error" przy błędzie 400: code, message i details.

    Pole details (nazwa parametru i lista komunikatów) występuje tylko przy tym kodzie.
    Pozostałe klasy Tresc* mają tylko code i message.
    """

    code = _KodInvalidQuery()
    message = serializers.CharField()
    details = serializers.DictField(
        child=serializers.ListField(child=serializers.CharField()),
        help_text="Słownik: nazwa parametru i lista komunikatów.",
    )


class BladInvalidQuerySerializer(serializers.Serializer):
    """Odpowiedź API przy błędzie 400: {"error": {...}}.

    Odpowiada formatowi z repertoire.api_bledy.obsluz_wyjatek. Klasy Blad* są
    osobne dla każdego statusu (400, 404, 405, 500), żeby Swagger pokazywał
    właściwy kształt odpowiedzi przy każdym kodzie.
    """

    error = TrescInvalidQuerySerializer()


class TrescNotFoundSerializer(serializers.Serializer):
    code = _KodNotFound()
    message = serializers.CharField()


class BladNotFoundSerializer(serializers.Serializer):
    error = TrescNotFoundSerializer()


class TrescMethodNotAllowedSerializer(serializers.Serializer):
    code = _KodMethodNotAllowed()
    message = serializers.CharField()


class BladMethodNotAllowedSerializer(serializers.Serializer):
    error = TrescMethodNotAllowedSerializer()


class TrescInternalErrorSerializer(serializers.Serializer):
    code = _KodInternalError()
    message = serializers.CharField()


class BladInternalErrorSerializer(serializers.Serializer):
    error = TrescInternalErrorSerializer()


class KopertaListySerializer(serializers.Serializer):
    """Odpowiedź z listą seansów ze stronicowaniem: count, next, previous, results.

    Używana tylko w schemacie OpenAPI, żeby opisać format zwracany przez
    PaginacjaSeansow.
    """

    count = serializers.IntegerField()
    next = serializers.URLField(allow_null=True)
    previous = serializers.URLField(allow_null=True)
    results = SeansListySerializer(many=True)


def _parametr(nazwa, typ, opis, **extra):
    return OpenApiParameter(
        name=nazwa,
        type=typ,
        location=OpenApiParameter.QUERY,
        required=False,
        description=opis,
        **extra,
    )


PARAMETRY_LISTY = [
    _parametr(
        "date",
        OpenApiTypes.STR,
        "Data seansu w ścisłym formacie RRRR-MM-DD. Dozwolone lata to 1900–2999. "
        "Powtórzenie parametru daje błąd 400.",
        pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$",
    ),
    _parametr(
        "search",
        OpenApiTypes.STR,
        "Fragment tytułu. Białe znaki na brzegach są wycinane. "
        "Powtórzenie parametru daje błąd 400.",
    ),
    _parametr(
        "genre",
        {"type": "integer", "minimum": 1},
        "Jedno dodatnie ID gatunku. Powtórzenie parametru daje błąd 400.",
    ),
    _parametr(
        "available_only",
        OpenApiTypes.STR,
        "Tylko seanse z wolnym miejscem, które jeszcze się nie rozpoczęły. "
        "Dozwolone wartości to true albo false. Powtórzenie parametru daje błąd 400.",
        enum=["true", "false"],
    ),
    _parametr(
        "min_duration_minutes",
        {"type": "integer", "minimum": 0},
        "Minimalny czas trwania filmu w minutach. Liczba nieujemna. "
        "Powtórzenie parametru daje błąd 400.",
    ),
    _parametr(
        "max_duration_minutes",
        {"type": "integer", "minimum": 0},
        "Maksymalny czas trwania filmu w minutach. Liczba nieujemna. "
        "Powtórzenie parametru daje błąd 400.",
    ),
    _parametr(
        "page",
        {"type": "integer", "minimum": 1},
        "Numer strony, liczba całkowita większa lub równa 1. Na stronę przypada 20 seansów. "
        "Powtórzenie parametru daje błąd 400.",
    ),
]

PARAMETR_ID = OpenApiParameter(
    name="id",
    type={"type": "integer", "minimum": 1},
    location=OpenApiParameter.PATH,
    description="Identyfikator seansu. Dodatnia liczba całkowita bez zer wiodących.",
)

_FILM_LISTY = {
    "id": 1,
    "title": "Przykładowy film",
    "poster_url": "http://testserver/static/catalog/grafika-zastepcza.png",
    "genres": [{"id": 1, "name": "Dramat"}],
}
_SEANS = {
    "id": 1,
    "room_number": 1,
    "movie": _FILM_LISTY,
    "starts_at": "2026-06-15T14:00:00+02:00",
    "ends_at": "2026-06-15T15:40:00+02:00",
    "duration_minutes": 100,
    "price_in_grosze": 0,
    "currency": "PLN",
    "capacity": 10,
    "available_seats": 8,
    "bookable": True,
}
_SEANS_SZCZEGOLY = {
    **_SEANS,
    "movie": {
        **_FILM_LISTY,
        "description": "Opis przykładowego filmu.",
        "release_date": "2024-01-15",
        "actors": [{"id": 1, "name": "Anna Aktor"}],
        "directors": [{"id": 1, "name": "Adam Reżyser"}],
        "trailer_url": None,
    },
}

PRZYKLAD_LISTY = OpenApiExample(
    "Lista seansów",
    value={"count": 1, "next": None, "previous": None, "results": [_SEANS]},
    response_only=True,
    status_codes=["200"],
)
PRZYKLAD_SZCZEGOLOW = OpenApiExample(
    "Szczegóły seansu",
    value=_SEANS_SZCZEGOLY,
    response_only=True,
    status_codes=["200"],
)
PRZYKLAD_400 = OpenApiExample(
    "Nieprawidłowe zapytanie",
    value={
        "error": {
            "code": "invalid_query",
            "message": KOMUNIKAT_ZAPYTANIA,
            "details": {"date": ["Podaj datę w formacie RRRR-MM-DD."]},
        }
    },
    response_only=True,
    status_codes=["400"],
)
PRZYKLAD_404 = OpenApiExample(
    "Nie znaleziono",
    value={"error": {"code": "not_found", "message": KOMUNIKAT_NIE_ZNALEZIONO}},
    response_only=True,
    status_codes=["404"],
)
PRZYKLAD_405 = OpenApiExample(
    "Niedozwolona metoda",
    value={"error": {"code": "method_not_allowed", "message": KOMUNIKAT_METODY}},
    response_only=True,
    status_codes=["405"],
)
PRZYKLAD_500 = OpenApiExample(
    "Błąd serwera",
    value={"error": {"code": "internal_error", "message": KOMUNIKAT_SERWERA}},
    response_only=True,
    status_codes=["500"],
)

schemat_listy = extend_schema(
    operation_id="listScreenings",
    tags=["screenings"],
    summary="Lista seansów",
    description=(
        "Publiczna lista przyszłych seansów filmów spoza archiwum. "
        "Bez daty zwraca seanse późniejsze niż bieżąca chwila."
    ),
    parameters=PARAMETRY_LISTY,
    responses={
        200: OpenApiResponse(
            response=KopertaListySerializer, examples=[PRZYKLAD_LISTY]
        ),
        400: OpenApiResponse(
            response=BladInvalidQuerySerializer,
            description="Parametry zapytania są nieprawidłowe.",
            examples=[PRZYKLAD_400],
        ),
        405: OpenApiResponse(
            response=BladMethodNotAllowedSerializer,
            description=OPIS_405,
            examples=[PRZYKLAD_405],
        ),
        500: OpenApiResponse(
            response=BladInternalErrorSerializer,
            description="Nieoczekiwany błąd serwera.",
            examples=[PRZYKLAD_500],
        ),
    },
)

schemat_szczegolow = extend_schema(
    operation_id="retrieveScreening",
    tags=["screenings"],
    summary="Szczegóły seansu",
    description=(
        "Publiczne szczegóły jednego seansu filmu spoza archiwum. "
        "Seans rozpoczęty lub przeszły też jest zwracany. Parametry zapytania są ignorowane."
    ),
    parameters=[PARAMETR_ID],
    responses={
        200: OpenApiResponse(
            response=SeansSzczegolySerializer, examples=[PRZYKLAD_SZCZEGOLOW]
        ),
        404: OpenApiResponse(
            response=BladNotFoundSerializer,
            description=OPIS_404,
            examples=[PRZYKLAD_404],
        ),
        405: OpenApiResponse(
            response=BladMethodNotAllowedSerializer,
            description=OPIS_405,
            examples=[PRZYKLAD_405],
        ),
        500: OpenApiResponse(
            response=BladInternalErrorSerializer,
            description="Nieoczekiwany błąd serwera.",
            examples=[PRZYKLAD_500],
        ),
    },
)
