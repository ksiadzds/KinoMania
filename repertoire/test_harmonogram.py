import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone as dt_timezone
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import close_old_connections, connection, transaction
from django.test import TestCase, TransactionTestCase
from django.urls import reverse
from django.utils import timezone

from catalog.admin import FilmAdminForm
from catalog.models import Film
from repertoire.harmonogram import (
    sprawdz_film,
    zablokuj_harmonogram,
    zapisz_seans_w_harmonogramie,
)
from repertoire.kwoty import formatuj_kwote, grosze_na_zlote, zlote_na_grosze
from repertoire.models import Seans
from repertoire.tests import (
    dane_formularza_seansu,
    konto_personelu,
    swiadomy,
    tekst_komorki,
    wiersz_filmu,
    zapisz_film,
    zapisz_rezerwacje_seansu,
    zapisz_seans,
)

UPRAWNIENIA = ["add_seans", "change_seans", "view_seans"]


def utc(rok, miesiac, dzien, godzina, minuta):
    return datetime(rok, miesiac, dzien, godzina, minuta, tzinfo=dt_timezone.utc)


def dane_nowego_seansu(film, dzien, godzina, minuta, sala, **nadpisania):
    dane = {
        "film": str(film.pk),
        "czas_rozpoczecia_0": f"{dzien:02d}.12.2026",
        "czas_rozpoczecia_1": f"{godzina:02d}:{minuta:02d}:00",
        "ilosc_miejsc": "40",
        "cena_zl": "15,00",
        "numer_sali": str(sala),
        "_save": "Zapisz",
    }
    dane.update({k: str(v) for k, v in nadpisania.items()})
    return dane


def dane_filmu(film, **nadpisania):
    dane = {
        "tytul": film.tytul,
        "opis": film.opis,
        "data_premiery": film.data_premiery.isoformat(),
        "czas_trwania_minut": str(film.czas_trwania_minut),
        "zwiastun_url": "",
        "_save": "Zapisz",
    }
    if film.czy_archiwum:
        dane["czy_archiwum"] = "on"
    for prefiks in ("Film_aktorzy", "Film_rezyserzy", "Film_gatunki"):
        dane[f"{prefiks}-TOTAL_FORMS"] = "0"
        dane[f"{prefiks}-INITIAL_FORMS"] = "0"
        dane[f"{prefiks}-MIN_NUM_FORMS"] = "0"
        dane[f"{prefiks}-MAX_NUM_FORMS"] = "1000"
    for klucz, wartosc in nadpisania.items():
        if wartosc is None:
            dane.pop(klucz, None)
        else:
            dane[klucz] = str(wartosc)
    return dane


class KwotyTests(TestCase):
    def test_formatowanie_kwot(self):
        self.assertEqual(formatuj_kwote(2499), "24,99 zł")
        self.assertEqual(formatuj_kwote(100), "1,00 zł")
        self.assertEqual(formatuj_kwote(1), "0,01 zł")
        self.assertEqual(formatuj_kwote(0), "Free")

    def test_przeliczanie_zlotych_na_grosze_i_z_powrotem(self):
        self.assertEqual(zlote_na_grosze(Decimal("24.99")), 2499)
        self.assertEqual(zlote_na_grosze(Decimal("0.01")), 1)
        self.assertEqual(grosze_na_zlote(2499), Decimal("24.99"))
        self.assertEqual(grosze_na_zlote(0), Decimal("0.00"))


class BazaAdminaMixin:
    uprawnienia = UPRAWNIENIA

    def zaloguj_personel(self):
        self.client.force_login(konto_personelu("kasjer", self.uprawnienia))

    def zaloguj_superusera(self):
        superuser = get_user_model().objects.create_superuser(
            "szef", "szef@example.com", "haslo-testowe-k06b"
        )
        self.client.force_login(superuser)

    def dodaj(self, film, dzien, godzina, minuta, sala, **nadpisania):
        return self.client.post(
            reverse("admin:repertoire_seans_add"),
            dane_nowego_seansu(film, dzien, godzina, minuta, sala, **nadpisania),
        )


