from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from catalog.models import Film
from repertoire.models import Hall, Screening

User = get_user_model()


def create_film(title, is_archived=False):
    """Tworzy film testowy z minimalnym kompletem pól."""
    return Film.objects.create(
        title=title,
        description="Opis filmu testowego.",
        release_date=date(2024, 1, 1),
        duration_minutes=120,
        is_archived=is_archived,
    )


class FilmApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.film = create_film("Film w repertuarze")
        self.archived_film = create_film("Film w archiwum", is_archived=True)

    def test_list_returns_only_not_archived_films(self):
        response = self.client.get("/api/films/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["title"], "Film w repertuarze")

    def test_detail_returns_film(self):
        response = self.client.get(f"/api/films/{self.film.id}/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["title"], "Film w repertuarze")

    def test_detail_of_archived_film_returns_404(self):
        response = self.client.get(f"/api/films/{self.archived_film.id}/")

        self.assertEqual(response.status_code, 404)


class ScreeningApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        # Sale 1-3 tworzy migracja danych, więc testowa sala ma numer spoza tej puli.
        self.hall = Hall.objects.create(number=99, capacity=10)
        self.film = create_film("Film w repertuarze")
        # Seans "dziś" i dokładnie dobę później, więc lokalna data jest o dzień dalej.
        self.today_screening = Screening.objects.create(
            film=self.film,
            start_time=timezone.now(),
            hall=self.hall,
            price="24.99",
        )
        self.tomorrow_screening = Screening.objects.create(
            film=self.film,
            start_time=timezone.now() + timedelta(days=1),
            hall=self.hall,
            price="24.99",
        )

    def get_ids(self, url):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        return [item["id"] for item in response.data]

    def test_without_date_returns_today_screenings(self):
        ids = self.get_ids("/api/screenings/")

        self.assertEqual(ids, [self.today_screening.id])

    def test_date_parameter_returns_screenings_of_that_day(self):
        tomorrow = timezone.localdate() + timedelta(days=1)

        ids = self.get_ids(f"/api/screenings/?date={tomorrow}")

        self.assertEqual(ids, [self.tomorrow_screening.id])

    def test_invalid_date_means_today(self):
        ids = self.get_ids("/api/screenings/?date=to-nie-data")

        self.assertEqual(ids, [self.today_screening.id])

    def test_screenings_of_archived_film_are_hidden(self):
        self.film.is_archived = True
        self.film.save()

        ids = self.get_ids("/api/screenings/")

        self.assertEqual(ids, [])


class TokenApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        # Tak jak w seed_db: konto tworzymy przez create(), a hasło ustawiamy
        # przez set_password(), żeby zostało zapisane jako hash.
        user = User.objects.create(username="user_testowy")
        user.set_password("TestHaslo123!")
        user.save()

    # [TODO] Omówić: logowanie JWT. POST z loginem i hasłem ma zwrócić token access.
    def test_correct_credentials_return_access_token(self):
        # APIClient wysyła POST na /api/token/ z danymi logowania w JSON.
        response = self.client.post(
            "/api/token/",
            {"username": "user_testowy", "password": "TestHaslo123!"},
            format="json",
        )

        # Poprawne dane dają kod 200.
        self.assertEqual(response.status_code, 200)
        # Odpowiedź zawiera token access.
        self.assertIn("access", response.data)

    def test_wrong_password_returns_401(self):
        response = self.client.post(
            "/api/token/",
            {"username": "user_testowy", "password": "zle-haslo"},
            format="json",
        )

        self.assertEqual(response.status_code, 401)


class ReservationApiWithoutTokenTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_list_without_token_returns_401(self):
        response = self.client.get("/api/reservations/")

        self.assertEqual(response.status_code, 401)

    # [TODO] Omówić: rezerwacja przez API bez tokenu ma zostać odrzucona.
    def test_create_without_token_returns_401(self):
        # POST na /api/reservations/ bez nagłówka Authorization.
        response = self.client.post(
            "/api/reservations/",
            {"screening_id": 1, "seats_count": 2},
            format="json",
        )

        # Brak tokenu daje kod 401 (brak autoryzacji).
        self.assertEqual(response.status_code, 401)
