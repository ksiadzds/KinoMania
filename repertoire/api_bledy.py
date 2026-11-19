import logging

from django.core.exceptions import TooManyFieldsSent
from django.http import Http404
from rest_framework.exceptions import APIException, MethodNotAllowed, NotAcceptable, NotFound
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)

KOMUNIKAT_ZAPYTANIA = "Parametry zapytania są nieprawidłowe."
KOMUNIKAT_NIE_ZNALEZIONO = "Nie znaleziono zasobu."
KOMUNIKAT_METODY = "Ta metoda HTTP jest niedozwolona."
KOMUNIKAT_SERWERA = "Wystąpił błąd serwera."


class BladZapytania(APIException):
    status_code = 400
    default_code = "invalid_query"
    default_detail = KOMUNIKAT_ZAPYTANIA

    def __init__(self, szczegoly):
        self.szczegoly = szczegoly
        super().__init__(detail=self.default_detail)


def obsluz_wyjatek(exc, context):
    if isinstance(exc, BladZapytania):
        return Response(
            _tresc("invalid_query", KOMUNIKAT_ZAPYTANIA, exc.szczegoly),
            status=400,
        )
    if isinstance(exc, (Http404, NotFound)):
        return Response(
            _tresc("not_found", KOMUNIKAT_NIE_ZNALEZIONO),
            status=404,
        )
    if isinstance(exc, MethodNotAllowed):
        widok = context.get("view") if context else None
        if widok is not None and hasattr(widok, "allowed_methods"):
            dozwolone = ", ".join(widok.allowed_methods)
        else:
            dozwolone = "GET"
        return Response(
            _tresc("method_not_allowed", KOMUNIKAT_METODY),
            status=405,
            headers={"Allow": dozwolone},
        )
    if isinstance(exc, TooManyFieldsSent):
        return Response(
            _tresc("invalid_query", KOMUNIKAT_ZAPYTANIA, {}),
            status=400,
        )
    if isinstance(exc, NotAcceptable):
        return exception_handler(exc, context)
    logger.exception("Nieobsłużony wyjątek API")
    return Response(
        _tresc("internal_error", KOMUNIKAT_SERWERA),
        status=500,
    )


def _tresc(kod, komunikat, szczegoly=None):
    blad = {"code": kod, "message": komunikat}
    if szczegoly is not None:
        blad["details"] = szczegoly
    return {"error": blad}
