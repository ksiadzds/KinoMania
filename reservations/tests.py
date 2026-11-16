from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, transaction
from django.test import TestCase
from django.utils import timezone

from catalog.models import Film
from repertoire.models import Seans
from reservations.models import Rezerwacja


def zapisz_film(tytul="Przykładowy tytuł"):
    film = Film(
        tytul=tytul,
        opis="Opis przykładowego filmu.",
        data_premiery=date(2026, 1, 15),
        czas_trwania_minut=110,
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


def zapisz_uzytkownika(username):
    return get_user_model().objects.create_user(
        username=username,
        password="haslo-testowe",
    )


def zapisz_rezerwacje(seans, uzytkownik, ilosc_miejsc=1, status=None):
    dane = {
        "seans": seans,
        "uzytkownik": uzytkownik,
        "ilosc_miejsc": ilosc_miejsc,
    }
    if status is not None:
        dane["status"] = status
    rezerwacja = Rezerwacja(**dane)
    rezerwacja.full_clean()
    rezerwacja.save()
    return rezerwacja


def przyszly_seans(dni):
    return timezone.now() + timedelta(days=dni)


class ModelRezerwacjiTests(TestCase):
    def test_zapis_i_odczyt_wskazuje_seans_i_uzytkownika(self):
        film = zapisz_film()
        seans = zapisz_seans(film, przyszly_seans(2))
        anna = zapisz_uzytkownika("anna")
        pierwsza = zapisz_rezerwacje(seans, anna, ilosc_miejsc=2)
        druga = zapisz_rezerwacje(seans, anna, ilosc_miejsc=1)

        odczytana = Rezerwacja.objects.get(pk=pierwsza.pk)
        self.assertEqual(odczytana.seans, seans)
        self.assertEqual(odczytana.uzytkownik, anna)
        self.assertEqual(Rezerwacja.objects.get(pk=druga.pk).seans, seans)
        self.assertEqual(Rezerwacja.objects.get(pk=druga.pk).uzytkownik, anna)
        self.assertNotEqual(pierwsza.pk, druga.pk)
        self.assertEqual(seans.rezerwacje.count(), 2)
        self.assertEqual(anna.rezerwacje.count(), 2)

    def test_seans_jest_wymagany_przy_full_clean(self):
        rezerwacja = Rezerwacja(
            uzytkownik=zapisz_uzytkownika("anna"),
            ilosc_miejsc=1,
        )
        with self.assertRaises(ValidationError) as ctx:
            rezerwacja.full_clean()
        self.assertIn("seans", ctx.exception.message_dict)

    def test_uzytkownik_jest_wymagany_przy_full_clean(self):
        rezerwacja = Rezerwacja(
            seans=zapisz_seans(zapisz_film(), przyszly_seans(2)),
            ilosc_miejsc=1,
        )
        with self.assertRaises(ValidationError) as ctx:
            rezerwacja.full_clean()
        self.assertIn("uzytkownik", ctx.exception.message_dict)

    def test_zapis_bez_seansu_narusza_ograniczenie_bazy(self):
        rezerwacja = Rezerwacja(
            uzytkownik=zapisz_uzytkownika("anna"),
            ilosc_miejsc=1,
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                rezerwacja.save()
        self.assertEqual(Rezerwacja.objects.count(), 0)

    def test_zapis_bez_uzytkownika_narusza_ograniczenie_bazy(self):
        rezerwacja = Rezerwacja(
            seans=zapisz_seans(zapisz_film(), przyszly_seans(2)),
            ilosc_miejsc=1,
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                rezerwacja.save()
        self.assertEqual(Rezerwacja.objects.count(), 0)

    def test_ilosc_miejsc_rowna_1_przechodzi(self):
        rezerwacja = zapisz_rezerwacje(
            zapisz_seans(zapisz_film(), przyszly_seans(2)),
            zapisz_uzytkownika("anna"),
            ilosc_miejsc=1,
        )
        self.assertEqual(Rezerwacja.objects.get(pk=rezerwacja.pk).ilosc_miejsc, 1)

    def test_ilosc_miejsc_rowna_0_nie_przechodzi_full_clean(self):
        rezerwacja = Rezerwacja(
            seans=zapisz_seans(zapisz_film(), przyszly_seans(2)),
            uzytkownik=zapisz_uzytkownika("anna"),
            ilosc_miejsc=0,
        )
        with self.assertRaises(ValidationError) as ctx:
            rezerwacja.full_clean()
        self.assertIn("ilosc_miejsc", ctx.exception.message_dict)

    def test_ilosc_miejsc_ujemna_nie_przechodzi_full_clean(self):
        rezerwacja = Rezerwacja(
            seans=zapisz_seans(zapisz_film(), przyszly_seans(2)),
            uzytkownik=zapisz_uzytkownika("anna"),
            ilosc_miejsc=-1,
        )
        with self.assertRaises(ValidationError) as ctx:
            rezerwacja.full_clean()
        self.assertIn("ilosc_miejsc", ctx.exception.message_dict)

    def test_zapis_ilosc_miejsc_0_narusza_ograniczenie_bazy(self):
        rezerwacja = Rezerwacja(
            seans=zapisz_seans(zapisz_film(), przyszly_seans(2)),
            uzytkownik=zapisz_uzytkownika("anna"),
            ilosc_miejsc=0,
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                rezerwacja.save()
        self.assertEqual(Rezerwacja.objects.count(), 0)

    def test_zapis_ilosc_miejsc_ujemnej_narusza_ograniczenie_bazy(self):
        rezerwacja = Rezerwacja(
            seans=zapisz_seans(zapisz_film(), przyszly_seans(2)),
            uzytkownik=zapisz_uzytkownika("anna"),
            ilosc_miejsc=-1,
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                rezerwacja.save()
        self.assertEqual(Rezerwacja.objects.count(), 0)

    def test_zapis_bez_statusu_daje_potwierdzona_a_anulowanie_zachowuje_rekord(self):
        rezerwacja = zapisz_rezerwacje(
            zapisz_seans(zapisz_film(), przyszly_seans(2)),
            zapisz_uzytkownika("anna"),
            ilosc_miejsc=2,
        )

        odczytana = Rezerwacja.objects.get(pk=rezerwacja.pk)
        self.assertEqual(odczytana.status, Rezerwacja.Status.POTWIERDZONA)

        odczytana.status = Rezerwacja.Status.ANULOWANA
        odczytana.full_clean()
        odczytana.save()

        po_zmianie = Rezerwacja.objects.get(pk=rezerwacja.pk)
        self.assertEqual(po_zmianie.status, Rezerwacja.Status.ANULOWANA)
        self.assertEqual(po_zmianie.pk, rezerwacja.pk)
        self.assertEqual(Rezerwacja.objects.count(), 1)

    def test_nieznany_status_nie_przechodzi_full_clean(self):
        rezerwacja = Rezerwacja(
            seans=zapisz_seans(zapisz_film(), przyszly_seans(2)),
            uzytkownik=zapisz_uzytkownika("anna"),
            ilosc_miejsc=1,
            status="nieznany",
        )
        with self.assertRaises(ValidationError) as ctx:
            rezerwacja.full_clean()
        self.assertIn("status", ctx.exception.message_dict)

    def test_zapis_nieznanego_statusu_narusza_ograniczenie_bazy(self):
        rezerwacja = Rezerwacja(
            seans=zapisz_seans(zapisz_film(), przyszly_seans(2)),
            uzytkownik=zapisz_uzytkownika("anna"),
            ilosc_miejsc=1,
            status="nieznany",
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                rezerwacja.save()
        self.assertEqual(Rezerwacja.objects.count(), 0)

    def test_kwota_grosze_bierze_aktualna_cene_seansu(self):
        seans = zapisz_seans(
            zapisz_film(),
            przyszly_seans(2),
            cena_grosze=2499,
        )
        rezerwacja = zapisz_rezerwacje(
            seans,
            zapisz_uzytkownika("anna"),
            ilosc_miejsc=2,
        )

        odczytana = Rezerwacja.objects.get(pk=rezerwacja.pk)
        self.assertEqual(odczytana.kwota_grosze, 4998)

        seans.cena_grosze = 2000
        seans.save()
        po_zmianie = Rezerwacja.objects.get(pk=rezerwacja.pk)
        self.assertEqual(po_zmianie.kwota_grosze, 4000)
        self.assertFalse(
            any(
                pole.name in {"kwota_grosze", "cena_grosze"}
                for pole in Rezerwacja._meta.fields
            )
        )
        with connection.cursor() as cursor:
            opisy = connection.introspection.get_table_description(
                cursor, "reservations_rezerwacja"
            )
        kolumny = {opis.name for opis in opisy}
        self.assertEqual(
            kolumny,
            {"id", "ilosc_miejsc", "seans_id", "status", "uzytkownik_id"},
        )

    def test_usuniecie_przyszlego_seansu_usuwa_rezerwacje_obu_statusow(self):
        film = zapisz_film()
        usuwany = zapisz_seans(film, przyszly_seans(2), cena_grosze=2499)
        zostaje = zapisz_seans(film, przyszly_seans(5), cena_grosze=1800)
        self.assertGreater(usuwany.czas_rozpoczecia, timezone.now())
        anna = zapisz_uzytkownika("anna")
        bartek = zapisz_uzytkownika("bartek")
        potwierdzona = zapisz_rezerwacje(usuwany, anna, ilosc_miejsc=2)
        anulowana = zapisz_rezerwacje(
            usuwany,
            anna,
            ilosc_miejsc=1,
            status=Rezerwacja.Status.ANULOWANA,
        )
        obca = zapisz_rezerwacje(zostaje, bartek, ilosc_miejsc=3)
        seans_id = usuwany.pk

        usuwany.delete()

        self.assertFalse(Seans.objects.filter(pk=seans_id).exists())
        self.assertFalse(Rezerwacja.objects.filter(pk=potwierdzona.pk).exists())
        self.assertFalse(Rezerwacja.objects.filter(pk=anulowana.pk).exists())
        self.assertTrue(get_user_model().objects.filter(pk=anna.pk).exists())
        self.assertTrue(get_user_model().objects.filter(pk=bartek.pk).exists())
        self.assertTrue(Film.objects.filter(pk=film.pk).exists())
        self.assertTrue(Seans.objects.filter(pk=zostaje.pk).exists())
        self.assertEqual(Rezerwacja.objects.get(pk=obca.pk).seans, zostaje)

    def test_usuniecie_konta_usuwa_rezerwacje_obu_statusow(self):
        film = zapisz_film()
        seans = zapisz_seans(film, przyszly_seans(4), cena_grosze=2499)
        self.assertGreater(seans.czas_rozpoczecia, timezone.now())
        anna = zapisz_uzytkownika("anna")
        bartek = zapisz_uzytkownika("bartek")
        potwierdzona = zapisz_rezerwacje(seans, anna, ilosc_miejsc=2)
        anulowana = zapisz_rezerwacje(
            seans,
            anna,
            ilosc_miejsc=1,
            status=Rezerwacja.Status.ANULOWANA,
        )
        obca = zapisz_rezerwacje(seans, bartek, ilosc_miejsc=1)
        uzytkownik_id = anna.pk

        anna.delete()

        self.assertFalse(
            get_user_model().objects.filter(pk=uzytkownik_id).exists()
        )
        self.assertFalse(Rezerwacja.objects.filter(pk=potwierdzona.pk).exists())
        self.assertFalse(Rezerwacja.objects.filter(pk=anulowana.pk).exists())
        zostawiony = Seans.objects.get(pk=seans.pk)
        self.assertEqual(zostawiony.film, film)
        zostawiona = Rezerwacja.objects.get(pk=obca.pk)
        self.assertEqual(zostawiona.uzytkownik, bartek)
        self.assertEqual(zostawiona.seans, seans)
        self.assertEqual(zostawiona.status, Rezerwacja.Status.POTWIERDZONA)
