import re
from datetime import UTC, date, datetime, timedelta
from html import unescape
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from catalog.models import Film
from repertoire.models import Seans
from reservations.forms import NAJWIEKSZA_LICZBA_MIEJSC
from reservations.models import Rezerwacja
from reservations.uslugi import zarezerwuj

HASLO = "Poprawne-haslo-19"
SKRAJNE_ID = 9_223_372_036_854_775_807


def token_formularza_rezerwacji(html):
    dopasowanie = re.search(
        r'<form method="post">\s*<input type="hidden" name="csrfmiddlewaretoken" value="([^"]*)"',
        html,
    )
    if dopasowanie is None:
        raise AssertionError("Brak tokena CSRF w formularzu rezerwacji.")
    return unescape(dopasowanie.group(1))


def utworz_konto(username, *, staff=False, superuser=False):
    model = get_user_model()
    if superuser:
        return model.objects.create_superuser(username, f"{username}@example.com", HASLO)
    konto = model.objects.create_user(username, password=HASLO)
    if staff:
        konto.is_staff = True
        konto.save(update_fields=["is_staff"])
    return konto


def utworz_seans(
    *,
    tytul="Latarnia",
    start=None,
    sala=1,
    miejsca=5,
    cena=2499,
    archiwum=False,
):
    film = Film.objects.create(
        tytul=tytul,
        opis="Opis filmu do rezerwacji.",
        data_premiery=date(2024, 4, 1),
        czas_trwania_minut=100,
        czy_archiwum=archiwum,
    )
    seans = Seans.objects.create(
        film=film,
        czas_rozpoczecia=start or (timezone.now() + timedelta(days=2)),
        numer_sali=sala,
        ilosc_miejsc=miejsca,
        cena_grosze=cena,
    )
    return film, seans


class TrasyRezerwacjiTests(TestCase):
    def test_nazwy_tras_formularza_i_potwierdzenia(self):
        self.assertEqual(reverse("reservations:rezerwuj", args=[5]), "/rezerwacje/seans/5/")
        self.assertEqual(
            reverse("reservations:potwierdzenie", args=[7]),
            "/rezerwacje/7/potwierdzenie/",
        )


class GoscINextTests(TestCase):
    def setUp(self):
        self.widz = utworz_konto("widz")
        self.film, self.seans = utworz_seans()
        self.adres = reverse("reservations:rezerwuj", args=[self.seans.pk])

    def test_gosc_wraca_po_logowaniu_do_formularza_tego_samego_seansu(self):
        wejscie = self.client.get(self.adres)
        self.assertEqual(wejscie.status_code, 302)
        lokalizacja = urlparse(wejscie.url)
        self.assertEqual(lokalizacja.path, "/konto/logowanie/")
        self.assertEqual(parse_qs(lokalizacja.query)["next"], [self.adres])

        logowanie = self.client.post(
            reverse("accounts:login"),
            {"username": "widz", "password": HASLO, "next": self.adres},
        )
        self.assertEqual(logowanie.status_code, 302)
        self.assertEqual(logowanie.url, self.adres)
        formularz = self.client.get(logowanie.url)
        self.assertEqual(formularz.status_code, 200)
        self.assertContains(formularz, "Latarnia")
        self.assertContains(formularz, "Liczba miejsc")

    def test_post_goscia_nie_tworzy_rezerwacji(self):
        przed = Rezerwacja.objects.count()
        odpowiedz = self.client.post(self.adres, {"ilosc_miejsc": 1})
        lokalizacja = urlparse(odpowiedz.url)
        self.assertEqual(odpowiedz.status_code, 302)
        self.assertEqual(lokalizacja.path, "/konto/logowanie/")
        self.assertEqual(parse_qs(lokalizacja.query)["next"], [self.adres])
        self.assertEqual(Rezerwacja.objects.count(), przed)

    def test_gosc_dostaje_next_do_potwierdzenia(self):
        rezerwacja = self.seans.rezerwacje.create(
            uzytkownik=self.widz,
            ilosc_miejsc=1,
        )
        adres = reverse("reservations:potwierdzenie", args=[rezerwacja.pk])
        odpowiedz = self.client.get(adres)
        lokalizacja = urlparse(odpowiedz.url)
        self.assertEqual(odpowiedz.status_code, 302)
        self.assertEqual(lokalizacja.path, "/konto/logowanie/")
        self.assertEqual(parse_qs(lokalizacja.query)["next"], [adres])


