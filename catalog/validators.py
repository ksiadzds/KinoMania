from io import BytesIO

from django.core.exceptions import ValidationError
from PIL import Image

# PRD określa limit w MB (1 MB = 1 000 000 B). Plik równy limitowi jest dozwolony.
MAX_IMAGE_SIZE_BYTES = 5_000_000

_DOZWOLONE_FORMATY = frozenset({"JPEG", "PNG"})


def validate_catalog_image(value):
    if not value:
        return
    # Sama nazwa zapisanej ścieżki nie jest nowym ani zastępowanym plikiem.
    # FieldFile.__init__ ustawia _file na None, więc sam hasattr nie wystarcza.
    if getattr(value, "_committed", None) is True and not getattr(value, "_file", None):
        return
    if value.size > MAX_IMAGE_SIZE_BYTES:
        raise ValidationError(
            "Plik jest za duży. Maksymalny rozmiar to 5 MB.",
            code="max_size",
        )

    dane = _odczytaj_i_przewin(value)
    try:
        obraz = Image.open(BytesIO(dane))
        # Sam nagłówek nie wystarcza: load() odrzuca ucięty obraz.
        obraz.load()
    except OSError as exc:
        raise ValidationError(
            "Prześlij poprawny plik JPEG lub PNG.",
            code="invalid_catalog_image",
        ) from exc
    if obraz.format not in _DOZWOLONE_FORMATY:
        raise ValidationError(
            "Dozwolone są tylko pliki JPEG i PNG.",
            code="invalid_format",
        )


def _odczytaj_i_przewin(value):
    # Odczyt przesuwa wskaźnik, a zapis modelu czyta ten sam obiekt od początku.
    if hasattr(value, "seek"):
        value.seek(0)
    dane = value.read()
    if hasattr(value, "seek"):
        value.seek(0)
    return dane
