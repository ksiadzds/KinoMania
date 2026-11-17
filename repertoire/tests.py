import re
import threading
from datetime import date, datetime, timedelta, timezone as dt_timezone
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError
from django.db import IntegrityError, OperationalError, connection, transaction
from django.db.models import ProtectedError
from django.test import TestCase, TransactionTestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import localize
from django.utils.timezone import template_localtime
from psycopg.errors import LockNotAvailable

from catalog.models import Film
from repertoire.admin import SeansAdmin
from repertoire.models import Seans
from repertoire.zajetosc import policz_zajete_miejsca
from reservations.models import Rezerwacja

STREFA_WARSZAWA = ZoneInfo("Europe/Warsaw")


def swiadomy(rok, miesiac, dzien, godzina, minuta):
    return timezone.make_aware(
        datetime(rok, miesiac, dzien, godzina, minuta),
        timezone.get_current_timezone(),
    )


def poczatek_dnia(rok, miesiac, dzien):
    return datetime(rok, miesiac, dzien, tzinfo=timezone.get_current_timezone())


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


def zapisz_seans(
    film, czas_rozpoczecia, ilosc_miejsc=80, cena_grosze=2499, numer_sali=1
):
    seans = Seans(
        film=film,
        czas_rozpoczecia=czas_rozpoczecia,
        ilosc_miejsc=ilosc_miejsc,
        cena_grosze=cena_grosze,
        numer_sali=numer_sali,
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
            numer_sali=1,
            ilosc_miejsc=80,
            cena_grosze=2499,
        )
        with self.assertRaises(ValidationError) as ctx:
            seans.full_clean()
        self.assertIn("film", ctx.exception.message_dict)

    def test_zapis_bez_filmu_narusza_ograniczenie_bazy(self):
        seans = Seans(
            czas_rozpoczecia=swiadomy(2026, 11, 16, 18, 0),
            numer_sali=1,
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
            numer_sali=1,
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
            numer_sali=1,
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
            numer_sali=1,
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
            numer_sali=1,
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
            numer_sali=1,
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
            numer_sali=1,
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


def konto_personelu(nazwa, kody):
    uzytkownik = get_user_model().objects.create_user(
        username=nazwa,
        password="haslo-testowe-k06",
    )
    uzytkownik.is_staff = True
    uzytkownik.save(update_fields=["is_staff"])
    if kody:
        uzytkownik.user_permissions.set(
            Permission.objects.filter(codename__in=list(kody))
        )
    return uzytkownik


def konto_zwykle(nazwa):
    return get_user_model().objects.create_user(
        username=nazwa,
        password="haslo-testowe-k06",
    )


def zapisz_rezerwacje_seansu(seans, username, ilosc_miejsc, status=None):
    uzytkownik = get_user_model().objects.create_user(
        username=username,
        password="haslo-testowe-k06",
    )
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


def dane_formularza_seansu(seans, **nadpisania):
    lokalny = timezone.localtime(seans.czas_rozpoczecia)
    dane = {
        "film": str(seans.film_id),
        "czas_rozpoczecia_0": lokalny.strftime("%d.%m.%Y"),
        "czas_rozpoczecia_1": lokalny.strftime("%H:%M:%S"),
        "ilosc_miejsc": str(seans.ilosc_miejsc),
        "cena_zl": f"{seans.cena_grosze // 100},{seans.cena_grosze % 100:02d}",
        "numer_sali": str(seans.numer_sali),
        "_save": "Zapisz",
    }
    for klucz, wartosc in nadpisania.items():
        dane[klucz] = str(wartosc)
    return dane


def html_wynikow(odpowiedz):
    html = odpowiedz.content.decode()
    poczatek = html.find('id="result_list"')
    if poczatek < 0:
        return ""
    koniec = html.find("changelist-footer", poczatek)
    if koniec < 0:
        return html[poczatek:]
    return html[poczatek:koniec]


def tekst_komorki(wiersz, pole):
    dopasowanie = re.search(
        rf'class="field-{re.escape(pole)}(?: [^"]*)?">(.*?)</t[dh]>',
        wiersz,
        flags=re.S,
    )
    if dopasowanie is None:
        return ""
    return re.sub(r"<[^>]+>", "", dopasowanie.group(1)).strip()


def wiersz_filmu(odpowiedz, tytul):
    for kawalek in html_wynikow(odpowiedz).split("<tr"):
        if tekst_komorki(kawalek, "film") == tytul:
            return kawalek
    return ""


def tekst_daty(wartosc):
    return localize(template_localtime(wartosc))


class AdminSeansowTests(TestCase):
    def setUp(self):
        self.personel = konto_personelu(
            "bileter",
            ["add_seans", "change_seans", "view_seans"],
        )
        self.client.force_login(self.personel)

    def test_pracownik_bez_superusera_dodaje_i_edytuje_seans(self):
        self.assertFalse(self.personel.is_superuser)
        film = zapisz_film(tytul="Latarnia", czas_trwania_minut=100)

        dodanie = self.client.post(
            reverse("admin:repertoire_seans_add"),
            {
                "film": str(film.pk),
                "czas_rozpoczecia_0": "01.12.2026",
                "czas_rozpoczecia_1": "16:30:00",
                "ilosc_miejsc": "40",
                "cena_zl": "15,00",
                "numer_sali": "1",
                "_save": "Zapisz",
            },
        )

        self.assertRedirects(dodanie, reverse("admin:repertoire_seans_changelist"))
        seans = Seans.objects.get()
        self.assertEqual(seans.film, film)
        self.assertEqual(seans.ilosc_miejsc, 40)
        self.assertEqual(seans.cena_grosze, 1500)
        self.assertEqual(seans.numer_sali, 1)
        self.assertEqual(
            timezone.localtime(seans.czas_rozpoczecia),
            swiadomy(2026, 12, 1, 16, 30),
        )

        edycja = self.client.post(
            reverse("admin:repertoire_seans_change", args=[seans.pk]),
            dane_formularza_seansu(seans, cena_zl="16,00", ilosc_miejsc=30),
        )

        self.assertRedirects(edycja, reverse("admin:repertoire_seans_changelist"))
        seans.refresh_from_db()
        self.assertEqual(seans.cena_grosze, 1600)
        self.assertEqual(seans.ilosc_miejsc, 30)
        self.assertEqual(seans.film, film)

    def test_lista_pokazuje_powiazane_dane_i_zajetosc_piec(self):
        latarnia = zapisz_film(tytul="Latarnia", czas_trwania_minut=110)
        most = zapisz_film(tytul="Most", czas_trwania_minut=90)
        pusty_film = zapisz_film(tytul="Cisza", czas_trwania_minut=80)
        seans_a = zapisz_seans(
            latarnia,
            swiadomy(2026, 11, 20, 18, 0),
            ilosc_miejsc=8,
            cena_grosze=2499,
        )
        seans_b = zapisz_seans(
            most,
            swiadomy(2026, 11, 21, 18, 0),
            ilosc_miejsc=8,
            cena_grosze=1000,
        )
        seans_c = zapisz_seans(
            pusty_film,
            swiadomy(2026, 11, 22, 18, 0),
            ilosc_miejsc=8,
            cena_grosze=500,
        )
        zapisz_rezerwacje_seansu(seans_a, "anna", 3)
        zapisz_rezerwacje_seansu(seans_a, "bartek", 2)
        zapisz_rezerwacje_seansu(
            seans_a,
            "celina",
            4,
            status=Rezerwacja.Status.ANULOWANA,
        )
        zapisz_rezerwacje_seansu(seans_b, "dawid", 1)
        zapisz_rezerwacje_seansu(
            seans_c,
            "ewa",
            4,
            status=Rezerwacja.Status.ANULOWANA,
        )

        odpowiedz = self.client.get(reverse("admin:repertoire_seans_changelist"))

        self.assertEqual(odpowiedz.status_code, 200)
        wiersz_a = wiersz_filmu(odpowiedz, "Latarnia")
        self.assertEqual(
            tekst_komorki(wiersz_a, "czas_rozpoczecia"),
            tekst_daty(seans_a.czas_rozpoczecia),
        )
        self.assertEqual(tekst_komorki(wiersz_a, "koniec"), tekst_daty(seans_a.czas_zakonczenia))
        self.assertEqual(tekst_komorki(wiersz_a, "ilosc_miejsc"), "8")
        self.assertEqual(tekst_komorki(wiersz_a, "zajete_miejsca"), "5")
        self.assertEqual(tekst_komorki(wiersz_a, "cena"), "24,99 zł")
        self.assertEqual(tekst_komorki(wiersz_filmu(odpowiedz, "Most"), "zajete_miejsca"), "1")
        self.assertEqual(tekst_komorki(wiersz_filmu(odpowiedz, "Cisza"), "zajete_miejsca"), "0")
        self.assertEqual(policz_zajete_miejsca(seans_a.pk), 5)

    def test_lista_nie_wykonuje_osobnego_zapytania_zajetosci_na_wiersz(self):
        film = zapisz_film(tytul="Latarnia")
        seans = zapisz_seans(film, swiadomy(2026, 11, 20, 18, 0))
        zapisz_rezerwacje_seansu(seans, "anna", 1)
        adres = reverse("admin:repertoire_seans_changelist")
        self.client.get(adres)

        with CaptureQueriesContext(connection) as przy_jednym:
            self.assertEqual(self.client.get(adres).status_code, 200)
        for numer in (2, 3):
            kolejny = zapisz_seans(
                film,
                swiadomy(2026, 11, 20, 18, 0) + timedelta(days=numer),
            )
            zapisz_rezerwacje_seansu(kolejny, f"widz-{numer}", 1)
        with CaptureQueriesContext(connection) as przy_trzech:
            self.assertEqual(self.client.get(adres).status_code, 200)

        def o_rezerwacjach(kontekst):
            return [
                zapytanie
                for zapytanie in kontekst.captured_queries
                if "reservations_rezerwacja" in zapytanie["sql"]
            ]

        self.assertEqual(
            len(przy_jednym.captured_queries),
            len(przy_trzech.captured_queries),
        )
        self.assertEqual(
            len(o_rezerwacjach(przy_jednym)),
            len(o_rezerwacjach(przy_trzech)),
        )
        self.assertTrue(
            any("SUM(" in zapytanie["sql"].upper() for zapytanie in o_rezerwacjach(przy_trzech))
        )

    def test_wyszukiwanie_tytulu_zostawia_tylko_pasujacy_seans(self):
        latarnia = zapisz_film(tytul="Latarnia")
        most = zapisz_film(tytul="Most")
        zapisz_seans(latarnia, swiadomy(2026, 11, 20, 18, 0))
        zapisz_seans(most, swiadomy(2026, 11, 21, 18, 0))

        pasujace = self.client.get(
            reverse("admin:repertoire_seans_changelist"),
            {"q": "Latarnia"},
        )
        brak = self.client.get(
            reverse("admin:repertoire_seans_changelist"),
            {"q": "Brak"},
        )

        self.assertIn("Latarnia", html_wynikow(pasujace))
        self.assertNotIn("Most", html_wynikow(pasujace))
        self.assertNotIn("Latarnia", html_wynikow(brak))
        self.assertNotIn("Most", html_wynikow(brak))

    def test_filtr_filmu_zostawia_tylko_pasujacy_seans(self):
        latarnia = zapisz_film(tytul="Latarnia")
        most = zapisz_film(tytul="Most")
        zapisz_seans(latarnia, swiadomy(2026, 11, 20, 18, 0))
        zapisz_seans(most, swiadomy(2026, 11, 21, 18, 0))

        odpowiedz = self.client.get(
            reverse("admin:repertoire_seans_changelist"),
            {"film__id__exact": latarnia.pk},
        )

        self.assertIn("Latarnia", html_wynikow(odpowiedz))
        self.assertNotIn("Most", html_wynikow(odpowiedz))

    def test_filtr_daty_zostawia_tylko_pasujacy_seans(self):
        self.assertEqual(timezone.get_current_timezone_name(), "Europe/Warsaw")
        poczatek = poczatek_dnia(2026, 11, 20)
        koniec = poczatek_dnia(2026, 11, 21)
        self.assertEqual(poczatek.utcoffset(), timedelta(hours=1))
        self.assertEqual(koniec.utcoffset(), timedelta(hours=1))
        zapisz_seans(
            zapisz_film(tytul="Przed zakresem"),
            swiadomy(2026, 11, 19, 23, 30),
        )
        zapisz_seans(zapisz_film(tytul="Początek zakresu"), poczatek)
        zapisz_seans(
            zapisz_film(tytul="Wczesny seans"),
            swiadomy(2026, 11, 20, 0, 30),
        )
        zapisz_seans(zapisz_film(tytul="Następny dzień"), koniec)

        odpowiedz = self.client.get(
            reverse("admin:repertoire_seans_changelist"),
            {
                "czas_rozpoczecia__gte": poczatek.isoformat(),
                "czas_rozpoczecia__lt": koniec.isoformat(),
            },
        )

        wyniki = html_wynikow(odpowiedz)
        self.assertIn("Początek zakresu", wyniki)
        self.assertIn("Wczesny seans", wyniki)
        self.assertNotIn("Przed zakresem", wyniki)
        self.assertNotIn("Następny dzień", wyniki)

    def test_formularz_seansu_nie_ma_inline_rezerwacji(self):
        film = zapisz_film()
        seans = zapisz_seans(film, swiadomy(2026, 11, 20, 18, 0))

        dodanie = self.client.get(reverse("admin:repertoire_seans_add"))
        edycja = self.client.get(reverse("admin:repertoire_seans_change", args=[seans.pk]))

        for odpowiedz in (dodanie, edycja):
            self.assertEqual(odpowiedz.status_code, 200)
            self.assertNotContains(odpowiedz, "rezerwacje-TOTAL_FORMS")

    def test_pojemnosc_ponizej_zajetosci_zostaje_odrzucona_a_rowna_przechodzi(self):
        film = zapisz_film(tytul="Latarnia")
        seans = zapisz_seans(
            film,
            swiadomy(2026, 11, 20, 18, 0),
            ilosc_miejsc=8,
            cena_grosze=2499,
        )
        zapisz_rezerwacje_seansu(seans, "anna", 3)
        zapisz_rezerwacje_seansu(seans, "bartek", 2)
        zapisz_rezerwacje_seansu(
            seans,
            "celina",
            4,
            status=Rezerwacja.Status.ANULOWANA,
        )
        adres = reverse("admin:repertoire_seans_change", args=[seans.pk])

        with CaptureQueriesContext(connection) as zapytania:
            odrzucone = self.client.post(
                adres,
                dane_formularza_seansu(seans, ilosc_miejsc=4),
            )

        self.assertEqual(odrzucone.status_code, 200)
        self.assertContains(
            odrzucone,
            "Nie można ustawić pojemności na 4. Na ten seans zarezerwowano już 5 miejsc.",
        )
        seans.refresh_from_db()
        self.assertEqual(seans.ilosc_miejsc, 8)
        sql = [zapytanie["sql"] for zapytanie in zapytania.captured_queries]
        indeks_blokady = next(
            indeks for indeks, tekst in enumerate(sql) if "FOR UPDATE" in tekst.upper()
        )
        self.assertTrue(
            any(
                "SUM(" in tekst.upper() and "reservations_rezerwacja" in tekst
                for tekst in sql[indeks_blokady + 1 :]
            )
        )

        zapisane = self.client.post(adres, dane_formularza_seansu(seans, ilosc_miejsc=5))

        self.assertRedirects(zapisane, reverse("admin:repertoire_seans_changelist"))
        seans.refresh_from_db()
        self.assertEqual(seans.ilosc_miejsc, 5)

    def test_pusty_seans_odrzuca_pojemnosc_zero_i_przyjmuje_jeden(self):
        film = zapisz_film()
        seans = zapisz_seans(film, swiadomy(2026, 11, 20, 18, 0), ilosc_miejsc=8)
        adres = reverse("admin:repertoire_seans_change", args=[seans.pk])

        odrzucone = self.client.post(adres, dane_formularza_seansu(seans, ilosc_miejsc=0))

        self.assertEqual(odrzucone.status_code, 200)
        seans.refresh_from_db()
        self.assertEqual(seans.ilosc_miejsc, 8)

        zapisane = self.client.post(adres, dane_formularza_seansu(seans, ilosc_miejsc=1))

        self.assertRedirects(zapisane, reverse("admin:repertoire_seans_changelist"))
        seans.refresh_from_db()
        self.assertEqual(seans.ilosc_miejsc, 1)

    def test_zapis_uwzglednia_zajetosc_z_chwili_posta_a_nie_z_formularza(self):
        film = zapisz_film()
        seans = zapisz_seans(film, swiadomy(2026, 11, 20, 18, 0), ilosc_miejsc=8)
        zapisz_rezerwacje_seansu(seans, "anna", 3)
        adres = reverse("admin:repertoire_seans_change", args=[seans.pk])
        self.assertEqual(self.client.get(adres).status_code, 200)
        zapisz_rezerwacje_seansu(seans, "bartek", 3)
        self.assertEqual(policz_zajete_miejsca(seans.pk), 6)

        odpowiedz = self.client.post(adres, dane_formularza_seansu(seans, ilosc_miejsc=5))

        self.assertEqual(odpowiedz.status_code, 200)
        self.assertContains(
            odpowiedz,
            "Nie można ustawić pojemności na 5. Na ten seans zarezerwowano już 6 miejsc.",
        )
        seans.refresh_from_db()
        self.assertEqual(seans.ilosc_miejsc, 8)

    def test_usuniety_seans_przed_blokada_daje_komunikat_i_nie_powstaje_ponownie(self):
        film = zapisz_film(tytul="Latarnia")
        seans = zapisz_seans(film, swiadomy(2026, 11, 20, 18, 0), ilosc_miejsc=8)
        seans_id = seans.pk
        oryginalne_pobranie = SeansAdmin.get_object

        def pobierz_i_usun(admin_self, request, object_id, from_field=None):
            obiekt = oryginalne_pobranie(admin_self, request, object_id, from_field)
            Seans.objects.filter(pk=seans_id).delete()
            return obiekt

        with patch.object(SeansAdmin, "get_object", pobierz_i_usun):
            odpowiedz = self.client.post(
                reverse("admin:repertoire_seans_change", args=[seans_id]),
                dane_formularza_seansu(seans, ilosc_miejsc=8),
            )

        self.assertEqual(odpowiedz.status_code, 200)
        self.assertContains(odpowiedz, "Ten seans został już usunięty.")
        self.assertFalse(Seans.objects.filter(pk=seans_id).exists())
        self.assertEqual(Seans.objects.count(), 0)
        self.assertTrue(Film.objects.filter(pk=film.pk).exists())

    def test_personel_katalogu_nie_widzi_seansow_i_nie_zmienia_danych(self):
        film = zapisz_film(tytul="Latarnia")
        seans = zapisz_seans(film, swiadomy(2026, 11, 20, 18, 0), ilosc_miejsc=8)
        katalog = konto_personelu("katalog", [])
        katalog.user_permissions.set(
            Permission.objects.filter(content_type__app_label="catalog")
        )
        self.client.force_login(katalog)

        indeks = self.client.get(reverse("admin:index"))
        self.assertEqual(indeks.status_code, 200)
        self.assertContains(indeks, "/admin/catalog/film/")
        self.assertNotContains(indeks, "/admin/repertoire/seans/")
        self.assertNotContains(indeks, "/admin/reservations/rezerwacja/")

        for nazwa in (
            "admin:repertoire_seans_changelist",
            "admin:repertoire_seans_add",
        ):
            with self.subTest(nazwa=nazwa):
                self.assertEqual(self.client.get(reverse(nazwa)).status_code, 403)
        self.assertEqual(
            self.client.get(
                reverse("admin:repertoire_seans_change", args=[seans.pk])
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                reverse("admin:repertoire_seans_add"),
                {
                    "film": str(film.pk),
                    "czas_rozpoczecia_0": "01.12.2026",
                    "czas_rozpoczecia_1": "16:30:00",
                    "ilosc_miejsc": "10",
                    "cena_zl": "1,00",
                    "numer_sali": "1",
                    "_save": "Zapisz",
                },
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                reverse("admin:repertoire_seans_change", args=[seans.pk]),
                dane_formularza_seansu(seans, ilosc_miejsc=4),
            ).status_code,
            403,
        )
        self.assertEqual(Seans.objects.count(), 1)
        seans.refresh_from_db()
        self.assertEqual(seans.ilosc_miejsc, 8)

    def test_zwykly_uzytkownik_trafia_na_logowanie_admina(self):
        film = zapisz_film(tytul="Latarnia")
        seans = zapisz_seans(film, swiadomy(2026, 11, 20, 18, 0))
        self.client.force_login(konto_zwykle("widz"))

        for nazwa, args in (
            ("admin:repertoire_seans_changelist", []),
            ("admin:repertoire_seans_add", []),
            ("admin:repertoire_seans_change", [seans.pk]),
        ):
            with self.subTest(nazwa=nazwa):
                odpowiedz = self.client.get(reverse(nazwa, args=args))
                self.assertEqual(odpowiedz.status_code, 302)
                self.assertIn("/admin/login/", odpowiedz.url)
                self.assertNotContains(odpowiedz, "Latarnia", status_code=302)
        seans.refresh_from_db()
        self.assertEqual(seans.film, film)

    def test_usuniecie_seansu_w_adminie_usuwa_rezerwacje_kaskadowo(self):
        film = zapisz_film()
        seans = zapisz_seans(film, swiadomy(2026, 11, 20, 18, 0))
        rezerwacja = zapisz_rezerwacje_seansu(seans, "anna", 2)
        seans_id = seans.pk
        rezerwacja_id = rezerwacja.pk

        bez_uprawnienia = self.client.post(
            reverse("admin:repertoire_seans_delete", args=[seans_id]),
            {"post": "yes"},
        )
        self.assertEqual(bez_uprawnienia.status_code, 403)
        self.assertTrue(Seans.objects.filter(pk=seans_id).exists())
        self.assertTrue(Rezerwacja.objects.filter(pk=rezerwacja_id).exists())

        self.client.force_login(
            konto_personelu(
                "kasjer",
                [
                    "view_seans",
                    "change_seans",
                    "delete_seans",
                    "delete_rezerwacja",
                ],
            )
        )
        usuniecie = self.client.post(
            reverse("admin:repertoire_seans_delete", args=[seans_id]),
            {"post": "yes"},
        )

        self.assertRedirects(usuniecie, reverse("admin:repertoire_seans_changelist"))
        self.assertFalse(Seans.objects.filter(pk=seans_id).exists())
        self.assertFalse(Rezerwacja.objects.filter(pk=rezerwacja_id).exists())
        self.assertTrue(Film.objects.filter(pk=film.pk).exists())


class BlokadaSeansuTests(TransactionTestCase):
    def test_drugie_polaczenie_nie_dostaje_wiersza_dopoki_pierwsza_transakcja_trwa(self):
        """Dwa osobne połączenia PostgreSQL.

        Pierwsze woła zajete_miejsca_po_blokadzie() i trzyma transakcję.
        Drugie select_for_update(nowait=True) dostaje błąd blokady. Po
        zakończeniu pierwszej transakcji drugie połączenie bierze ten sam
        wiersz.

        Test potwierdza blokadę wiersza między połączeniami. Nie wysyła
        dwóch równoległych żądań HTTP i nie odtwarza wyścigu rezerwacji z K12.
        """
        self.assertEqual(connection.vendor, "postgresql")
        film = zapisz_film()
        seans = zapisz_seans(film, swiadomy(2026, 11, 20, 18, 0), ilosc_miejsc=8)
        zapisz_rezerwacje_seansu(seans, "anna", 3)
        trzymaj = threading.Event()
        puszczaj = threading.Event()
        wynik = {}

        def trzyma_blokade():
            from django.db import close_old_connections

            close_old_connections()
            try:
                with transaction.atomic():
                    from repertoire.zajetosc import zajete_miejsca_po_blokadzie

                    wynik["zajete"] = zajete_miejsca_po_blokadzie(seans.pk)
                    wynik["pid"] = connection.connection.info.backend_pid
                    trzymaj.set()
                    if not puszczaj.wait(timeout=10):
                        wynik["timeout"] = True
            except Exception as exc:
                wynik["blad"] = exc
                trzymaj.set()
            finally:
                connection.close()

        watek = threading.Thread(target=trzyma_blokade)
        watek.start()
        self.assertTrue(trzymaj.wait(timeout=10))
        try:
            if "blad" in wynik:
                raise wynik["blad"]
            with self.assertRaises(OperationalError) as zlapany:
                with transaction.atomic():
                    Seans.objects.select_for_update(nowait=True).get(pk=seans.pk)
            self.assertIsInstance(zlapany.exception.__cause__, LockNotAvailable)
        finally:
            puszczaj.set()
            watek.join(timeout=10)

        self.assertFalse(watek.is_alive())
        self.assertNotIn("timeout", wynik)
        self.assertNotIn("blad", wynik)
        self.assertEqual(wynik["zajete"], 3)
        self.assertNotEqual(wynik["pid"], connection.connection.info.backend_pid)
        with transaction.atomic():
            odblokowany = Seans.objects.select_for_update(nowait=True).get(pk=seans.pk)
        self.assertEqual(odblokowany.pk, seans.pk)


def _kolumny_seansu():
    with connection.cursor() as cursor:
        opisy = connection.introspection.get_table_description(
            cursor, "repertoire_seans"
        )
    return {opis.name for opis in opisy}


def _wiersze_seansow():
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT id, film_id, czas_rozpoczecia, ilosc_miejsc, cena_grosze
            FROM repertoire_seans
            ORDER BY id
            """
        )
        return cursor.fetchall()


class SchematSaliTests(TestCase):
    def test_pusta_baza_testowa_ma_migracje_sali(self):
        from django.db.migrations.recorder import MigrationRecorder

        zastosowane = MigrationRecorder(connection).applied_migrations()
        self.assertIn(("repertoire", "0003_przerwij_gdy_sa_seanse"), zastosowane)
        self.assertIn(("repertoire", "0004_seans_numer_sali"), zastosowane)

    def test_straznik_nie_miesza_schematu_z_dodaniem_pola(self):
        from importlib import import_module

        from django.db import migrations

        straznik = import_module(
            "repertoire.migrations.0003_przerwij_gdy_sa_seanse"
        )
        sala = import_module("repertoire.migrations.0004_seans_numer_sali")

        self.assertTrue(
            all(
                isinstance(operacja, migrations.RunPython)
                for operacja in straznik.Migration.operations
            )
        )
        dodanie = next(
            operacja
            for operacja in sala.Migration.operations
            if getattr(operacja, "name", None) == "numer_sali"
        )
        self.assertFalse(dodanie.preserve_default)
        self.assertFalse(Seans._meta.get_field("numer_sali").has_default())

    def test_check_pojemnosci_ceny_i_sali_zostaje_w_bazie(self):
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT column_default, is_nullable
                FROM information_schema.columns
                WHERE table_schema = current_schema()
                  AND table_name = 'repertoire_seans'
                  AND column_name = 'numer_sali'
                """
            )
            domyslna, czy_null = cursor.fetchone()
            cursor.execute(
                """
                SELECT conname
                FROM pg_constraint
                WHERE conname IN (
                    'repertoire_seans_ilosc_miejsc_gte_1',
                    'repertoire_seans_cena_grosze_gte_0',
                    'repertoire_seans_numer_sali_dozwolony'
                )
                """
            )
            nazwy = {wiersz[0] for wiersz in cursor.fetchall()}

        self.assertIsNone(domyslna)
        self.assertEqual(czy_null, "NO")
        self.assertEqual(
            nazwy,
            {
                "repertoire_seans_ilosc_miejsc_gte_1",
                "repertoire_seans_cena_grosze_gte_0",
                "repertoire_seans_numer_sali_dozwolony",
            },
        )

    def test_sale_1_2_i_3_przechodza_zapis(self):
        film = zapisz_film()
        zapisane = [
            zapisz_seans(film, swiadomy(2026, 11, 16, 18, 0), numer_sali=numer)
            for numer in (1, 2, 3)
        ]

        self.assertEqual(
            [Seans.objects.get(pk=seans.pk).numer_sali for seans in zapisane],
            [1, 2, 3],
        )

    def test_brak_sali_nie_przechodzi_full_clean_ani_zapisu(self):
        seans = Seans(
            film=zapisz_film(),
            czas_rozpoczecia=swiadomy(2026, 11, 16, 18, 0),
            ilosc_miejsc=80,
            cena_grosze=2499,
        )

        with self.assertRaises(ValidationError) as ctx:
            seans.full_clean()
        self.assertIn("numer_sali", ctx.exception.message_dict)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                seans.save()
        self.assertEqual(Seans.objects.count(), 0)

    def test_sala_0_i_4_nie_przechodza_full_clean_ani_zapisu(self):
        film = zapisz_film()
        for numer in (0, 4):
            with self.subTest(numer_sali=numer):
                seans = Seans(
                    film=film,
                    czas_rozpoczecia=swiadomy(2026, 11, 16, 18, 0),
                    ilosc_miejsc=80,
                    cena_grosze=2499,
                    numer_sali=numer,
                )
                with self.assertRaises(ValidationError) as ctx:
                    seans.full_clean()
                self.assertIn("numer_sali", ctx.exception.message_dict)
                with self.assertRaises(IntegrityError):
                    with transaction.atomic():
                        seans.save()
                self.assertEqual(Seans.objects.count(), 0)


