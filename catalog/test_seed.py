import os
from datetime import date, datetime, time, timedelta
from io import StringIO
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.admin.models import ADDITION, LogEntry
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.contrib.sessions.backends.db import SessionStore
from django.contrib.sessions.models import Session
from django.core.management import call_command, load_command_class
from django.core.management.base import CommandError
from django.db import connection, connections
from django.db.models import Count, F
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from PIL import Image

from catalog import seed
from catalog.models import Aktor, Film, Gatunek, Rezyser
from repertoire.harmonogram import koniec_pokazu, znajdz_kolizje
from repertoire.models import Seans
from repertoire.zajetosc import wyrazenie_zajetych_miejsc
from reservations.models import Rezerwacja
from reservations.uslugi import zarezerwuj


def przyszle_widoczne(teraz):
    return Seans.objects.filter(film__czy_archiwum=False, czas_rozpoczecia__gt=teraz)


class SeedDbTests(TestCase):
    def setUp(self):
        katalog = TemporaryDirectory()
        self.addCleanup(katalog.cleanup)
        self.media = katalog.name
        ustawienia = self.settings(MEDIA_ROOT=self.media)
        ustawienia.enable()
        self.addCleanup(ustawienia.disable)
        # Rezerwacje sprawdzają zegar rzeczywisty, więc `teraz` nie może być
        # wcześniejsze niż bieżąca chwila.
        self.teraz = timezone.now()

    def liczba_plikow(self):
        return sum(len(pliki) for _, _, pliki in os.walk(self.media))

    def migawka(self):
        return {
            "filmy": Film.objects.count(),
            "aktorzy": Aktor.objects.count(),
            "rezyserzy": Rezyser.objects.count(),
            "gatunki": Gatunek.objects.count(),
            "seanse": Seans.objects.count(),
            "rezerwacje": Rezerwacja.objects.count(),
            "konta": get_user_model().objects.count(),
            "pliki": self.liczba_plikow(),
        }

    def test_komenda_na_czystej_bazie_zachowuje_slownik(self):
        wyjscie = StringIO()

        call_command("seed_db", stdout=wyjscie)

        self.assertIn("Zestaw danych testowych jest gotowy.", wyjscie.getvalue())
        self.assertEqual(Gatunek.objects.count(), 13)
        self.assertEqual(
            Film.objects.count(), seed.LICZBA_FILMOW + seed.LICZBA_ARCHIWALNYCH
        )

    def test_powtorka_tego_samego_dnia_niczego_nie_dubluje(self):
        seed.wypelnij_baze(teraz=self.teraz)
        przed = self.migawka()

        statystyki = seed.wypelnij_baze(teraz=self.teraz)

        self.assertEqual(self.migawka(), przed)
        self.assertEqual(statystyki.utworzone.get("filmy", 0), 0)
        self.assertEqual(statystyki.utworzone.get("seanse", 0), 0)
        self.assertEqual(statystyki.utworzone.get("rezerwacje", 0), 0)

    def test_kolejny_dzien_nie_dubluje_i_spelnia_progi(self):
        seed.wypelnij_baze(teraz=self.teraz)
        osoby_przed = (Aktor.objects.count(), Rezyser.objects.count())
        jutro = self.teraz + timedelta(days=1)

        seed.wypelnij_baze(teraz=jutro)

        self.assertEqual(
            Film.objects.count(), seed.LICZBA_FILMOW + seed.LICZBA_ARCHIWALNYCH
        )
        self.assertEqual((Aktor.objects.count(), Rezyser.objects.count()), osoby_przed)
        duplikaty = (
            Seans.objects.values("film", "numer_sali", "czas_rozpoczecia")
            .annotate(ile=Count("id"))
            .filter(ile__gt=1)
        )
        self.assertFalse(duplikaty.exists())
        self.sprawdz_progi(jutro)
        self.sprawdz_brak_kolizji()

    def test_zestaw_pochodzi_z_fakera_ze_stalym_ziarnem(self):
        nazwy = list(Gatunek.objects.values_list("nazwa", flat=True))

        pierwszy = seed.przygotuj_zestaw(nazwy)
        drugi = seed.przygotuj_zestaw(reversed(nazwy))

        self.assertEqual(pierwszy, drugi)
        tytuly = [spec.tytul for spec in pierwszy.filmy]
        self.assertEqual(len(set(tytuly)), len(tytuly))

        seed.wypelnij_baze(teraz=self.teraz)
        self.assertEqual(set(Film.objects.values_list("tytul", flat=True)), set(tytuly))

    def test_relacje_filmow(self):
        seed.wypelnij_baze(teraz=self.teraz)
        slownik = set(Gatunek.objects.values_list("pk", flat=True))

        for film in Film.objects.prefetch_related("gatunki", "aktorzy", "rezyserzy"):
            with self.subTest(film=film.tytul):
                self.assertTrue(film.opis)
                gatunki = {g.pk for g in film.gatunki.all()}
                self.assertTrue(gatunki)
                self.assertLessEqual(gatunki, slownik)
                self.assertGreaterEqual(len(film.aktorzy.all()), 3)
                self.assertGreaterEqual(len(film.rezyserzy.all()), 1)

    def test_trzy_sale_pokazy_rownolegle_i_brak_kolizji(self):
        seed.wypelnij_baze(teraz=self.teraz)

        self.assertEqual(
            set(Seans.objects.values_list("numer_sali", flat=True)), {1, 2, 3}
        )
        rownolegle = (
            przyszle_widoczne(self.teraz)
            .values("czas_rozpoczecia")
            .annotate(sale=Count("numer_sali", distinct=True))
            .filter(sale__gt=1)
        )
        self.assertTrue(rownolegle.exists())
        self.sprawdz_brak_kolizji()

    def test_pelne_i_wolne_pokazy_tylko_z_kontem_demo(self):
        seed.wypelnij_baze(teraz=self.teraz)
        z_zajetoscia = przyszle_widoczne(self.teraz).annotate(
            zajete=wyrazenie_zajetych_miejsc()
        )

        self.assertTrue(z_zajetoscia.filter(zajete=F("ilosc_miejsc")).exists())
        self.assertTrue(z_zajetoscia.filter(zajete__gt=0, zajete__lt=F("ilosc_miejsc")).exists())
        self.assertTrue(z_zajetoscia.filter(zajete=0).exists())
        self.assertTrue(przyszle_widoczne(self.teraz).filter(cena_grosze=0).exists())
        self.assertTrue(przyszle_widoczne(self.teraz).filter(cena_grosze__gt=0).exists())

        demo = get_user_model().objects.get(username=seed.LOGIN_DEMO)
        self.assertFalse(demo.has_usable_password())
        self.assertTrue(demo.is_active)
        self.assertFalse(demo.is_staff)
        self.assertFalse(demo.is_superuser)
        self.assertEqual(
            set(Rezerwacja.objects.values_list("uzytkownik", flat=True)), {demo.pk}
        )

    def test_plakaty_jpeg_png_i_filmy_bez_plakatu(self):
        seed.wypelnij_baze(teraz=self.teraz)

        formaty = set()
        for film in Film.objects.exclude(plakat=""):
            with Image.open(film.plakat.path) as obraz:
                formaty.add(obraz.format)
        self.assertEqual(formaty, {"JPEG", "PNG"})
        self.assertTrue(Film.objects.filter(plakat="").exists())
        self.assertTrue(Aktor.objects.exclude(zdjecie="").exists())
        self.assertTrue(Rezyser.objects.exclude(zdjecie="").exists())

    def test_archiwum_tylko_z_zakonczonymi_pokazami(self):
        seed.wypelnij_baze(teraz=self.teraz)

        archiwalne = Film.objects.filter(czy_archiwum=True)
        self.assertEqual(archiwalne.count(), seed.LICZBA_ARCHIWALNYCH)
        for film in archiwalne:
            seanse = list(film.seanse.all())
            with self.subTest(film=film.tytul):
                self.assertTrue(seanse)
                for seans in seanse:
                    koniec = koniec_pokazu(seans.czas_rozpoczecia, film.czas_trwania_minut)
                    self.assertLessEqual(koniec, self.teraz)

    def test_progi_trzynastu_filmow_i_dwudziestu_jeden_seansow(self):
        seed.wypelnij_baze(teraz=self.teraz)

        self.sprawdz_progi(self.teraz)

    def test_reczne_dane_i_inne_konta_bez_zmian(self):
        konto = get_user_model().objects.create_user(username="kasjer", password="Haslo-123!")
        film = Film.objects.create(
            tytul="Film dodany ręcznie",
            opis="Rekord z Admina.",
            data_premiery=date(2020, 1, 1),
            czas_trwania_minut=100,
        )
        dzien = timezone.localtime(self.teraz, seed.STREFA).date() + timedelta(days=20)
        seans = Seans.objects.create(
            film=film,
            numer_sali=1,
            czas_rozpoczecia=datetime.combine(dzien, time(11, 0), tzinfo=seed.STREFA),
            ilosc_miejsc=10,
            cena_grosze=1500,
        )
        haslo = konto.password

        seed.wypelnij_baze(teraz=self.teraz)

        film.refresh_from_db()
        seans.refresh_from_db()
        konto.refresh_from_db()
        self.assertEqual(film.tytul, "Film dodany ręcznie")
        self.assertEqual(film.opis, "Rekord z Admina.")
        self.assertEqual((seans.ilosc_miejsc, seans.cena_grosze), (10, 1500))
        self.assertEqual(konto.password, haslo)
        self.assertFalse(konto.rezerwacje.exists())

    def test_pokaz_zastepczy_gdy_wszystko_wykupione(self):
        seed.wypelnij_baze(teraz=self.teraz)
        widz = get_user_model().objects.create_user(username="widz")
        for seans in przyszle_widoczne(self.teraz).annotate(
            zajete=wyrazenie_zajetych_miejsc()
        ).filter(zajete__lt=F("ilosc_miejsc")):
            zarezerwuj(widz, seans.pk, seans.ilosc_miejsc - seans.zajete)
        przed = Seans.objects.count()

        seed.wypelnij_baze(teraz=self.teraz)

        self.assertEqual(Seans.objects.count(), przed + 1)
        wolne = przyszle_widoczne(self.teraz).annotate(
            zajete=wyrazenie_zajetych_miejsc()
        ).filter(zajete__lt=F("ilosc_miejsc"))
        self.assertEqual(wolne.count(), 1)
        self.assertEqual(
            timezone.localtime(wolne.get().czas_rozpoczecia, seed.STREFA).time(),
            seed.GODZINA_ZASTEPCZA,
        )

        seed.wypelnij_baze(teraz=self.teraz)

        self.assertEqual(Seans.objects.count(), przed + 1)

    def sprawdz_progi(self, teraz):
        seanse = przyszle_widoczne(teraz)
        self.assertGreaterEqual(seanse.count(), 21)
        self.assertGreaterEqual(seanse.values("film").distinct().count(), 13)

    def sprawdz_brak_kolizji(self):
        for seans in Seans.objects.select_related("film"):
            with self.subTest(seans=seans.pk):
                self.assertEqual(
                    znajdz_kolizje(
                        seans.film_id,
                        seans.czas_rozpoczecia,
                        seans.numer_sali,
                        seans.film.czas_trwania_minut,
                        wyklucz_pk=seans.pk,
                    ),
                    [],
                )


