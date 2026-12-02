from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.http import Http404
from django.test import TestCase
from django.utils import timezone

from catalog.models import Film
from repertoire.models import Hall, Screening

from .constants import (
    ERROR_MESSAGES,
    ERROR_NOT_ENOUGH_SEATS,
    ERROR_SCREENING_STARTED,
)
from .models import Reservation
from .services import create_reservation, get_available_seats

User = get_user_model()


class ReservationTestCase(TestCase):
    """Wspólne dane dla testów: sala na 10 miejsc, film, seans jutro i użytkownik."""

    # [TODO] Omówić: ReservationTestCase.setUp, wspólne dane testów: użytkownik, sala na
    # 10 miejsc, film i seans jutro. Każdy test dostaje świeżą, pustą bazę testową.
    def setUp(self):
        # Hasło nie jest tu potrzebne, bo testujemy tylko logikę rezerwacji.
        # Użytkownik testowy; hasło niepotrzebne, bo testujemy samą logikę rezerwacji.
        self.user = User.objects.create(username="user_testowy")
        # Sale 1-3 tworzy migracja danych, więc testowa sala ma numer spoza tej puli.
        # Sala na 10 miejsc. Numer 99 jest spoza sal 1-3 z migracji.
        self.hall = Hall.objects.create(number=99, capacity=10)
        # Film z minimalnym kompletem pól, czas trwania 120 minut.
        self.film = Film.objects.create(
            title="Film testowy",
            description="Opis filmu testowego.",
            release_date=date(2024, 1, 1),
            duration_minutes=120,
        )
        # Seans w przyszłości, żeby rezerwacja nie trafiła na ERROR_SCREENING_STARTED.
        # Seans jutro, więc nie jest jeszcze rozpoczęty.
        self.screening = Screening.objects.create(
            film=self.film,
            start_time=timezone.now() + timedelta(days=1),
            hall=self.hall,
            price="24.99",
        )


class GetAvailableSeatsTests(ReservationTestCase):
    def test_without_reservations_returns_hall_capacity(self):
        # Pusty seans: wszystkie miejsca z sali są wolne.
        self.assertEqual(get_available_seats(self.screening), 10)

    def test_confirmed_reservation_takes_seats(self):
        Reservation.objects.create(
            screening=self.screening,
            user=self.user,
            seats_count=4,
        )

        self.assertEqual(get_available_seats(self.screening), 6)

    def test_cancelled_reservation_does_not_take_seats(self):
        Reservation.objects.create(
            screening=self.screening,
            user=self.user,
            seats_count=4,
            status=Reservation.Status.CANCELLED,
        )

        self.assertEqual(get_available_seats(self.screening), 10)


class CreateReservationTests(ReservationTestCase):
    def test_creates_reservation_and_returns_no_error(self):
        reservation, error_code = create_reservation(
            self.screening.id,
            self.user,
            3,
        )

        self.assertIsNotNone(reservation)
        self.assertIsNone(error_code)
        self.assertEqual(reservation.seats_count, 3)
        self.assertEqual(reservation.user, self.user)
        self.assertEqual(reservation.status, Reservation.Status.CONFIRMED)
        self.assertEqual(get_available_seats(self.screening), 7)

    def test_reserving_all_remaining_seats_is_allowed(self):
        # Wartość graniczna: dokładnie tyle miejsc, ile jest wolnych.
        reservation, error_code = create_reservation(
            self.screening.id,
            self.user,
            10,
        )

        self.assertIsNotNone(reservation)
        self.assertIsNone(error_code)
        self.assertEqual(get_available_seats(self.screening), 0)

    def test_more_seats_than_capacity_returns_error(self):
        reservation, error_code = create_reservation(
            self.screening.id,
            self.user,
            11,
        )

        self.assertIsNone(reservation)
        self.assertEqual(error_code, ERROR_NOT_ENOUGH_SEATS)
        self.assertEqual(Reservation.objects.count(), 0)

    # [TODO] Omówić: sala na 10 miejsc, 8 już zajętych, więc rezerwacja 3 miejsc ma
    # zostać odrzucona kodem braku miejsc.
    def test_more_seats_than_remaining_returns_error(self):
        # Pierwsza rezerwacja: 8 z 10 miejsc.
        create_reservation(self.screening.id, self.user, 8)

        # Druga próba: 3 miejsca, a wolne są tylko 2.
        reservation, error_code = create_reservation(
            self.screening.id,
            self.user,
            3,
        )

        # Rezerwacja nie powstała.
        self.assertIsNone(reservation)
        # Kod błędu mówi, że zabrakło miejsc.
        self.assertEqual(error_code, ERROR_NOT_ENOUGH_SEATS)
        # Nieudana próba nie zmienia liczby wolnych miejsc.
        # Nieudana próba nie zmienia liczby wolnych miejsc (nadal 2).
        self.assertEqual(get_available_seats(self.screening), 2)

    def test_started_screening_returns_error(self):
        started_screening = Screening.objects.create(
            film=self.film,
            start_time=timezone.now() - timedelta(hours=1),
            hall=self.hall,
            price="24.99",
        )

        reservation, error_code = create_reservation(
            started_screening.id,
            self.user,
            2,
        )

        self.assertIsNone(reservation)
        self.assertEqual(error_code, ERROR_SCREENING_STARTED)
        self.assertEqual(Reservation.objects.count(), 0)

    def test_archived_film_screening_raises_404(self):
        # Seans zarchiwizowanego filmu traktujemy jak nieistniejący.
        self.film.is_archived = True
        self.film.save()

        with self.assertRaises(Http404):
            create_reservation(self.screening.id, self.user, 2)