class HarmonogramDodawanieTests(BazaAdminaMixin, TestCase):
    def setUp(self):
        self.zaloguj_personel()
        self.film = zapisz_film(tytul="Latarnia", czas_trwania_minut=120)
        self.drugi = zapisz_film(tytul="Most", czas_trwania_minut=60)
        # Sala 1, 1.12.2026 18:00–20:00.
        self.stary = zapisz_seans(self.film, swiadomy(2026, 12, 1, 18, 0), numer_sali=1)

    def assertKolizja(self, odpowiedz, liczba=1):
        self.assertEqual(odpowiedz.status_code, 200)
        self.assertContains(odpowiedz, "koliduje z")
        self.assertContains(odpowiedz, "Latarnia")
        self.assertContains(odpowiedz, "01.12.2026 18:00")
        self.assertEqual(Seans.objects.count(), liczba)

    def test_ten_sam_termin_w_innej_sali_przechodzi(self):
        for sala in (2, 3):
            odpowiedz = self.dodaj(self.drugi, 1, 18, 0, sala)
            self.assertEqual(odpowiedz.status_code, 302)
        self.assertEqual(Seans.objects.count(), 3)

    def test_wspolna_granica_przechodzi_w_obu_kolejnosciach(self):
        # Po koncu istniejącego (20:00) i tuż przed jego początkiem (17:00–18:00).
        self.assertEqual(self.dodaj(self.drugi, 1, 20, 0, 1).status_code, 302)
        self.assertEqual(self.dodaj(self.drugi, 1, 17, 0, 1).status_code, 302)
        self.assertEqual(Seans.objects.count(), 3)

    def test_czesciowe_zawieranie_i_identyczny_przedzial_sa_odrzucane(self):
        przypadki = {
            "nachodzi od początku": (17, 30),
            "nachodzi od końca": (19, 30),
            "zawarty w środku": (18, 30),
            "identyczny": (18, 0),
        }
        for opis, (godzina, minuta) in przypadki.items():
            with self.subTest(opis):
                self.assertKolizja(self.dodaj(self.drugi, 1, godzina, minuta, 1))
        # Pokaz obejmujący cały istniejący przedział.
        dlugi = zapisz_film(tytul="Maraton", czas_trwania_minut=300)
        self.assertKolizja(self.dodaj(dlugi, 1, 16, 0, 1))

    def test_blad_wskazuje_sale_i_nie_tworzy_rekordu(self):
        odpowiedz = self.dodaj(self.drugi, 1, 19, 0, 1)
        self.assertContains(odpowiedz, "sala 1")
        self.assertContains(odpowiedz, "18:00–20:00")
        self.assertEqual(Seans.objects.count(), 1)

    def test_superuser_ma_te_same_ograniczenia(self):
        self.zaloguj_superusera()
        self.assertKolizja(self.dodaj(self.drugi, 1, 19, 0, 1))

    def test_nakladanie_przez_polnoc(self):
        zapisz_seans(self.film, swiadomy(2026, 12, 5, 23, 30), numer_sali=2)
        # Istniejący trwa do 01:30 kolejnego dnia.
        self.assertEqual(self.dodaj(self.drugi, 6, 0, 30, 2).status_code, 200)
        self.assertEqual(self.dodaj(self.drugi, 6, 1, 30, 2).status_code, 302)

    def test_klasyczny_blad_porownania_tylko_poczatkow_nie_wystarcza(self):
        # Początek nowego pokazu jest przed początkiem starego, ale koniec
        # nachodzi na stary. Porównanie samych początków by to przepuściło.
        dlugi = zapisz_film(tytul="Epopeja", czas_trwania_minut=200)
        self.assertKolizja(self.dodaj(dlugi, 1, 17, 59, 1))