NAZWY_GATUNKOW = (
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
)


class _TymczasoweMedia:
    def setUp(self):
        katalog = TemporaryDirectory()
        self.addCleanup(katalog.cleanup)
        self.media = katalog.name
        ustawienia = self.settings(MEDIA_ROOT=self.media)
        ustawienia.enable()
        self.addCleanup(ustawienia.disable)
        nazwa = connection.settings_dict["NAME"]
        if not str(nazwa).startswith("test_"):
            raise AssertionError(f"Testy resetu widzą bazę {nazwa}.")

    def liczba_plikow(self):
        return sum(len(pliki) for _, _, pliki in os.walk(self.media))

    def migawka(self):
        return {
            "filmy": Film.objects.count(),
            "aktorzy": Aktor.objects.count(),
            "rezyserzy": Rezyser.objects.count(),
            "gatunki": Gatunek.objects.count(),
            "seanse": Seans.objects.count(),
            "rezerwacje": Rezerwacja.objects.count(),
            "konta": get_user_model().objects.count(),
            "pliki": self.liczba_plikow(),
        }

    def wywolaj_seed(self):
        wyjscie = StringIO()
        call_command("seed_db", stdout=wyjscie)
        return wyjscie.getvalue()

    def wywolaj_reset(self):
        wyjscie = StringIO()
        call_command("seed_db", "--reset", "--yes", stdout=wyjscie)
        return wyjscie.getvalue()


