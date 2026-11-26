from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from catalog.models import Actor, Director, Film, Genre
from repertoire.models import Screening
from reservations.models import Reservation

User = get_user_model()

# Konta testowe tworzone przez seed_db. Tylko one są usuwane spośród użytkowników.
TEST_USERNAMES = ["user_test", "admin_test"]


def clear_seed_data():
    """Usuwa dane kina i konta testowe. Wspólna funkcja dla clear_seed_db i seed_db.

    Kolejność ma znaczenie: Screening.film ma on_delete=PROTECT, więc najpierw
    rezerwacje i seanse, dopiero potem filmy. Sale (Hall) zostają, bo są słownikiem
    wypełnianym migracją. Innych użytkowników ani grup nie ruszamy.
    """
    deleted = {
        "rezerwacje": Reservation.objects.count(),
        "seanse": Screening.objects.count(),
        "filmy": Film.objects.count(),
        "aktorzy": Actor.objects.count(),
        "reżyserzy": Director.objects.count(),
        "gatunki": Genre.objects.count(),
        "konta testowe": User.objects.filter(username__in=TEST_USERNAMES).count(),
    }

    Reservation.objects.all().delete()
    Screening.objects.all().delete()
    Film.objects.all().delete()
    Actor.objects.all().delete()
    Director.objects.all().delete()
    Genre.objects.all().delete()
    User.objects.filter(username__in=TEST_USERNAMES).delete()

    return deleted


class Command(BaseCommand):
    help = "Removes cinema data and test accounts created by seed_db"

    def handle(self, *args, **kwargs):
        deleted = clear_seed_data()

        for name, count in deleted.items():
            self.stdout.write(self.style.ERROR(f"{count} {name} deleted."))
