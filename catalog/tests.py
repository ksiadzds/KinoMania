import io
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase

from repertoire.constants import SCREENING_GAP_MINUTES
from repertoire.models import Hall, Screening

from .models import Actor, Director, Film, Genre


def create_film(title, is_archived=False):
    """Tworzy film testowy z minimalnym kompletem pól."""
    return Film.objects.create(
        title=title,
        description="Opis filmu testowego.",
        release_date=date(2024, 1, 1),
        duration_minutes=120,
        is_archived=is_archived,
    )


class CatalogTestCase(TestCase):
    """Wspólne dane dla testów: film z aktorem, reżyserem i gatunkiem oraz film w archiwum."""

    # [TODO] Omówić: CatalogTestCase.setUp, dane testowe: aktor, reżyser, gatunek i
    # filmy z relacjami wiele do wielu oraz film w archiwum.
    def setUp(self):
        # Aktor testowy.
        self.actor = Actor.objects.create(full_name="Aktor Testowy")
        self.other_actor = Actor.objects.create(full_name="Inny Aktor")
        # Reżyser testowy.
        self.director = Director.objects.create(full_name="Reżyser Testowy")
        # Gatunki ze słownika tworzy migracja danych, więc testowy ma nazwę spoza tej puli.
        # Gatunek (nazwa spoza słownika z migracji).
        self.genre = Genre.objects.create(name="Gatunek testowy")
        self.other_genre = Genre.objects.create(name="Inny gatunek testowy")

        # Film, do którego podpinamy obsadę.
        self.film = create_film("Film z obsadą")
        # Podpina aktora do filmu (wiele do wielu).
        self.film.actors.add(self.actor)
        # Podpina reżysera.
        self.film.directors.add(self.director)
        # Podpina gatunek.
        self.film.genres.add(self.genre)

        self.other_film = create_film("Film bez obsady")
        self.other_film.actors.add(self.other_actor)
        self.other_film.genres.add(self.other_genre)

        # Film w archiwum do testów 404.
        self.archived_film = create_film("Film w archiwum", is_archived=True)


class CatalogModelTests(CatalogTestCase):
    def test_film_is_not_archived_by_default(self):
        self.assertFalse(self.film.is_archived)

    def test_str_returns_title_or_name(self):
        self.assertEqual(str(self.film), "Film z obsadą")
        self.assertEqual(str(self.actor), "Aktor Testowy")
        self.assertEqual(str(self.director), "Reżyser Testowy")
        self.assertEqual(str(self.genre), "Gatunek testowy")

    # [TODO] Omówić: model tworzy się poprawnie, a relacje wiele do wielu działają.
    def test_film_has_many_to_many_relations(self):
        # Aktorzy filmu to dokładnie ten jeden aktor.
        self.assertEqual(list(self.film.actors.all()), [self.actor])
        # Reżyserzy filmu to dokładnie ten jeden reżyser.
        self.assertEqual(list(self.film.directors.all()), [self.director])
        # Gatunki filmu to dokładnie ten jeden gatunek.
        self.assertEqual(list(self.film.genres.all()), [self.genre])

    def test_reverse_relations_return_films(self):
        # related_name="films" daje dostęp do filmów z drugiej strony relacji.
        self.assertEqual(list(self.actor.films.all()), [self.film])
        self.assertEqual(list(self.director.films.all()), [self.film])
        self.assertEqual(list(self.genre.films.all()), [self.film])


class HomeViewTests(CatalogTestCase):
    # [TODO] Omówić: widok zwraca kod 200.
    def test_home_returns_200(self):
        # Klient testowy Django wykonuje GET na stronę główną.
        response = self.client.get("/")

        # Kod 200 oznacza, że strona się wyrenderowała.
        self.assertEqual(response.status_code, 200)

    def test_home_with_invalid_date_returns_200(self):
        # Błędna data nie psuje strony: widok wraca do dzisiaj i ostrzega.
        response = self.client.get("/?date=nie-data")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Niepoprawna data, pokazuję dzisiejszy repertuar.")

    def test_non_numeric_film_on_home_returns_404(self):
        response = self.client.get("/?film=abc")

        self.assertEqual(response.status_code, 404)


