from datetime import UTC, date, datetime, timedelta
from unittest.mock import patch

import yaml
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from catalog.models import Aktor, Film, Gatunek, Rezyser
from drf_spectacular.drainage import GENERATOR_STATS, reset_generator_stats
from drf_spectacular.generators import SchemaGenerator
from repertoire.models import Seans

NAGLOWEK_JSON = "application/vnd.oai.openapi+json"
PARAMETRY_LISTY = {
    "date",
    "search",
    "genre",
    "available_only",
    "min_duration_minutes",
    "max_duration_minutes",
    "page",
}


class OpenApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.widz = get_user_model().objects.create_user(username="widz-openapi")
        cls.teraz = datetime(2026, 6, 15, 12, 0, tzinfo=UTC)
        gatunek = Gatunek.objects.create(nazwa="Dramat OpenAPI")
        aktor = Aktor.objects.create(imie_nazwisko="Anna OpenAPI")
        rezyser = Rezyser.objects.create(imie_nazwisko="Adam OpenAPI")
        film = Film.objects.create(
            tytul="Film OpenAPI",
            opis="Opis testowy filmu.",
            data_premiery=date(2024, 1, 15),
            czas_trwania_minut=100,
        )
        film.gatunki.set([gatunek])
        film.aktorzy.set([aktor])
        film.rezyserzy.set([rezyser])
        cls.seans = Seans.objects.create(
            film=film,
            czas_rozpoczecia=cls.teraz + timedelta(hours=2),
            numer_sali=1,
            ilosc_miejsc=10,
            cena_grosze=0,
        )

    def setUp(self):
        self.klient = APIClient()

    def _schemat_json(self, klient=None):
        klient = self.klient if klient is None else klient
        odpowiedz = klient.get("/api/schema/", HTTP_ACCEPT=NAGLOWEK_JSON)
        self.assertEqual(odpowiedz.status_code, 200, odpowiedz.content)
        self.assertIn("json", odpowiedz["Content-Type"])
        return odpowiedz.json()

    def test_schemat_yaml_i_json_dla_goscia_i_zalogowanego(self):
        gosc = self.klient.get("/api/schema/")
        self.assertEqual(gosc.status_code, 200)
        dokument = yaml.safe_load(gosc.content)
        self.assertEqual(dokument["openapi"][:1], "3")
        self.assertEqual(dokument["info"]["title"], "KinoMania API")

        zalogowany = APIClient()
        zalogowany.force_login(self.widz)
        json_gosc = self.klient.get("/api/schema/", HTTP_ACCEPT=NAGLOWEK_JSON)
        json_zalogowany = zalogowany.get("/api/schema/", HTTP_ACCEPT=NAGLOWEK_JSON)
        self.assertEqual(json_gosc.status_code, 200)
        self.assertEqual(json_gosc.content, json_zalogowany.content)
        self.assertEqual(json_gosc.json()["info"]["title"], "KinoMania API")
        self.assertEqual(gosc.content, zalogowany.get("/api/schema/").content)

    def test_sa_dokladnie_dwie_sciezki_i_tylko_get(self):
        sciezki = self._schemat_json()["paths"]
        self.assertEqual(
            set(sciezki),
            {"/api/v1/screenings/", "/api/v1/screenings/{id}/"},
        )
        self.assertNotIn("/api/schema/", sciezki)
        for sciezka in sciezki.values():
            self.assertEqual(set(sciezki_metody(sciezka)), {"get"})

    def test_parametry_listy_i_identyfikator_szczegolow(self):
        schemat = self._schemat_json()
        lista = schemat["paths"]["/api/v1/screenings/"]["get"]["parameters"]
        nazwy = [parametr["name"] for parametr in lista]
        self.assertEqual(set(nazwy), PARAMETRY_LISTY)
        self.assertEqual(len(nazwy), len(PARAMETRY_LISTY))
        for parametr in lista:
            self.assertEqual(parametr["in"], "query")
            self.assertTrue(parametr.get("description", "").strip())

        parametry = schemat["paths"]["/api/v1/screenings/{id}/"]["get"]["parameters"]
        self.assertEqual(len(parametry), 1)
        identyfikator = parametry[0]
        self.assertEqual(identyfikator["name"], "id")
        self.assertEqual(identyfikator["in"], "path")
        self.assertEqual(self._rozwiaz(schemat, identyfikator["schema"])["type"], "integer")

    def test_odpowiedzi_i_details_tylko_w_400(self):
        schemat = self._schemat_json()
        lista = schemat["paths"]["/api/v1/screenings/"]["get"]["responses"]
        szczegoly = schemat["paths"]["/api/v1/screenings/{id}/"]["get"]["responses"]
        self.assertEqual(set(lista), {"200", "400", "405", "500"})
        self.assertEqual(set(szczegoly), {"200", "404", "405", "500"})
        self.assertIn("details", self._wlasciwosci_bledu(schemat, lista["400"]))
        for status, operacje in (
            ("404", szczegoly),
            ("405", lista),
            ("405", szczegoly),
            ("500", lista),
            ("500", szczegoly),
        ):
            self.assertNotIn("details", self._wlasciwosci_bledu(schemat, operacje[status]))

    def test_pola_seansu_maja_typy_i_opisy(self):
        schemat = self._schemat_json()
        operacja = schemat["paths"]["/api/v1/screenings/{id}/"]["get"]
        pola = {}
        self._zbierz_pola(schemat, operacja["responses"]["200"]["content"]["application/json"]["schema"], pola)
        self.assertEqual(pola["room_number"]["type"], "integer")
        self.assertEqual(pola["price_in_grosze"]["type"], "integer")
        self.assertEqual(pola["bookable"]["type"], "boolean")
        self.assertIn("poster_url", pola)
        self.assertTrue(pola["trailer_url"].get("nullable"))
        for nazwa in ("room_number", "poster_url", "price_in_grosze"):
            self.assertTrue(pola[nazwa].get("description", "").strip(), nazwa)

    def test_klucze_przykladow_zgadzaja_sie_z_odpowiedziami(self):
        schemat = self._schemat_json()
        lista = schemat["paths"]["/api/v1/screenings/"]["get"]
        szczegoly = schemat["paths"]["/api/v1/screenings/{id}/"]["get"]
        with patch("repertoire.api_views.timezone.now", return_value=self.teraz):
            odpowiedz_listy = self.klient.get("/api/v1/screenings/")
            odpowiedz_szczegolow = self.klient.get(f"/api/v1/screenings/{self.seans.pk}/")
        self.assertEqual(odpowiedz_listy.status_code, 200)
        self.assertEqual(odpowiedz_szczegolow.status_code, 200)
        self._te_same_klucze(
            self._przyklad(lista["responses"]["200"]),
            odpowiedz_listy.json(),
        )
        self._te_same_klucze(
            self._przyklad(szczegoly["responses"]["200"]),
            odpowiedz_szczegolow.json(),
        )

        klient = APIClient()
        klient.raise_request_exception = False
        przypadki = (
            (lista, "400", self.klient.get("/api/v1/screenings/", {"date": "zła"})),
            (szczegoly, "404", self.klient.get("/api/v1/screenings/abc/")),
            (lista, "405", self.klient.post("/api/v1/screenings/")),
            (szczegoly, "405", self.klient.post(f"/api/v1/screenings/{self.seans.pk}/")),
        )
        for operacja, status, odpowiedz in przypadki:
            self.assertEqual(odpowiedz.status_code, int(status), odpowiedz.content)
            self._te_same_klucze(self._przyklad(operacja["responses"][status]), odpowiedz.json())

        with self.assertLogs("repertoire.api_bledy", level="ERROR"):
            with patch(
                "repertoire.api_views.seans_publiczny",
                side_effect=RuntimeError("tajny szczegół"),
            ):
                blad = klient.get(f"/api/v1/screenings/{self.seans.pk}/")
        self.assertEqual(blad.status_code, 500)
        self._te_same_klucze(self._przyklad(szczegoly["responses"]["500"]), blad.json())

    def test_nieobslugiwany_accept_w_dokumentacji_daje_406_nie_500(self):
        klient = APIClient()
        klient.raise_request_exception = False
        for accept in ("text/html", "application/xml", "text/plain"):
            with self.subTest(sciezka="/api/schema/", accept=accept):
                odpowiedz = klient.get("/api/schema/", HTTP_ACCEPT=accept)
                self.assertEqual(odpowiedz.status_code, 406)
                self.assertNotEqual(odpowiedz.status_code, 500)
        for accept in ("application/json", "application/xml", "text/plain"):
            with self.subTest(sciezka="/api/docs/", accept=accept):
                odpowiedz = klient.get("/api/docs/", HTTP_ACCEPT=accept)
                self.assertEqual(odpowiedz.status_code, 406)
                self.assertNotEqual(odpowiedz.status_code, 500)
        self.assertEqual(klient.get("/api/schema/").status_code, 200)
        self.assertEqual(klient.get("/api/schema/", HTTP_ACCEPT="*/*").status_code, 200)
        self.assertEqual(klient.get("/api/docs/").status_code, 200)

    def test_swagger_dla_goscia_i_zalogowanego(self):
        gosc = self.klient.get("/api/docs/")
        zalogowany = APIClient()
        zalogowany.force_login(self.widz)
        sesja = zalogowany.get("/api/docs/")
        for odpowiedz in (gosc, sesja):
            self.assertEqual(odpowiedz.status_code, 200)
            self.assertIn("text/html", odpowiedz["Content-Type"])
            self.assertIn("/api/schema/", odpowiedz.content.decode())

    def test_generator_nie_zglasza_ostrzezen(self):
        reset_generator_stats()
        schemat = SchemaGenerator().get_schema(request=None, public=True)
        self.assertEqual(schemat["info"]["title"], "KinoMania API")
        self.assertEqual(dict(GENERATOR_STATS._warn_cache), {})
        self.assertEqual(dict(GENERATOR_STATS._error_cache), {})

    def _rozwiaz(self, schemat, wezel):
        if isinstance(wezel, dict) and "$ref" in wezel:
            nazwa = wezel["$ref"].rsplit("/", 1)[-1]
            return schemat["components"]["schemas"][nazwa]
        return wezel

    def _wlasciwosci_bledu(self, schemat, odpowiedz):
        tresc = self._rozwiaz(schemat, odpowiedz["content"]["application/json"]["schema"])
        blad = self._rozwiaz(schemat, tresc["properties"]["error"])
        return blad["properties"]

    def _zbierz_pola(self, schemat, wezel, pola):
        rozwiązany = self._rozwiaz(schemat, wezel)
        if not isinstance(rozwiązany, dict):
            return
        for nazwa, pole in rozwiązany.get("properties", {}).items():
            pola[nazwa] = self._rozwiaz(schemat, pole)
            self._zbierz_pola(schemat, pole, pola)
        elementy = rozwiązany.get("items")
        if elementy:
            self._zbierz_pola(schemat, elementy, pola)

    def _przyklad(self, odpowiedz):
        tresc = odpowiedz["content"]["application/json"]
        if "examples" in tresc:
            return next(iter(tresc["examples"].values()))["value"]
        return tresc["example"]

    def _te_same_klucze(self, wzor, dane):
        if isinstance(wzor, dict):
            self.assertIsInstance(dane, dict)
            self.assertEqual(set(wzor), set(dane))
            for klucz in wzor:
                self._te_same_klucze(wzor[klucz], dane[klucz])
        elif isinstance(wzor, list):
            self.assertIsInstance(dane, list)
            if wzor or dane:
                self.assertTrue(wzor and dane)
                self._te_same_klucze(wzor[0], dane[0])


def sciezki_metody(sciezka):
    return {klucz for klucz in sciezka if klucz in {"get", "post", "put", "patch", "delete", "head", "options", "trace"}}