class FormularzRezerwacjiTests(TestCase):
    def setUp(self):
        self.widz = utworz_konto("widz")
        self.client.force_login(self.widz)

    def test_formularz_pokazuje_termin_warszawski_sale_cene_i_token(self):
        # 23:30 UTC to już następny dzień kalendarzowy w Warszawie (UTC+1).
        start = datetime(2027, 1, 15, 23, 30, tzinfo=UTC)
        for cena, tekst in ((2499, "24,99 zł"), (0, "Free")):
            with self.subTest(cena=cena):
                _, seans = utworz_seans(start=start, sala=2, miejsca=4, cena=cena)
                odpowiedz = self.client.get(reverse("reservations:rezerwuj", args=[seans.pk]))
                self.assertEqual(odpowiedz.status_code, 200)
                self.assertContains(odpowiedz, "16.01.2027, 00:30")
                self.assertNotContains(odpowiedz, "23:30")
                self.assertContains(odpowiedz, "Sala 2")
                self.assertContains(odpowiedz, f"Cena za miejsce: {tekst}")
                self.assertContains(odpowiedz, "Dostępne miejsca: 4")
                self.assertContains(odpowiedz, 'name="csrfmiddlewaretoken"')
                self.assertContains(odpowiedz, 'name="ilosc_miejsc"')
                self.assertContains(odpowiedz, 'value="1"')
                self.assertContains(
                    odpowiedz,
                    f'href="{reverse("catalog:film", args=[seans.film_id])}"',
                )
                self.assertContains(odpowiedz, "<form", count=2)

    def test_csrf_odrzuca_post_bez_tokena_i_przyjmuje_token_z_formularza(self):
        _, seans = utworz_seans(miejsca=2)
        adres = reverse("reservations:rezerwuj", args=[seans.pk])
        klient = Client(enforce_csrf_checks=True)
        klient.force_login(self.widz)
        formularz = klient.get(adres)
        self.assertEqual(formularz.status_code, 200)
        token = token_formularza_rezerwacji(formularz.content.decode())

        bez_tokena = klient.post(adres, {"ilosc_miejsc": 1})
        self.assertEqual(bez_tokena.status_code, 403)
        self.assertEqual(Rezerwacja.objects.count(), 0)

        z_tokenem = klient.post(
            adres,
            {"ilosc_miejsc": 1, "csrfmiddlewaretoken": token},
        )
        self.assertEqual(z_tokenem.status_code, 302)
        self.assertEqual(Rezerwacja.objects.count(), 1)

    def test_bledna_liczba_miejsc_zostaje_bledem_pola(self):
        _, seans = utworz_seans()
        adres = reverse("reservations:rezerwuj", args=[seans.pk])
        przypadki = {
            "0": "Podaj liczbę miejsc większą od zera.",
            "-1": "Podaj liczbę miejsc większą od zera.",
            "abc": "Podaj liczbę całkowitą.",
            "": "Podaj liczbę miejsc.",
            "1.5": "Podaj liczbę całkowitą.",
            "1,5": "Podaj liczbę całkowitą.",
            str(NAJWIEKSZA_LICZBA_MIEJSC + 1): "Podaj liczbę miejsc z dozwolonego zakresu.",
            "9" * 40: "Podaj liczbę miejsc z dozwolonego zakresu.",
        }
        for wartosc, komunikat in przypadki.items():
            with self.subTest(wartosc=wartosc):
                przed = Rezerwacja.objects.count()
                odpowiedz = self.client.post(adres, {"ilosc_miejsc": wartosc})
                self.assertEqual(odpowiedz.status_code, 200)
                self.assertContains(odpowiedz, komunikat)
                self.assertContains(odpowiedz, 'name="ilosc_miejsc"')
                self.assertEqual(Rezerwacja.objects.count(), przed)

    def test_powtorzone_parametry_post_nie_koncza_sie_bledem_serwera(self):
        _, seans = utworz_seans(miejsca=3)
        adres = reverse("reservations:rezerwuj", args=[seans.pk])
        odrzucone = self.client.post(
            adres,
            data="ilosc_miejsc=1&ilosc_miejsc=999999999999",
            content_type="application/x-www-form-urlencoded",
        )
        self.assertEqual(odrzucone.status_code, 200)
        self.assertContains(odrzucone, "Podaj liczbę miejsc z dozwolonego zakresu.")
        self.assertEqual(Rezerwacja.objects.count(), 0)

        przyjete = self.client.post(
            adres,
            data="ilosc_miejsc=abc&ilosc_miejsc=2",
            content_type="application/x-www-form-urlencoded",
        )
        self.assertEqual(przyjete.status_code, 302)
        self.assertEqual(Rezerwacja.objects.get().ilosc_miejsc, 2)

    def test_seans_rozpoczety_i_na_granicy_nie_oferuje_formularza(self):
        # Blisko bieżącego czasu, żeby sesja logowania nie wygasła przy podmianie zegara.
        teraz = timezone.now() + timedelta(minutes=5)
        _, na_granicy = utworz_seans(start=teraz, tytul="Granica")
        _, wczesniejszy = utworz_seans(
            start=teraz - timedelta(minutes=1),
            sala=2,
            tytul="Miniony",
        )
        _, za_chwile = utworz_seans(
            start=teraz + timedelta(seconds=1),
            sala=3,
            tytul="Przyszly",
        )
        with patch("django.utils.timezone.now", return_value=teraz):
            for seans in (na_granicy, wczesniejszy):
                with self.subTest(seans=seans.film.tytul):
                    adres = reverse("reservations:rezerwuj", args=[seans.pk])
                    przed = Rezerwacja.objects.count()
                    formularz = self.client.get(adres)
                    self.assertEqual(formularz.status_code, 200)
                    self.assertContains(
                        formularz,
                        "Ten seans już się rozpoczął. Rezerwacja nie jest możliwa.",
                    )
                    self.assertNotContains(formularz, 'name="ilosc_miejsc"')
                    self.assertContains(
                        formularz,
                        f'href="{reverse("catalog:film", args=[seans.film_id])}"',
                    )
                    zapis = self.client.post(adres, {"ilosc_miejsc": 1})
                    self.assertEqual(zapis.status_code, 200)
                    self.assertContains(
                        zapis,
                        "Ten seans już się rozpoczął. Rezerwacja nie jest możliwa.",
                    )
                    self.assertEqual(Rezerwacja.objects.count(), przed)
                    tekst = self.client.post(adres, {"ilosc_miejsc": "abc"})
                    self.assertEqual(tekst.status_code, 200)
                    self.assertEqual(Rezerwacja.objects.count(), przed)

            dostepny = self.client.get(reverse("reservations:rezerwuj", args=[za_chwile.pk]))
            self.assertContains(dostepny, 'name="ilosc_miejsc"')

    def test_pelny_seans_nie_oferuje_formularza(self):
        _, seans = utworz_seans(miejsca=2)
        seans.rezerwacje.create(uzytkownik=self.widz, ilosc_miejsc=2)
        adres = reverse("reservations:rezerwuj", args=[seans.pk])
        formularz = self.client.get(adres)
        self.assertEqual(formularz.status_code, 200)
        self.assertContains(formularz, "Brak wolnych miejsc.")
        self.assertNotContains(formularz, 'name="ilosc_miejsc"')
        self.assertContains(
            formularz,
            f'href="{reverse("catalog:film", args=[seans.film_id])}"',
        )
        przed = Rezerwacja.objects.count()
        zapis = self.client.post(adres, {"ilosc_miejsc": 1})
        self.assertEqual(zapis.status_code, 200)
        self.assertContains(zapis, "Brak wolnych miejsc.")
        self.assertNotContains(zapis, 'name="ilosc_miejsc"')
        self.assertEqual(Rezerwacja.objects.count(), przed)

    def test_nieistniejacy_i_archiwalny_seans_daja_404(self):
        _, archiwalny = utworz_seans(archiwum=True, tytul="Stary film")
        adresy = [
            reverse("reservations:rezerwuj", args=[archiwalny.pk]),
            reverse("reservations:rezerwuj", args=[archiwalny.pk + 1000]),
            reverse("reservations:rezerwuj", args=[SKRAJNE_ID]),
            reverse("reservations:rezerwuj", args=[SKRAJNE_ID + 1]),
        ]
        przed = Rezerwacja.objects.count()
        for adres in adresy:
            for metoda in ("get", "post"):
                with self.subTest(adres=adres, metoda=metoda):
                    odpowiedz = getattr(self.client, metoda)(adres, {"ilosc_miejsc": 1})
                    self.assertEqual(odpowiedz.status_code, 404)
                    self.assertNotContains(odpowiedz, "Stary film", status_code=404)
        self.assertEqual(Rezerwacja.objects.count(), przed)


