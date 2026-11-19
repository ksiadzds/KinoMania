from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from re import search
from unittest.mock import patch
from urllib.parse import quote_plus

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import connection
from django.templatetags.static import static
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from catalog.models import Film, Gatunek
from repertoire.models import Seans
from reservations.models import Rezerwacja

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


class RepertuarHtmlTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.widz = get_user_model().objects.create_user(username="widz")
        cls.teraz = datetime(2027, 6, 10, 12, 0, tzinfo=UTC)

    def _film(self, tytul, minuty=100, archiwum=False):
        return Film.objects.create(
            tytul=tytul,
            opis="Opis testowy filmu.",
            data_premiery=date(2024, 1, 15),
            czas_trwania_minut=minuty,
            czy_archiwum=archiwum,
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

    def get(self, params=None, teraz=None, user=None):
        if user is not None:
            self.client.force_login(user)
        moment = self.teraz if teraz is None else teraz
        with patch("repertoire.views.now", return_value=moment):
            return self.client.get(reverse("repertoire:repertuar"), params or {})

    def get_query(self, query):
        adres = reverse("repertoire:repertuar")
        if query:
            adres = f"{adres}?{query}"
        with patch("repertoire.views.now", return_value=self.teraz):
            return self.client.get(adres)

    def _href(self, html, etykieta):
        znaleziony = search(rf'href="([^"]*)">{etykieta}</a>', html)
        self.assertIsNotNone(znaleziony, etykieta)
        return znaleziony.group(1)

    def test_bez_daty_pokazuje_tylko_przyszle_seanse(self):
        film = self._film("Poranek nad rzeką")
        self._seans(film, self.teraz - timedelta(hours=2), sala=1)
        self._seans(film, self.teraz, sala=2)
        przyszly = self._seans(film, self.teraz + timedelta(hours=3), sala=3)
        samo_przeszle = self._film("Wczorajszy seans")
        self._seans(samo_przeszle, self.teraz - timedelta(days=1))

        for konto in (None, self.widz):
            with self.subTest(konto=konto):
                self.client.logout()
                odpowiedz = self.get(user=konto)
                self.assertEqual(odpowiedz.status_code, 200)
                self.assertTemplateUsed(odpowiedz, "repertoire/repertuar.html")
                self.assertTemplateUsed(odpowiedz, "base.html")
                self.assertContains(odpowiedz, "<title>Repertuar — KinoMania</title>")
                self.assertContains(odpowiedz, "<h1>Repertuar</h1>", html=True)
                self.assertContains(odpowiedz, 'class="karta-filmu"', count=1)
                self.assertContains(odpowiedz, f'href="/filmy/{film.pk}/"')
                self.assertContains(odpowiedz, "10.06.2027, 17:00")
                self.assertNotContains(odpowiedz, "10.06.2027, 12:00")
                self.assertNotContains(odpowiedz, "10.06.2027, 14:00")
                self.assertNotContains(odpowiedz, samo_przeszle.tytul)
                # Odnośnik „Moje rezerwacje” w nawigacji zalogowanego zawiera „rezerw”.
                tresc_kart = odpowiedz.content.decode().replace(
                    f'href="{reverse("accounts:moje_rezerwacje")}">Moje rezerwacje',
                    "",
                )
                self.assertNotIn("rezerw", tresc_kart)
                self.assertNotContains(odpowiedz, "zł")
                self.assertNotContains(odpowiedz, "Free")
                self.assertContains(odpowiedz, "Wyloguj" if konto else "Logowanie")
                karty = list(odpowiedz.context["strona"])
                self.assertEqual(karty, [film])
                self.assertEqual([seans.pk for seans in karty[0].pasujace_seanse], [przyszly.pk])

    def test_archiwum_znika_z_listy_takze_dla_administratora(self):
        publiczny = self._film("Publiczny pokaz")
        archiwum = self._film("Archiwalna kronika", archiwum=True)
        self._seans(publiczny, self.teraz + timedelta(days=1))
        self._seans(archiwum, self.teraz + timedelta(days=1))
        self._seans(publiczny, datetime(2027, 1, 10, 18, tzinfo=UTC))
        self._seans(archiwum, datetime(2027, 1, 10, 18, tzinfo=UTC))
        personel = get_user_model().objects.create_user(
            username="personel",
            is_staff=True,
        )
        szef = get_user_model().objects.create_superuser(username="szef")

        for konto in (None, self.widz, personel, szef):
            with self.subTest(konto=getattr(konto, "username", None)):
                self.client.logout()
                bez_daty = self.get(user=konto)
                self.assertContains(bez_daty, publiczny.tytul)
                self.assertNotContains(bez_daty, archiwum.tytul)
                self.assertContains(bez_daty, "Wyloguj" if konto else "Logowanie")
                z_data = self.get({"date": "2027-01-10"})
                self.assertContains(z_data, publiczny.tytul)
                self.assertNotContains(z_data, archiwum.tytul)
                szukane = self.get({"search": "Archiwalna kronika"})
                self.assertContains(szukane, "Brak filmów spełniających wybrane kryteria.")
                self.assertNotContains(szukane, f'href="/filmy/{archiwum.pk}/"')

    def test_kilka_seansow_filmu_to_jedna_karta(self):
        film = self._film("Trzy sale")
        drugi = self._film("Drugi tytuł")
        for dni, sala in ((1, 1), (2, 2), (4, 3)):
            self._seans(film, self.teraz + timedelta(days=dni), sala=sala)
        self._seans(drugi, self.teraz + timedelta(days=3), sala=1)

        odpowiedz = self.get()
        self.assertContains(odpowiedz, 'class="karta-filmu"', count=2)
        self.assertContains(odpowiedz, f'href="/filmy/{film.pk}/"', count=1)
        for sala in ("Sala 1", "Sala 2", "Sala 3"):
            self.assertContains(odpowiedz, sala)
        self.assertContains(odpowiedz, "<time ", count=4)

    def test_data_pokazuje_tylko_seanse_dnia_w_tym_rozpoczete(self):
        film = self._film("Cały dzień")
        # 08:00 UTC to 10:00 w Warszawie i seans już trwa. Jest też pełny.
        rozpoczety = self._seans(film, datetime(2027, 6, 10, 8, tzinfo=UTC), sala=1, miejsca=1)
        self._rezerwacja(rozpoczety, 1)
        self._seans(film, self.teraz, sala=2)
        self._seans(film, datetime(2027, 6, 10, 16, tzinfo=UTC), sala=3)

        z_data = self.get({"date": "2027-06-10"})
        self.assertContains(z_data, 'class="karta-filmu"', count=1)
        self.assertContains(z_data, "10.06.2027, 10:00")
        self.assertContains(z_data, "10.06.2027, 14:00")
        self.assertContains(z_data, "10.06.2027, 18:00")
        self.assertContains(z_data, "Rozpoczęty", count=2)
        self.assertNotContains(z_data, "Brak wolnych miejsc")
        self.assertNotContains(z_data, "rezerw")

        bez_daty = self.get()
        self.assertContains(bez_daty, "10.06.2027, 18:00")
        self.assertNotContains(bez_daty, "10.06.2027, 10:00")
        self.assertNotContains(bez_daty, "10.06.2027, 14:00")
        self.assertNotContains(bez_daty, "Rozpoczęty")

    def test_granice_dnia_w_strefie_warszawskiej(self):
        # 22:30 UTC to jeszcze 23:30 lokalnie, a 23:30 UTC to już kolejny dzień.
        styczen = self._film("Styczniowa północ")
        self._seans(styczen, datetime(2027, 1, 15, 22, 30, tzinfo=UTC), sala=1)
        self._seans(styczen, datetime(2027, 1, 15, 23, 30, tzinfo=UTC), sala=2)
        pietnastego = self.get({"date": "2027-01-15"})
        self.assertContains(pietnastego, "15.01.2027, 23:30")
        self.assertContains(pietnastego, "Sala 1")
        self.assertNotContains(pietnastego, "16.01.2027")
        szesnastego = self.get({"date": "2027-01-16"})
        self.assertContains(szesnastego, "16.01.2027, 00:30")
        self.assertContains(szesnastego, "Sala 2")
        self.assertNotContains(szesnastego, "15.01.2027")

        # 25.10.2026 trwa od 24.10 22:00 UTC do 25.10 23:00 UTC, bez tej chwili.
        zmiana = self._film("Jesienna zmiana")
        self._seans(zmiana, datetime(2026, 10, 24, 22, 0, tzinfo=UTC), sala=1)
        self._seans(zmiana, datetime(2026, 10, 25, 22, 30, tzinfo=UTC), sala=2)
        self._seans(zmiana, datetime(2026, 10, 25, 23, 0, tzinfo=UTC), sala=3)
        dnia_zmiany = self.get({"date": "2026-10-25"})
        self.assertContains(dnia_zmiany, "25.10.2026, 00:00")
        self.assertContains(dnia_zmiany, "25.10.2026, 23:30")
        self.assertNotContains(dnia_zmiany, "26.10.2026")
        self.assertContains(dnia_zmiany, 'class="karta-filmu"', count=1)
        nastepnego = self.get({"date": "2026-10-26"})
        self.assertContains(nastepnego, "26.10.2026, 00:00")
        self.assertContains(nastepnego, "Sala 3")
        self.assertNotContains(nastepnego, "25.10.2026")

    def test_karty_sortowane_po_najwczesniejszym_pasujacym_seansie(self):
        # Wcześniejszy pk ma pokaz 10 czerwca, który odpada po filtrze daty.
        wczesniejszy_pk = self._film("Alfa")
        pozniejszy_pk = self._film("Beta")
        self._seans(wczesniejszy_pk, datetime(2027, 6, 10, 12, tzinfo=UTC), sala=1)
        self._seans(wczesniejszy_pk, datetime(2027, 6, 11, 16, tzinfo=UTC), sala=2)
        self._seans(pozniejszy_pk, datetime(2027, 6, 11, 10, tzinfo=UTC), sala=3)

        calosc = self.get(teraz=datetime(2027, 6, 10, 10, tzinfo=UTC)).content.decode()
        self.assertLess(calosc.index("Alfa"), calosc.index("Beta"))
        self.assertIn("10.06.2027, 14:00", calosc)
        self.assertIn("11.06.2027, 18:00", calosc)

        filtr = self.get({"date": "2027-06-11"}).content.decode()
        self.assertLess(filtr.index("Beta"), filtr.index("Alfa"))
        self.assertIn("11.06.2027, 12:00", filtr)
        self.assertIn("11.06.2027, 18:00", filtr)
        self.assertNotIn("10.06.2027", filtr)

        zet = self._film("Zet")
        ala = self._film("Ala")
        ta_sama_chwila = datetime(2027, 6, 12, 12, tzinfo=UTC)
        self._seans(zet, ta_sama_chwila, sala=1)
        self._seans(ala, ta_sama_chwila, sala=2)
        remis = self.get({"date": "2027-06-12"}).content.decode()
        self.assertLess(zet.pk, ala.pk)
        self.assertLess(remis.index("Zet"), remis.index("Ala"))

    def test_szukanie_tytulu_ignoruje_wielkosc_liter_i_spacje_na_brzegach(self):
        self._film("Żółta łódź")
        self._film("Inny tytuł")
        for film in Film.objects.all():
            self._seans(film, self.teraz + timedelta(hours=2))

        for fraza in ("ŻÓŁTA", "żółta", "  żółta łódź  ", "łódź"):
            with self.subTest(fraza=fraza):
                odpowiedz = self.get({"search": fraza})
                self.assertContains(odpowiedz, "Żółta łódź")
                self.assertNotContains(odpowiedz, "Inny tytuł")
                self.assertContains(odpowiedz, 'class="karta-filmu"', count=1)

        puste = self.get({"search": "   "})
        self.assertContains(puste, "Żółta łódź")
        self.assertContains(puste, "Inny tytuł")
        self.assertContains(puste, 'class="karta-filmu"', count=2)

    def test_gatunek_jest_lista_jednego_id(self):
        komedia = Gatunek.objects.get(nazwa="Komedia")
        dramat = Gatunek.objects.get(nazwa="Dramat")
        komediowy = self._film("Sama komedia")
        komediowy.gatunki.add(komedia)
        dramatyczny = self._film("Sam dramat")
        dramatyczny.gatunki.add(dramat)
        oba = self._film("Komedia i dramat")
        oba.gatunki.add(komedia, dramat)
        for film in (komediowy, dramatyczny, oba):
            self._seans(film, self.teraz + timedelta(hours=4), sala=1)
            self._seans(film, self.teraz + timedelta(hours=6), sala=2)

        strona = self.get()
        self.assertContains(strona, "<select", count=1)
        self.assertNotContains(strona, "multiple")
        self.assertEqual(strona.content.decode().count("<option"), 14)
        self.assertContains(strona, '<option value="">Wszystkie gatunki</option>')
        for nazwa in NAZWY_GATUNKOW:
            gatunek = Gatunek.objects.get(nazwa=nazwa)
            self.assertContains(strona, f'<option value="{gatunek.pk}">{nazwa}</option>')
        for etykieta in (
            "id_date",
            "id_search",
            "id_genre",
            "id_available_only",
            "id_min_duration_minutes",
            "id_max_duration_minutes",
        ):
            self.assertContains(strona, f'<label for="{etykieta}">')
        self.assertContains(strona, ">Filtruj</button>")
        self.assertContains(
            strona,
            f'href="{reverse("repertoire:repertuar")}">Wyczyść filtry</a>',
        )
        self.assertNotContains(strona, "csrfmiddlewaretoken")

        wybrane = self.get({"genre": str(komedia.pk)})
        self.assertContains(wybrane, "Sama komedia")
        self.assertContains(wybrane, "Komedia i dramat")
        self.assertNotContains(wybrane, "Sam dramat")
        self.assertContains(wybrane, "<time ", count=4)
        self.assertContains(
            wybrane,
            f'<option value="{komedia.pk}" selected>Komedia</option>',
        )

        brakujace = Gatunek.objects.order_by("-pk").values_list("pk", flat=True).first() + 1
        puste = self.get({"genre": str(brakujace)})
        self.assertEqual(puste.status_code, 200)
        self.assertContains(puste, "Brak filmów spełniających wybrane kryteria.")
        self.assertNotContains(puste, 'class="karta-filmu"')
        self.assertNotContains(puste, 'class="errorlist"')

    def test_bledne_gatunki_daja_blad_pola_bez_listy(self):
        film = self._film("Nie pokazuj przy błędzie")
        self._seans(film, self.teraz + timedelta(hours=1))
        for parametr in ("0", "-1", "abc", "1.5", "9" * 30):
            with self.subTest(genre=parametr):
                odpowiedz = self.get({"genre": parametr})
                self.assertEqual(odpowiedz.status_code, 200)
                self.assertContains(odpowiedz, "Podaj dodatnie ID gatunku.")
                self.assertNotContains(odpowiedz, film.tytul)
                self.assertNotContains(odpowiedz, "Brak filmów")
                self.assertTemplateNotUsed(odpowiedz, "repertoire/_karta_filmu.html")

        pierwszy = Gatunek.objects.order_by("pk").first()
        drugi = Gatunek.objects.order_by("pk")[1]
        podwojny = self.get_query(f"genre={pierwszy.pk}&genre={drugi.pk}")
        self.assertEqual(podwojny.status_code, 200)
        self.assertContains(podwojny, "Wybierz jeden gatunek.")
        self.assertNotContains(podwojny, film.tytul)
        self.assertTemplateNotUsed(podwojny, "repertoire/_karta_filmu.html")

    def test_dostepnosc_uwzglednia_tylko_potwierdzone_rezerwacje(self):
        wolny = self._film("Jedno wolne miejsce")
        wolny.gatunki.add(
            Gatunek.objects.get(nazwa="Komedia"),
            Gatunek.objects.get(nazwa="Dramat"),
        )
        miejscowy = self._seans(wolny, self.teraz + timedelta(hours=5), miejsca=5)
        self._rezerwacja(miejscowy, 2)
        self._rezerwacja(miejscowy, 2)
        self._rezerwacja(miejscowy, 3, Rezerwacja.Status.ANULOWANA)

        pelny_film = self._film("Całkiem pełny")
        pelny = self._seans(pelny_film, self.teraz + timedelta(hours=6), miejsca=2)
        self._rezerwacja(pelny, 2)

        anulowany = self._film("Tylko anulowane")
        odwolany = self._seans(anulowany, self.teraz + timedelta(hours=7), miejsca=2)
        self._rezerwacja(odwolany, 2, Rezerwacja.Status.ANULOWANA)

        mieszany = self._film("Mieszany pokaz")
        self._seans(mieszany, datetime(2027, 6, 11, 8, tzinfo=UTC), miejsca=4)
        przyszly_pelny = self._seans(
            mieszany,
            datetime(2027, 6, 11, 18, tzinfo=UTC),
            miejsca=1,
            sala=2,
        )
        self._rezerwacja(przyszly_pelny, 1)

        bez_filtra = self.get()
        karty = {pozycja.tytul: pozycja for pozycja in bez_filtra.context["strona"]}
        self.assertEqual(karty["Jedno wolne miejsce"].pasujace_seanse[0].zajete_miejsca, 4)
        self.assertEqual(karty["Całkiem pełny"].pasujace_seanse[0].zajete_miejsca, 2)
        self.assertEqual(karty["Tylko anulowane"].pasujace_seanse[0].zajete_miejsca, 0)
        self.assertContains(bez_filtra, "Brak wolnych miejsc")
        self.assertNotContains(bez_filtra, "Rozpoczęty")
        self.assertNotContains(bez_filtra, "rezerw")

        tylko_wolne = self.get({"available_only": "true"})
        self.assertContains(tylko_wolne, "Jedno wolne miejsce")
        self.assertContains(tylko_wolne, "Tylko anulowane")
        self.assertNotContains(tylko_wolne, "Całkiem pełny")
        self.assertNotContains(tylko_wolne, "Brak wolnych miejsc")
        self.assertContains(tylko_wolne, 'value="true" checked')
        wolne_karty = {pozycja.tytul: pozycja for pozycja in tylko_wolne.context["strona"]}
        self.assertEqual(
            [seans.pk for seans in wolne_karty["Mieszany pokaz"].pasujace_seanse],
            [mieszany.seanse.earliest("czas_rozpoczecia").pk],
        )

        self.assertContains(self.get({"available_only": "false"}), "Całkiem pełny")

        # W południe 11 czerwca wcześniejszy pokaz już trwa, a późniejszy jest pełny.
        poludnie = datetime(2027, 6, 11, 12, tzinfo=UTC)
        ukryty = self.get(
            {"date": "2027-06-11", "available_only": "true"},
            teraz=poludnie,
        )
        self.assertNotContains(ukryty, "Mieszany pokaz")
        widoczny_dzien = self.get({"date": "2027-06-11"}, teraz=poludnie)
        self.assertContains(widoczny_dzien, "Rozpoczęty")
        self.assertContains(widoczny_dzien, "Brak wolnych miejsc")
        self.assertNotContains(widoczny_dzien, "rezerw")

    def test_czas_trwania_ma_domkniete_granice(self):
        krotszy = self._film("Krótki metraż", minuty=80)
        sredni = self._film("Godzina i pół", minuty=90)
        dluzszy = self._film("Długi seans", minuty=100)
        for film in (krotszy, sredni, dluzszy):
            self._seans(film, self.teraz + timedelta(hours=3))

        def tytuly(params):
            return self.get(params).content.decode()

        samo_minimum = tytuly({"min_duration_minutes": "90"})
        self.assertNotIn("Krótki metraż", samo_minimum)
        self.assertIn("Godzina i pół", samo_minimum)
        self.assertIn("Długi seans", samo_minimum)

        samo_maksimum = tytuly({"max_duration_minutes": "90"})
        self.assertIn("Krótki metraż", samo_maksimum)
        self.assertIn("Godzina i pół", samo_maksimum)
        self.assertNotIn("Długi seans", samo_maksimum)

        oba = tytuly({"min_duration_minutes": "90", "max_duration_minutes": "90"})
        self.assertNotIn("Krótki metraż", oba)
        self.assertIn("Godzina i pół", oba)
        self.assertNotIn("Długi seans", oba)

        puste = tytuly({"min_duration_minutes": "", "max_duration_minutes": ""})
        self.assertIn("Krótki metraż", puste)
        self.assertIn("Długi seans", puste)
        zero = self.get({"min_duration_minutes": "0"})
        self.assertEqual(zero.status_code, 200)
        self.assertContains(zero, "Krótki metraż")
        self.assertContains(zero, "Długi seans")

        odwrotne = self.get({"min_duration_minutes": "100", "max_duration_minutes": "80"})
        self.assertContains(odwrotne, "Minimalny czas nie może być większy od maksymalnego.", count=2)
        self.assertNotContains(odwrotne, "Krótki metraż")
        self.assertNotContains(odwrotne, "Brak filmów")
        self.assertTemplateNotUsed(odwrotne, "repertoire/_karta_filmu.html")

        for params in (
            {"min_duration_minutes": "-1"},
            {"max_duration_minutes": "-1"},
            {"min_duration_minutes": "abc"},
            {"max_duration_minutes": "1.5"},
        ):
            with self.subTest(params=params):
                odpowiedz = self.get(params)
                self.assertEqual(odpowiedz.status_code, 200)
                self.assertContains(odpowiedz, "Podaj nieujemną liczbę całkowitą.")
                self.assertNotContains(odpowiedz, "Długi seans")

        ogromne = self.get({"min_duration_minutes": "9" * 30})
        self.assertEqual(ogromne.status_code, 200)
        self.assertContains(ogromne, "Podaj liczbę całkowitą z dozwolonego zakresu.")
        self.assertNotContains(ogromne, "Długi seans")
        self.assertNotContains(ogromne, "Brak filmów")

    def test_filtry_lacza_sie_przez_and(self):
        komedia = Gatunek.objects.get(nazwa="Komedia")
        dramat = Gatunek.objects.get(nazwa="Dramat")
        pasuje = self._film("Pasujący zestaw", minuty=100)
        pasuje.gatunki.add(komedia)
        pelny = self._seans(pasuje, datetime(2027, 6, 11, 8, tzinfo=UTC), miejsca=1)
        self._rezerwacja(pelny, 1)
        wolny = self._seans(pasuje, datetime(2027, 6, 11, 16, tzinfo=UTC), sala=2, miejsca=4)

        dramatyczny = self._film("Zły gatunek", minuty=100)
        dramatyczny.gatunki.add(dramat)
        self._seans(dramatyczny, datetime(2027, 6, 11, 16, tzinfo=UTC))

        inny_dzien = self._film("Inny dzień", minuty=100)
        inny_dzien.gatunki.add(komedia)
        self._seans(inny_dzien, datetime(2027, 6, 12, 16, tzinfo=UTC))

        krotki = self._film("Za krótki", minuty=40)
        krotki.gatunki.add(komedia)
        self._seans(krotki, datetime(2027, 6, 11, 16, tzinfo=UTC))

        odpowiedz = self.get(
            {
                "date": "2027-06-11",
                "genre": str(komedia.pk),
                "available_only": "true",
                "min_duration_minutes": "90",
            }
        )
        self.assertContains(odpowiedz, 'class="karta-filmu"', count=1)
        self.assertContains(odpowiedz, "Pasujący zestaw")
        self.assertContains(odpowiedz, "11.06.2027, 18:00")
        self.assertNotContains(odpowiedz, "11.06.2027, 10:00")
        for tytul in ("Zły gatunek", "Inny dzień", "Za krótki"):
            self.assertNotContains(odpowiedz, tytul)
        karty = list(odpowiedz.context["strona"])
        self.assertEqual([seans.pk for seans in karty[0].pasujace_seanse], [wolny.pk])

    def test_paginacja_liczy_filmy_i_zachowuje_filtry(self):
        for numer in range(13, 0, -1):
            film = self._film(f"Żółta paginacja {numer:02d}")
            self._seans(film, self.teraz + timedelta(days=numer))
        self._seans(self._film("Poza filtrem"), self.teraz + timedelta(days=20))
        parametry = {"search": "żółta paginacja", "min_duration_minutes": "40"}

        pierwsza = self.get(parametry)
        self.assertContains(pierwsza, 'class="karta-filmu"', count=12)
        self.assertContains(pierwsza, "Żółta paginacja 01")
        self.assertContains(pierwsza, "Żółta paginacja 12")
        self.assertNotContains(pierwsza, "Żółta paginacja 13")
        self.assertNotContains(pierwsza, "Poza filtrem")
        self.assertContains(pierwsza, "Strona 1 z 2")
        self.assertNotContains(pierwsza, ">Poprzednia</a>")
        nastepna = self._href(pierwsza.content.decode(), "Następna")
        self.assertIn(quote_plus("żółta paginacja"), nastepna)
        self.assertIn("min_duration_minutes=40", nastepna)
        self.assertIn("page=2", nastepna)
        self.assertNotIn("żółta", nastepna)

        druga = self.get({**parametry, "page": "2"})
        self.assertContains(druga, 'class="karta-filmu"', count=1)
        self.assertContains(druga, "Żółta paginacja 13")
        self.assertNotContains(druga, "Żółta paginacja 01")
        self.assertContains(druga, "Strona 2 z 2")
        self.assertNotContains(druga, ">Następna</a>")
        poprzednia = self._href(druga.content.decode(), "Poprzednia")
        self.assertIn(quote_plus("żółta paginacja"), poprzednia)
        self.assertIn("min_duration_minutes=40", poprzednia)
        self.assertIn("page=1", poprzednia)

        self.assertEqual(pierwsza.content, self.get({**parametry, "page": "1"}).content)
        for zly in ("0", "-1", "abc", "3"):
            with self.subTest(page=zly):
                self.assertEqual(self.get({**parametry, "page": zly}).status_code, 404)

    def test_karta_pokazuje_sale_czas_warszawski_i_grafike_zastepcza(self):
        film = self._film("Bez plakatu")
        self._seans(
            film,
            datetime(2027, 6, 10, 12, tzinfo=UTC),
            sala=2,
            cena=0,
        )
        odpowiedz = self.get(teraz=datetime(2027, 6, 10, 10, tzinfo=UTC))
        self.assertInHTML(
            '<li><time datetime="2027-06-10T14:00:00+02:00">10.06.2027, 14:00</time>'
            "<span>Sala 2</span></li>",
            odpowiedz.content.decode(),
        )
        self.assertContains(odpowiedz, f'src="{static("catalog/grafika-zastepcza.png")}"')
        self.assertContains(odpowiedz, 'alt="Plakat filmu Bez plakatu"')
        self.assertContains(
            odpowiedz,
            f'<a href="/filmy/{film.pk}/">Bez plakatu</a>',
            html=True,
        )
        self.assertNotContains(odpowiedz, "rezerw")
        self.assertNotContains(odpowiedz, "zł")
        self.assertNotContains(odpowiedz, "Free")

    def test_formularz_pokazuje_puste_wyniki_wartosci_i_bledy(self):
        self._film("Latarnia")
        self._seans(Film.objects.get(tytul="Latarnia"), self.teraz + timedelta(days=2))
        pusto = self.get({"search": "nieistniejący tytuł"})
        self.assertContains(pusto, "Brak filmów spełniających wybrane kryteria.")
        self.assertContains(pusto, 'value="nieistniejący tytuł"')
        self.assertNotContains(pusto, 'class="karta-filmu"')

        komedia = Gatunek.objects.get(nazwa="Komedia")
        wypelniony = self.get(
            {
                "date": "2027-06-12",
                "search": "Latarnia",
                "genre": str(komedia.pk),
                "available_only": "true",
                "min_duration_minutes": "80",
                "max_duration_minutes": "120",
            }
        )
        self.assertContains(wypelniony, 'value="2027-06-12"')
        self.assertContains(wypelniony, 'value="Latarnia"')
        self.assertContains(wypelniony, 'value="80"')
        self.assertContains(wypelniony, 'value="120"')
        self.assertContains(wypelniony, 'value="true" checked')
        self.assertContains(
            wypelniony,
            f'<option value="{komedia.pk}" selected>Komedia</option>',
        )

        bledy = self.get({"date": "2027-02-31", "min_duration_minutes": "-1"})
        self.assertEqual(bledy.status_code, 200)
        self.assertContains(bledy, "Podaj datę w formacie RRRR-MM-DD.")
        self.assertContains(bledy, "Podaj nieujemną liczbę całkowitą.")
        self.assertContains(bledy, 'value="-1"')
        self.assertNotContains(bledy, "Latarnia")
        self.assertNotContains(bledy, "Brak filmów")
        self.assertContains(self.get({"available_only": "tak"}), "Dozwolona wartość to true albo false.")

    def test_data_spoza_lat_1900_2999_jest_bledem_pola(self):
        film = self._film("Poza kalendarzem")
        self._seans(film, self.teraz + timedelta(hours=2))
        for dzien in ("9999-12-31", "0001-01-01", "1899-12-31", "3000-01-01"):
            with self.subTest(date=dzien):
                odpowiedz = self.get({"date": dzien})
                self.assertEqual(odpowiedz.status_code, 200)
                self.assertContains(odpowiedz, "Podaj datę z lat 1900–2999.")
                self.assertContains(odpowiedz, f'value="{dzien}"')
                self.assertNotContains(odpowiedz, film.tytul)
                self.assertNotContains(odpowiedz, "Brak filmów")
                self.assertNotContains(odpowiedz, 'class="karta-filmu"')
                self.assertTemplateNotUsed(odpowiedz, "repertoire/_karta_filmu.html")
        for dzien in ("1900-01-01", "2999-12-31"):
            with self.subTest(date=dzien):
                odpowiedz = self.get({"date": dzien})
                self.assertEqual(odpowiedz.status_code, 200)
                self.assertNotContains(odpowiedz, "Podaj datę z lat 1900–2999.")
                self.assertNotContains(odpowiedz, "Podaj datę w formacie RRRR-MM-DD.")
                self.assertContains(odpowiedz, "Brak filmów spełniających wybrane kryteria.")
                self.assertContains(odpowiedz, f'value="{dzien}"')

    def test_stala_liczba_zapytan_dla_jednego_i_dwunastu_filmow(self):
        gatunki = list(Gatunek.objects.filter(nazwa__in=["Akcja", "Dramat"]))
        self.assertEqual(len(gatunki), 2)
        for numer in range(12):
            film = self._film("Jedyny film" if numer == 0 else f"Zbiorowy {numer:02d}")
            film.gatunki.set(gatunki)
            self._seans(film, datetime(2020, 1, 1, 12, tzinfo=UTC))
            ostatni = None
            for indeks, godzina in enumerate((15, 18, 21)):
                ostatni = self._seans(
                    film,
                    datetime(2027, 7, 1, godzina, tzinfo=UTC),
                    sala=indeks + 1,
                )
            self._rezerwacja(ostatni, 1)

        def pobierz(params):
            with (
                patch("repertoire.views.now", return_value=self.teraz),
                CaptureQueriesContext(connection) as ctx,
            ):
                odpowiedz = self.client.get(reverse("repertoire:repertuar"), params)
            return len(ctx.captured_queries), odpowiedz

        zapytania_jednego, jeden = pobierz({"search": "Jedyny film"})
        zapytania_wielu, wiele = pobierz({})
        self.assertContains(jeden, 'class="karta-filmu"', count=1)
        self.assertContains(jeden, "<time ", count=3)
        self.assertContains(wiele, 'class="karta-filmu"', count=12)
        self.assertContains(wiele, "<time ", count=36)
        self.assertNotContains(wiele, "01.01.2020")
        self.assertEqual(zapytania_jednego, zapytania_wielu)
        self.assertGreater(zapytania_jednego, 0)

    def test_odnosnik_repertuaru_z_nawigacji_prowadzi_do_dzialajacej_strony(self):
        film = self._film("Cel nawigacji")
        self._seans(film, self.teraz + timedelta(hours=2))
        adres = reverse("repertoire:repertuar")
        self.assertEqual(adres, "/repertuar/")
        for konto in (None, self.widz):
            with self.subTest(konto=konto):
                self.client.logout()
                if konto is not None:
                    self.client.force_login(konto)
                for start in ("/", reverse("catalog:film", args=[film.pk])):
                    strona = self.client.get(start)
                    self.assertContains(strona, f'href="{adres}"')
                repertuar = self.client.get(adres)
                self.assertEqual(repertuar.status_code, 200)
                self.assertContains(repertuar, "Wyloguj" if konto else "Logowanie")

        for wzgledna in (
            "templates/base.html",
            "catalog/templates/catalog/strona_glowna.html",
        ):
            tresc = Path(settings.BASE_DIR, wzgledna).read_text(encoding="utf-8")
            self.assertIn("{% url 'repertoire:repertuar' %}", tresc)
            self.assertNotIn('href="/repertuar/"', tresc)
            self.assertNotIn("K11 zastąpi", tresc)
