from django.db.models import IntegerField, Q, Sum, Value
from django.db.models.functions import Coalesce

from reservations.models import Rezerwacja


def wyrazenie_zajetych_miejsc():
    # Pusty wynik Sum to NULL. Coalesce zamienia go na 0.
    return Coalesce(
        Sum(
            "rezerwacje__ilosc_miejsc",
            filter=Q(rezerwacje__status=Rezerwacja.Status.POTWIERDZONA),
        ),
        Value(0),
        output_field=IntegerField(),
    )


def policz_zajete_miejsca(seans_id):
    from repertoire.models import Seans

    return (
        Seans.objects.filter(pk=seans_id)
        .annotate(zajete_miejsca=wyrazenie_zajetych_miejsc())
        .values_list("zajete_miejsca", flat=True)
        .get()
    )


def zajete_miejsca_po_blokadzie(seans_id):
    from repertoire.models import Seans

    # Zajętość czytamy dopiero po select_for_update(). Wcześniejszy odczyt
    # mógłby pominąć rezerwację zatwierdzoną, zanim dostaliśmy wiersz seansu.
    # Blokada zostaje do końca transakcji widoku Admina, który woła tę funkcję.
    Seans.objects.select_for_update().get(pk=seans_id)
    return policz_zajete_miejsca(seans_id)