class HarmonogramEdycjaTests(BazaAdminaMixin, TestCase):
    def setUp(self):
        self.zaloguj_personel()
        self.film = zapisz_film(tytul="Latarnia", czas_trwania_minut=120)
        self.drugi = zapisz_film(tytul="Most", czas_trwania_minut=60)
        self.seans_a = zapisz_seans(self.film, swiadomy(2026, 12, 1, 18, 0), numer_sali=1)
        self.seans_b = zapisz_seans(self.drugi, swiadomy(2026, 12, 1, 18, 0), numer_sali=2)

    def edytuj(self, seans, **nadpisania):
        return self.client.post(
            reverse("admin:repertoire_seans_change", args=[seans.pk]),
            dane_formularza_seansu(seans, **nadpisania),
        )

    def assertOdrzucone(self, odpowiedz, seans, stary_start, stara_sala, stary_film):
        self.assertEqual(odpowiedz.status_code, 200)
        self.assertContains(odpowiedz, "koliduje z")
        odczytany = Seans.objects.get(pk=seans.pk)
        self.assertEqual(odczytany.czas_rozpoczecia, stary_start)
        self.assertEqual(odczytany.numer_sali, stara_sala)
        self.assertEqual(odczytany.film_id, stary_film.pk)

    def test_zmiana_godziny_na_kolidujaca_jest_odrzucona(self):
        zapisz_seans(self.drugi, swiadomy(2026, 12, 1, 21, 0), numer_sali=1)
        odpowiedz = self.edytuj(
            self.seans_a,
            czas_rozpoczecia_0="01.12.2026",
            czas_rozpoczecia_1="20:30:00",
        )
        self.assertOdrzucone(
            odpowiedz, self.seans_a, swiadomy(2026, 12, 1, 18, 0), 1, self.film
        )

    def test_zmiana_sali_na_kolidujaca_jest_odrzucona(self):
        odpowiedz = self.edytuj(self.seans_a, numer_sali=2)
        self.assertOdrzucone(
            odpowiedz, self.seans_a, swiadomy(2026, 12, 1, 18, 0), 1, self.film
        )

    def test_zmiana_filmu_na_dluzszy_kolidujacy_jest_odrzucona(self):
        dlugi = zapisz_film(tytul="Epopeja", czas_trwania_minut=200)
        x = zapisz_seans(self.drugi, swiadomy(2026, 12, 1, 21, 0), numer_sali=1)
        zapisz_seans(self.drugi, swiadomy(2026, 12, 1, 23, 0), numer_sali=1)
        odpowiedz = self.edytuj(x, film=dlugi.pk)
        self.assertOdrzucone(odpowiedz, x, swiadomy(2026, 12, 1, 21, 0), 1, self.drugi)
        # Ten sam film w wolnym terminie przechodzi.
        wolny = zapisz_seans(self.drugi, swiadomy(2026, 12, 4, 21, 0), numer_sali=1)
        self.assertEqual(self.edytuj(wolny, film=dlugi.pk).status_code, 302)

    def test_zapis_wlasnego_seansu_bez_zmian_terminu_przechodzi(self):
        odpowiedz = self.edytuj(self.seans_a, ilosc_miejsc=70)
        self.assertEqual(odpowiedz.status_code, 302)
        self.assertEqual(Seans.objects.get(pk=self.seans_a.pk).ilosc_miejsc, 70)

    def test_przesuniecie_wlasnego_seansu_na_nakladajacy_sie_stary_termin(self):
        # Przesunięcie o 30 minut nie koliduje z samym sobą.
        odpowiedz = self.edytuj(
            self.seans_a,
            czas_rozpoczecia_0="01.12.2026",
            czas_rozpoczecia_1="18:30:00",
        )
        self.assertEqual(odpowiedz.status_code, 302)

    def test_zmiana_czasu_trwania_filmu_odrzuca_kolizje_dalszego_pokazu(self):
        # Latarnia: 18:00 (A) oraz 2.12 w sali 1; ten drugi pokaz tego samego
        # filmu koliduje po wydłużeniu z kolejnym pokazem innego filmu.
        drugi_latarni = zapisz_seans(self.film, swiadomy(2026, 12, 2, 18, 0), numer_sali=1)
        zapisz_seans(self.drugi, swiadomy(2026, 12, 2, 20, 30), numer_sali=1)
        odpowiedz = self.client.post(
            reverse("admin:catalog_film_change", args=[self.film.pk]),
            dane_filmu(self.film, czas_trwania_minut=200),
        )
        # Personel bez uprawnień katalogu dostaje 403 – używamy superusera.
        self.assertEqual(odpowiedz.status_code, 403)
        self.zaloguj_superusera()
        odpowiedz = self.client.post(
            reverse("admin:catalog_film_change", args=[self.film.pk]),
            dane_filmu(self.film, czas_trwania_minut=200),
        )
        self.assertEqual(odpowiedz.status_code, 200)
        self.assertContains(odpowiedz, "powoduje kolizję pokazów")
        self.assertContains(odpowiedz, "02.12.2026 18:00")
        self.film.refresh_from_db()
        self.assertEqual(self.film.czas_trwania_minut, 120)
        self.assertEqual(drugi_latarni.film_id, self.film.pk)

    def test_zmiana_czasu_trwania_filmu_odrzuca_kolizje_miedzy_pokazami_tego_samego_filmu(self):
        # Dwa pokazy jednego filmu w tej samej sali: 18:00 i 20:00.
        zapisz_seans(self.film, swiadomy(2026, 12, 3, 18, 0), numer_sali=3)
        zapisz_seans(self.film, swiadomy(2026, 12, 3, 20, 0), numer_sali=3)
        self.zaloguj_superusera()
        odpowiedz = self.client.post(
            reverse("admin:catalog_film_change", args=[self.film.pk]),
            dane_filmu(self.film, czas_trwania_minut=130),
        )
        self.assertEqual(odpowiedz.status_code, 200)
        self.assertContains(odpowiedz, "powoduje kolizję pokazów")

    def test_zmiana_czasu_trwania_bez_kolizji_przechodzi(self):
        self.zaloguj_superusera()
        odpowiedz = self.client.post(
            reverse("admin:catalog_film_change", args=[self.film.pk]),
            dane_filmu(self.film, czas_trwania_minut=125),
        )
        self.assertEqual(odpowiedz.status_code, 302)
        self.film.refresh_from_db()
        self.assertEqual(self.film.czas_trwania_minut, 125)


