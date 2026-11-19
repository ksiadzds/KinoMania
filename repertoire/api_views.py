import re

from django.core.paginator import EmptyPage, PageNotAnInteger
from django.db.models import Prefetch
from django.utils import timezone
from rest_framework.exceptions import NotFound
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from catalog.models import Gatunek
from repertoire.api_bledy import BladZapytania
from repertoire.api_negocjacja import NegocjacjaJson
from repertoire.api_schema import schemat_listy, schemat_szczegolow
from repertoire.forms import RepertuarFiltrForm
from repertoire.repertuar import seans_publiczny, seanse_repertuaru
from repertoire.serializers import SeansListySerializer, SeansSzczegolySerializer

# Górna granica BigAutoField, czyli klucza głównego Seans. Większa wartość nie jest rekordem.
MAKSYMALNE_ID_SEANSU = 9_223_372_036_854_775_807
WZOR_ID_SEANSU = re.compile(r"[1-9][0-9]*")

KOMUNIKAT_STRONY = "Podaj dodatni numer strony."
KOMUNIKAT_STRONY_POZA_ZAKRESEM = "Podaj numer istniejącej strony."


class PaginacjaSeansow(PageNumberPagination):
    page_size = 20
    page_size_query_param = None

    def paginate_queryset(self, queryset, request, view=None):
        self.request = request
        paginator = self.django_paginator_class(queryset, self.page_size)
        page_number = self.get_page_number(request, paginator)
        # Domyślny paginator DRF zgłasza tutaj 404. Kontrakt wymaga 400.
        try:
            self.page = paginator.page(page_number)
        except PageNotAnInteger:
            raise BladZapytania({"page": [KOMUNIKAT_STRONY]}) from None
        except EmptyPage:
            raise BladZapytania({"page": [KOMUNIKAT_STRONY_POZA_ZAKRESEM]}) from None
        return list(self.page)


class WidokApiSeansow(APIView):
    http_method_names = ["get"]
    content_negotiation_class = NegocjacjaJson


class ListaSeansow(WidokApiSeansow):
    @schemat_listy
    def get(self, request):
        teraz = timezone.now()
        # Ten sam formularz co repertuar HTML.
        formularz = RepertuarFiltrForm(request.query_params)
        if not formularz.is_valid():
            raise BladZapytania(
                {pole: list(bledy) for pole, bledy in formularz.errors.items()}
            )
        dane = formularz.cleaned_data
        seanse = seanse_repertuaru(
            data=dane["date"],
            fraza=dane["search"],
            gatunek_id=dane["genre"],
            tylko_dostepne=dane["available_only"],
            min_minut=dane["min_duration_minutes"],
            max_minut=dane["max_duration_minutes"],
            teraz=teraz,
        )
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
