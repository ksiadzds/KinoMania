import os
from datetime import date, datetime, time, timedelta
from io import StringIO
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db.models import Count, F
from django.test import TestCase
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
