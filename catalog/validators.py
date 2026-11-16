import zlib
from io import BytesIO

from django.core.exceptions import ValidationError
from PIL import Image

# PRD określa limit w MB (1 MB = 1 000 000 B). Plik równy limitowi jest dozwolony.
MAX_IMAGE_SIZE_BYTES = 5_000_000

_DOZWOLONE_FORMATY = frozenset({"JPEG", "PNG"})

# SyntaxError to błąd integralności PNG, m.in. zła suma CRC bloku.
# DecompressionBombError nie dziedziczy po OSError.
_WYJATKI_OBRAZU = (
    OSError,
    SyntaxError,
    EOFError,
    zlib.error,
    Image.DecompressionBombError,
)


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
    except _WYJATKI_OBRAZU as exc:
        raise _blad_obrazu() from exc
    if obraz.format not in _DOZWOLONE_FORMATY:
        raise ValidationError(
            "Dozwolone są tylko pliki JPEG i PNG.",
            code="invalid_format",
        )

    try:
        # verify() zużywa obiekt obrazu. Potem trzeba otworzyć te same bajty
        # od nowa i dopiero wtedy je zdekodować.
        obraz.verify()
        Image.open(BytesIO(dane)).load()
    except _WYJATKI_OBRAZU as exc:
        raise _blad_obrazu() from exc


def _blad_obrazu():
    return ValidationError(
        "Prześlij poprawny plik JPEG lub PNG.",
        code="invalid_catalog_image",
    )


def _odczytaj_i_przewin(value):
    # Odczyt przesuwa wskaźnik, a zapis modelu czyta ten sam obiekt od początku.
    if hasattr(value, "seek"):
        value.seek(0)
    dane = value.read()
    if hasattr(value, "seek"):
        value.seek(0)
    return dane