class HarmonogramCzasTests(TestCase):
    def test_zmiana_czasu_na_zimowy_liczy_rzeczywiste_minuty(self):
        # 25.10.2026: o 03:00 CEST cofamy zegar do 02:00 CET.
        film = zapisz_film(tytul="Noc", czas_trwania_minut=120)
        start = utc(2026, 10, 24, 23, 30)  # 01:30 CEST
        zapisz_seans_w_harmonogramie(
            Seans(film=film, czas_rozpoczecia=start, numer_sali=1, ilosc_miejsc=10, cena_grosze=0)
        )
        # Koniec 01:30 UTC (02:30 CET). Pokaz o 01:29 UTC koliduje, o 01:30 nie.
        for minuta, ok in ((29, False), (30, True)):
            with self.subTest(minuta=minuta):
                seans = Seans(
                    film=film,
                    czas_rozpoczecia=utc(2026, 10, 25, 1, minuta),
                    numer_sali=1,
                    ilosc_miejsc=10,
                    cena_grosze=0,
                )
                if ok:
                    zapisz_seans_w_harmonogramie(seans)
                else:
                    with self.assertRaises(ValidationError):
                        zapisz_seans_w_harmonogramie(seans)

    def test_zmiana_czasu_na_letni_liczy_rzeczywiste_minuty(self):
        # 29.03.2026: o 02:00 CET zegar przeskakuje na 03:00 CEST.
        film = zapisz_film(tytul="Wiosna", czas_trwania_minut=60)
        zapisz_seans_w_harmonogramie(
            Seans(
                film=film,
                czas_rozpoczecia=swiadomy(2026, 3, 29, 1, 30),
                numer_sali=2,
                ilosc_miejsc=10,
                cena_grosze=0,
            )
        )
        # 01:30 CET + 60 min = 03:30 CEST.
        kolidujacy = Seans(
            film=film,
            czas_rozpoczecia=swiadomy(2026, 3, 29, 3, 0),
            numer_sali=2,
            ilosc_miejsc=10,
            cena_grosze=0,
        )
        with self.assertRaises(ValidationError):
            zapisz_seans_w_harmonogramie(kolidujacy)
        wolny = Seans(
            film=film,
            czas_rozpoczecia=swiadomy(2026, 3, 29, 3, 30),
            numer_sali=2,
            ilosc_miejsc=10,
            cena_grosze=0,
        )
        zapisz_seans_w_harmonogramie(wolny)
        self.assertEqual(Seans.objects.count(), 2)


