from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from catalog.models import Film

from .models import Hall, Screening

User = get_user_model()


class ScreeningCleanTests(TestCase):
    """Sala, film na 120 minut i seans za dwa dni. Drugi seans dokładamy w teście."""

    # [TODO] Omówić: ScreeningCleanTests.setUp, dane do testów kolizji: dwie sale, film
    # na 120 minut i pierwszy seans za dwa dni w sali 99.
    def setUp(self):
        # Sale 1-3 tworzy migracja danych, więc testowe numery są spoza tej puli.
        # Sala na 10 miejsc.
        self.hall = Hall.objects.create(number=99, capacity=10)
        # Druga sala, do testu tej samej godziny w innej sali.
        self.other_hall = Hall.objects.create(number=98, capacity=10)
        # Film na 120 minut.
        self.film = Film.objects.create(
            title="Film testowy",
            description="Opis filmu testowego.",
            release_date=date(2024, 1, 1),
            duration_minutes=120,
        )
        # Godzina startu pierwszego seansu: za dwa dni.
        self.start = timezone.now() + timedelta(days=2)
        # Pierwszy seans zapisany w bazie.
        self.screening = Screening.objects.create(
            film=self.film,
            start_time=self.start,
            hall=self.hall,
            price="24.99",
        )

    # [TODO] Omówić: _unsaved, pomocnik tworzący niezapisany seans do sprawdzenia przez
    # full_clean().
    def _unsaved(self, start_time, hall=None, price="24.99"):
        # Obiekt tylko w pamięci, nie trafia do bazy.
        return Screening(
            film=self.film,
            start_time=start_time,
            hall=hall or self.hall,
            price=price,
        )

    def test_new_screening_in_the_past_is_rejected(self):
        screening = self._unsaved(timezone.now() - timedelta(hours=1))

        with self.assertRaises(ValidationError) as caught:
            screening.full_clean()

        self.assertIn(
            "Czas rozpoczęcia nowego seansu nie może być w przeszłości.",
            caught.exception.message_dict["start_time"],
        )

    def test_editing_past_screening_is_allowed(self):
        # Istniejący seans z przeszłości (np. ze seeda) można poprawić, tu cenę.
        past = Screening.objects.create(
            film=self.film,
            start_time=timezone.now() - timedelta(days=1),
            hall=self.hall,
            price="24.99",
        )
        past.price = "19.00"

        past.full_clean()

    def test_same_start_in_the_same_hall_is_rejected(self):
        screening = self._unsaved(self.start)

        with self.assertRaises(ValidationError) as caught:
            screening.full_clean()

        message = caught.exception.message_dict["__all__"][0]
        self.assertIn(self.film.title, message)
        start = timezone.localtime(self.start)
        self.assertIn(f"{start:%d.%m.%Y %H:%M}", message)

    def test_overlapping_screenings_are_rejected(self):
        # Start w trakcie trwającego pokazu (film ma 120 minut).
        screening = self._unsaved(self.start + timedelta(minutes=30))

        with self.assertRaises(ValidationError):
            screening.full_clean()

    # [TODO] Omówić: wartość graniczna przerwy. Pierwszy seans trwa 120 minut, a drugi
    # zaczyna się 15 minut po jego końcu.
    def test_gap_of_exactly_15_minutes_is_allowed(self):
        # Start dokładnie 15 minut po końcu pierwszego seansu.
        screening = self._unsaved(self.start + timedelta(minutes=120 + 15))

        # Brak wyjątku oznacza, że walidacja przeszła.
        screening.full_clean()

    # [TODO] Omówić: ten sam układ co wyżej, ale przerwa 14 minut, więc seans ma zostać
    # odrzucony.
    def test_gap_of_14_minutes_is_rejected(self):
        # Start 14 minut po końcu pierwszego seansu.
        screening = self._unsaved(self.start + timedelta(minutes=120 + 14))

        # Oczekujemy błędu walidacji.
        with self.assertRaises(ValidationError) as caught:
            # Walidacja wykrywa kolizję.
            screening.full_clean()

        # Komunikat o kolizji (błąd ogólny „__all__”) zawiera tytuł kolidującego filmu.
        self.assertIn(self.film.title, caught.exception.message_dict["__all__"][0])

    def test_same_start_in_another_hall_is_allowed(self):
        screening = self._unsaved(self.start, hall=self.other_hall)

        screening.full_clean()

    def test_editing_screening_does_not_collide_with_itself(self):
        self.screening.price = "10.00"

        self.screening.full_clean()

    def test_zero_price_is_allowed(self):
        # 0 zł to bezpłatny pokaz. Godzina nie koliduje z seansem z setUp.
        screening = self._unsaved(self.start + timedelta(days=1), price="0.00")

        screening.full_clean()

    def test_missing_film_hall_or_start_does_not_raise(self):
        screening = Screening(price="24.99")

        screening.clean()

    def test_price_change_of_already_colliding_screening_is_allowed(self):
        # objects.create omija clean(), więc w bazie może zostać kolidująca para.
        colliding = Screening.objects.create(
            film=self.film,
            start_time=self.start + timedelta(minutes=30),
            hall=self.hall,
            price="24.99",
        )
        colliding.price = "15.00"

        colliding.full_clean()

    def test_changing_start_time_to_collision_is_rejected(self):
        other = Screening.objects.create(
            film=self.film,
            start_time=self.start + timedelta(hours=6),
            hall=self.hall,
            price="24.99",
        )
        other.start_time = self.start + timedelta(minutes=30)

        with self.assertRaises(ValidationError) as caught:
            other.full_clean()

        self.assertIn(self.film.title, caught.exception.message_dict["__all__"][0])

    def test_changing_hall_to_collision_is_rejected(self):
        other = Screening.objects.create(
            film=self.film,
            start_time=self.start,
            hall=self.other_hall,
            price="24.99",
        )
        other.hall = self.hall

        with self.assertRaises(ValidationError) as caught:
            other.full_clean()

        self.assertIn(self.film.title, caught.exception.message_dict["__all__"][0])

    def test_changing_film_to_longer_colliding_one_is_rejected(self):
        # 60 min + przerwa 15 min mieści się przed kolejnym seansem. 180 min już nie.
        short = Film.objects.create(
            title="Krótki film",
            description="Opis krótkiego filmu.",
            release_date=date(2024, 1, 1),
            duration_minutes=60,
        )
        longer = Film.objects.create(
            title="Długi film",
            description="Opis długiego filmu.",
            release_date=date(2024, 1, 1),
            duration_minutes=180,
        )
        start = self.start + timedelta(hours=8)
        first = Screening.objects.create(
            film=short,
            start_time=start,
            hall=self.other_hall,
            price="24.99",
        )
        Screening.objects.create(
            film=self.film,
            start_time=start + timedelta(minutes=60 + 15),
            hall=self.other_hall,
            price="24.99",
        )
        first.film = longer

        with self.assertRaises(ValidationError) as caught:
            first.full_clean()

        self.assertIn(self.film.title, caught.exception.message_dict["__all__"][0])