class MigracjaNumeruSaliTests(TransactionTestCase):
    def test_migracja_przerywa_przy_istniejacych_seansach_i_nie_zmienia_danych(self):
        from django.db.migrations.executor import MigrationExecutor
        from django.db.migrations.recorder import MigrationRecorder

        self.assertEqual(connection.vendor, "postgresql")
        executor = MigrationExecutor(connection)
        try:
            executor.migrate([("repertoire", "0002_admin_labels")])
            executor.loader.build_graph()
            film = zapisz_film(tytul="Przed salą")
            stary_model = executor.loader.project_state(
                ("repertoire", "0002_admin_labels")
            ).apps.get_model("repertoire", "Seans")
            utworzony = stary_model.objects.create(
                film_id=film.pk,
                czas_rozpoczecia=swiadomy(2026, 11, 16, 18, 0),
                ilosc_miejsc=40,
                cena_grosze=2499,
            )
            przed = _wiersze_seansow()

            self.assertEqual(len(przed), 1)
            self.assertNotIn("numer_sali", _kolumny_seansu())
            with self.assertRaises(RuntimeError) as ctx:
                executor.loader.build_graph()
                executor.migrate([("repertoire", "0003_przerwij_gdy_sa_seanse")])

            komunikat = str(ctx.exception)
            self.assertIn("nie jest pusta", komunikat)
            self.assertIn("Uzgodnij numery sal", komunikat)
            self.assertEqual(_wiersze_seansow(), przed)
            self.assertEqual(przed[0][0], utworzony.pk)
            self.assertEqual(przed[0][1], film.pk)
            self.assertEqual(przed[0][3], 40)
            self.assertEqual(przed[0][4], 2499)
            self.assertNotIn("numer_sali", _kolumny_seansu())
            zastosowane = MigrationRecorder(connection).applied_migrations()
            self.assertNotIn(("repertoire", "0003_przerwij_gdy_sa_seanse"), zastosowane)
            self.assertNotIn(("repertoire", "0004_seans_numer_sali"), zastosowane)
        finally:
            connection.rollback()
            with connection.cursor() as cursor:
                cursor.execute("DELETE FROM repertoire_seans")
            przywroc = MigrationExecutor(connection)
            przywroc.migrate(przywroc.loader.graph.leaf_nodes())

    def test_istniejacy_film_dostaje_czy_archiwum_false(self):
        from django.db.migrations.executor import MigrationExecutor

        self.assertEqual(connection.vendor, "postgresql")
        try:
            MigrationExecutor(connection).migrate(
                [("repertoire", "0003_przerwij_gdy_sa_seanse")]
            )
            executor = MigrationExecutor(connection)
            executor.migrate(
                [("catalog", "0004_optional_poster_and_genre_dictionary")]
            )
            historyczny = executor.loader.project_state(
                ("catalog", "0004_optional_poster_and_genre_dictionary")
            ).apps.get_model("catalog", "Film")
            film = historyczny.objects.create(
                tytul="Przed archiwum",
                opis="Opis filmu sprzed flagi.",
                data_premiery=date(2020, 1, 1),
                czas_trwania_minut=90,
                plakat="",
                zwiastun_url="",
            )
            film_id = film.pk

            MigrationExecutor(connection).migrate(
                [("catalog", "0005_film_czy_archiwum")]
            )
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT czy_archiwum FROM catalog_film WHERE id = %s",
                    [film_id],
                )
                (flaga,) = cursor.fetchone()
            self.assertIs(flaga, False)
        finally:
            connection.rollback()
            MigrationExecutor(connection).migrate(
                MigrationExecutor(connection).loader.graph.leaf_nodes()
            )