class ArchiwumTests(BazaAdminaMixin, TestCase):
    uprawnienia = UPRAWNIENIA

    def setUp(self):
        self.zaloguj_superusera()
        self.film = zapisz_film(tytul="Latarnia", czas_trwania_minut=100)

    def archiwizuj(self, film, **nadpisania):
        return self.client.post(
            reverse("admin:catalog_film_change", args=[film.pk]),
            dane_filmu(film, czy_archiwum="on", **nadpisania),
        )

    def test_film_bez_seansow_mozna_zarchiwizowac_i_przywrocic(self):
        self.assertEqual(self.archiwizuj(self.film).status_code, 302)
        self.film.refresh_from_db()
        self.assertTrue(self.film.czy_archiwum)
        odpowiedz = self.client.post(
            reverse("admin:catalog_film_change", args=[self.film.pk]),
            dane_filmu(self.film, czy_archiwum=None),
        )
        self.assertEqual(odpowiedz.status_code, 302)
        self.film.refresh_from_db()
        self.assertFalse(self.film.czy_archiwum)

    def test_archiwizacja_po_zakonczonych_pokazach_zachowuje_rezerwacje(self):
        stary = zapisz_seans(self.film, timezone.now() - timedelta(days=3))
        rezerwacja = zapisz_rezerwacje_seansu(stary, "anna", 2)
        self.assertEqual(self.archiwizuj(self.film).status_code, 302)
        self.film.refresh_from_db()
        self.assertTrue(self.film.czy_archiwum)
        rezerwacja.refresh_from_db()
        self.assertEqual(rezerwacja.seans_id, stary.pk)
        self.assertEqual(rezerwacja.ilosc_miejsc, 2)
        self.assertEqual(Seans.objects.filter(film=self.film).count(), 1)

    def test_archiwizacja_z_przyszlym_lub_trwajacym_pokazem_jest_odrzucona(self):
        przypadki = {
            "przyszły": timezone.now() + timedelta(days=2),
            "trwający": timezone.now() - timedelta(minutes=10),
        }
        for opis, start in przypadki.items():
            with self.subTest(opis):
                seans = zapisz_seans(self.film, start)
                odpowiedz = self.archiwizuj(self.film)
                self.assertEqual(odpowiedz.status_code, 200)
                self.assertContains(odpowiedz, "trwające lub przyszłe pokazy")
                self.film.refresh_from_db()
                self.assertFalse(self.film.czy_archiwum)
                seans.delete()

    def test_dokladny_moment_poczatku_i_konca(self):
        teraz = timezone.now().replace(microsecond=0)
        seans = zapisz_seans(self.film, teraz)  # start równy chwili sprawdzenia
        with self.assertRaises(ValidationError):
            sprawdz_film(self.film, 100, True, teraz=teraz)
        # Koniec równy chwili sprawdzenia oznacza pokaz zakończony.
        seans.czas_rozpoczecia = teraz - timedelta(minutes=100)
        seans.save()
        sprawdz_film(self.film, 100, True, teraz=teraz)
        with self.assertRaises(ValidationError):
            sprawdz_film(self.film, 100, True, teraz=teraz - timedelta(seconds=1))

    def test_archiwizacja_z_jednoczesnym_wydluzeniem_ocenia_stan_po_zmianach(self):
        zapisz_seans(self.film, timezone.now() - timedelta(minutes=110))
        # Dziś zakończony (100 min), po wydłużeniu do 200 min trwałby jeszcze.
        odpowiedz = self.archiwizuj(self.film, czas_trwania_minut=200)
        self.assertEqual(odpowiedz.status_code, 200)
        self.film.refresh_from_db()
        self.assertFalse(self.film.czy_archiwum)

    def test_wydluzenie_filmu_archiwalnego_nie_wskrzesza_pokazu(self):
        zapisz_seans(self.film, timezone.now() - timedelta(minutes=110))
        self.assertEqual(self.archiwizuj(self.film).status_code, 302)
        self.film.refresh_from_db()
        odpowiedz = self.client.post(
            reverse("admin:catalog_film_change", args=[self.film.pk]),
            dane_filmu(self.film, czas_trwania_minut=200),
        )
        self.assertEqual(odpowiedz.status_code, 200)
        self.film.refresh_from_db()
        self.assertEqual(self.film.czas_trwania_minut, 100)

    def test_dodanie_pokazu_filmu_archiwalnego_jest_odrzucone_do_przywrocenia(self):
        Film.objects.filter(pk=self.film.pk).update(czy_archiwum=True)
        odpowiedz = self.client.post(
            reverse("admin:repertoire_seans_add"),
            dane_nowego_seansu(self.film, 1, 18, 0, 1),
        )
        self.assertEqual(odpowiedz.status_code, 200)
        self.assertContains(odpowiedz, "jest w archiwum")
        self.assertEqual(Seans.objects.count(), 0)
        Film.objects.filter(pk=self.film.pk).update(czy_archiwum=False)
        odpowiedz = self.client.post(
            reverse("admin:repertoire_seans_add"),
            dane_nowego_seansu(self.film, 1, 18, 0, 1),
        )
        self.assertEqual(odpowiedz.status_code, 302)
        self.assertEqual(Seans.objects.count(), 1)

    def test_przypisanie_archiwalnego_filmu_do_innego_seansu_jest_odrzucone(self):
        inny = zapisz_film(tytul="Most", czas_trwania_minut=60)
        seans = zapisz_seans(inny, swiadomy(2026, 12, 1, 18, 0))
        Film.objects.filter(pk=self.film.pk).update(czy_archiwum=True)
        odpowiedz = self.client.post(
            reverse("admin:repertoire_seans_change", args=[seans.pk]),
            dane_formularza_seansu(seans, film=self.film.pk),
        )
        self.assertEqual(odpowiedz.status_code, 200)
        self.assertContains(odpowiedz, "jest w archiwum")
        seans.refresh_from_db()
        self.assertEqual(seans.film_id, inny.pk)

    def test_edycja_historycznego_pokazu_archiwalnego_filmu(self):
        stary = zapisz_seans(self.film, timezone.now() - timedelta(days=3))
        self.assertEqual(self.archiwizuj(self.film).status_code, 302)
        # Zmiana pojemności historycznego pokazu jest dozwolona.
        odpowiedz = self.client.post(
            reverse("admin:repertoire_seans_change", args=[stary.pk]),
            dane_formularza_seansu(stary, ilosc_miejsc=70),
        )
        self.assertEqual(odpowiedz.status_code, 302)
        # Przesunięcie w przyszłość już nie.
        przyszlosc = timezone.localtime(timezone.now() + timedelta(days=5))
        odpowiedz = self.client.post(
            reverse("admin:repertoire_seans_change", args=[stary.pk]),
            dane_formularza_seansu(
                stary,
                czas_rozpoczecia_0=przyszlosc.strftime("%d.%m.%Y"),
                czas_rozpoczecia_1=przyszlosc.strftime("%H:%M:%S"),
            ),
        )
        self.assertEqual(odpowiedz.status_code, 200)
        self.assertContains(odpowiedz, "jest w archiwum")

    def test_film_archiwalny_jest_widoczny_i_filtrowalny_w_adminie(self):
        Film.objects.filter(pk=self.film.pk).update(czy_archiwum=True)
        lista = self.client.get(reverse("admin:catalog_film_changelist"))
        self.assertContains(lista, "Latarnia")
        przefiltrowana = self.client.get(
            reverse("admin:catalog_film_changelist"), {"czy_archiwum__exact": "0"}
        )
        self.assertNotContains(przefiltrowana, "Latarnia")


