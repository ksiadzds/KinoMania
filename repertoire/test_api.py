import os
import shutil
import subprocess
import sys
from datetime import UTC, date, datetime, timedelta
from io import BytesIO
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.templatetags.static import static
from django.test import TestCase
from django.test.utils import CaptureQueriesContext, override_settings
from django.urls import reverse
from PIL import Image
from rest_framework.exceptions import NotFound
from rest_framework.test import APIClient

from catalog.models import Film, Gatunek
from repertoire.api_bledy import (
    KOMUNIKAT_METODY,
    KOMUNIKAT_NIE_ZNALEZIONO,
    KOMUNIKAT_SERWERA,
    KOMUNIKAT_ZAPYTANIA,
    obsluz_wyjatek,
)
from repertoire.api_filtry import (
    KOMUNIKAT_CZASU,
    KOMUNIKAT_DATY,
    KOMUNIKAT_DOSTEPNOSCI,
    KOMUNIKAT_GATUNKU,
    KOMUNIKAT_JEDNEGO_GATUNKU,
    KOMUNIKAT_MIN_MAX,
    KOMUNIKAT_NUL,
    KOMUNIKAT_POWTORZENIA,
    KOMUNIKAT_STRONY,
    KOMUNIKAT_STRONY_POZA_ZAKRESEM,
    KOMUNIKAT_ZAKRESU_DATY,
)
from repertoire.forms import NAJWIEKSZE_ID_GATUNKU, NAJWIEKSZY_CZAS_MINUT, RepertuarFiltrForm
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
KLUCZE_FILMU = {"id", "title", "poster_url", "genres"}


class ListaSeansowApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.widz = get_user_model().objects.create_user(username="widz-api")
        cls.administrator = get_user_model().objects.create_superuser(
            username="admin-api",
        )
        cls.teraz = datetime(2026, 6, 15, 12, 0, tzinfo=UTC)
        cls.adres = reverse("api_v1:screenings")

    def setUp(self):
        self.klient = APIClient()

    def _film(self, tytul, minuty=100, archiwum=False, plakat=None):
        return Film.objects.create(
            tytul=tytul,
            opis="Opis testowy filmu.",
            data_premiery=date(2024, 1, 15),
            czas_trwania_minut=minuty,
            czy_archiwum=archiwum,
            plakat=plakat,
        )

    def _seans(self, film, czas, sala=1, miejsca=10, cena=2500):
        return Seans.objects.create(
            film=film,
            czas_rozpoczecia=czas,
            numer_sali=sala,
            ilosc_miejsc=miejsca,
            cena_grosze=cena,
        )

    def _rezerwacja(self, seans, miejsca, status=Rezerwacja.Status.POTWIERDZONA):
        return seans.rezerwacje.create(
            uzytkownik=self.widz,
            ilosc_miejsc=miejsca,
            status=status,
        )

    def _gatunek(self, nazwa):
        return Gatunek.objects.create(nazwa=nazwa)

    def get(self, params=None, teraz=None, klient=None, **extra):
        moment = self.teraz if teraz is None else teraz
        klient = self.klient if klient is None else klient
        with patch("repertoire.api_views.timezone.now", return_value=moment):
            return klient.get(self.adres, params or {}, **extra)

    def get_adres(self, adres, teraz=None, klient=None):
        moment = self.teraz if teraz is None else teraz
        klient = self.klient if klient is None else klient
        with patch("repertoire.api_views.timezone.now", return_value=moment):
            return klient.get(adres)

    def _ids(self, odpowiedz):
        self.assertEqual(odpowiedz.status_code, 200, odpowiedz.content)
        self.assertTrue(odpowiedz["Content-Type"].startswith("application/json"))
        dane = odpowiedz.json()
        self.assertEqual(set(dane), {"count", "next", "previous", "results"})
        return [element["id"] for element in dane["results"]], dane

    def _assert_invalid(self, odpowiedz, klucze, komunikaty=None):
        self.assertEqual(odpowiedz.status_code, 400, odpowiedz.content)
        self.assertTrue(odpowiedz["Content-Type"].startswith("application/json"))
        dane = odpowiedz.json()
        self.assertEqual(set(dane), {"error"})
        blad = dane["error"]
        self.assertEqual(set(blad), {"code", "message", "details"})
        self.assertEqual(blad["code"], "invalid_query")
        self.assertEqual(blad["message"], KOMUNIKAT_ZAPYTANIA)
        self.assertEqual(set(blad["details"]), set(klucze))
        for klucz in klucze:
            self.assertIsInstance(blad["details"][klucz], list)
            self.assertTrue(blad["details"][klucz])
            self.assertTrue(all(isinstance(tekst, str) for tekst in blad["details"][klucz]))
        if komunikaty:
            for klucz, komunikat in komunikaty.items():
                self.assertEqual(blad["details"][klucz], [komunikat])
        return blad

    def test_trasa_listy_i_szczegolow(self):
        self.assertEqual(reverse("api_v1:screenings"), "/api/v1/screenings/")
        self.assertEqual(
            reverse("api_v1:screening-detail", kwargs={"seans_id": 5}),
            "/api/v1/screenings/5/",
        )

    def test_komunikaty_filtrow_api_rowne_komunikatom_formularza(self):
        formularz = RepertuarFiltrForm({"date": "abc", "min_duration_minutes": "-1"})
        self.assertFalse(formularz.is_valid())
        blad = self._assert_invalid(
            self.get({"date": "abc", "min_duration_minutes": "-1"}),
            ["date", "min_duration_minutes"],
        )
        self.assertEqual(blad["details"]["date"], list(formularz.errors["date"]))
        self.assertEqual(
            blad["details"]["min_duration_minutes"],
            list(formularz.errors["min_duration_minutes"]),
        )

    def test_element_ma_pola_typy_gatunki_sale_i_cene_zero(self):
        dramat = self._gatunek("Dramat testowy")
        komedia = self._gatunek("Komedia testowa")
        romans = self._gatunek("Romans testowy")
        film = self._film("Wieczór w sali", minuty=125)
        film.gatunki.set([romans, dramat, komedia])
        pusty = self._film("Bez gatunków")
        self._seans(film, self.teraz + timedelta(hours=3), sala=2, miejsca=120, cena=3200)
        self._seans(pusty, self.teraz + timedelta(hours=4), sala=1, miejsca=5, cena=0)
        self._seans(
            self._film("Sala trzecia"),
            self.teraz + timedelta(hours=5),
            sala=3,
            cena=100,
        )

        _, dane = self._ids(self.get())
        self.assertEqual(dane["count"], 3)
        sale = []
        for element in dane["results"]:
            self.assertEqual(set(element), KLUCZE_SEANSU)
            self.assertEqual(set(element["movie"]), KLUCZE_FILMU)
            for nazwa in (
                "room_number",
                "price_in_grosze",
                "capacity",
                "available_seats",
                "duration_minutes",
                "id",
            ):
                self.assertIs(type(element[nazwa]), int)
            self.assertIs(type(element["bookable"]), bool)
            self.assertEqual(element["currency"], "PLN")
            self.assertIs(type(element["movie"]["id"]), int)
            sale.append(element["room_number"])
            for gatunek in element["movie"]["genres"]:
                self.assertEqual(set(gatunek), {"id", "name"})
            nazwy = [gatunek["name"] for gatunek in element["movie"]["genres"]]
            self.assertEqual(nazwy, sorted(nazwy))
        self.assertEqual(sale, [2, 1, 3])
        pierwszy = dane["results"][0]
        self.assertEqual(
            pierwszy["movie"]["genres"],
            [
                {"id": dramat.pk, "name": "Dramat testowy"},
                {"id": komedia.pk, "name": "Komedia testowa"},
                {"id": romans.pk, "name": "Romans testowy"},
            ],
        )
        self.assertEqual(pierwszy["duration_minutes"], 125)
        self.assertEqual(pierwszy["price_in_grosze"], 3200)
        self.assertEqual(pierwszy["capacity"], 120)
        bez_gatunku = dane["results"][1]
        self.assertEqual(bez_gatunku["movie"]["genres"], [])
        self.assertEqual(bez_gatunku["price_in_grosze"], 0)
        self.assertIs(type(bez_gatunku["price_in_grosze"]), int)

    def test_plakat_i_grafika_zastepcza_sa_adresami_bezwzglednymi(self):
        with override_settings(MEDIA_ROOT=self._katalog_mediow()):
            png = BytesIO()
            Image.new("RGB", (8, 8), (10, 20, 30)).save(png, format="PNG")
            plik = SimpleUploadedFile("plakat.png", png.getvalue(), content_type="image/png")
            z_plakatem = self._film("Z plakatem", plakat=plik)
            bez = self._film("Bez plakatu")
            self._seans(z_plakatem, self.teraz + timedelta(hours=1), sala=1)
            self._seans(bez, self.teraz + timedelta(hours=2), sala=2)
            _, dane = self._ids(self.get())

        adresy = {element["movie"]["title"]: element["movie"]["poster_url"] for element in dane["results"]}
        self.assertIn("/media/", adresy["Z plakatem"])
        self.assertTrue(adresy["Z plakatem"].startswith("http://testserver/"))
        self.assertNotIn(SCIEZKA_GRAFIKI_ZASTEPCZEJ, adresy["Z plakatem"])
        self.assertEqual(
            adresy["Bez plakatu"],
            "http://testserver" + static(SCIEZKA_GRAFIKI_ZASTEPCZEJ),
        )

    def _katalog_mediow(self):
        from tempfile import mkdtemp

        katalog = mkdtemp()
        self.addCleanup(lambda: shutil.rmtree(katalog, ignore_errors=True))
        return katalog

    def test_czasy_w_warszawie_przez_polnoc_i_zmiane_czasu(self):
        przypadki = (
            (
                datetime(2026, 1, 15, 18, 30, tzinfo=STREFA),
                90,
                "2026-01-15T18:30:00+01:00",
                "2026-01-15T20:00:00+01:00",
            ),
            (
                datetime(2026, 7, 15, 18, 30, tzinfo=STREFA),
                90,
                "2026-07-15T18:30:00+02:00",
                "2026-07-15T20:00:00+02:00",
            ),
            (
                datetime(2026, 11, 16, 23, 30, tzinfo=STREFA),
                90,
                "2026-11-16T23:30:00+01:00",
                "2026-11-17T01:00:00+01:00",
            ),
            (
                datetime(2026, 3, 29, 1, 30, tzinfo=STREFA),
                120,
                "2026-03-29T01:30:00+01:00",
                "2026-03-29T04:30:00+02:00",
            ),
            (
                datetime(2026, 10, 25, 1, 30, tzinfo=STREFA),
                120,
                "2026-10-25T01:30:00+02:00",
                "2026-10-25T02:30:00+01:00",
            ),
        )
        for start, minuty, oczekiwany_start, oczekiwany_koniec in przypadki:
            with self.subTest(start=oczekiwany_start):
                film = self._film(f"Czas {oczekiwany_start}", minuty=minuty)
                seans = self._seans(film, start)
                _, dane = self._ids(self.get({"date": start.date().isoformat()}))
                element = next(item for item in dane["results"] if item["id"] == seans.pk)
                self.assertEqual(element["starts_at"], oczekiwany_start)
                self.assertEqual(element["ends_at"], oczekiwany_koniec)

    def test_dostepnosc_i_bookable(self):
        film = self._film("Miejsca")
        wolny = self._seans(film, self.teraz + timedelta(hours=2), sala=1, miejsca=5)
        self._rezerwacja(wolny, 2)
        self._rezerwacja(wolny, 1, status=Rezerwacja.Status.ANULOWANA)
        jedno = self._seans(film, self.teraz + timedelta(hours=3), sala=2, miejsca=4)
        self._rezerwacja(jedno, 3)
        pelny = self._seans(film, self.teraz + timedelta(hours=4), sala=3, miejsca=2)
        self._rezerwacja(pelny, 2)
        nadmiar = self._seans(film, self.teraz + timedelta(hours=5), sala=1, miejsca=2)
        self._rezerwacja(nadmiar, 5)
        rozpoczety = self._seans(film, self.teraz - timedelta(minutes=1), sala=2, miejsca=8)
        granica = self._seans(film, self.teraz, sala=3, miejsca=8)

        _, dane = self._ids(self.get({"date": "2026-06-15"}))
        po_id = {element["id"]: element for element in dane["results"]}
        self.assertEqual(po_id[wolny.pk]["available_seats"], 3)
        self.assertIs(po_id[wolny.pk]["bookable"], True)
        self.assertEqual(po_id[jedno.pk]["available_seats"], 1)
        self.assertIs(po_id[jedno.pk]["bookable"], True)
        self.assertEqual(po_id[pelny.pk]["available_seats"], 0)
        self.assertIs(po_id[pelny.pk]["bookable"], False)
        self.assertEqual(po_id[nadmiar.pk]["available_seats"], 0)
        self.assertIs(po_id[nadmiar.pk]["bookable"], False)
        self.assertIs(po_id[rozpoczety.pk]["bookable"], False)
        self.assertEqual(po_id[rozpoczety.pk]["available_seats"], 8)
        self.assertIs(po_id[granica.pk]["bookable"], False)

        _, tylko_wolne = self._ids(self.get({"date": "2026-06-15", "available_only": "true"}))
        self.assertEqual(
            [element["id"] for element in tylko_wolne["results"]],
            [wolny.pk, jedno.pk],
        )
        self.assertTrue(all(element["bookable"] for element in tylko_wolne["results"]))
        _, bez_ograniczenia = self._ids(
            self.get({"date": "2026-06-15", "available_only": "false"})
        )
        self.assertEqual(len(bez_ograniczenia["results"]), 6)

    def test_archiwum_znika_z_listy_i_count_takze_dla_administratora(self):
        publiczny = self._film("Publiczny pokaz")
        archiwum = self._film("Archiwalna taśma", archiwum=True)
        self._seans(publiczny, self.teraz + timedelta(days=1))
        self._seans(archiwum, self.teraz + timedelta(days=1))
        self._seans(publiczny, datetime(2026, 1, 10, 18, tzinfo=UTC))
        self._seans(archiwum, datetime(2026, 1, 10, 18, tzinfo=UTC))
        oczekiwane = None
        for konto in (None, self.widz, self.administrator):
            with self.subTest(konto=getattr(konto, "username", None)):
                self.klient.logout()
                if konto is not None:
                    self.klient.force_login(konto)
                _, bez_daty = self._ids(self.get())
                self.assertEqual([element["movie"]["title"] for element in bez_daty["results"]], ["Publiczny pokaz"])
                self.assertEqual(bez_daty["count"], 1)
                _, z_data = self._ids(self.get({"date": "2026-01-10"}))
                self.assertEqual(z_data["count"], 1)
                self.assertEqual(z_data["results"][0]["movie"]["title"], "Publiczny pokaz")
                _, szukane = self._ids(self.get({"search": "Archiwalna taśma"}))
                self.assertEqual(szukane["count"], 0)
                self.assertEqual(szukane["results"], [])
                if oczekiwane is None:
                    oczekiwane = (bez_daty, z_data, szukane)
                else:
                    self.assertEqual((bez_daty, z_data, szukane), oczekiwane)

    def test_bez_daty_tylko_przyszle_od_najwczesniejszego(self):
        film = self._film("Kolejność")
        pozniejszy = self._seans(film, self.teraz + timedelta(hours=5), sala=1)
        wczesniejszy = self._seans(film, self.teraz + timedelta(hours=2), sala=2)
        remis = self._seans(film, self.teraz + timedelta(hours=5), sala=3)
        self._seans(film, self.teraz, sala=1)
        self._seans(film, self.teraz - timedelta(hours=1), sala=2)

        identyfikatory, dane = self._ids(self.get())
        self.assertEqual(identyfikatory, [wczesniejszy.pk, pozniejszy.pk, remis.pk])
        self.assertEqual(dane["count"], 3)
        self.assertLess(pozniejszy.pk, wczesniejszy.pk)
        self.assertLess(pozniejszy.pk, remis.pk)

    def test_date_dnia_lokalnego_i_bledy(self):
        film = self._film("Granica doby")
        przed_polnoca = self._seans(
            film,
            datetime(2026, 11, 5, 23, 30, tzinfo=STREFA),
            sala=1,
        )
        po_polnocy = self._seans(
            film,
            datetime(2026, 11, 6, 0, 30, tzinfo=STREFA),
            sala=2,
        )
        zmiana_25 = self._seans(film, datetime(2026, 10, 25, 22, 30, tzinfo=UTC), sala=3)
        zmiana_26 = self._seans(film, datetime(2026, 10, 25, 23, 0, tzinfo=UTC), sala=1)
        rozpoczety = self._seans(film, datetime(2026, 11, 5, 10, 0, tzinfo=STREFA), sala=2)

        ids_5, _ = self._ids(self.get({"date": "2026-11-05"}))
        self.assertEqual(ids_5, [rozpoczety.pk, przed_polnoca.pk])
        w_trakcie_dnia = self.get(
            {"date": "2026-11-05"},
            teraz=datetime(2026, 11, 5, 12, 0, tzinfo=STREFA),
        )
        po_id = {element["id"]: element for element in w_trakcie_dnia.json()["results"]}
        self.assertIs(po_id[rozpoczety.pk]["bookable"], False)
        self.assertIs(po_id[przed_polnoca.pk]["bookable"], True)
        ids_6, _ = self._ids(self.get({"date": "2026-11-06"}))
        self.assertEqual(ids_6, [po_polnocy.pk])
        ids_25, _ = self._ids(self.get({"date": "2026-10-25"}))
        self.assertEqual(ids_25, [zmiana_25.pk])
        ids_26, _ = self._ids(self.get({"date": "2026-10-26"}))
        self.assertEqual(ids_26, [zmiana_26.pk])

        for wartosc in (
            "",
            "2026-13-01",
            "2026-02-30",
            "20261105",
            "2026-1-5",
            "abc",
            "2026-11-05 ",
            "2026-11-05\n",
            "2026-11-0\u0665",
        ):
            with self.subTest(date=wartosc):
                self._assert_invalid(
                    self.get({"date": wartosc}),
                    ["date"],
                    {"date": KOMUNIKAT_DATY},
                )
        for wartosc in ("1899-12-31", "3000-01-01"):
            with self.subTest(date=wartosc):
                self._assert_invalid(
                    self.get({"date": wartosc}),
                    ["date"],
                    {"date": KOMUNIKAT_ZAKRESU_DATY},
                )
        self._assert_invalid(
            self.get({"date": ["2026-11-05", "2026-11-06"]}),
            ["date"],
            {"date": KOMUNIKAT_POWTORZENIA},
        )

    def test_search_wielkosci_liter_spacji_i_nul(self):
        self._seans(self._film("Żółta łódź"), self.teraz + timedelta(hours=1), sala=1)
        self._seans(self._film("Inny tytuł"), self.teraz + timedelta(hours=2), sala=2)

        for fraza in ("żółta", "ŻÓŁTA ŁÓDŹ", "  Żółta łódź  "):
            with self.subTest(search=fraza):
                _, dane = self._ids(self.get({"search": fraza}))
                self.assertEqual(dane["count"], 1)
                self.assertEqual(dane["results"][0]["movie"]["title"], "Żółta łódź")
        _, puste = self._ids(self.get({"search": "   "}))
        self.assertEqual(puste["count"], 2)
        _, dluga = self._ids(self.get({"search": "x" * 4000}))
        self.assertEqual(dluga["count"], 0)
        for fraza in ("100%", "a&b=c", "łódź/noc"):
            with self.subTest(search=fraza):
                self.assertEqual(self.get({"search": fraza}).status_code, 200)
        for fraza in ("\x00", "abc\x00"):
            with self.subTest(search=fraza):
                self._assert_invalid(
                    self.get({"search": fraza}),
                    ["search"],
                    {"search": KOMUNIKAT_NUL},
                )
        self._assert_invalid(
            self.get({"search": ["a", "b"]}),
            ["search"],
            {"search": KOMUNIKAT_POWTORZENIA},
        )

    def test_genre_poprawne_i_odrzucone(self):
        komedia = self._gatunek("Komedia API")
        horror = self._gatunek("Horror API")
        film = self._film("Z komedią")
        film.gatunki.add(komedia)
        self._seans(film, self.teraz + timedelta(hours=1))
        inny = self._film("Z horrorem")
        inny.gatunki.add(horror)
        self._seans(inny, self.teraz + timedelta(hours=2), sala=2)

        ids, dane = self._ids(self.get({"genre": str(komedia.pk)}))
        self.assertEqual(ids, [film.seanse.get().pk])
        self.assertEqual(dane["count"], 1)
        _, bez = self._ids(self.get())
        self.assertEqual(bez["count"], 2)
        _, nieistniejacy = self._ids(self.get({"genre": str(komedia.pk + horror.pk + 1000)}))
        self.assertEqual(nieistniejacy["count"], 0)
        self.assertEqual(nieistniejacy["results"], [])

        for wartosc in ("", "0", "-1", "abc", "1.5", "+1", " 1", "1\n", "1_0", "\u0663"):
            with self.subTest(genre=wartosc):
                self._assert_invalid(
                    self.get({"genre": wartosc}),
                    ["genre"],
                    {"genre": KOMUNIKAT_GATUNKU},
                )
        self._assert_invalid(
            self.get({"genre": [str(komedia.pk), str(horror.pk)]}),
            ["genre"],
            {"genre": KOMUNIKAT_JEDNEGO_GATUNKU},
        )

    def test_genre_i_czas_poza_kolumna_nie_daja_500(self):
        film = self._film("Wciąż widoczny", minuty=80)
        self._seans(film, self.teraz + timedelta(hours=2))
        _, rowne = self._ids(self.get({"genre": str(NAJWIEKSZE_ID_GATUNKU)}))
        self.assertEqual(rowne["count"], 0)
        self.assertEqual(rowne["results"], [])
        with CaptureQueriesContext(connection) as kontekst:
            _, wieksze = self._ids(self.get({"genre": str(2**70)}))
        self.assertEqual(wieksze["count"], 0)
        self.assertNotIn(str(2**70), " ".join(zapytanie["sql"] for zapytanie in kontekst.captured_queries))

        with CaptureQueriesContext(connection) as kontekst:
            _, za_duze_min = self._ids(
                self.get({"min_duration_minutes": "99999999999999999999"})
            )
        self.assertEqual(za_duze_min["count"], 0)
        self.assertNotIn("99999999999999999999", " ".join(z["sql"] for z in kontekst.captured_queries))
        _, bez_gornego = self._ids(self.get())
        with CaptureQueriesContext(connection) as kontekst:
            _, za_duze_max = self._ids(
                self.get({"max_duration_minutes": str(NAJWIEKSZY_CZAS_MINUT + 1)})
            )
        self.assertEqual(za_duze_max["results"], bez_gornego["results"])
        self.assertNotIn(
            str(NAJWIEKSZY_CZAS_MINUT + 1),
            " ".join(z["sql"] for z in kontekst.captured_queries),
        )
        self._assert_invalid(
            self.get(
                {
                    "min_duration_minutes": str(10**40),
                    "max_duration_minutes": str(10**39),
                }
            ),
            ["min_duration_minutes", "max_duration_minutes"],
            {
                "min_duration_minutes": KOMUNIKAT_MIN_MAX,
                "max_duration_minutes": KOMUNIKAT_MIN_MAX,
            },
        )
        _, oba_za_duze = self._ids(
            self.get(
                {
                    "min_duration_minutes": str(10**20),
                    "max_duration_minutes": str(10**21),
                }
            )
        )
        self.assertEqual(oba_za_duze["count"], 0)
        ciag = "9" * 5001
        for nazwa in ("min_duration_minutes", "max_duration_minutes", "genre", "page"):
            with self.subTest(parametr=nazwa):
                self.assertEqual(self.get({nazwa: ciag}).status_code, 400)
                self.assertNotIn("Traceback", self.get({nazwa: ciag}).content.decode())

    def test_available_only_odrzucone_wartosci(self):
        for wartosc in ("", "TRUE", "1", "yes", "True", "False"):
            with self.subTest(available_only=wartosc):
                self._assert_invalid(
                    self.get({"available_only": wartosc}),
                    ["available_only"],
                    {"available_only": KOMUNIKAT_DOSTEPNOSCI},
                )
        self._assert_invalid(
            self.get({"available_only": ["true", "false"]}),
            ["available_only"],
            {"available_only": KOMUNIKAT_POWTORZENIA},
        )

    def test_czas_trwania_wlacznie_i_bledy(self):
        krotki = self._film("Krótki", minuty=90)
        sredni = self._film("Średni", minuty=100)
        dlugi = self._film("Długi", minuty=120)
        self._seans(krotki, self.teraz + timedelta(hours=1), sala=1)
        self._seans(sredni, self.teraz + timedelta(hours=2), sala=2)
        self._seans(dlugi, self.teraz + timedelta(hours=3), sala=3)

        def tytuly(params):
            _, dane = self._ids(self.get(params))
            return [element["movie"]["title"] for element in dane["results"]]

        self.assertEqual(tytuly({"min_duration_minutes": "100", "max_duration_minutes": "120"}), ["Średni", "Długi"])
        self.assertEqual(tytuly({"min_duration_minutes": "100"}), ["Średni", "Długi"])
        self.assertEqual(tytuly({"max_duration_minutes": "100"}), ["Krótki", "Średni"])
        self._assert_invalid(
            self.get({"min_duration_minutes": "121", "max_duration_minutes": "90"}),
            ["min_duration_minutes", "max_duration_minutes"],
            {
                "min_duration_minutes": KOMUNIKAT_MIN_MAX,
                "max_duration_minutes": KOMUNIKAT_MIN_MAX,
            },
        )
        for nazwa in ("min_duration_minutes", "max_duration_minutes"):
            for wartosc in ("", "-1", "abc", "+5", " 5", "5\n", "5_0", "\u0665"):
                with self.subTest(parametr=nazwa, wartosc=wartosc):
                    self._assert_invalid(
                        self.get({nazwa: wartosc}),
                        [nazwa],
                        {nazwa: KOMUNIKAT_CZASU},
                    )
            self._assert_invalid(
                self.get({nazwa: ["10", "20"]}),
                [nazwa],
                {nazwa: KOMUNIKAT_POWTORZENIA},
            )

    def test_filtry_lacza_sie_przez_and(self):
        komedia = self._gatunek("Komedia łączona")
        horror = self._gatunek("Horror łączony")
        pasujacy = self._film("Pasujący", minuty=100)
        pasujacy.gatunki.add(komedia)
        pelny = self._film("Pełny", minuty=100)
        pelny.gatunki.add(komedia)
        inny_gatunek = self._film("Inny gatunek", minuty=100)
        inny_gatunek.gatunki.add(horror)
        krotki = self._film("Za krótki", minuty=40)
        krotki.gatunki.add(komedia)
        inny_dzien = self._film("Inny dzień", minuty=100)
        inny_dzien.gatunki.add(komedia)
        termin = datetime(2026, 6, 20, 18, 0, tzinfo=STREFA)
        pokaz = self._seans(pasujacy, termin, sala=1, miejsca=5)
        zajety = self._seans(pelny, termin + timedelta(hours=3), sala=2, miejsca=1)
        self._rezerwacja(zajety, 1)
        self._seans(inny_gatunek, termin + timedelta(hours=6), sala=3)
        self._seans(krotki, termin + timedelta(hours=8), sala=1)
        self._seans(inny_dzien, termin + timedelta(days=1), sala=2)

        ids, dane = self._ids(
            self.get(
                {
                    "genre": str(komedia.pk),
                    "date": "2026-06-20",
                    "available_only": "true",
                    "min_duration_minutes": "90",
                    "max_duration_minutes": "110",
                }
            )
        )
        self.assertEqual(ids, [pokaz.pk])
        self.assertEqual(dane["count"], 1)

    def test_paginacja_i_linki_z_filtrami(self):
        film = self._film("Paginacja Łódź")
        identyfikatory = [
            self._seans(
                film,
                self.teraz + timedelta(hours=index + 1),
                sala=(index % 3) + 1,
            ).pk
            for index in range(45)
        ]
        parametry = {
            "search": "Paginacja Łódź",
            "available_only": "false",
            "min_duration_minutes": "0",
        }
        _, pierwsza = self._ids(self.get(parametry))
        self.assertEqual(pierwsza["count"], 45)
        self.assertEqual(len(pierwsza["results"]), 20)
        self.assertIsNone(pierwsza["previous"])
        self.assertEqual(
            [element["id"] for element in pierwsza["results"]],
            identyfikatory[:20],
        )
        self._assert_link(pierwsza["next"], {**parametry, "page": ["2"]})
        self.assertNotIn("Ł", pierwsza["next"])
        self.assertIn("%C5%81", pierwsza["next"])

        druga_odpowiedz = self.get_adres(pierwsza["next"])
        _, druga = self._ids(druga_odpowiedz)
        self.assertEqual(len(druga["results"]), 20)
        self.assertEqual([element["id"] for element in druga["results"]], identyfikatory[20:40])
        self._assert_link(druga["next"], {**parametry, "page": ["3"]})
        self._assert_link(druga["previous"], parametry)
        self.assertNotIn("page=", druga["previous"])

        _, trzecia = self._ids(self.get_adres(druga["next"]))
        self.assertEqual(len(trzecia["results"]), 5)
        self.assertEqual([element["id"] for element in trzecia["results"]], identyfikatory[40:])
        self.assertIsNone(trzecia["next"])
        self._assert_link(trzecia["previous"], {**parametry, "page": ["2"]})

        _, domyslna = self._ids(self.get(parametry))
        self.assertEqual(
            [element["id"] for element in domyslna["results"]],
            identyfikatory[:20],
        )

    def _assert_link(self, adres, oczekiwane):
        czesci = urlsplit(adres)
        self.assertEqual(czesci.path, "/api/v1/screenings/")
        odczytane = parse_qs(czesci.query, keep_blank_values=True)
        self.assertEqual(odczytane, {klucz: [wartosc] if isinstance(wartosc, str) else wartosc for klucz, wartosc in oczekiwane.items()})

    def test_page_bledy_i_pusty_wynik(self):
        film = self._film("Jedna strona")
        self._seans(film, self.teraz + timedelta(hours=1))
        for wartosc in ("0", "-1", "abc", "", "1.5", "+1", " 1", "1\n", "1_0"):
            with self.subTest(page=wartosc):
                self._assert_invalid(
                    self.get({"page": wartosc}),
                    ["page"],
                    {"page": KOMUNIKAT_STRONY},
                )
        self._assert_invalid(
            self.get({"page": ["1", "2"]}),
            ["page"],
            {"page": KOMUNIKAT_POWTORZENIA},
        )
        self._assert_invalid(
            self.get({"page": "99"}),
            ["page"],
            {"page": KOMUNIKAT_STRONY_POZA_ZAKRESEM},
        )
        self.assertNotEqual(self.get({"page": "99"}).status_code, 404)
        _, pusta = self._ids(self.get({"search": "brak takiego tytułu", "page": "1"}))
        self.assertEqual(pusta["count"], 0)
        self.assertEqual(pusta["results"], [])
        self._assert_invalid(
            self.get({"search": "brak takiego tytułu", "page": "2"}),
            ["page"],
            {"page": KOMUNIKAT_STRONY_POZA_ZAKRESEM},
        )
        with CaptureQueriesContext(connection) as kontekst:
            blad = self._assert_invalid(
                self.get({"date": "abc", "page": "99"}),
                ["date"],
                {"date": KOMUNIKAT_DATY},
            )
        self.assertNotIn("page", blad["details"])
        self.assertFalse(
            any("repertoire_seans" in zapytanie["sql"] for zapytanie in kontekst.captured_queries)
        )

    def test_bledy_parametrow_zbierane_naraz(self):
        self._assert_invalid(
            self.get({"date": "abc", "genre": "0", "available_only": "yes"}),
            ["date", "genre", "available_only"],
            {
                "date": KOMUNIKAT_DATY,
                "genre": KOMUNIKAT_GATUNKU,
                "available_only": KOMUNIKAT_DOSTEPNOSCI,
            },
        )
        self.assertEqual(self.get({"nieznany": "parametr"}).status_code, 200)

    def test_metody_inne_niz_get_daja_405(self):
        for metoda in ("options", "post", "put", "patch", "delete", "trace"):
            with self.subTest(metoda=metoda):
                odpowiedz = getattr(self.klient, metoda)(self.adres)
                self.assertEqual(odpowiedz.status_code, 405, metoda)
                self.assertIn("GET", odpowiedz["Allow"])
                self.assertTrue(odpowiedz["Content-Type"].startswith("application/json"))
                dane = odpowiedz.json()
                self.assertEqual(dane["error"]["code"], "method_not_allowed")
                self.assertEqual(dane["error"]["message"], KOMUNIKAT_METODY)
                self.assertNotIn("details", dane["error"])
                self.assertNotIn("Traceback", odpowiedz.content.decode())
        glowa = self.klient.head(self.adres)
        self.assertEqual(glowa.status_code, 405)
        self.assertIn("GET", glowa["Allow"])
        self.assertEqual(glowa.content, b"")

        zalogowany = APIClient(enforce_csrf_checks=True)
        zalogowany.force_login(self.widz)
        for metoda in ("post", "put", "patch", "delete"):
            with self.subTest(metoda=metoda, csrf=True):
                odpowiedz = getattr(zalogowany, metoda)(self.adres)
                self.assertEqual(odpowiedz.status_code, 405)
                self.assertNotEqual(odpowiedz.status_code, 403)
                self.assertNotIn("details", odpowiedz.json()["error"])

    def test_import_widokow_drf_przed_api_views_nie_zrywa_konfiguracji(self):
        kod = (
            "import django; django.setup(); "
            "import rest_framework.views; import rest_framework.generics"
        )
        wynik = subprocess.run(
            [sys.executable, "-c", kod],
            cwd=settings.BASE_DIR,
            env={**os.environ, "DJANGO_SETTINGS_MODULE": "config.settings"},
            capture_output=True,
            text=True,
        )
        self.assertEqual(wynik.returncode, 0, wynik.stderr)

    def test_zbyt_wiele_parametrow_zapytania_daje_400(self):
        klient = APIClient()
        klient.raise_request_exception = False
        with self.assertNoLogs("repertoire.api_bledy", level="ERROR"):
            granica = self.get({f"x{numer}": "1" for numer in range(1000)}, klient=klient)
            self.assertEqual(granica.status_code, 200)

            for parametry in (
                {f"x{numer}": "1" for numer in range(1001)},
                {"genre": ["1"] * 1001},
            ):
                odpowiedz = self.get(parametry, klient=klient)
                self.assertEqual(odpowiedz.status_code, 400)
                self.assertTrue(odpowiedz["Content-Type"].startswith("application/json"))
                dane = odpowiedz.json()
                self.assertEqual(dane["error"]["code"], "invalid_query")
                self.assertEqual(dane["error"]["message"], KOMUNIKAT_ZAPYTANIA)
                self.assertEqual(dane["error"]["details"], {})
                self.assertNotIn("Traceback", odpowiedz.content.decode())

    def test_negocjacja_zawsze_zwraca_json(self):
        self._seans(self._film("JSON"), self.teraz + timedelta(hours=1))
        for naglowek in ("text/html", "application/xml", "*/*"):
            with self.subTest(accept=naglowek):
                odpowiedz = self.get(HTTP_ACCEPT=naglowek)
                self.assertEqual(odpowiedz.status_code, 200)
                self.assertTrue(odpowiedz["Content-Type"].startswith("application/json"))
                self.assertIn("count", odpowiedz.json())
        for format_zapytania in ("api", "xml", "json"):
            with self.subTest(format=format_zapytania):
                odpowiedz = self.get({"format": format_zapytania})
                self.assertEqual(odpowiedz.status_code, 200)
                self.assertTrue(odpowiedz["Content-Type"].startswith("application/json"))

    def test_nieoczekiwany_wyjatek_daje_500_bez_szczegolow(self):
        klient = APIClient()
        klient.raise_request_exception = False
        with self.assertLogs("repertoire.api_bledy", level="ERROR") as logi:
            with patch(
                "repertoire.api_views.seanse_repertuaru",
                side_effect=RuntimeError("tajny szczegół"),
            ):
                odpowiedz = klient.get(self.adres)
        self.assertTrue(any("tajny szczegół" in wpis for wpis in logi.output))
        self.assertEqual(odpowiedz.status_code, 500)
        self.assertTrue(odpowiedz["Content-Type"].startswith("application/json"))
        tresc = odpowiedz.content.decode()
        dane = odpowiedz.json()
        self.assertEqual(set(dane), {"error"})
        self.assertEqual(set(dane["error"]), {"code", "message"})
        self.assertEqual(dane["error"]["code"], "internal_error")
        self.assertEqual(dane["error"]["message"], KOMUNIKAT_SERWERA)
        self.assertNotIn("details", dane["error"])
        self.assertNotIn("tajny", tresc)
        self.assertNotIn("Traceback", tresc)
        self.assertNotIn("RuntimeError", tresc)

    def test_handler_not_found(self):
        odpowiedz = obsluz_wyjatek(NotFound(), {})
        self.assertEqual(odpowiedz.status_code, 404)
        self.assertEqual(odpowiedz.data["error"]["code"], "not_found")
        self.assertEqual(odpowiedz.data["error"]["message"], KOMUNIKAT_NIE_ZNALEZIONO)
        self.assertNotIn("details", odpowiedz.data["error"])

    def test_liczba_zapytan_nie_rosnie_z_liczba_seansow(self):
        gatunki = [self._gatunek(nazwa) for nazwa in ("Alfa API", "Beta API", "Gamma API")]

        def dodaj(numer):
            film = self._film(f"Zapytanie {numer}")
            film.gatunki.set(gatunki)
            seans = self._seans(
                film,
                self.teraz + timedelta(hours=numer + 1),
                sala=(numer % 3) + 1,
            )
            self._rezerwacja(seans, 1)

        dodaj(0)

        def licz():
            with CaptureQueriesContext(connection) as kontekst:
                odpowiedz = self.get()
            self.assertEqual(odpowiedz.status_code, 200)
            return len(kontekst.captured_queries), odpowiedz.json()["count"]

        pierwsze, count_1 = licz()
        for numer in range(1, 20):
            dodaj(numer)
        drugie, count_20 = licz()
        self.assertEqual(count_1, 1)
        self.assertEqual(count_20, 20)
        self.assertEqual(pierwsze, drugie)
        self.assertGreater(pierwsze, 0)