class ReservationCleanTests(ReservationTestCase):
    def _reservation(self, seats_count, status=Reservation.Status.CONFIRMED):
        return Reservation(
            screening=self.screening,
            user=self.user,
            seats_count=seats_count,
            status=status,
        )

    # [TODO] Omówić: walidacja pojemności w panelu admina (Reservation.clean) sprawdzona
    # na samym modelu, bez przeglądarki.
    def test_exceeding_capacity_is_rejected(self):
        # Niezapisana rezerwacja na 11 miejsc w sali na 10.
        too_many = self._reservation(11)

        # Oczekujemy błędu walidacji.
        with self.assertRaises(ValidationError) as caught:
            # full_clean uruchamia walidatory pól i metodę clean(), tak jak formularz w
            # adminie.
            too_many.full_clean()

        # Komunikat jest przypisany do pola seats_count i ma ten sam tekst co na
        # stronie.
        self.assertEqual(
            caught.exception.message_dict["seats_count"],
            [ERROR_MESSAGES[ERROR_NOT_ENOUGH_SEATS]],
        )

        # 6 miejsc już zajętych, kolejne 5 przekracza salę na 10.
        # Zapisana rezerwacja na 6 miejsc.
        Reservation.objects.create(
            screening=self.screening,
            user=self.user,
            seats_count=6,
        )
        # Kolejne 5 miejsc przekracza salę (6 + 5 > 10).
        another = self._reservation(5)
        # Oczekujemy błędu walidacji.
        with self.assertRaises(ValidationError):
            # Zapis zostałby odrzucony.
            another.full_clean()

    def test_full_hall_is_allowed(self):
        Reservation.objects.create(
            screening=self.screening,
            user=self.user,
            seats_count=6,
        )
        reservation = self._reservation(4)

        reservation.full_clean()

    def test_editing_reservation_does_not_count_itself_twice(self):
        # Cała sala w jednej rezerwacji. Przy edycji nie doliczamy jej drugi raz.
        reservation = Reservation.objects.create(
            screening=self.screening,
            user=self.user,
            seats_count=10,
        )
        reservation.seats_count = 10

        reservation.full_clean()

    def test_cancelled_reservation_is_not_checked_and_does_not_take_seats(self):
        Reservation.objects.create(
            screening=self.screening,
            user=self.user,
            seats_count=10,
            status=Reservation.Status.CANCELLED,
        )
        # Anulowana nie zajmuje miejsc, więc cała sala dalej jest wolna.
        confirmed = self._reservation(10)
        confirmed.full_clean()

        Reservation.objects.create(
            screening=self.screening,
            user=self.user,
            seats_count=10,
        )
        # Ponad limit, ale anulowanej nie sprawdzamy.
        cancelled = self._reservation(6, status=Reservation.Status.CANCELLED)
        cancelled.full_clean()

    def test_confirming_cancelled_reservation_without_free_seats_is_rejected(self):
        Reservation.objects.create(
            screening=self.screening,
            user=self.user,
            seats_count=10,
        )
        cancelled = Reservation.objects.create(
            screening=self.screening,
            user=self.user,
            seats_count=2,
            status=Reservation.Status.CANCELLED,
        )
        cancelled.status = Reservation.Status.CONFIRMED

        with self.assertRaises(ValidationError) as caught:
            cancelled.full_clean()

        self.assertEqual(
            caught.exception.message_dict["seats_count"],
            [ERROR_MESSAGES[ERROR_NOT_ENOUGH_SEATS]],
        )

    def test_missing_screening_does_not_raise(self):
        reservation = Reservation(
            user=self.user,
            seats_count=1,
            status=Reservation.Status.CONFIRMED,
        )

        reservation.clean()

        reservation.screening = self.screening
        reservation.seats_count = None
        reservation.clean()


class ReservationAdminFormTests(ReservationTestCase):
    def test_admin_add_rejects_too_many_seats(self):
        admin_user = User.objects.create_superuser(
            username="admin_rezerwacji",
            email="admin-rezerwacji@example.com",
            password="haslo-testowe",
        )
        self.client.force_login(admin_user)

        response = self.client.post(
            "/admin/reservations/reservation/add/",
            {
                "screening": self.screening.pk,
                "user": self.user.pk,
                "seats_count": 11,
                "status": Reservation.Status.CONFIRMED,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, ERROR_MESSAGES[ERROR_NOT_ENOUGH_SEATS])
        self.assertEqual(Reservation.objects.count(), 0)