class ZapisRezerwacjiTests(TestCase):
    def setUp(self):
        self.widz = utworz_konto("widz")
        self.client.force_login(self.widz)

    def test_poprawny_zapis_tworzy_jedna_rezerwacje_i_potwierdzenie(self):
        _, seans = utworz_seans(miejsca=4, sala=3, cena=2499)
        adres = reverse("reservations:rezerwuj", args=[seans.pk])
        odpowiedz = self.client.post(adres, {"ilosc_miejsc": 2}, follow=True)
        rezerwacja = Rezerwacja.objects.get()
        self.assertEqual(
            odpowiedz.redirect_chain,
            [(reverse("reservations:potwierdzenie", args=[rezerwacja.pk]), 302)],
        )
        self.assertEqual(rezerwacja.status, Rezerwacja.Status.POTWIERDZONA)
        self.assertEqual(rezerwacja.ilosc_miejsc, 2)
        self.assertEqual(rezerwacja.seans_id, seans.pk)
        self.assertEqual(rezerwacja.uzytkownik_id, self.widz.pk)
        self.assertContains(odpowiedz, "Rezerwacja potwierdzona.")
        self.assertEqual(odpowiedz.status_code, 200)

        ponownie = self.client.get(odpowiedz.request["PATH_INFO"])
        self.assertEqual(ponownie.status_code, 200)
        self.assertEqual(Rezerwacja.objects.count(), 1)

    def test_role_rezerwuja_dla_siebie_i_ignoruja_cudzy_identyfikator(self):
        personel = utworz_konto("personel", staff=True)
        szef = utworz_konto("szef", superuser=True)
        obcy = utworz_konto("obcy")
        for osoba in (self.widz, personel, szef):
            with self.subTest(osoba=osoba.username):
                _, seans = utworz_seans(tytul=osoba.username, miejsca=3)
                self.client.force_login(osoba)
                odpowiedz = self.client.post(
                    reverse("reservations:rezerwuj", args=[seans.pk]),
                    {
                        "ilosc_miejsc": 1,
                        "uzytkownik": obcy.pk,
                        "user": obcy.pk,
                        "uzytkownik_id": obcy.pk,
                    },
                )
                self.assertEqual(odpowiedz.status_code, 302)
                rezerwacja = Rezerwacja.objects.get(seans=seans)
                self.assertEqual(rezerwacja.uzytkownik_id, osoba.pk)
                self.assertNotEqual(rezerwacja.uzytkownik_id, obcy.pk)

    def test_dwa_zapisy_tej_samej_osoby_tworza_dwie_rezerwacje(self):
        _, seans = utworz_seans(miejsca=4)
        adres = reverse("reservations:rezerwuj", args=[seans.pk])
        pierwszy = self.client.post(adres, {"ilosc_miejsc": 1})
        drugi = self.client.post(adres, {"ilosc_miejsc": 1})
        self.assertEqual(pierwszy.status_code, 302)
        self.assertEqual(drugi.status_code, 302)
        self.assertNotEqual(pierwszy.url, drugi.url)
        self.assertEqual(Rezerwacja.objects.filter(uzytkownik=self.widz, seans=seans).count(), 2)

    def test_zapis_rowny_wolnym_miejscam_przechodzi_a_wiekszy_nie(self):
        inny = utworz_konto("inny")
        _, seans = utworz_seans(miejsca=4)
        seans.rezerwacje.create(uzytkownik=inny, ilosc_miejsc=1)
        adres = reverse("reservations:rezerwuj", args=[seans.pk])

        odrzucone = self.client.post(adres, {"ilosc_miejsc": 4})
        self.assertEqual(odrzucone.status_code, 200)
        self.assertContains(odrzucone, "Dostępne: 3.")
        self.assertContains(odrzucone, "Dostępne miejsca: 3")
        self.assertEqual(Rezerwacja.objects.filter(uzytkownik=self.widz).count(), 0)

        przyjete = self.client.post(adres, {"ilosc_miejsc": 3})
        self.assertEqual(przyjete.status_code, 302)
        self.assertEqual(Rezerwacja.objects.get(uzytkownik=self.widz).ilosc_miejsc, 3)

    def test_anulowana_rezerwacja_nie_zajmuje_miejsc(self):
        _, seans = utworz_seans(miejsca=2)
        seans.rezerwacje.create(
            uzytkownik=self.widz,
            ilosc_miejsc=2,
            status=Rezerwacja.Status.ANULOWANA,
        )
        adres = reverse("reservations:rezerwuj", args=[seans.pk])
        formularz = self.client.get(adres)
        self.assertContains(formularz, "Dostępne miejsca: 2")
        self.assertContains(formularz, 'name="ilosc_miejsc"')
        zapis = self.client.post(adres, {"ilosc_miejsc": 2})
        self.assertEqual(zapis.status_code, 302)
        self.assertEqual(
            Rezerwacja.objects.filter(status=Rezerwacja.Status.POTWIERDZONA).count(),
            1,
        )

    def test_zmiana_dostepnosci_po_otwarciu_formularza(self):
        inny = utworz_konto("inny")
        _, seans = utworz_seans(miejsca=4)
        adres = reverse("reservations:rezerwuj", args=[seans.pk])
        otwarty = self.client.get(adres)
        self.assertContains(otwarty, "Dostępne miejsca: 4")

        seans.rezerwacje.create(uzytkownik=inny, ilosc_miejsc=3)
        czesciowo = self.client.post(adres, {"ilosc_miejsc": 2})
        self.assertEqual(czesciowo.status_code, 200)
        self.assertContains(czesciowo, "Dostępne: 1.")
        self.assertContains(czesciowo, "Dostępne miejsca: 1")
        self.assertContains(czesciowo, 'name="ilosc_miejsc"')
        self.assertEqual(Rezerwacja.objects.filter(uzytkownik=self.widz).count(), 0)

        seans.rezerwacje.create(uzytkownik=inny, ilosc_miejsc=1)
        pelny = self.client.post(adres, {"ilosc_miejsc": 1})
        self.assertEqual(pelny.status_code, 200)
        self.assertContains(pelny, "Brak wolnych miejsc.")
        self.assertNotContains(pelny, 'name="ilosc_miejsc"')
        self.assertEqual(Rezerwacja.objects.filter(uzytkownik=self.widz).count(), 0)

    def test_widok_przekazuje_int_do_zarezerwuj_i_nie_ocenia_dostepnosci(self):
        _, seans = utworz_seans(miejsca=3)
        adres = reverse("reservations:rezerwuj", args=[seans.pk])

        with patch("reservations.views.zarezerwuj", wraps=zarezerwuj) as usluga:
            zapis = self.client.post(adres, {"ilosc_miejsc": "2"})
        usluga.assert_called_once_with(self.widz, seans.pk, 2)
        self.assertIs(type(usluga.call_args.args[2]), int)
        self.assertNotIsInstance(usluga.call_args.args[2], bool)
        self.assertEqual(zapis.status_code, 302)

        def przyjmij(uzytkownik, seans_id, ilosc_miejsc):
            self.assertIs(type(ilosc_miejsc), int)
            self.assertEqual(ilosc_miejsc, 99)
            return Rezerwacja.objects.create(
                uzytkownik=uzytkownik,
                seans_id=seans_id,
                ilosc_miejsc=1,
            )

        with patch("reservations.views.zarezerwuj", side_effect=przyjmij) as nadmiar:
            odpowiedz = self.client.post(adres, {"ilosc_miejsc": 99})
        nadmiar.assert_called_once()
        self.assertEqual(odpowiedz.status_code, 302)