class FilmListViewTests(CatalogTestCase):
    def test_list_returns_200_and_hides_archived_films(self):
        response = self.client.get("/filmy/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Film z obsadą")
        self.assertContains(response, "Film bez obsady")
        self.assertNotContains(response, "Film w archiwum")

    def test_genre_filter_returns_only_films_of_genre(self):
        response = self.client.get(f"/filmy/?genre={self.genre.id}")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Film z obsadą")
        self.assertNotContains(response, "Film bez obsady")

    def test_actor_filter_returns_only_films_of_actor(self):
        response = self.client.get(f"/filmy/?actor={self.actor.id}")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Film z obsadą")
        self.assertNotContains(response, "Film bez obsady")

    def test_not_existing_genre_returns_404(self):
        response = self.client.get("/filmy/?genre=999999")

        self.assertEqual(response.status_code, 404)

    def test_not_existing_actor_returns_404(self):
        response = self.client.get("/filmy/?actor=999999")

        self.assertEqual(response.status_code, 404)

    def test_non_numeric_genre_returns_404(self):
        response = self.client.get("/filmy/?genre=abc")

        self.assertEqual(response.status_code, 404)

    def test_non_numeric_actor_returns_404(self):
        response = self.client.get("/filmy/?actor=abc")

        self.assertEqual(response.status_code, 404)


class GenreNameCaseTests(TestCase):
    """Słownik z migracji ma już „Akcja”, więc „akcja” nie może dojść drugi raz."""

    def setUp(self):
        admin_user = get_user_model().objects.create_superuser(
            username="admin_gatunku",
            email="gatunek@example.com",
            password="haslo-testowe",
        )
        self.client.force_login(admin_user)

    def test_same_name_with_different_case_is_rejected(self):
        genre = Genre(name="akcja")

        with self.assertRaises(ValidationError) as caught:
            genre.full_clean()

        self.assertIn("wielkość liter", caught.exception.message_dict["name"][0])

    def test_admin_rejects_genre_that_differs_only_by_case(self):
        response = self.client.post("/admin/catalog/genre/add/", {"name": "akcja"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "Gatunek o tej nazwie już istnieje (wielkość liter nie ma znaczenia).",
        )
        self.assertFalse(Genre.objects.filter(name="akcja").exists())

    def test_saving_genre_with_its_own_name_is_allowed(self):
        genre = Genre.objects.get(name="Akcja")

        genre.full_clean()


class ActorsViewTests(CatalogTestCase):
    def test_actors_returns_200_and_lists_actors(self):
        response = self.client.get("/gwiazdy/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Aktor Testowy")
        self.assertContains(response, "Inny Aktor")


class FilmDetailViewTests(CatalogTestCase):
    # [TODO] Omówić: szczegóły filmu zwracają 200 i pokazują dane filmu oraz obsadę.
    def test_detail_returns_200_with_film_data(self):
        # GET na stronę filmu.
        response = self.client.get(f"/filmy/{self.film.id}/")

        # Kod 200.
        self.assertEqual(response.status_code, 200)
        # Strona zawiera tytuł filmu.
        self.assertContains(response, "Film z obsadą")
        # Strona zawiera aktora z obsady.
        self.assertContains(response, "Aktor Testowy")

    def test_not_existing_film_returns_404(self):
        response = self.client.get("/filmy/999999/")

        self.assertEqual(response.status_code, 404)

    def test_archived_film_returns_404(self):
        response = self.client.get(f"/filmy/{self.archived_film.id}/")

        self.assertEqual(response.status_code, 404)


class SeedDbScreeningsTests(TestCase):
    """seed_db układa seanse tak, że w jednej sali nie nachodzą na siebie."""

    def test_seed_does_not_create_colliding_screenings_in_the_same_hall(self):
        call_command("seed_db", stdout=io.StringIO())

        gap = timedelta(minutes=SCREENING_GAP_MINUTES)
        halls = list(Hall.objects.all())
        self.assertGreater(len(halls), 0)
        for hall in halls:
            screenings = list(
                Screening.objects.filter(hall=hall)
                .select_related("film")
                .order_by("start_time", "pk")
            )
            self.assertGreater(len(screenings), 1)
            for earlier, later in zip(screenings, screenings[1:]):
                overlaps = (
                    earlier.start_time < later.end_time + gap
                    and later.start_time < earlier.end_time + gap
                )
                self.assertFalse(
                    overlaps,
                    f"Sala {hall.number}: „{earlier.film}” "
                    f"({earlier.start_time}) nachodzi na „{later.film}” "
                    f"({later.start_time}).",
                )
