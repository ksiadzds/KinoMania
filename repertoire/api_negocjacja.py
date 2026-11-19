from rest_framework.negotiation import BaseContentNegotiation


class NegocjacjaJson(BaseContentNegotiation):
    """Ignoruje nagłówek Accept i parametr format. Kontrakt przewiduje tylko JSON."""

    def select_parser(self, request, parsers):
        return parsers[0]

    def select_renderer(self, request, renderers, format_suffix=None):
        renderer = renderers[0]
        return (renderer, renderer.media_type)