class PotwierdzenieTests(TestCase):
    def setUp(self):
        self.widz = utworz_konto("widz")
        self.client.force_login(self.widz)
        start = datetime(2027, 1, 15, 23, 30, tzinfo=UTC)
        self.film, self.seans = utworz_seans(start=start, sala=3, cena=2499, miejsca=5)
        self.rezerwacja = self.seans.rezerwacje.create(uzytkownik=self.widz, ilosc_miejsc=2)
        self.adres = reverse("reservations:potwierdzenie", args=[self.rezerwacja.pk])

    def test_wlasciciel_widzi_sale_termin_i_aktualna_kwote(self):
        odpowiedz = self.client.get(self.adres)
        self.assertEqual(odpowiedz.status_code, 200)
        self.assertContains(odpowiedz, "Latarnia")
        self.assertContains(odpowiedz, "16.01.2027, 00:30")
        self.assertNotContains(odpowiedz, "23:30")
        self.assertContains(odpowiedz, "Sala 3")
        self.assertContains(odpowiedz, "Liczba miejsc: 2")
        self.assertContains(odpowiedz, "Status: Potwierdzona")
        self.assertContains(odpowiedz, "Kwota: 49,98 zł")
        self.assertContains(odpowiedz, f'href="{reverse("catalog:film", args=[self.film.pk])}"')
        self.assertContains(odpowiedz, f'href="{reverse("repertoire:repertuar")}"')
        self.assertContains(odpowiedz, "Moje rezerwacje", count=2)

        self.seans.cena_grosze = 1000
        self.seans.save(update_fields=["cena_grosze"])
        po_obnizce = self.client.get(self.adres)
        self.assertContains(po_obnizce, "Kwota: 20,00 zł")
        self.assertNotContains(po_obnizce, "49,98 zł")

        self.seans.cena_grosze = 0
        self.seans.save(update_fields=["cena_grosze"])
        darmowy = self.client.get(self.adres)
        self.assertContains(darmowy, "Kwota: Free")

    def test_cudze_i_nieistniejace_potwierdzenie_daje_404(self):
        personel = utworz_konto("personel", staff=True)
        szef = utworz_konto("szef", superuser=True)
        obcy = utworz_konto("obcy")
        for osoba in (obcy, personel, szef):
            with self.subTest(osoba=osoba.username):
                self.client.force_login(osoba)
                odpowiedz = self.client.get(self.adres)
                self.assertEqual(odpowiedz.status_code, 404)
                self.assertNotContains(odpowiedz, "Latarnia", status_code=404)
                self.assertNotContains(odpowiedz, "49,98 zł", status_code=404)

        self.client.force_login(self.widz)
        for adres in (
            reverse("reservations:potwierdzenie", args=[self.rezerwacja.pk + 1000]),
            reverse("reservations:potwierdzenie", args=[SKRAJNE_ID]),
            reverse("reservations:potwierdzenie", args=[SKRAJNE_ID + 1]),
        ):
            with self.subTest(adres=adres):
                self.assertEqual(self.client.get(adres).status_code, 404)

    def test_wlasciciel_widzi_potwierdzenie_po_archiwizacji_filmu(self):
        self.film.czy_archiwum = True
        self.film.save(update_fields=["czy_archiwum"])
        odpowiedz = self.client.get(self.adres)
        self.assertEqual(odpowiedz.status_code, 200)
        self.assertContains(odpowiedz, "Latarnia")
        self.assertContains(odpowiedz, "16.01.2027, 00:30")
        self.assertContains(odpowiedz, "Sala 3")


