import random
from datetime import datetime, time, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand
from django.db.models import Sum
from django.utils import timezone
from faker import Faker

from catalog.models import Actor, Director, Film, Genre
from repertoire.models import Hall, Screening
from reservations.models import Reservation

from .clear_seed_db import clear_seed_data

User = get_user_model()

# Jedno wspólne hasło kont testowych. Ustawiane tylko przy tworzeniu konta.
TEST_PASSWORD = "KinoTest123!"

# Nazwa grupy z uprawnieniami do modeli kina (istnieje w bazie, seed jej nie tworzy).
GROUP_NAME = "Obsługa kina"

# Numer sali -> pojemność (te same wartości co w migracji z salami).
HALLS = {1: 55, 2: 70, 3: 64}

# Te same gatunki co słownik wstawiany pierwotnie migracją catalog 0004.
GENRE_NAMES = [
    "Akcja",
    "Animacja",
    "Dokumentalny",
    "Dramat",
    "Familijny",
    "Fantasy",
    "Horror",
    "Komedia",
    "Kryminał",
    "Przygodowy",
    "Romans",
    "Science fiction",
    "Thriller",
]

# Odstęp 3 h 15 min: przerwa 15 min i filmy do ok. 3 h. update_from_tmdb nadpisuje
# czasy trwania wartościami z TMDB.
START_TIMES = [time(10, 0), time(13, 15), time(16, 30), time(19, 45)]

PRICES = ["18.00", "22.50", "25.00", "28.00", "32.00"]