class ScreeningListQueryTests(TestCase):
    def test_non_numeric_film_returns_404(self):
        response = self.client.get("/repertuar/?film=abc")

        self.assertEqual(response.status_code, 404)

    def test_invalid_date_shows_today_with_warning(self):
        response = self.client.get("/repertuar/?date=abc")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Niepoprawna data, pokazuję dzisiejszy repertuar.")


class HallAdminNumberTests(TestCase):
    def setUp(self):
        admin_user = User.objects.create_superuser(
            username="admin_sali",
            email="sala@example.com",
            password="haslo-testowe",
        )
        self.client.force_login(admin_user)

    def test_admin_rejects_hall_number_zero(self):
        response = self.client.post(
            "/admin/repertoire/hall/add/",
            {"number": "0", "capacity": "10"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Hall.objects.filter(number=0).exists())
        self.assertContains(response, "Numer sali musi wynosić co najmniej 1.")


class AdminPanelTitleTests(TestCase):
    def test_admin_index_contains_panel_title(self):
        admin_user = User.objects.create_superuser(
            username="admin_testowy",
            email="admin@example.com",
            password="haslo-testowe",
        )
        self.client.force_login(admin_user)

        response = self.client.get("/admin/")

        self.assertContains(response, "KinoMania panel")


class FilmAdminSaveWithCollidingScreeningsTests(TestCase):
    """Zapis filmu w adminie, gdy inline ma już kolidujące seanse z bazy."""

    def setUp(self):
        # Sale 1-3 tworzy migracja danych, więc testowy numer jest spoza tej puli.
        self.hall = Hall.objects.create(number=97, capacity=10)
        self.film = Film.objects.create(
            title="Film z kolizją",
            description="Opis przed zapisem.",
            release_date=date(2024, 1, 1),
            duration_minutes=120,
        )
        # Bez mikrosekund, bo formularz admina oddaje godzinę co do sekundy.
        local_start = timezone.localtime(timezone.now() + timedelta(days=2)).replace(
            microsecond=0
        )
        self.first = Screening.objects.create(
            film=self.film,
            start_time=local_start,
            hall=self.hall,
            price="24.99",
        )
        # 120 minut filmu i start po 2 h zostawiają 0 minut przerwy.
        self.second = Screening.objects.create(
            film=self.film,
            start_time=local_start + timedelta(hours=2),
            hall=self.hall,
            price="24.99",
        )
        admin_user = User.objects.create_superuser(
            username="admin_kolizji",
            email="kolizja@example.com",
            password="haslo-testowe",
        )
        self.client.force_login(admin_user)
        self.url = f"/admin/catalog/film/{self.film.pk}/change/"

    def _split_local(self, moment):
        local = timezone.localtime(moment)
        return local.strftime("%Y-%m-%d"), local.strftime("%H:%M:%S")

    def _post_data(self, description, is_archived=False, start_overrides=None):
        start_overrides = start_overrides or {}
        data = {
            "title": self.film.title,
            "description": description,
            "release_date": "2024-01-01",
            "duration_minutes": "120",
            "trailer_url": "",
            "screenings-TOTAL_FORMS": "2",
            "screenings-INITIAL_FORMS": "2",
            "screenings-MIN_NUM_FORMS": "0",
            "screenings-MAX_NUM_FORMS": "1000",
        }
        if is_archived:
            data["is_archived"] = "on"
        for index, screening in enumerate((self.first, self.second)):
            start = start_overrides.get(screening.pk, screening.start_time)
            day, clock = self._split_local(start)
            data[f"screenings-{index}-id"] = str(screening.pk)
            data[f"screenings-{index}-film"] = str(self.film.pk)
            data[f"screenings-{index}-start_time_0"] = day
            data[f"screenings-{index}-start_time_1"] = clock
            data[f"screenings-{index}-hall"] = str(self.hall.pk)
            data[f"screenings-{index}-price"] = "24.99"
        return data

    def test_saving_film_keeps_unchanged_colliding_screenings(self):
        self.client.get(self.url)
        response = self.client.post(
            self.url,
            self._post_data("Opis po zapisie."),
        )

        self.assertEqual(response.status_code, 302, response.content.decode())
        self.film.refresh_from_db()
        self.assertEqual(self.film.description, "Opis po zapisie.")
        self.assertFalse(self.film.is_archived)

    def test_archiving_film_with_unchanged_colliding_screenings(self):
        self.client.get(self.url)
        response = self.client.post(
            self.url,
            self._post_data("Opis przed zapisem.", is_archived=True),
        )

        self.assertEqual(response.status_code, 302, response.content.decode())
        self.film.refresh_from_db()
        self.assertTrue(self.film.is_archived)

    def test_changing_start_to_the_other_screening_is_rejected(self):
        original_start = self.second.start_time
        self.client.get(self.url)
        response = self.client.post(
            self.url,
            self._post_data(
                "Opis, który nie może wejść.",
                start_overrides={self.second.pk: self.first.start_time},
            ),
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "koliduje")
        self.film.refresh_from_db()
        self.second.refresh_from_db()
        self.assertEqual(self.film.description, "Opis przed zapisem.")
        self.assertEqual(self.second.start_time, original_start)