class StronaFilmuRezerwacjaTests(TestCase):
    def test_odnosnik_jest_przy_wolnym_seansie_a_nie_przy_pelnym(self):
        teraz = datetime(2027, 8, 1, 12, tzinfo=UTC)
        film, wolny = utworz_seans(
            tytul="Wolny seans",
            start=teraz + timedelta(hours=2),
            miejsca=3,
            sala=1,
        )
        pelny = film.seanse.create(
            czas_rozpoczecia=teraz + timedelta(hours=4),
            numer_sali=2,
            ilosc_miejsc=2,
            cena_grosze=1000,
        )
        pelny.rezerwacje.create(uzytkownik=utworz_konto("widz"), ilosc_miejsc=2)
        adres_wolnego = reverse("reservations:rezerwuj", args=[wolny.pk])
        adres_pelnego = reverse("reservations:rezerwuj", args=[pelny.pk])
        for osoba in (None, utworz_konto("anna")):
            with self.subTest(osoba=getattr(osoba, "username", None)):
                if osoba:
                    self.client.force_login(osoba)
                else:
                    self.client.logout()
                with patch("catalog.views.now", return_value=teraz):
                    odpowiedz = self.client.get(reverse("catalog:film", args=[film.pk]))
                self.assertContains(odpowiedz, f'href="{adres_wolnego}"')
                self.assertContains(
                    odpowiedz,
                    'aria-label="Zarezerwuj Wolny seans, 01.08.2027, 16:00"',
                )
                self.assertNotContains(odpowiedz, adres_pelnego)
                self.assertContains(odpowiedz, "Brak wolnych miejsc")