class Command(BaseCommand):
    help = "Clears cinema data and seeds the database with sample data"

    # [TODO] Omówić: seed_db, własna komenda zarządzania (python manage.py seed_db),
    # która generuje dane testowe biblioteką Faker.
    def handle(self, *args, **kwargs):
        self.stdout.write("Seeding cinema...")

        # Powtarzalne dane z Fakera.
        # Stałe ziarno: za każdym razem powstają te same dane.
        Faker.seed(1234)
        # Generator polskich danych (imiona, zdania).
        fake = Faker("pl_PL")

        # Czyścimy dane kina i konta testowe. Pozostali użytkownicy zostają.
        # Czyści dane kina i konta testowe. Pozostali użytkownicy zostają.
        deleted = clear_seed_data()
        for name, count in deleted.items():
            self.stdout.write(self.style.ERROR(f"{count} {name} deleted."))

        # Sale są w bazie z migracji. get_or_create tylko uzupełnia brakujące.
        # Sale 1-3 są w bazie z migracji; get_or_create tylko uzupełnia brakujące.
        halls = []
        for number, capacity in HALLS.items():
            hall, _ = Hall.objects.get_or_create(
                number=number,
                defaults={"capacity": capacity},
            )
            halls.append(hall)

        # Gatunki ze stałej listy.
        genres = [Genre.objects.create(name=name) for name in GENRE_NAMES]
        # 15 aktorów z losowymi imionami i nazwiskami.
        actors = [Actor.objects.create(full_name=fake.name()) for _ in range(15)]
        # 5 reżyserów.
        directors = [Director.objects.create(full_name=fake.name()) for _ in range(5)]

        # 9 zwykłych filmów i 1 zarchiwizowany. Bez plakatów (poster zostaje pusty).
        # 10 filmów: ostatni jest zarchiwizowany, pozostałe w repertuarze.
        films = []
        for index in range(10):
            # Film z danymi z Fakera: tytuł, opis, data premiery z ostatnich 3 lat, czas
            # trwania 80-170 minut.
            film = Film.objects.create(
                title=fake.sentence(nb_words=3).rstrip("."),
                description=" ".join(fake.paragraphs(nb=2)),
                release_date=fake.date_between(start_date="-3y", end_date="today"),
                duration_minutes=random.randint(80, 170),
                trailer_url=fake.url(),
                is_archived=(index == 9),
            )
            # Relacja wiele do wielu: film dostaje od 2 do 5 losowych aktorów.
            film.actors.set(random.sample(actors, k=random.randint(2, 5)))
            # Od 1 do 2 reżyserów.
            film.directors.set(random.sample(directors, k=random.randint(1, 2)))
            # Od 1 do 3 gatunków.
            film.genres.set(random.sample(genres, k=random.randint(1, 3)))
            films.append(film)

        active_films = [film for film in films if not film.is_archived]
        archived_film = films[-1]

        # Seanse: tydzień wstecz i 14 dni do przodu, od dnia uruchomienia seeda.
        # Seanse liczymy od dnia uruchomienia: tydzień wstecz i 14 dni naprzód.
        today = timezone.localdate()
        screenings = []
        # Pętla po dniach.
        for day_offset in range(-7, 14):
            day = today + timedelta(days=day_offset)
            # W każdej sali.
            for hall in halls:
                # 3-4 losowe godziny startu z listy, od najwcześniejszej.
                for start in sorted(random.sample(START_TIMES, k=random.randint(3, 4))):
                    screenings.append(
                        # Seans: losowy film (bez archiwalnego), godzina w czasie
                        # lokalnym (make_aware), sala i losowa cena z listy.
                        Screening.objects.create(
                            film=random.choice(active_films),
                            start_time=timezone.make_aware(datetime.combine(day, start)),
                            hall=hall,
                            price=Decimal(random.choice(PRICES)),
                        )
                    )

        # Zarchiwizowany film ma własny seans jutro o 23:00 (do testu 404).
        # 22:00 nachodziłoby na seans o 19:45 w tej samej sali, gdy film trwa ponad 2 h.
        Screening.objects.create(
            film=archived_film,
            start_time=timezone.make_aware(
                datetime.combine(today + timedelta(days=1), time(23, 0))
            ),
            hall=halls[0],
            price=Decimal("20.00"),
        )

        # Konta testowe. Po clear_seed_data() ich nie ma, ale get_or_create zabezpiecza
        # przed nadpisaniem hasła istniejącego konta.
        # Konta testowe: zwykły użytkownik oraz pracownik (is_staff) z dostępem do
        # panelu.
        user_test, user_created = User.objects.get_or_create(username="user_test")
        admin_test, admin_created = User.objects.get_or_create(
            username="admin_test",
            defaults={"is_staff": True},
        )
        # Hasło ustawiamy tylko nowo utworzonym kontom (set_password zapisuje hash).
        for account, created in ((user_test, user_created), (admin_test, admin_created)):
            if created:
                account.set_password(TEST_PASSWORD)
                account.save()

        # Uprawnienia do modeli kina daje grupa "Obsługa kina", utworzona ręcznie w adminie.
        # Seed jej nie tworzy ani nie zmienia, tylko dodaje do niej konto admin_test.
        group = Group.objects.filter(name=GROUP_NAME).first()
        if admin_created and group is not None:
            admin_test.groups.add(group)

        # Rezerwacje testowe na wybranych seansach (każda na innym seansie).
        # Rezerwacje testowe: wybieramy seanse przyszłe i przeszłe.
        now = timezone.now()
        upcoming = [s for s in screenings if s.start_time > now]
        past = [s for s in screenings if s.start_time <= now]
        chosen_upcoming = random.sample(upcoming, k=5)
        chosen_past = random.sample(past, k=2)

        reservations = [
            # user_test: 2 potwierdzone, 1 anulowana, 1 na seans z przeszłości.
            (user_test, chosen_upcoming[0], Reservation.Status.CONFIRMED),
            (user_test, chosen_upcoming[1], Reservation.Status.CONFIRMED),
            (user_test, chosen_upcoming[2], Reservation.Status.CANCELLED),
            (user_test, chosen_past[0], Reservation.Status.CONFIRMED),
            # admin_test: 2 potwierdzone i 1 na seans z przeszłości.
            (admin_test, chosen_upcoming[3], Reservation.Status.CONFIRMED),
            (admin_test, chosen_upcoming[4], Reservation.Status.CONFIRMED),
            (admin_test, chosen_past[1], Reservation.Status.CONFIRMED),
        ]

        # Tworzenie rezerwacji z pilnowaniem pojemności sali.
        created_reservations = 0
        for user, screening, status in reservations:
            seats = random.randint(1, 4)
            if status == Reservation.Status.CONFIRMED:
                # Suma potwierdzonych miejsc nie może przekroczyć pojemności sali.
                taken = screening.reservations.filter(
                    status=Reservation.Status.CONFIRMED
                ).aggregate(total=Sum("seats_count"))["total"] or 0
                if taken + seats > screening.hall.capacity:
                    continue
            Reservation.objects.create(
                screening=screening,
                user=user,
                seats_count=seats,
                status=status,
            )
            created_reservations += 1

        self.stdout.write(self.style.SUCCESS(f"{len(genres)} genres created."))
        self.stdout.write(self.style.SUCCESS(f"{len(actors)} actors created."))
        self.stdout.write(self.style.SUCCESS(f"{len(directors)} directors created."))
        self.stdout.write(self.style.SUCCESS(f"{len(films)} films created (1 archived)."))
        self.stdout.write(
            self.style.SUCCESS(f"{len(screenings) + 1} screenings created.")
        )
        self.stdout.write(
            self.style.SUCCESS(f"{created_reservations} reservations created.")
        )

        if group is None:
            self.stdout.write(
                self.style.WARNING(
                    f'Brak grupy "{GROUP_NAME}": admin_test nie ma uprawnień do modeli.'
                )
            )

        self.stdout.write("Konta testowe:")
        for account, created in ((user_test, user_created), (admin_test, admin_created)):
            if created:
                self.stdout.write(f"  {account.username} / {TEST_PASSWORD}")
            else:
                self.stdout.write(
                    f"  {account.username} już istniał, hasło bez zmian"
                )
