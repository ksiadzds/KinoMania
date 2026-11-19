from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.staticfiles import finders
from django.core.files.base import ContentFile
from django.templatetags.static import static
from django.test import TestCase
from django.urls import reverse

from repertoire.models import Seans
from reservations.models import Rezerwacja

from .models import Aktor, Film, Gatunek, Rezyser


class StronyKataloguTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.film = Film.objects.create(
            tytul="Noc nad morzem",
            opis="Podróż wzdłuż polskiego wybrzeża.",
            data_premiery=date(2024, 6, 3),
            czas_trwania_minut=98,
        )
        cls.widz = get_user_model().objects.create_user(username="widz")

    def szczegoly(self):
        return self.client.get(reverse("catalog:film", args=[self.film.pk]))

    def test_strona_glowna_i_nawigacja_dla_goscia_i_widza(self):
        self.assertEqual(reverse("catalog:strona_glowna"), "/")
        adres_repertuaru = reverse("repertoire:repertuar")
        self.assertEqual(adres_repertuaru, "/repertuar/")
        for konto in (None, self.widz):
            with self.subTest(konto=konto):
                if konto:
                    self.client.force_login(konto)
                odpowiedz = self.client.get("/")
                self.assertTemplateUsed(odpowiedz, "catalog/strona_glowna.html")
                self.assertTemplateUsed(odpowiedz, "base.html")
                self.assertContains(odpowiedz, "<h1>KinoMania</h1>", html=True)
                self.assertContains(
                    odpowiedz, '<a href="/">Strona główna</a>', html=True
                )
                self.assertContains(odpowiedz, f'href="{adres_repertuaru}"', count=2)
                self.assertContains(odpowiedz, "Wyloguj" if konto else "Logowanie")

    def test_dane_filmu_i_puste_sekcje(self):
        self.assertEqual(
            reverse("catalog:film", args=[self.film.pk]), f"/filmy/{self.film.pk}/"
        )
        odpowiedz = self.szczegoly()
        self.assertTemplateUsed(odpowiedz, "catalog/film.html")
        self.assertTemplateUsed(odpowiedz, "base.html")
        for tekst in (
            "<title>Noc nad morzem — KinoMania</title>",
            self.film.opis,
            "03.06.2024",
            "98 min",
            "Brak informacji o gatunkach",
            "Brak informacji o obsadzie",
            "Brak informacji o reżyserach",
            "Brak zaplanowanych seansów",
        ):
            self.assertContains(odpowiedz, tekst)
        self.assertNotContains(odpowiedz, "Obejrzyj zwiastun")

    def test_gatunki_osoby_zwiastun_i_grafika_zastepcza(self):
        self.film.gatunki.add(*Gatunek.objects.filter(nazwa__in=["Komedia", "Dramat"]))
        for nazwisko in ("Anna Lis", "Jan Wrona"):
            self.film.aktorzy.create(imie_nazwisko=nazwisko)
        for nazwisko in ("Ola Rak", "Iwo Wilk"):
            self.film.rezyserzy.create(imie_nazwisko=nazwisko)
        self.film.zwiastun_url = "https://example.org/zwiastun"
        self.film.save(update_fields=["zwiastun_url"])

        odpowiedz = self.szczegoly()
        zastepcza = static("catalog/grafika-zastepcza.png")
        self.assertContains(odpowiedz, f'src="{zastepcza}"', count=5)
        for tekst in ("Komedia", "Dramat", 'alt="Plakat filmu Noc nad morzem"'):
            self.assertContains(odpowiedz, tekst)
        for nazwisko in ("Anna Lis", "Jan Wrona", "Ola Rak", "Iwo Wilk"):
            self.assertContains(odpowiedz, f'alt="Zdjęcie — {nazwisko}"')
            self.assertContains(odpowiedz, nazwisko, count=2)
        self.assertContains(
            odpowiedz,
            '<a href="https://example.org/zwiastun" rel="noopener">Obejrzyj zwiastun</a>',
            html=True,
        )

    def test_plakat_i_portrety_z_media(self):
        obraz = Path(finders.find("catalog/grafika-zastepcza.png")).read_bytes()
        with TemporaryDirectory() as katalog, self.settings(MEDIA_ROOT=katalog):
            self.film.plakat.save("morze.png", ContentFile(obraz))
            aktor = self.film.aktorzy.create(imie_nazwisko="Jan Kos")
            aktor.zdjecie.save("jan.png", ContentFile(obraz))
            rezyser = self.film.rezyserzy.create(imie_nazwisko="Ewa Lis")
            rezyser.zdjecie.save("ewa.png", ContentFile(obraz))

            odpowiedz = self.szczegoly()
            for pole in (self.film.plakat, aktor.zdjecie, rezyser.zdjecie):
                self.assertContains(odpowiedz, f'src="{pole.url}"')
            self.assertNotContains(odpowiedz, static("catalog/grafika-zastepcza.png"))

    def test_seanse_czas_lokalny_kolejnosc_i_dostepnosc(self):
        teraz = datetime(2027, 6, 10, 10, tzinfo=UTC)
        inny = Film.objects.create(
            tytul="Inny film",
            opis="Opis",
            data_premiery=date(2024, 3, 1),
            czas_trwania_minut=90,
        )

        def dodaj_seans(film, czas, sala, cena):
            return film.seanse.create(
                czas_rozpoczecia=czas,
                numer_sali=sala,
                cena_grosze=cena,
                ilosc_miejsc=3,
            )

        # Późniejszy pokaz zapisujemy pierwszy, aby sprawdzić sortowanie po dacie.
        pozny = dodaj_seans(self.film, datetime(2027, 6, 10, 22, 30, tzinfo=UTC), 3, 0)
        wczesny = dodaj_seans(self.film, teraz + timedelta(hours=1), 2, 2499)
        dodaj_seans(self.film, teraz - timedelta(days=1), 1, 111)
        dodaj_seans(self.film, teraz, 1, 222)
        dodaj_seans(inny, teraz + timedelta(hours=3), 1, 333)
        for seans, status in (
            (wczesny, Rezerwacja.Status.POTWIERDZONA),
            (pozny, Rezerwacja.Status.ANULOWANA),
        ):
            seans.rezerwacje.create(uzytkownik=self.widz, ilosc_miejsc=3, status=status)

        with patch("catalog.views.now", return_value=teraz):
            odpowiedz = self.szczegoly()
        self.assertEqual(list(odpowiedz.context["seanse"]), [wczesny, pozny])
        self.assertInHTML(
            '<li><time datetime="2027-06-10T13:00:00+02:00">10.06.2027, 13:00</time>'
            "<span>Sala 2</span><span>24,99 zł</span><strong>Brak wolnych miejsc</strong></li>",
            odpowiedz.content.decode(),
        )
        adres_wolnego = reverse("reservations:rezerwuj", args=[pozny.pk])
        self.assertInHTML(
            '<li><time datetime="2027-06-11T00:30:00+02:00">11.06.2027, 00:30</time>'
            "<span>Sala 3</span><span>Free</span>"
            f'<a href="{adres_wolnego}" '
            'aria-label="Zarezerwuj Noc nad morzem, 11.06.2027, 00:30">Zarezerwuj</a></li>',
            odpowiedz.content.decode(),
        )
        self.assertNotContains(
            odpowiedz, reverse("reservations:rezerwuj", args=[wczesny.pk])
        )
        self.assertLess(
            odpowiedz.content.index(b"13:00</time>"),
            odpowiedz.content.index(b"00:30</time>"),
        )
        self.assertNotContains(odpowiedz, "Sala 1")
        self.assertNotContains(odpowiedz, "<form")
        self.client.force_login(self.widz)
        with patch("catalog.views.now", return_value=teraz):
            zalogowany = self.szczegoly()
        self.assertContains(
            zalogowany, "<form", count=1
        )  # Formularz wylogowania w nawigacji.
        self.assertContains(zalogowany, f'href="{adres_wolnego}"')
        self.assertNotContains(
            zalogowany, reverse("reservations:rezerwuj", args=[wczesny.pk])
        )

    def test_archiwum_daje_404_niezaleznie_od_uprawnien(self):
        self.film.czy_archiwum = True
        self.film.save(update_fields=["czy_archiwum"])
        personel = get_user_model().objects.create_user(
            username="personel", is_staff=True
        )
        personel.user_permissions.add(
            Permission.objects.get(
                content_type__app_label="catalog", codename="change_film"
            )
        )
        szef = get_user_model().objects.create_superuser(username="szef")
        for konto in (None, self.widz, personel, szef):
            with self.subTest(konto=konto):
                if konto:
                    self.client.force_login(konto)
                self.assertEqual(self.szczegoly().status_code, 404)
                brak = reverse("catalog:film", args=[self.film.pk + 1])
                self.assertEqual(self.client.get(brak).status_code, 404)

    def test_stala_liczba_zapytan_dla_jednego_i_pieciu(self):
        for numer in range(1, 6):
            self.film.aktorzy.add(Aktor.objects.create(imie_nazwisko=f"Aktor {numer}"))
            self.film.rezyserzy.add(
                Rezyser.objects.create(imie_nazwisko=f"Reżyser {numer}")
            )
            Seans.objects.create(
                film=self.film,
                czas_rozpoczecia=datetime(2027, 2, numer, 15, tzinfo=UTC),
                numer_sali=1,
                cena_grosze=1000,
                ilosc_miejsc=3,
            )
            if numer in (1, 5):
                teraz = datetime(2027, 2, 1, 10, tzinfo=UTC)
                with (
                    self.subTest(liczba=numer),
                    patch("catalog.views.now", return_value=teraz),
                ):
                    # Jeden film, trzy kolekcje M2M i seanse z zajętością.
                    with self.assertNumQueries(5):
                        odpowiedz = self.szczegoly()
                    self.assertContains(odpowiedz, "<time ", count=numer)
                    self.assertContains(odpowiedz, f"Aktor {numer}")
