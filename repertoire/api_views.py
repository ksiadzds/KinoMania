import re

from django.core.paginator import InvalidPage
from django.db.models import Prefetch
from django.utils import timezone
from rest_framework.exceptions import NotFound
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from catalog.models import Gatunek
from repertoire.api_bledy import BladZapytania
from repertoire.api_filtry import KOMUNIKAT_STRONY_POZA_ZAKRESEM, odczytaj_filtry
from repertoire.api_negocjacja import NegocjacjaJson
from repertoire.api_schema import schemat_listy, schemat_szczegolow
from repertoire.repertuar import seans_publiczny, seanse_repertuaru
from repertoire.serializers import SeansListySerializer, SeansSzczegolySerializer

# [TODO][API] Wwystarczyłobu PageNumberPagination z page_size i domyślne
# zachowanie DRF (np 404). A mi nadpisało paginate_queryset bo mi w api-plan zle model odczytal


# Górna granica BigAutoField, czyli klucza głównego Seans. Większa wartość nie jest rekordem.
MAKSYMALNE_ID_SEANSU = 9_223_372_036_854_775_807
WZOR_ID_SEANSU = re.compile(r"[1-9][0-9]*")


class PaginacjaSeansow(PageNumberPagination):
    page_size = 20
    page_size_query_param = None

    def paginate_queryset(self, queryset, request, view=None):
        self.request = request
        paginator = self.django_paginator_class(queryset, self.page_size)
        page_number = self.get_page_number(request, paginator)
        try:
            self.page = paginator.page(page_number)
        except InvalidPage:
            # Domyślny paginator DRF zgłasza tutaj 404. Kontrakt wymaga 400.
            raise BladZapytania({"page": [KOMUNIKAT_STRONY_POZA_ZAKRESEM]})
        return list(self.page)


class WidokApiSeansow(APIView):
    http_method_names = ["get"]
    content_negotiation_class = NegocjacjaJson


class ListaSeansow(WidokApiSeansow):
    @schemat_listy
    def get(self, request):
        teraz = timezone.now()
        filtry, bledy = odczytaj_filtry(request.query_params)
        if bledy:
            raise BladZapytania(bledy)
        seanse = seanse_repertuaru(
            data=filtry.data,
            fraza=filtry.fraza,
            gatunek_id=filtry.gatunek_id,
            tylko_dostepne=filtry.tylko_dostepne,
            min_minut=filtry.min_minut,
            max_minut=filtry.max_minut,
            teraz=teraz,
        )
        if filtry.pusty_wynik:
            seanse = seanse.none()
        seanse = seanse.select_related("film").prefetch_related(
            Prefetch("film__gatunki", queryset=Gatunek.objects.order_by("nazwa"))
        )
        paginator = PaginacjaSeansow()
        strona = paginator.paginate_queryset(seanse, request, view=self)
        serializer = SeansListySerializer(
            strona,
            many=True,
            context={"request": request, "teraz": teraz},
        )
        return paginator.get_paginated_response(serializer.data)


class SzczegolySeansu(WidokApiSeansow):
    @schemat_szczegolow
    def get(self, request, seans_id):
        teraz = timezone.now()
        identyfikator = _identyfikator_seansu(seans_id)
        seans = seans_publiczny(identyfikator)
        if seans is None:
            raise NotFound()
        serializer = SeansSzczegolySerializer(
            seans,
            context={"request": request, "teraz": teraz},
        )
        return Response(serializer.data)


def _identyfikator_seansu(tekst):
    if not isinstance(tekst, str) or WZOR_ID_SEANSU.fullmatch(tekst) is None:
        raise NotFound()
    try:
        identyfikator = int(tekst)
    except ValueError:
        raise NotFound() from None
    if identyfikator > MAKSYMALNE_ID_SEANSU:
        raise NotFound()
    return identyfikator
