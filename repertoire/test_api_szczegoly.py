import shutil
from datetime import UTC, date, datetime, timedelta
from io import BytesIO
from tempfile import mkdtemp
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.templatetags.static import static
from django.test import TestCase
from django.test.utils import CaptureQueriesContext, override_settings
from django.urls import reverse
from PIL import Image
from rest_framework.test import APIClient

from catalog.models import Aktor, Film, Gatunek, Rezyser
from repertoire.api_bledy import KOMUNIKAT_METODY, KOMUNIKAT_NIE_ZNALEZIONO, KOMUNIKAT_SERWERA
from repertoire.api_views import MAKSYMALNE_ID_SEANSU
from repertoire.models import Seans
from repertoire.serializers import SCIEZKA_GRAFIKI_ZASTEPCZEJ
from reservations.models import Rezerwacja

STREFA = ZoneInfo("Europe/Warsaw")
KLUCZE_SEANSU = {
    "id",
    "room_number",
    "movie",
    "starts_at",
    "ends_at",
    "duration_minutes",
    "price_in_grosze",
    "currency",
    "capacity",
    "available_seats",
    "bookable",
}
KLUCZE_FILMU = {
    "id",
    "title",
    "poster_url",
    "description",
    "release_date",
    "genres",
    "actors",
    "directors",
    "trailer_url",
}
DODATKOWE_POLA_FILMU = KLUCZE_FILMU - {"id", "title", "poster_url", "genres"}


class SzczegolySeansuApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.widz = get_user_model().objects.create_user(
            username="tajny-widz-k16",
            email="tajny-k16@example.test",
        )
        cls.administrator = get_user_model().objects.create_superuser(
            username="admin-szczegoly-k16",
            email="admin-k16@example.test",
        )
        cls.teraz = datetime(2026, 6, 15, 12, 0, tzinfo=UTC)

    def setUp(self):
        self.klient = APIClient()

    def _film(self, tytul="Film szczegółów", minuty=100, archiwum=False, zwiastun=""):
        return Film.objects.create(
            tytul=tytul,
            opis="Opis testowy filmu.",
            data_premiery=date(2024, 1, 15),
            czas_trwania_minut=minuty,
            czy_archiwum=archiwum,
            zwiastun_url=zwiastun,
        )

    def _seans(self, film, czas, sala=1, miejsca=10, cena=2500):
        return Seans.objects.create(
            film=film,
            czas_rozpoczecia=czas,
            numer_sali=sala,
            ilosc_miejsc=miejsca,
            cena_grosze=cena,
        )

    def _adres(self, seans_id):
        return reverse("api_v1:screening-detail", kwargs={"seans_id": seans_id})

    def get(self, seans_id, params=None, teraz=None, klient=None, **extra):
        moment = self.teraz if teraz is None else teraz
        klient = self.klient if klient is None else klient
        with patch("repertoire.api_views.timezone.now", return_value=moment):
            return klient.get(self._adres(seans_id), params or {}, **extra)

    def _dane(self, odpowiedz):
        self.assertEqual(odpowiedz.status_code, 200, odpowiedz.content)
        self.assertTrue(odpowiedz["Content-Type"].startswith("application/json"))
        return odpowiedz.json()

    def test_trasa_szczegolow(self):
        self.assertEqual(self._adres(5), "/api/v1/screenings/5/")

    def test_struktura_i_zgodnosc_z_lista(self):
        dramat = Gatunek.objects.create(nazwa="Dramat szczegółów")
        komedia = Gatunek.objects.create(nazwa="Komedia szczegółów")
        anna = Aktor.objects.create(imie_nazwisko="Anna Aktor")
        cela_pozniejsza = Aktor.objects.create(imie_nazwisko="Cela Aktor")
        cela_wczesniejsza = Aktor.objects.create(imie_nazwisko="Cela Aktor")
        adam = Rezyser.objects.create(imie_nazwisko="Adam Reżyser")
        film = self._film(minuty=90, zwiastun="")
        film.gatunki.set([komedia, dramat])
        film.aktorzy.set([cela_pozniejsza, anna, cela_wczesniejsza])
        film.rezyserzy.set([adam])
        start = datetime(2026, 7, 15, 18, 30, tzinfo=STREFA)
        seans = self._seans(film, start, sala=2, miejsca=12, cena=0)
        self._seans(self._film("Inny"), self.teraz + timedelta(hours=5), sala=1)

        szczegoly = self._dane(self.get(seans.pk))
        self.assertEqual(set(szczegoly), KLUCZE_SEANSU)
        self.assertEqual(set(szczegoly["movie"]), KLUCZE_FILMU)
        for nazwa in ("room_number", "price_in_grosze", "capacity", "available_seats", "duration_minutes"):
            self.assertIs(type(szczegoly[nazwa]), int)
        self.assertIs(type(szczegoly["bookable"]), bool)
        self.assertRegex(szczegoly["movie"]["release_date"], r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")

        with patch("repertoire.api_views.timezone.now", return_value=self.teraz):
            lista = self.klient.get(reverse("api_v1:screenings"))
        element = next(pozycja for pozycja in lista.json()["results"] if pozycja["id"] == seans.pk)
        film_szczegolow = {
            klucz: wartosc
            for klucz, wartosc in szczegoly["movie"].items()
            if klucz not in DODATKOWE_POLA_FILMU
        }
        self.assertEqual(film_szczegolow, element["movie"])
        self.assertEqual(
            {klucz: wartosc for klucz, wartosc in szczegoly.items() if klucz != "movie"},
            {klucz: wartosc for klucz, wartosc in element.items() if klucz != "movie"},
        )
        self.assertEqual(set(element["movie"]), {"id", "title", "poster_url", "genres"})

    def test_relacje_sa_posortowane_a_brak_daje_pusta_liste(self):
        dramat = Gatunek.objects.create(nazwa="Alfa gatunek")
        romans = Gatunek.objects.create(nazwa="Beta gatunek")
        anna = Aktor.objects.create(imie_nazwisko="Anna")
        cela_a = Aktor.objects.create(imie_nazwisko="Cela")
        cela_b = Aktor.objects.create(imie_nazwisko="Cela")
        adam = Rezyser.objects.create(imie_nazwisko="Adam")
        cela_rezyser_a = Rezyser.objects.create(imie_nazwisko="Cela")
        cela_rezyser_b = Rezyser.objects.create(imie_nazwisko="Cela")
        film = self._film()
        film.gatunki.set([romans, dramat])
        film.aktorzy.set([cela_b, anna, cela_a])
        film.rezyserzy.set([cela_rezyser_b, adam, cela_rezyser_a])
        seans = self._seans(film, self.teraz + timedelta(hours=2))
        pusty = self._seans(self._film("Bez osób"), self.teraz + timedelta(hours=3), sala=2)

        dane = self._dane(self.get(seans.pk))
        self.assertEqual(
            dane["movie"]["genres"],
            [
                {"id": dramat.pk, "name": "Alfa gatunek"},
                {"id": romans.pk, "name": "Beta gatunek"},
            ],
        )
        self.assertEqual(
            [osoba["name"] for osoba in dane["movie"]["actors"]],
            ["Anna", "Cela", "Cela"],
        )
        self.assertEqual(
            [osoba["id"] for osoba in dane["movie"]["actors"] if osoba["name"] == "Cela"],
            sorted([cela_a.pk, cela_b.pk]),
        )
        self.assertEqual(
            [osoba["id"] for osoba in dane["movie"]["directors"] if osoba["name"] == "Cela"],
            sorted([cela_rezyser_a.pk, cela_rezyser_b.pk]),
        )
        self.assertEqual(dane["movie"]["directors"][0], {"id": adam.pk, "name": "Adam"})
        for osoba in dane["movie"]["actors"] + dane["movie"]["directors"]:
            self.assertEqual(set(osoba), {"id", "name"})

        bez_relacji = self._dane(self.get(pusty.pk))["movie"]
        self.assertEqual(bez_relacji["genres"], [])
        self.assertEqual(bez_relacji["actors"], [])
        self.assertEqual(bez_relacji["directors"], [])

    def test_zwiastun_null_albo_adres_bez_zmian(self):
        adres = "https://example.com/zwiastun?x=1"
        bez = self._seans(self._film(zwiastun=""), self.teraz + timedelta(hours=1))
        z = self._seans(
            self._film(tytul="Ze zwiastunem", zwiastun=adres),
            self.teraz + timedelta(hours=2),
            sala=2,
        )
        self.assertIsNone(self._dane(self.get(bez.pk))["movie"]["trailer_url"])
        self.assertEqual(self._dane(self.get(z.pk))["movie"]["trailer_url"], adres)

    def test_sala_cena_zero_i_plakat_jak_na_liscie(self):
        katalog = mkdtemp()
        self.addCleanup(lambda: shutil.rmtree(katalog, ignore_errors=True))
        with override_settings(MEDIA_ROOT=katalog):
            png = BytesIO()
            Image.new("RGB", (8, 8), (10, 20, 30)).save(png, format="PNG")
            plik = SimpleUploadedFile("plakat.png", png.getvalue(), content_type="image/png")
            z_plakatem = Film.objects.create(
                tytul="Z plakatem szczegółów",
                opis="Opis testowy filmu.",
                data_premiery=date(2024, 1, 15),
                czas_trwania_minut=100,
                plakat=plik,
            )
            bez = self._film("Bez plakatu szczegółów")
            seans_plakatu = self._seans(z_plakatem, self.teraz + timedelta(hours=1), sala=3, cena=0)
            seans_bez = self._seans(bez, self.teraz + timedelta(hours=2), sala=1, cena=1500)
            szczegoly_plakatu = self._dane(self.get(seans_plakatu.pk))
            szczegoly_bez = self._dane(self.get(seans_bez.pk))
            with patch("repertoire.api_views.timezone.now", return_value=self.teraz):
                lista = self.klient.get(reverse("api_v1:screenings")).json()["results"]

        self.assertEqual(szczegoly_plakatu["room_number"], 3)
        self.assertIs(type(szczegoly_plakatu["room_number"]), int)
        self.assertEqual(szczegoly_plakatu["price_in_grosze"], 0)
        self.assertIs(type(szczegoly_plakatu["price_in_grosze"]), int)
        self.assertEqual(szczegoly_bez["room_number"], 1)
        oczekiwany_zastepczy = "http://testserver" + static(SCIEZKA_GRAFIKI_ZASTEPCZEJ)
        self.assertEqual(szczegoly_bez["movie"]["poster_url"], oczekiwany_zastepczy)
        self.assertTrue(szczegoly_plakatu["movie"]["poster_url"].startswith("http://testserver/"))
        self.assertIn("/media/", szczegoly_plakatu["movie"]["poster_url"])
        po_tytule = {element["movie"]["title"]: element["movie"]["poster_url"] for element in lista}
        self.assertEqual(po_tytule["Z plakatem szczegółów"], szczegoly_plakatu["movie"]["poster_url"])
        self.assertEqual(po_tytule["Bez plakatu szczegółów"], szczegoly_bez["movie"]["poster_url"])

    def test_czasy_w_warszawie_zima_i_lato(self):
        zimowy = self._seans(
            self._film("Zima"),
            datetime(2026, 1, 15, 18, 30, tzinfo=STREFA),
            sala=1,
        )
        letni = self._seans(
            self._film("Lato"),
            datetime(2026, 7, 15, 18, 30, tzinfo=STREFA),
            sala=2,
        )
        zima = self._dane(self.get(zimowy.pk, teraz=datetime(2026, 1, 1, tzinfo=UTC)))
        lato = self._dane(self.get(letni.pk, teraz=datetime(2026, 7, 1, tzinfo=UTC)))
        self.assertTrue(zima["starts_at"].endswith("+01:00"))
        self.assertTrue(zima["ends_at"].endswith("+01:00"))
        self.assertTrue(lato["starts_at"].endswith("+02:00"))
        self.assertTrue(lato["ends_at"].endswith("+02:00"))

    def test_dostepnosc_i_bookable(self):
        film = self._film()
        wolny = self._seans(film, self.teraz + timedelta(hours=2), sala=1, miejsca=5)
        pelny = self._seans(film, self.teraz + timedelta(hours=3), sala=2, miejsca=2)
        nadmiar = self._seans(film, self.teraz + timedelta(hours=4), sala=3, miejsca=1)
        granica = self._seans(film, self.teraz, sala=1, miejsca=4)
        wolny.rezerwacje.create(uzytkownik=self.widz, ilosc_miejsc=2, status=Rezerwacja.Status.POTWIERDZONA)
        wolny.rezerwacje.create(uzytkownik=self.widz, ilosc_miejsc=9, status=Rezerwacja.Status.ANULOWANA)
        pelny.rezerwacje.create(uzytkownik=self.widz, ilosc_miejsc=2, status=Rezerwacja.Status.POTWIERDZONA)
        nadmiar.rezerwacje.create(uzytkownik=self.widz, ilosc_miejsc=4, status=Rezerwacja.Status.POTWIERDZONA)

        dane_wolne = self._dane(self.get(wolny.pk))
        self.assertEqual(dane_wolne["available_seats"], 3)
        self.assertIs(dane_wolne["bookable"], True)
        dane_pelne = self._dane(self.get(pelny.pk))
        self.assertEqual(dane_pelne["available_seats"], 0)
        self.assertIs(dane_pelne["bookable"], False)
        dane_nadmiar = self._dane(self.get(nadmiar.pk))
        self.assertEqual(dane_nadmiar["available_seats"], 0)
        self.assertIs(dane_nadmiar["bookable"], False)
        self.assertIs(self._dane(self.get(granica.pk))["bookable"], False)

    def test_rozpoczety_i_dawny_seans_daja_200(self):
        film = self._film()
        rozpoczety = self._seans(film, self.teraz - timedelta(hours=1), sala=1)
        dawny = self._seans(film, self.teraz - timedelta(days=31), sala=2)
        for seans in (rozpoczety, dawny):
            dane = self._dane(self.get(seans.pk))
            self.assertIs(dane["bookable"], False)

    def test_archiwum_daje_404_a_przywrocenie_200(self):
        film = self._film(archiwum=True)
        seans = self._seans(film, self.teraz + timedelta(hours=2))
        klient = APIClient()
        klient.force_login(self.administrator)
        brak = self.get(seans.pk, klient=klient)
        self.assertEqual(brak.status_code, 404)
        self.assertEqual(brak.json()["error"]["code"], "not_found")
        film.czy_archiwum = False
        film.save(update_fields=["czy_archiwum"])
        self.assertEqual(self.get(seans.pk, klient=klient).status_code, 200)

    def test_brak_seansu_daje_json_404_bez_details(self):
        odpowiedz = self.get(MAKSYMALNE_ID_SEANSU)
        self.assertEqual(odpowiedz.status_code, 404)
        self.assertTrue(odpowiedz["Content-Type"].startswith("application/json"))
        dane = odpowiedz.json()
        self.assertEqual(set(dane), {"error"})
        self.assertEqual(set(dane["error"]), {"code", "message"})
        self.assertEqual(dane["error"]["code"], "not_found")
        self.assertEqual(dane["error"]["message"], KOMUNIKAT_NIE_ZNALEZIONO)

    def test_niepoprawny_identyfikator_daje_404_nie_500(self):
        cyfra_arabska = "\u0661"
        identyfikatory = [
            "abc",
            "0",
            "-1",
            "007",
            "1.5",
            "+1",
            "%201",
            "1%0A",
            "1_0",
            cyfra_arabska,
            str(MAKSYMALNE_ID_SEANSU),
            str(MAKSYMALNE_ID_SEANSU + 1),
            "9" * 20,
            "9" * 5001,
        ]
        for identyfikator in identyfikatory:
            with self.subTest(identyfikator=identyfikator[:24]):
                if identyfikator == str(MAKSYMALNE_ID_SEANSU + 1):
                    with CaptureQueriesContext(connection) as kontekst:
                        odpowiedz = self.klient.get(f"/api/v1/screenings/{identyfikator}/")
                    self.assertFalse(kontekst.captured_queries)
                else:
                    odpowiedz = self.klient.get(f"/api/v1/screenings/{identyfikator}/")
                self.assertEqual(odpowiedz.status_code, 404)
                self.assertNotEqual(odpowiedz.status_code, 500)
                self.assertTrue(odpowiedz["Content-Type"].startswith("application/json"))
                self.assertNotIn("details", odpowiedz.json()["error"])

    def test_odpowiedz_nie_ujawnia_rezerwujacych_i_jest_taka_sama(self):
        film = self._film()
        seans = self._seans(film, self.teraz + timedelta(hours=2), miejsca=8)
        seans.rezerwacje.create(
            uzytkownik=self.widz,
            ilosc_miejsc=1,
            status=Rezerwacja.Status.POTWIERDZONA,
        )
        gosc = self.get(seans.pk)
        wlasciciel = APIClient()
        wlasciciel.force_login(self.widz)
        swoja = self.get(seans.pk, klient=wlasciciel)
        self.assertEqual(gosc.content, swoja.content)
        tresc = gosc.content.decode()
        self.assertNotIn(self.widz.username, tresc)
        self.assertNotIn(self.widz.email, tresc)
        self.assertNotIn("tajny", tresc)
        klucze = set()

        def zbierz_klucze(wartosc):
            if isinstance(wartosc, dict):
                klucze.update(wartosc)
                for pozycja in wartosc.values():
                    zbierz_klucze(pozycja)
            elif isinstance(wartosc, list):
                for pozycja in wartosc:
                    zbierz_klucze(pozycja)

        zbierz_klucze(gosc.json())
        self.assertTrue(klucze <= KLUCZE_SEANSU | KLUCZE_FILMU | {"id", "name"})
        for klucz in klucze:
            for fragment in ("rezerw", "reserv", "user", "uzytkownik", "email"):
                self.assertNotIn(fragment, klucz)

    def test_parametry_zapytania_sa_ignorowane(self):
        seans = self._seans(self._film(), self.teraz + timedelta(hours=2))
        bez = self.get(seans.pk)
        z_parametrami = self.get(seans.pk, {"date": "zła", "genre": "abc", "page": "99"})
        self.assertEqual(z_parametrami.status_code, 200)
        self.assertEqual(z_parametrami.content, bez.content)

    def test_metody_inne_niz_get_daja_405_bez_details(self):
        seans = self._seans(self._film(), self.teraz + timedelta(hours=2))
        adres = self._adres(seans.pk)
        for metoda in ("options", "post", "put", "patch", "delete"):
            with self.subTest(metoda=metoda):
                odpowiedz = getattr(self.klient, metoda)(adres)
                self._assert_405(odpowiedz)
        self._assert_405(self.klient.generic("TRACE", adres))
        glowa = self.klient.head(adres)
        self.assertEqual(glowa.status_code, 405)
        self.assertIn("GET", glowa["Allow"])
        self.assertEqual(glowa.content, b"")

        zalogowany = APIClient(enforce_csrf_checks=True)
        zalogowany.force_login(self.widz)
        for metoda in ("post", "put", "patch", "delete", "options"):
            with self.subTest(metoda=metoda, csrf=True):
                odpowiedz = getattr(zalogowany, metoda)(adres)
                self.assertEqual(odpowiedz.status_code, 405)
                self.assertNotEqual(odpowiedz.status_code, 403)
                self.assertNotIn("details", odpowiedz.json()["error"])

    def _assert_405(self, odpowiedz):
        self.assertEqual(odpowiedz.status_code, 405, odpowiedz.content)
        self.assertIn("GET", odpowiedz["Allow"])
        self.assertTrue(odpowiedz["Content-Type"].startswith("application/json"))
        dane = odpowiedz.json()
        self.assertEqual(set(dane["error"]), {"code", "message"})
        self.assertEqual(dane["error"]["code"], "method_not_allowed")
        self.assertEqual(dane["error"]["message"], KOMUNIKAT_METODY)

    def test_negocjacja_zawsze_zwraca_json(self):
        seans = self._seans(self._film(), self.teraz + timedelta(hours=1))
        for naglowek in ("text/html", "application/xml"):
            with self.subTest(accept=naglowek):
                odpowiedz = self.get(seans.pk, HTTP_ACCEPT=naglowek)
                self.assertEqual(odpowiedz.status_code, 200)
                self.assertTrue(odpowiedz["Content-Type"].startswith("application/json"))
        odpowiedz = self.get(seans.pk, {"format": "api"})
        self.assertEqual(odpowiedz.status_code, 200)
        self.assertTrue(odpowiedz["Content-Type"].startswith("application/json"))

    def test_nieoczekiwany_wyjatek_daje_500_bez_szczegolow(self):
        seans = self._seans(self._film(), self.teraz + timedelta(hours=1))
        klient = APIClient()
        klient.raise_request_exception = False
        with self.assertLogs("repertoire.api_bledy", level="ERROR") as logi:
            with patch(
                "repertoire.api_views.seans_publiczny",
                side_effect=RuntimeError("tajny szczegół"),
            ):
                odpowiedz = klient.get(self._adres(seans.pk))
        self.assertTrue(any("tajny szczegół" in wpis for wpis in logi.output))
        self.assertEqual(odpowiedz.status_code, 500)
        tresc = odpowiedz.content.decode()
        dane = odpowiedz.json()
        self.assertEqual(set(dane["error"]), {"code", "message"})
        self.assertEqual(dane["error"]["code"], "internal_error")
        self.assertEqual(dane["error"]["message"], KOMUNIKAT_SERWERA)
        self.assertNotIn("tajny", tresc)
        self.assertNotIn("Traceback", tresc)
        self.assertNotIn("RuntimeError", tresc)

    def test_liczba_zapytan_nie_zalezy_od_liczby_relacji(self):
        def przygotuj(ile):
            film = self._film(f"Relacje {ile}")
            film.gatunki.set(Gatunek.objects.create(nazwa=f"Gatunek {ile}-{numer}") for numer in range(ile))
            film.aktorzy.set(Aktor.objects.create(imie_nazwisko=f"Aktor {ile}-{numer}") for numer in range(ile))
            film.rezyserzy.set(
                Rezyser.objects.create(imie_nazwisko=f"Reżyser {ile}-{numer}") for numer in range(ile)
            )
            seans = self._seans(film, self.teraz + timedelta(hours=ile), sala=ile)
            for numer in range(ile):
                seans.rezerwacje.create(
                    uzytkownik=self.widz,
                    ilosc_miejsc=1,
                    status=Rezerwacja.Status.POTWIERDZONA,
                )
            return seans

        maly = przygotuj(1)
        duzy = przygotuj(3)

        def licz(seans):
            with CaptureQueriesContext(connection) as kontekst:
                odpowiedz = self.get(seans.pk)
            self.assertEqual(odpowiedz.status_code, 200)
            return len(kontekst.captured_queries)

        self.assertEqual(licz(maly), licz(duzy))
        self.assertGreater(licz(maly), 0)
