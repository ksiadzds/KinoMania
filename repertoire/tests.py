from datetime import date, datetime, timedelta, timezone as dt_timezone
from zoneinfo import ZoneInfo

from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, transaction
from django.db.models import ProtectedError
from django.test import TestCase
from django.utils import timezone

from catalog.models import Film
from repertoire.models import Seans

STREFA_WARSZAWA = ZoneInfo("Europe/Warsaw")


def swiadomy(rok, miesiac, dzien, godzina, minuta):
    return timezone.make_aware(
        datetime(rok, miesiac, dzien, godzina, minuta),
        timezone.get_current_timezone(),
    )


def zapisz_film(tytul="Przykładowy tytuł", czas_trwania_minut=110):
    film = Film(
        tytul=tytul,
        opis="Opis przykładowego filmu.",
        data_premiery=date(2026, 1, 15),
        czas_trwania_minut=czas_trwania_minut,
        plakat=f"plakaty/{tytul}.jpg",
    )
    film.full_clean()
    film.save()
    return film


def zapisz_seans(film, czas_rozpoczecia, ilosc_miejsc=80, cena_grosze=2499):
    seans = Seans(
        film=film,
        czas_rozpoczecia=czas_rozpoczecia,
        ilosc_miejsc=ilosc_miejsc,
        cena_grosze=cena_grosze,
    )
    seans.full_clean()
    seans.save()
    return seans


