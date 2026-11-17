from decimal import Decimal

# Największa cena mieszcząca się w kolumnie IntegerField (grosze).
NAJWIEKSZA_CENA_GROSZE = 2_147_483_647


def formatuj_kwote(grosze):
    """Zamienia grosze na tekst: 2499 -> '24,99 zł', 0 -> 'Free'."""
    if grosze == 0:
        return "Free"
    zlote, reszta = divmod(grosze, 100)
    return f"{zlote},{reszta:02d} zł"


def grosze_na_zlote(grosze):
    """Liczba groszy jako Decimal w złotych, do pola formularza."""
    return (Decimal(grosze) / 100).quantize(Decimal("0.01"))


def zlote_na_grosze(zlote):
    """Złote (Decimal z dokładnością do grosza) na całkowitą liczbę groszy."""
    # Mnożenie Decimal jest dokładne, więc nie ma błędów zmiennoprzecinkowych.
    return int(zlote * 100)