class CenaAdminTests(BazaAdminaMixin, TestCase):
    def setUp(self):
        self.zaloguj_personel()
        self.film = zapisz_film(tytul="Latarnia", czas_trwania_minut=100)

    def zapisz_cene(self, tekst, dzien=1):
        return self.dodaj(self.film, dzien, 12, 0, 1, cena_zl=tekst)

    def test_wpisanie_zlotych_zapisuje_grosze(self):
        przypadki = {"24,99": 2499, "0,00": 0, "0,01": 1, "15": 1500, "24.99": 2499}
        for indeks, (tekst, grosze) in enumerate(przypadki.items(), start=1):
            with self.subTest(tekst):
                self.assertEqual(self.zapisz_cene(tekst, dzien=indeks).status_code, 302)
                self.assertEqual(Seans.objects.latest("pk").cena_grosze, grosze)

    def test_bledna_cena_wraca_do_formularza(self):
        for tekst in ("-1,00", "24,999", "abc", "", "99999999,00"):
            with self.subTest(tekst):
                odpowiedz = self.zapisz_cene(tekst)
                self.assertEqual(odpowiedz.status_code, 200)
                self.assertTrue(odpowiedz.context["adminform"].form.errors["cena_zl"])
        self.assertEqual(Seans.objects.count(), 0)

    def test_edycja_pokazuje_zlote_i_ponowny_zapis_nie_mnozy_ceny(self):
        seans = zapisz_seans(self.film, swiadomy(2026, 12, 1, 12, 0), cena_grosze=2499)
        adres = reverse("admin:repertoire_seans_change", args=[seans.pk])
        formularz = self.client.get(adres).context["adminform"].form
        self.assertEqual(formularz["cena_zl"].value(), Decimal("24.99"))
        self.assertContains(self.client.get(adres), "24,99")
        for _ in range(2):
            odpowiedz = self.client.post(adres, dane_formularza_seansu(seans))
            self.assertEqual(odpowiedz.status_code, 302)
            seans.refresh_from_db()
            self.assertEqual(seans.cena_grosze, 2499)

    def test_lista_pokazuje_kwote_i_free(self):
        zapisz_seans(self.film, swiadomy(2026, 12, 1, 12, 0), cena_grosze=2499)
        zapisz_seans(self.film, swiadomy(2026, 12, 2, 12, 0), cena_grosze=0)
        lista = self.client.get(reverse("admin:repertoire_seans_changelist"))
        ceny = sorted(
            tekst_komorki(wiersz, "cena")
            for wiersz in lista.content.decode().split("<tr")
            if tekst_komorki(wiersz, "cena")
        )
        self.assertEqual(ceny, ["24,99 zł", "Free"])
        self.assertTrue(wiersz_filmu(lista, "Latarnia"))