class SeedDbResetTests(_TymczasoweMedia, TestCase):
    def zbior(self):
        return {
            "tytuly": set(Film.objects.values_list("tytul", flat=True)),
            "aktorzy": set(Aktor.objects.values_list("imie_nazwisko", flat=True)),
            "rezyserzy": set(Rezyser.objects.values_list("imie_nazwisko", flat=True)),
            "filmy": Film.objects.count(),
            "aktorzy_n": Aktor.objects.count(),
            "rezyserzy_n": Rezyser.objects.count(),
            "seanse": Seans.objects.count(),
            "rezerwacje": Rezerwacja.objects.count(),
        }

    def sprawdz_jakosc(self):
        teraz = timezone.now()
        seanse = przyszle_widoczne(teraz)
        self.assertGreaterEqual(seanse.count(), 21)
        self.assertGreaterEqual(seanse.values("film").distinct().count(), 13)
        for seans in Seans.objects.select_related("film"):
            with self.subTest(seans=seans.pk):
                self.assertEqual(
                    znajdz_kolizje(
                        seans.film_id,
                        seans.czas_rozpoczecia,
                        seans.numer_sali,
                        seans.film.czas_trwania_minut,
                        wyklucz_pk=seans.pk,
                    ),
                    [],
                )
        archiwalne = Film.objects.filter(czy_archiwum=True)
        self.assertEqual(archiwalne.count(), seed.LICZBA_ARCHIWALNYCH)
        for film in archiwalne:
            pokazy = list(film.seanse.all())
            self.assertTrue(pokazy)
            for seans in pokazy:
                koniec = koniec_pokazu(seans.czas_rozpoczecia, film.czas_trwania_minut)
                self.assertLessEqual(koniec, teraz)
        formaty = set()
        for film in Film.objects.exclude(plakat=""):
            with Image.open(film.plakat.path) as obraz:
                formaty.add(obraz.format)
        self.assertEqual(formaty, {"JPEG", "PNG"})
        self.assertTrue(Film.objects.filter(plakat="").exists())

    def nowy_film(self, tytul):
        return Film.objects.create(
            tytul=tytul,
            opis="Rekord dodany ręcznie.",
            data_premiery=date(2020, 1, 1),
            czas_trwania_minut=100,
        )

    def test_pomoc_resetu_ostrzega_ze_kasuje_dane(self):
        komenda = load_command_class("catalog", "seed_db")
        tekst = komenda.create_parser("manage.py", "seed_db").format_help()

        self.assertIn("--reset", tekst)
        self.assertIn("--yes", tekst)
        self.assertIn("Kasuje dane", tekst)
        self.assertIn("lokaln", tekst)

    def test_reset_bez_yes_nie_usuwa_danych(self):
        film = self.nowy_film("Film przed odmową resetu")
        sciezka = os.path.join(self.media, "zostaje.txt")
        with open(sciezka, "w", encoding="utf-8") as plik:
            plik.write("tak")
        przed = self.migawka()
        gatunki = list(Gatunek.objects.order_by("pk").values_list("pk", "nazwa"))

        with self.assertRaises(CommandError) as zlapany:
            call_command("seed_db", "--reset", stdout=StringIO())

        komunikat = str(zlapany.exception)
        self.assertIn("--yes", komunikat)
        self.assertIn("Nic nie zostało usunięte", komunikat)
        self.assertIn("rezerwacje", komunikat)
        self.assertIn("lokaln", komunikat)
        self.assertEqual(self.migawka(), przed)
        self.assertEqual(
            list(Gatunek.objects.order_by("pk").values_list("pk", "nazwa")), gatunki
        )
        self.assertTrue(Film.objects.filter(pk=film.pk).exists())
        with open(sciezka, encoding="utf-8") as plik:
            self.assertEqual(plik.read(), "tak")

    def test_yes_bez_reset_nie_zmienia_danych(self):
        film = self.nowy_film("Film przed samotnym yes")
        przed = self.migawka()

        with self.assertRaises(CommandError) as zlapany:
            call_command("seed_db", "--yes", stdout=StringIO())

        self.assertIn("--reset", str(zlapany.exception))
        self.assertEqual(self.migawka(), przed)
        self.assertTrue(Film.objects.filter(pk=film.pk).exists())

    def test_zwykle_seed_db_nie_wypisuje_usunieto(self):
        tekst = self.wywolaj_seed()

        self.assertNotIn("Usunięto", tekst)
        self.assertNotIn("Reset wykonano na bazie", tekst)
        self.assertIn("filmy: utworzono", tekst)
        self.assertIn("zaktualizowano", tekst)
        self.assertTrue(tekst.rstrip().endswith("Zestaw danych testowych jest gotowy."))

    def test_reset_usuwa_reczne_dane_zachowuje_konta_i_odtwarza_zestaw(self):
        uzytkownik = get_user_model()
        widz = uzytkownik.objects.create_user("widz_staly", password="Haslo-123!")
        widz.is_active = False
        widz.save(update_fields=["is_active"])
        personel = uzytkownik.objects.create_user(
            "kasjer", password="Haslo-456!", is_staff=True
        )
        szef = uzytkownik.objects.create_superuser(
            "szef", "szef@example.com", "Haslo-789!"
        )
        konta = {
            "widz_staly": (widz, "Haslo-123!", False, False, False),
            "kasjer": (personel, "Haslo-456!", True, True, False),
            "szef": (szef, "Haslo-789!", True, True, True),
        }
        hasla = {nazwa: konto.password for nazwa, (konto, *_) in konta.items()}
        gatunki_przed = list(Gatunek.objects.order_by("pk").values_list("pk", "nazwa"))
        uprawnienia_przed = Permission.objects.count()
        sesja = SessionStore()
        sesja["zrodlo"] = "test"
        sesja.save()

        self.wywolaj_seed()
        czysty = self.zbior()
        pliki_po_seedzie = self.liczba_plikow()
        self.assertEqual(uzytkownik.objects.count(), 4)

        reczny = self.nowy_film("Film dodany ręcznie w Adminie")
        reczne_pk = reczny.pk
        Aktor.objects.create(imie_nazwisko="Aktor Dodany Ręcznie")
        Rezyser.objects.create(imie_nazwisko="Reżyser Dodany Ręcznie")
        seans = Seans.objects.create(
            film=reczny,
            numer_sali=1,
            czas_rozpoczecia=timezone.now() + timedelta(days=30),
            ilosc_miejsc=20,
            cena_grosze=1000,
        )
        kolega = uzytkownik.objects.create_user("kolega", password="Haslo-000!")
        zarezerwuj(kolega, seans.pk, 2)
        wpis = LogEntry.objects.create(
            user=szef,
            content_type=ContentType.objects.get_for_model(Film),
            object_id=str(reczny.pk),
            object_repr=reczny.tytul,
            action_flag=ADDITION,
        )
        konta_przed_resetem = uzytkownik.objects.count()

        tekst = self.wywolaj_reset()

        self.assertFalse(Film.objects.filter(tytul="Film dodany ręcznie w Adminie").exists())
        self.assertFalse(Aktor.objects.filter(imie_nazwisko="Aktor Dodany Ręcznie").exists())
        self.assertFalse(
            Rezyser.objects.filter(imie_nazwisko="Reżyser Dodany Ręcznie").exists()
        )
        self.assertFalse(
            Rezerwacja.objects.exclude(uzytkownik__username=seed.LOGIN_DEMO).exists()
        )
        self.assertEqual(self.zbior(), czysty)
        self.assertEqual(self.liczba_plikow(), pliki_po_seedzie)
        self.assertGreater(Film.objects.order_by("pk").first().pk, reczne_pk)
        self.assertEqual(
            list(Gatunek.objects.order_by("pk").values_list("pk", "nazwa")),
            gatunki_przed,
        )
        self.assertEqual(
            set(Gatunek.objects.values_list("nazwa", flat=True)), set(NAZWY_GATUNKOW)
        )
        self.assertEqual(Gatunek.objects.count(), 13)
        self.assertEqual(uzytkownik.objects.count(), konta_przed_resetem)
        for nazwa, (_, haslo, aktywny, staff, superuser) in konta.items():
            konto = uzytkownik.objects.get(username=nazwa)
            self.assertEqual(konto.password, hasla[nazwa])
            self.assertTrue(konto.check_password(haslo))
            self.assertEqual(konto.is_active, aktywny)
            self.assertEqual(konto.is_staff, staff)
            self.assertEqual(konto.is_superuser, superuser)
        self.assertEqual(uzytkownik.objects.get(username="szef").email, "szef@example.com")
        demo = uzytkownik.objects.get(username=seed.LOGIN_DEMO)
        self.assertFalse(demo.has_usable_password())
        self.assertTrue(demo.is_active)
        self.assertTrue(LogEntry.objects.filter(pk=wpis.pk).exists())
        self.assertTrue(Session.objects.filter(session_key=sesja.session_key).exists())
        self.assertEqual(Permission.objects.count(), uprawnienia_przed)
        self.assertTrue(tekst.splitlines()[0].startswith("Usunięto:"))
        self.assertIn(connection.settings_dict["NAME"], tekst)
        self.assertTrue(tekst.rstrip().endswith("Zestaw danych testowych jest gotowy."))
        self.sprawdz_jakosc()

    def test_seed_po_resecie_i_drugi_reset_nie_dubluja(self):
        self.wywolaj_reset()
        po_resecie = self.migawka()
        tytuly = set(Film.objects.values_list("tytul", flat=True))

        tekst = self.wywolaj_seed()

        self.assertNotIn("Usunięto", tekst)
        self.assertEqual(self.migawka(), po_resecie)

        self.wywolaj_reset()

        self.assertEqual(self.migawka(), po_resecie)
        self.assertEqual(set(Film.objects.values_list("tytul", flat=True)), tytuly)

    def test_reset_pustej_bazy_wypisuje_zera(self):
        self.assertEqual(Film.objects.count(), 0)
        self.assertEqual(Seans.objects.count(), 0)
        konta = get_user_model().objects.count()

        tekst = self.wywolaj_reset()

        pierwsza = tekst.splitlines()[0]
        self.assertTrue(pierwsza.startswith("Usunięto:"))
        for fragment in (
            "rezerwacje 0",
            "seanse 0",
            "filmy 0",
            "aktorzy 0",
            "reżyserzy 0",
        ):
            self.assertIn(fragment, pierwsza)
        self.assertIn(connection.settings_dict["NAME"], tekst)
        self.assertIn("Zestaw danych testowych jest gotowy.", tekst)
        self.assertEqual(
            Film.objects.count(), seed.LICZBA_FILMOW + seed.LICZBA_ARCHIWALNYCH
        )
        self.assertEqual(get_user_model().objects.count(), konta + 1)
        self.sprawdz_jakosc()

    def test_reset_nie_usuwa_plikow_z_media_root(self):
        self.wywolaj_seed()
        przed = self.liczba_plikow()
        self.assertGreater(przed, 0)
        osierocony = os.path.join(self.media, "osierocony-z-admina.txt")
        with open(osierocony, "w", encoding="utf-8") as plik:
            plik.write("zostaje")

        self.wywolaj_reset()

        self.assertEqual(self.liczba_plikow(), przed + 1)
        with open(osierocony, encoding="utf-8") as plik:
            self.assertEqual(plik.read(), "zostaje")
        nazwy = []
        for _, _, pliki in os.walk(self.media):
            nazwy.extend(pliki)
        seed_nazwy = [nazwa for nazwa in nazwy if nazwa.startswith("seed-")]
        self.assertEqual(len(seed_nazwy), przed)
        self.assertEqual(len(seed_nazwy), len(set(seed_nazwy)))

    def test_blad_odtwarzania_wycofuje_usuniecie(self):
        film = self.nowy_film("Film przed awarią odtwarzania")
        seans = Seans.objects.create(
            film=film,
            numer_sali=2,
            czas_rozpoczecia=timezone.now() + timedelta(days=12),
            ilosc_miejsc=8,
            cena_grosze=500,
        )
        widz = get_user_model().objects.create_user("widz_awarii", password="Haslo-123!")
        rezerwacja = zarezerwuj(widz, seans.pk, 1)

        def awaria(*args, **kwargs):
            raise seed.BladSeedera("awaria odtwarzania")

        with patch("catalog.seed.wypelnij_baze", side_effect=awaria):
            with self.assertRaises(CommandError) as zlapany:
                call_command("seed_db", "--reset", "--yes", stdout=StringIO())

        self.assertIn("awaria odtwarzania", str(zlapany.exception))
        self.assertTrue(Film.objects.filter(pk=film.pk).exists())
        self.assertTrue(Seans.objects.filter(pk=seans.pk).exists())
        self.assertTrue(Rezerwacja.objects.filter(pk=rezerwacja.pk).exists())

    def test_brak_slownika_przerywa_przed_usunieciem(self):
        film = self.nowy_film("Film przy brakującym słowniku")
        seans = Seans.objects.create(
            film=film,
            numer_sali=3,
            czas_rozpoczecia=timezone.now() + timedelta(days=9),
            ilosc_miejsc=6,
            cena_grosze=0,
        )
        widz = get_user_model().objects.create_user("widz_slownika", password="Haslo-123!")
        rezerwacja = zarezerwuj(widz, seans.pk, 1)
        Gatunek.objects.all().delete()

        with self.assertRaises(CommandError) as zlapany:
            call_command("seed_db", "--reset", "--yes", stdout=StringIO())

        self.assertIn("Brak słownika gatunków", str(zlapany.exception))
        self.assertTrue(Film.objects.filter(pk=film.pk).exists())
        self.assertTrue(Seans.objects.filter(pk=seans.pk).exists())
        self.assertTrue(Rezerwacja.objects.filter(pk=rezerwacja.pk).exists())

    def test_skrajne_dane_i_wielokrotny_reset(self):
        uzytkownik = get_user_model()
        film = self.nowy_film("Film skrajny archiwalny")
        aktorzy = [Aktor.objects.create(imie_nazwisko=f"Aktor Skrajny {i}") for i in range(4)]
        rezyserzy = [
            Rezyser.objects.create(imie_nazwisko=f"Reżyser Skrajny {i}") for i in range(3)
        ]
        film.gatunki.set(Gatunek.objects.all())
        film.aktorzy.set(aktorzy)
        film.rezyserzy.set(rezyserzy)
        Seans.objects.create(
            film=film,
            numer_sali=1,
            czas_rozpoczecia=timezone.now() - timedelta(days=400),
            ilosc_miejsc=30,
            cena_grosze=0,
        )
        przyszly = Seans.objects.create(
            film=film,
            numer_sali=2,
            czas_rozpoczecia=timezone.now() + timedelta(days=40),
            ilosc_miejsc=30,
            cena_grosze=2500,
        )
        pierwszy = uzytkownik.objects.create_user("widz_a", password="Haslo-123!")
        drugi = uzytkownik.objects.create_user("widz_b", password="Haslo-123!")
        trzeci = uzytkownik.objects.create_user("widz_c", password="Haslo-123!")
        zarezerwuj(pierwszy, przyszly.pk, 2)
        zarezerwuj(drugi, przyszly.pk, 3)
        Rezerwacja.objects.create(
            seans=przyszly,
            uzytkownik=trzeci,
            ilosc_miejsc=1,
            status=Rezerwacja.Status.ANULOWANA,
        )
        Film.objects.filter(pk=film.pk).update(czy_archiwum=True)

        tekst = self.wywolaj_reset()

        self.assertIn("Usunięto:", tekst)
        self.assertFalse(Film.objects.filter(tytul="Film skrajny archiwalny").exists())
        self.assertFalse(Aktor.objects.filter(imie_nazwisko__startswith="Aktor Skrajny").exists())
        self.assertFalse(
            Rezyser.objects.filter(imie_nazwisko__startswith="Reżyser Skrajny").exists()
        )
        self.assertFalse(
            Rezerwacja.objects.exclude(uzytkownik__username=seed.LOGIN_DEMO).exists()
        )
        self.sprawdz_jakosc()
        po_pierwszym = self.zbior()

        self.wywolaj_reset()

        self.assertEqual(self.zbior(), po_pierwszym)
        self.sprawdz_jakosc()


