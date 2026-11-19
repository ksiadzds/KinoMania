from django.core.paginator import InvalidPage
from django.db.models import Prefetch
from django.utils import timezone
from rest_framework.negotiation import BaseContentNegotiation

# Klasa musi powstać przed importem APIView. Wczytanie widoku DRF od razu
# importuje DEFAULT_CONTENT_NEGOTIATION_CLASS, a to wskazuje ten moduł.
class NegocjacjaJson(BaseContentNegotiation):
    """Ignoruje nagłówek Accept i parametr format. Kontrakt przewiduje tylko JSON."""

    def select_parser(self, request, parsers):
        return parsers[0]

    def select_renderer(self, request, renderers, format_suffix=None):
        renderer = renderers[0]
        return (renderer, renderer.media_type)


from rest_framework.pagination import PageNumberPagination
from rest_framework.views import APIView

from catalog.models import Gatunek
from repertoire.api_bledy import BladZapytania
from repertoire.api_filtry import KOMUNIKAT_STRONY_POZA_ZAKRESEM, odczytaj_filtry
from repertoire.repertuar import seanse_repertuaru
from repertoire.serializers import SeansListySerializer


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


class ListaSeansow(APIView):
    http_method_names = ["get"]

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
