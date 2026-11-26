from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.http import Http404
from django.test import TestCase
from django.utils import timezone

from catalog.models import Film
from repertoire.models import Hall, Screening

from .constants import ERROR_NOT_ENOUGH_SEATS, ERROR_SCREENING_STARTED
from .models import Reservation
from .services import create_reservation, get_available_seats

User = get_user_model()


class ReservationTestCase(TestCase):
    """Wspólne dane dla testów: sala na 10 miejsc, film, seans jutro i użytkownik."""

    def setUp(self):
        # Hasło nie jest tu potrzebne, bo testujemy tylko logikę rezerwacji.
        self.user = User.objects.create(username="user_testowy")
        # Sale 1-3 tworzy migracja danych, więc testowa sala ma numer spoza tej puli.
        self.hall = Hall.objects.create(number=99, capacity=10)
        self.film = Film.objects.create(
            title="Film testowy",
            description="Opis filmu testowego.",
            release_date=date(2024, 1, 1),
            duration_minutes=120,
        )
        # Seans w przyszłości, żeby rezerwacja nie trafiła na ERROR_SCREENING_STARTED.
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

    def test_more_seats_than_remaining_returns_error(self):
        create_reservation(self.screening.id, self.user, 8)

        reservation, error_code = create_reservation(
            self.screening.id,
            self.user,
            3,
        )

        self.assertIsNone(reservation)
        self.assertEqual(error_code, ERROR_NOT_ENOUGH_SEATS)
        # Nieudana próba nie zmienia liczby wolnych miejsc.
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