class SeedDbResetTransakcjaTests(_TymczasoweMedia, TransactionTestCase):
    serialized_rollback = True

    def _fixture_teardown(self):
        super()._fixture_teardown()
        # Flush czyści także słownik z migracji. Przywrócenie stanu po migracji
        # zostawia gatunki kolejnym testom TestCase.
        for alias in self._databases_names(include_mirrors=False):
            polaczenie = connections[alias]
            tresc = getattr(polaczenie, "_test_serialized_contents", None)
            if tresc:
                polaczenie.creation.deserialize_db_from_string(tresc)

    def test_komenda_resetu_bierze_blokade_w_transakcji(self):
        self.assertEqual(Gatunek.objects.count(), 13)
        identyfikatory = list(Gatunek.objects.order_by("pk").values_list("pk", flat=True))

        tekst = self.wywolaj_reset()

        self.assertIn("Zestaw danych testowych jest gotowy.", tekst)
        self.assertIn("Usunięto:", tekst)
        self.assertIn(connection.settings_dict["NAME"], tekst)
        self.assertEqual(
            list(Gatunek.objects.order_by("pk").values_list("pk", flat=True)),
            identyfikatory,
        )
        self.assertEqual(
            Film.objects.count(), seed.LICZBA_FILMOW + seed.LICZBA_ARCHIWALNYCH
        )