class ModelSeansuTests(TestCase):
    def test_zapis_i_odczyt_seansu_oraz_dwa_seanse_tego_samego_filmu(self):
        film = zapisz_film(tytul="Za kurtyną", czas_trwania_minut=118)
        pierwszy_start = swiadomy(2026, 11, 16, 18, 0)
        drugi_start = swiadomy(2020, 3, 1, 12, 15)
        pierwszy = zapisz_seans(
            film,
            pierwszy_start,
            ilosc_miejsc=120,
            cena_grosze=2499,
        )
        drugi = zapisz_seans(
            film,
            drugi_start,
            ilosc_miejsc=40,
            cena_grosze=1500,
        )

        odczytany = Seans.objects.get(pk=pierwszy.pk)
        self.assertEqual(odczytany.film, film)
        self.assertEqual(odczytany.czas_rozpoczecia, pierwszy_start)
        self.assertEqual(odczytany.ilosc_miejsc, 120)
        self.assertEqual(odczytany.cena_grosze, 2499)
        self.assertEqual(Seans.objects.get(pk=drugi.pk).film, film)
        self.assertEqual(film.seanse.count(), 2)
        self.assertEqual(Seans.objects.get(pk=drugi.pk).czas_rozpoczecia, drugi_start)

    def test_film_jest_wymagany_przy_full_clean(self):
        seans = Seans(
            czas_rozpoczecia=swiadomy(2026, 11, 16, 18, 0),
            ilosc_miejsc=80,
            cena_grosze=2499,
        )
        with self.assertRaises(ValidationError) as ctx:
            seans.full_clean()
        self.assertIn("film", ctx.exception.message_dict)

    def test_zapis_bez_filmu_narusza_ograniczenie_bazy(self):
        seans = Seans(
            czas_rozpoczecia=swiadomy(2026, 11, 16, 18, 0),
            ilosc_miejsc=80,
            cena_grosze=2499,
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                seans.save()
        self.assertEqual(Seans.objects.count(), 0)

    def test_czas_zakonczenia_w_tym_samym_dniu_bierze_aktualny_czas_filmu(self):
        film = zapisz_film(czas_trwania_minut=95)
        start = swiadomy(2026, 6, 2, 18, 0)
        seans = zapisz_seans(film, start)

        odczytany = Seans.objects.get(pk=seans.pk)
        self.assertEqual(odczytany.czas_zakonczenia, swiadomy(2026, 6, 2, 19, 35))

        film.czas_trwania_minut = 120
        film.save()
        po_zmianie = Seans.objects.get(pk=seans.pk)
        self.assertEqual(po_zmianie.czas_zakonczenia, swiadomy(2026, 6, 2, 20, 0))
        self.assertFalse(
            any(pole.name == "czas_zakonczenia" for pole in Seans._meta.fields)
        )
        with connection.cursor() as cursor:
            opisy = connection.introspection.get_table_description(
                cursor, "repertoire_seans"
            )
        kolumny = {opis.name for opis in opisy}
        self.assertNotIn("czas_zakonczenia", kolumny)
        self.assertNotIn("czas_trwania_minut", kolumny)

    def test_czas_zakonczenia_po_polnocy(self):
        film = zapisz_film(czas_trwania_minut=110)
        start = swiadomy(2026, 11, 16, 23, 30)
        seans = zapisz_seans(film, start)

        odczytany = Seans.objects.get(pk=seans.pk)
        self.assertEqual(odczytany.czas_rozpoczecia, start)
        self.assertEqual(odczytany.czas_zakonczenia, swiadomy(2026, 11, 17, 1, 20))

    def test_czas_zakonczenia_przy_przejscu_na_czas_letni(self):
        film = zapisz_film(czas_trwania_minut=120)
        seans = Seans(
            film=film,
            czas_rozpoczecia=datetime(2026, 3, 29, 1, 30, tzinfo=STREFA_WARSZAWA),
            ilosc_miejsc=80,
            cena_grosze=2499,
        )

        koniec = seans.czas_zakonczenia

        self.assertEqual(koniec, datetime(2026, 3, 29, 4, 30, tzinfo=STREFA_WARSZAWA))
        self.assertEqual(koniec.utcoffset(), timedelta(hours=2))
        self.assertEqual(
            koniec.astimezone(dt_timezone.utc),
            datetime(2026, 3, 29, 2, 30, tzinfo=dt_timezone.utc),
        )

    def test_czas_zakonczenia_przy_przejscu_na_czas_zimowy(self):
        film = zapisz_film(czas_trwania_minut=120)
        seans = Seans(
            film=film,
            czas_rozpoczecia=datetime(2026, 10, 25, 1, 30, tzinfo=STREFA_WARSZAWA),
            ilosc_miejsc=80,
            cena_grosze=2499,
        )

        koniec = seans.czas_zakonczenia

        self.assertEqual(
            (koniec.year, koniec.month, koniec.day, koniec.hour, koniec.minute),
            (2026, 10, 25, 2, 30),
        )
        self.assertEqual(koniec.fold, 1)
        self.assertEqual(koniec.utcoffset(), timedelta(hours=1))
        self.assertEqual(
            koniec.astimezone(dt_timezone.utc),
            datetime(2026, 10, 25, 1, 30, tzinfo=dt_timezone.utc),
        )

    def test_ilosc_miejsc_rowna_1_przechodzi_full_clean(self):
        film = zapisz_film()
        seans = zapisz_seans(film, swiadomy(2026, 11, 16, 18, 0), ilosc_miejsc=1)
        self.assertEqual(Seans.objects.get(pk=seans.pk).ilosc_miejsc, 1)

    def test_ilosc_miejsc_rowna_0_nie_przechodzi_full_clean(self):
        seans = Seans(
            film=zapisz_film(),
            czas_rozpoczecia=swiadomy(2026, 11, 16, 18, 0),
            ilosc_miejsc=0,
            cena_grosze=2499,
        )
        with self.assertRaises(ValidationError) as ctx:
            seans.full_clean()
        self.assertIn("ilosc_miejsc", ctx.exception.message_dict)

    def test_ilosc_miejsc_ujemna_nie_przechodzi_full_clean(self):
        seans = Seans(
            film=zapisz_film(),
            czas_rozpoczecia=swiadomy(2026, 11, 16, 18, 0),
            ilosc_miejsc=-1,
            cena_grosze=2499,
        )
        with self.assertRaises(ValidationError) as ctx:
            seans.full_clean()
        self.assertIn("ilosc_miejsc", ctx.exception.message_dict)

    def test_cena_rowna_0_przechodzi_full_clean(self):
        film = zapisz_film()
        seans = zapisz_seans(film, swiadomy(2026, 11, 16, 18, 0), cena_grosze=0)
        self.assertEqual(Seans.objects.get(pk=seans.pk).cena_grosze, 0)

    def test_cena_ujemna_nie_przechodzi_full_clean(self):
        seans = Seans(
            film=zapisz_film(),
            czas_rozpoczecia=swiadomy(2026, 11, 16, 18, 0),
            ilosc_miejsc=80,
            cena_grosze=-1,
        )
        with self.assertRaises(ValidationError) as ctx:
            seans.full_clean()
        self.assertIn("cena_grosze", ctx.exception.message_dict)

    def test_zapis_ilosc_miejsc_0_narusza_ograniczenie_bazy(self):
        seans = Seans(
            film=zapisz_film(),
            czas_rozpoczecia=swiadomy(2026, 11, 16, 18, 0),
            ilosc_miejsc=0,
            cena_grosze=2499,
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                seans.save()
        self.assertEqual(Seans.objects.count(), 0)

    def test_zapis_ilosc_miejsc_ujemnej_narusza_ograniczenie_bazy(self):
        seans = Seans(
            film=zapisz_film(),
            czas_rozpoczecia=swiadomy(2026, 11, 16, 18, 0),
            ilosc_miejsc=-1,
            cena_grosze=2499,
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                seans.save()
        self.assertEqual(Seans.objects.count(), 0)

    def test_zapis_ceny_ujemnej_narusza_ograniczenie_bazy(self):
        seans = Seans(
            film=zapisz_film(),
            czas_rozpoczecia=swiadomy(2026, 11, 16, 18, 0),
            ilosc_miejsc=80,
            cena_grosze=-1,
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                seans.save()
        self.assertEqual(Seans.objects.count(), 0)

    def test_film_bez_seansow_mozna_usunac(self):
        film = zapisz_film(tytul="Bez seansu")
        pk = film.pk
        film.delete()
        self.assertFalse(Film.objects.filter(pk=pk).exists())

    def test_film_z_przyszlym_seansem_jest_chroniony(self):
        film = zapisz_film(tytul="Z przyszłym seansem")
        seans = zapisz_seans(
            film,
            timezone.now() + timedelta(days=2),
            ilosc_miejsc=50,
            cena_grosze=2000,
        )
        with self.assertRaises(ProtectedError):
            film.delete()
        self.assertTrue(Film.objects.filter(pk=film.pk).exists())
        self.assertTrue(Seans.objects.filter(pk=seans.pk).exists())

    def test_film_z_wylacznie_zakonczonym_seansem_jest_chroniony(self):
        film = zapisz_film(tytul="Po seansie", czas_trwania_minut=90)
        start = timezone.now() - timedelta(days=2)
        seans = zapisz_seans(film, start, ilosc_miejsc=30, cena_grosze=1000)
        self.assertLess(seans.czas_zakonczenia, timezone.now())

        with self.assertRaises(ProtectedError):
            film.delete()

        self.assertTrue(Film.objects.filter(pk=film.pk).exists())
        self.assertTrue(Seans.objects.filter(pk=seans.pk).exists())
        self.assertEqual(film.seanse.get().pk, seans.pk)