def _uruchom_w_watku(funkcja):
    def opakowanie():
        close_old_connections()
        try:
            return funkcja()
        finally:
            connection.close()

    return opakowanie


class WspolbieznyHarmonogramTests(TransactionTestCase):
    """Dwa niezależne połączenia PostgreSQL i blokada harmonogramu."""

    def czekajacych_na_blokade(self):
        with connection.cursor() as kursor:
            kursor.execute(
                "SELECT count(*) FROM pg_locks "
                "WHERE locktype = 'advisory' AND NOT granted"
            )
            return kursor.fetchone()[0]

    def czekaj_na(self, liczba):
        koniec = time.monotonic() + 10
        while time.monotonic() < koniec:
            if self.czekajacych_na_blokade() >= liczba:
                return
            time.sleep(0.05)
        self.fail(f"Oczekiwano {liczba} oczekujących na blokadę harmonogramu.")

    def nowy_seans(self, film, godzina, minuta):
        return Seans(
            film=film,
            czas_rozpoczecia=swiadomy(2026, 12, 1, godzina, minuta),
            numer_sali=3,
            ilosc_miejsc=10,
            cena_grosze=1000,
        )

    def test_dwa_kolidujace_zapisy_w_poczatkowo_pustej_sali(self):
        self.assertEqual(connection.vendor, "postgresql")
        film = zapisz_film(tytul="Wyścig", czas_trwania_minut=120)
        wyniki = []
        with ThreadPoolExecutor(max_workers=2) as pula:
            with transaction.atomic():
                zablokuj_harmonogram()
                zadania = [
                    pula.submit(
                        _uruchom_w_watku(
                            lambda s=self.nowy_seans(film, 18, minuty): (
                                zapisz_seans_w_harmonogramie(s)
                            )
                        )
                    )
                    for minuty in (0, 30)
                ]
                # Obie próby czekają na tę samą blokadę. Żadna nie widzi
                # drugiej, dopóki pierwsza nie zakończy transakcji.
                self.czekaj_na(2)
            for zadanie in zadania:
                try:
                    zadanie.result(timeout=10)
                    wyniki.append("zapisano")
                except ValidationError as blad:
                    wyniki.append(blad.code)
        self.assertEqual(sorted(wyniki), ["kolizja_sali", "zapisano"])
        self.assertEqual(Seans.objects.filter(numer_sali=3).count(), 1)

    def test_zmiana_filmu_i_dodanie_pokazu_dziela_ta_sama_blokade(self):
        film = zapisz_film(tytul="Wyścig", czas_trwania_minut=120)
        zadanie_filmu = self.zadanie_archiwizacji(film)
        with ThreadPoolExecutor(max_workers=2) as pula:
            with transaction.atomic():
                zablokuj_harmonogram()
                archiwizacja = pula.submit(_uruchom_w_watku(zadanie_filmu))
                nowy = self.nowy_seans(film, 18, 0)
                nowy.czas_rozpoczecia = timezone.now() + timedelta(days=3)
                dodanie = pula.submit(
                    _uruchom_w_watku(lambda: zapisz_seans_w_harmonogramie(nowy))
                )
                self.czekaj_na(2)
            wyniki = {}
            for nazwa, zadanie in (("archiwum", archiwizacja), ("seans", dodanie)):
                try:
                    zadanie.result(timeout=10)
                    wyniki[nazwa] = True
                except ValidationError:
                    wyniki[nazwa] = False
        # Dokładnie jedna operacja wygrywa, nigdy obie.
        self.assertEqual(sorted(wyniki.values()), [False, True])
        film.refresh_from_db()
        przyszle = Seans.objects.filter(film=film).count()
        self.assertFalse(film.czy_archiwum and przyszle)

    def zadanie_archiwizacji(self, film):
        def archiwizuj():
            with transaction.atomic():
                formularz = FilmAdminForm(
                    instance=Film.objects.get(pk=film.pk),
                    data={
                        "tytul": film.tytul,
                        "opis": film.opis,
                        "data_premiery": film.data_premiery.isoformat(),
                        "czas_trwania_minut": film.czas_trwania_minut,
                        "zwiastun_url": "",
                        "czy_archiwum": "on",
                    },
                )
                if not formularz.is_valid():
                    raise ValidationError(formularz.errors.as_text())
                formularz.save()

        return archiwizuj
