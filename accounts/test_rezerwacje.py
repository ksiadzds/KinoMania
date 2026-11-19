from datetime import UTC, date, datetime, timedelta
from urllib.parse import parse_qs, urlparse

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import Client, TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from catalog.models import Film
from repertoire.kwoty import NAJWIEKSZA_CENA_GROSZE, formatuj_kwote
from repertoire.models import Seans
from reservations.models import Rezerwacja
from reservations.uslugi import zarezerwuj

HASLO = "Poprawne-haslo-19"


def utworz_konto(username, *, staff=False, superuser=False):
    model = get_user_model()
    if superuser:
        return model.objects.create_superuser(
            username, f"{username}@example.com", HASLO
        )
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
        opis="Opis filmu do listy rezerwacji.",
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


def utworz_rezerwacje(seans, uzytkownik, ilosc_miejsc=1, status=None):
    dane = {
        "seans": seans,
        "uzytkownik": uzytkownik,
        "ilosc_miejsc": ilosc_miejsc,
    }
    if status is not None:
        dane["status"] = status
    return seans.rezerwacje.create(**dane)


class GoscINextTests(TestCase):
    def test_gosc_wraca_po_logowaniu_na_liste_bez_cudzych_danych(self):
        widz = utworz_konto("widz")
        obcy = utworz_konto("obcy")
        _, seans = utworz_seans(tytul="Cudzy tytuł")
        utworz_rezerwacje(seans, obcy, ilosc_miejsc=4)
        adres = reverse("accounts:moje_rezerwacje")

        wejscie = self.client.get(adres)
        lokalizacja = urlparse(wejscie.url)
        self.assertEqual(wejscie.status_code, 302)
        self.assertEqual(lokalizacja.path, "/konto/logowanie/")
        self.assertEqual(parse_qs(lokalizacja.query)["next"], [adres])
        self.assertNotContains(wejscie, "Cudzy tytuł", status_code=302)
        self.assertNotContains(wejscie, "Liczba miejsc: 4", status_code=302)

        logowanie = self.client.post(
            reverse("accounts:login"),
            {"username": "widz", "password": HASLO, "next": adres},
        )
        self.assertEqual(logowanie.status_code, 302)
        self.assertEqual(logowanie.url, adres)
        lista = self.client.get(logowanie.url)
        self.assertEqual(lista.status_code, 200)
        self.assertContains(lista, "Nie masz jeszcze rezerwacji.")
        self.assertNotContains(lista, "Cudzy tytuł")
        self.assertEqual(list(lista.context["rezerwacje"]), [])
        self.assertEqual(widz.rezerwacje.count(), 0)


class IzolacjaRezerwacjiTests(TestCase):
    def setUp(self):
        self.anna = utworz_konto("anna")
        self.bartek = utworz_konto("bartek")
        _, seans_anny = utworz_seans(tytul="Film Anny", sala=1)
        _, seans_bartka = utworz_seans(tytul="Film Bartka", sala=2)
        self.rezerwacja_anny = utworz_rezerwacje(seans_anny, self.anna, ilosc_miejsc=2)
        self.rezerwacja_bartka = utworz_rezerwacje(
            seans_bartka, self.bartek, ilosc_miejsc=3
        )
        self.adres = reverse("accounts:moje_rezerwacje")

    def test_kazdy_widzi_tylko_swoje_rezerwacje(self):
        self.client.force_login(self.anna)
        odpowiedz = self.client.get(self.adres)
        self.assertContains(odpowiedz, "Film Anny")
        self.assertContains(odpowiedz, "Liczba miejsc: 2")
        self.assertNotContains(odpowiedz, "Film Bartka")
        self.assertNotContains(odpowiedz, "Liczba miejsc: 3")
        self.assertEqual(
            [rekord.pk for rekord in odpowiedz.context["rezerwacje"]],
            [self.rezerwacja_anny.pk],
        )

        self.client.force_login(self.bartek)
        odpowiedz = self.client.get(self.adres)
        self.assertContains(odpowiedz, "Film Bartka")
        self.assertContains(odpowiedz, "Liczba miejsc: 3")
        self.assertNotContains(odpowiedz, "Film Anny")
        self.assertEqual(
            [rekord.pk for rekord in odpowiedz.context["rezerwacje"]],
            [self.rezerwacja_bartka.pk],
        )

    def test_personel_i_superuser_widza_tylko_wlasne_rezerwacje(self):
        personel = utworz_konto("personel", staff=True)
        szef = utworz_konto("szef", superuser=True)
        _, seans_personelu = utworz_seans(tytul="Film personelu", sala=3)
        _, seans_szefa = utworz_seans(tytul="Film szefa", sala=1)
        utworz_rezerwacje(seans_personelu, personel, ilosc_miejsc=1)
        utworz_rezerwacje(seans_szefa, szef, ilosc_miejsc=4)

        for konto, wlasny, cudze in (
            (self.anna, "Film Anny", ("Film Bartka", "Film personelu", "Film szefa")),
            (personel, "Film personelu", ("Film Anny", "Film Bartka", "Film szefa")),
            (szef, "Film szefa", ("Film Anny", "Film Bartka", "Film personelu")),
        ):
            with self.subTest(konto=konto.username):
                self.client.force_login(konto)
                odpowiedz = self.client.get(self.adres)
                self.assertEqual(odpowiedz.status_code, 200)
                self.assertContains(odpowiedz, wlasny)
                identyfikatory = {rekord.uzytkownik_id for rekord in odpowiedz.context["rezerwacje"]}
                self.assertEqual(identyfikatory, {konto.pk})
                for tytul in cudze:
                    self.assertNotContains(odpowiedz, tytul)

    def test_parametry_get_nie_zmieniaja_wlasnej_listy(self):
        anulowana = utworz_rezerwacje(
            self.rezerwacja_anny.seans,
            self.anna,
            ilosc_miejsc=1,
            status=Rezerwacja.Status.ANULOWANA,
        )
        self.client.force_login(self.anna)
        zapytania = (
            f"?uzytkownik={self.bartek.pk}",
            f"?user={self.bartek.pk}",
            f"?user_id={self.bartek.pk}",
            "?status=anulowana",
            "?page=2",
            (
                f"?uzytkownik={self.bartek.pk}&uzytkownik={self.anna.pk}"
                "&user=&user_id=abc&status=anulowana&status=potwierdzona"
                "&page=2&page=0&nieznany=1"
            ),
        )
        for zapytanie in zapytania:
            with self.subTest(zapytanie=zapytanie):
                odpowiedz = self.client.get(self.adres + zapytanie)
                self.assertEqual(odpowiedz.status_code, 200)
                self.assertEqual(
                    {rekord.pk for rekord in odpowiedz.context["rezerwacje"]},
                    {self.rezerwacja_anny.pk, anulowana.pk},
                )
                self.assertContains(odpowiedz, "Status: Potwierdzona")
                self.assertContains(odpowiedz, "Status: Anulowana")
                self.assertNotContains(odpowiedz, "Film Bartka")


class PrezentacjaRezerwacjiTests(TestCase):
    def setUp(self):
        self.widz = utworz_konto("widz")
        self.client.force_login(self.widz)
        self.adres = reverse("accounts:moje_rezerwacje")

    def test_lista_pokazuje_termin_warszawski_sale_status_i_kwote(self):
        film, seans = utworz_seans(
            tytul='Róża & <b>„Cytat”</b>',
            start=datetime(2027, 1, 15, 23, 30, tzinfo=UTC),
            sala=2,
            cena=2499,
        )
        rezerwacja = utworz_rezerwacje(seans, self.widz, ilosc_miejsc=3)
        Rezerwacja.objects.filter(pk=rezerwacja.pk).update(
            czas_utworzenia=datetime(2026, 6, 1, 22, 15, tzinfo=UTC)
        )

        odpowiedz = self.client.get(self.adres)
        self.assertContains(odpowiedz, "Róża &amp; &lt;b&gt;„Cytat”&lt;/b&gt;")
        self.assertNotContains(odpowiedz, "<b>")
        self.assertContains(odpowiedz, "16.01.2027, 00:30")
        self.assertNotContains(odpowiedz, "23:30")
        self.assertContains(odpowiedz, "Sala 2")
        self.assertContains(odpowiedz, "Liczba miejsc: 3")
        self.assertContains(odpowiedz, "Status: Potwierdzona")
        self.assertContains(odpowiedz, "Kwota: 74,97 zł")
        self.assertContains(odpowiedz, "Zarezerwowano: 02.06.2026, 00:15")
        self.assertNotContains(odpowiedz, "22:15")
        self.assertContains(
            odpowiedz,
            f'href="{reverse("catalog:film", args=[film.pk])}"',
        )

        seans.cena_grosze = 0
        seans.save(update_fields=["cena_grosze"])
        darmowy = self.client.get(self.adres)
        self.assertContains(darmowy, "Kwota: Free")
        self.assertNotContains(darmowy, "74,97 zł")

    def test_dwie_rezerwacje_jednego_seansu_zostaja_osobne_po_anulowaniu_jednej(self):
        _, seans = utworz_seans(tytul="Wspólny seans", sala=1, cena=1000)
        pierwsza = utworz_rezerwacje(seans, self.widz, ilosc_miejsc=1)
        druga = utworz_rezerwacje(seans, self.widz, ilosc_miejsc=2)
        Rezerwacja.objects.filter(pk=pierwsza.pk).update(
            status=Rezerwacja.Status.ANULOWANA
        )

        odpowiedz = self.client.get(self.adres)
        self.assertEqual(odpowiedz.content.decode().count("Wspólny seans"), 2)
        self.assertContains(odpowiedz, "Liczba miejsc: 1")
        self.assertContains(odpowiedz, "Liczba miejsc: 2")
        self.assertContains(odpowiedz, "Status: Anulowana")
        self.assertContains(odpowiedz, "Status: Potwierdzona")
        self.assertContains(odpowiedz, "Kwota: 10,00 zł")
        self.assertContains(odpowiedz, "Kwota: 20,00 zł")
        druga.refresh_from_db()
        self.assertEqual(druga.status, Rezerwacja.Status.POTWIERDZONA)
        self.assertEqual(druga.ilosc_miejsc, 2)

    def test_miniony_i_przyszly_seans_sa_widoczne(self):
        utworz_rezerwacje(
            utworz_seans(
                tytul="Seans miniony",
                start=timezone.now() - timedelta(days=1),
            )[1],
            self.widz,
        )
        utworz_rezerwacje(
            utworz_seans(
                tytul="Seans przyszły",
                start=timezone.now() + timedelta(days=1),
            )[1],
            self.widz,
        )
        odpowiedz = self.client.get(self.adres)
        self.assertContains(odpowiedz, "Seans miniony")
        self.assertContains(odpowiedz, "Seans przyszły")

    def test_archiwum_zostawia_tytul_bez_odnosnika_do_filmu(self):
        archiwum, seans = utworz_seans(
            tytul="Film archiwalny",
            start=timezone.now() - timedelta(days=2),
            sala=3,
        )
        archiwum.czy_archiwum = True
        archiwum.save(update_fields=["czy_archiwum"])
        utworz_rezerwacje(seans, self.widz, ilosc_miejsc=2)
        biezacy, seans_biezacy = utworz_seans(tytul="Film bieżący", sala=1)
        utworz_rezerwacje(seans_biezacy, self.widz, ilosc_miejsc=1)

        odpowiedz = self.client.get(self.adres)
        self.assertContains(odpowiedz, "Film archiwalny")
        self.assertContains(odpowiedz, "Sala 3")
        self.assertNotContains(
            odpowiedz,
            f'href="{reverse("catalog:film", args=[archiwum.pk])}"',
        )
        self.assertContains(
            odpowiedz,
            f'href="{reverse("catalog:film", args=[biezacy.pk])}"',
        )

    def test_nowsza_rezerwacja_jest_wyzej_a_przy_rownym_czasie_wyzsze_pk(self):
        _, wczesniejszy = utworz_seans(tytul="Wpis starszy", sala=1)
        _, pozniejszy = utworz_seans(tytul="Wpis nowszy", sala=2)
        starsza = utworz_rezerwacje(wczesniejszy, self.widz)
        nowsza = utworz_rezerwacje(pozniejszy, self.widz)
        self.assertGreater(nowsza.pk, starsza.pk)
        wspolny = datetime(2026, 3, 1, 12, 0, tzinfo=UTC)
        Rezerwacja.objects.filter(pk=starsza.pk).update(czas_utworzenia=wspolny)
        Rezerwacja.objects.filter(pk=nowsza.pk).update(czas_utworzenia=wspolny)

        przy_rownym_czasie = self.client.get(self.adres).content.decode()
        self.assertLess(
            przy_rownym_czasie.find("Wpis nowszy"),
            przy_rownym_czasie.find("Wpis starszy"),
        )

        Rezerwacja.objects.filter(pk=starsza.pk).update(
            czas_utworzenia=wspolny + timedelta(hours=1)
        )
        po_pozniejszym_czasie = self.client.get(self.adres).content.decode()
        self.assertLess(
            po_pozniejszym_czasie.find("Wpis starszy"),
            po_pozniejszym_czasie.find("Wpis nowszy"),
        )


class CzasUtworzeniaNaSciezkachZapisuTests(TestCase):
    def test_zarezerwuj_i_formularz_ustawiaja_czas_a_post_go_nie_nadpisuje(self):
        widz = utworz_konto("widz")
        _, seans_uslugi = utworz_seans(tytul="Przez usługę", sala=1)
        przed_usluga = timezone.now()
        z_uslugi = zarezerwuj(widz, seans_uslugi.pk, 1)
        po_usludze = timezone.now()
        self.assertGreaterEqual(z_uslugi.czas_utworzenia, przed_usluga)
        self.assertLessEqual(z_uslugi.czas_utworzenia, po_usludze)
        zapamietany = z_uslugi.czas_utworzenia
        z_uslugi.save()
        z_uslugi.refresh_from_db()
        self.assertEqual(z_uslugi.czas_utworzenia, zapamietany)

        _, seans_formularza = utworz_seans(tytul="Przez formularz", sala=2)
        self.client.force_login(widz)
        przed_formularzem = timezone.now()
        zapis = self.client.post(
            reverse("reservations:rezerwuj", args=[seans_formularza.pk]),
            {"ilosc_miejsc": "2", "czas_utworzenia": "1999-01-01 00:00:00"},
        )
        po_formularzu = timezone.now()
        self.assertEqual(zapis.status_code, 302)
        z_formularza = Rezerwacja.objects.get(seans=seans_formularza)
        self.assertGreaterEqual(z_formularza.czas_utworzenia, przed_formularzem)
        self.assertLessEqual(z_formularza.czas_utworzenia, po_formularzu)
        self.assertNotEqual(z_formularza.czas_utworzenia.year, 1999)


class BrakAnulowaniaTests(TestCase):
    def test_metody_zapisu_daja_405_i_nie_zmieniaja_statusu(self):
        widz = utworz_konto("widz")
        rezerwacja = utworz_rezerwacje(
            utworz_seans(tytul="Bez anulowania")[1],
            widz,
            ilosc_miejsc=2,
        )
        adres = reverse("accounts:moje_rezerwacje")
        for wymus_csrf in (False, True):
            klient = Client(enforce_csrf_checks=wymus_csrf)
            klient.force_login(widz)
            for metoda in ("post", "put", "patch", "delete"):
                with self.subTest(csrf=wymus_csrf, metoda=metoda):
                    odpowiedz = getattr(klient, metoda)(adres)
                    self.assertEqual(odpowiedz.status_code, 405)
        rezerwacja.refresh_from_db()
        self.assertEqual(rezerwacja.status, Rezerwacja.Status.POTWIERDZONA)
        self.assertEqual(rezerwacja.ilosc_miejsc, 2)

        self.client.force_login(widz)
        odczyt = self.client.get(adres)
        self.assertEqual(odczyt.status_code, 200)
        self.assertNotContains(odczyt, "Anuluj")
        self.assertEqual(odczyt.content.decode().count("<form"), 1)
        self.assertContains(odczyt, f'action="{reverse("accounts:logout")}"')
        rezerwacja.refresh_from_db()
        self.assertEqual(rezerwacja.status, Rezerwacja.Status.POTWIERDZONA)

        from accounts.urls import urlpatterns as trasy_kont
        from reservations.urls import urlpatterns as trasy_rezerwacji

        nazwy = [wzorzec.name or "" for wzorzec in (*trasy_kont, *trasy_rezerwacji)]
        self.assertFalse(any("anul" in nazwa for nazwa in nazwy))


class PustyStanINawigacjaTests(TestCase):
    def test_uzytkownik_bez_rezerwacji_widzi_odnosnik_do_repertuaru(self):
        self.client.force_login(utworz_konto("widz"))
        odpowiedz = self.client.get(reverse("accounts:moje_rezerwacje"))
        self.assertEqual(odpowiedz.status_code, 200)
        self.assertContains(odpowiedz, "Nie masz jeszcze rezerwacji.")
        self.assertContains(
            odpowiedz,
            f'href="{reverse("repertoire:repertuar")}"',
        )

    def test_nawigacja_zalezy_od_logowania_a_potwierdzenie_prowadzi_na_liste(self):
        widz = utworz_konto("widz")
        obcy = utworz_konto("obcy")
        film, seans = utworz_seans(tytul="Film z potwierdzenia", sala=2, cena=2499)
        adres_listy = reverse("accounts:moje_rezerwacje")
        strony = (
            reverse("catalog:strona_glowna"),
            reverse("repertoire:repertuar"),
            reverse("catalog:film", args=[film.pk]),
        )
        for adres in strony:
            gosc = self.client.get(adres)
            self.assertNotContains(gosc, "Moje rezerwacje")
            self.assertNotContains(gosc, f'href="{adres_listy}"')

        self.client.force_login(widz)
        for adres in strony:
            zalogowany = self.client.get(adres)
            self.assertContains(
                zalogowany,
                f'<a href="{adres_listy}">Moje rezerwacje</a>',
                html=True,
            )

        zapis = self.client.post(
            reverse("reservations:rezerwuj", args=[seans.pk]),
            {"ilosc_miejsc": 3},
        )
        self.assertEqual(zapis.status_code, 302)
        potwierdzenie = self.client.get(zapis.url)
        self.assertEqual(potwierdzenie.status_code, 200)
        self.assertContains(
            potwierdzenie,
            f'<a href="{adres_listy}">Moje rezerwacje</a>',
            html=True,
        )
        lista = self.client.get(adres_listy)
        self.assertEqual(lista.status_code, 200)
        self.assertContains(lista, "Film z potwierdzenia")
        self.assertContains(lista, "Sala 2")
        self.assertContains(lista, "Kwota: 74,97 zł")
        self.assertNotContains(lista, obcy.username)


class WydajnoscITrasaTests(TestCase):
    def test_liczba_zapytan_nie_zalezy_od_liczby_rezerwacji(self):
        widz = utworz_konto("widz")
        self.client.force_login(widz)
        adres = reverse("accounts:moje_rezerwacje")
        utworz_rezerwacje(utworz_seans(tytul="Jedna", sala=1)[1], widz)
        self.client.get(adres)

        def liczba_zapytan():
            with CaptureQueriesContext(connection) as kontekst:
                odpowiedz = self.client.get(adres)
            self.assertEqual(odpowiedz.status_code, 200)
            return len(kontekst)

        przy_jednej = liczba_zapytan()
        for numer in range(2, 13):
            utworz_rezerwacje(
                utworz_seans(
                    tytul=f"Film {numer}",
                    sala=(numer % 3) + 1,
                    start=timezone.now() + timedelta(days=numer),
                )[1],
                widz,
            )
        przy_dwunastu = liczba_zapytan()
        self.assertEqual(przy_jednej, przy_dwunastu)
        self.assertGreater(przy_jednej, 0)
        self.assertEqual(
            self.client.get(adres).content.decode().count("Film "),
            11,
        )

    def test_trasa_i_head(self):
        self.assertEqual(reverse("accounts:moje_rezerwacje"), "/konto/rezerwacje/")
        self.client.force_login(utworz_konto("widz"))
        self.assertEqual(
            self.client.head(reverse("accounts:moje_rezerwacje")).status_code,
            200,
        )


class SkrajneWartosciTests(TestCase):
    def test_skrajna_cena_granica_seansu_i_pusta_lista_nie_daja_500(self):
        widz = utworz_konto("widz")
        self.client.force_login(widz)
        adres = reverse("accounts:moje_rezerwacje")
        pusta = self.client.get(adres + "?page=2&page=x&status=")
        self.assertEqual(pusta.status_code, 200)
        self.assertContains(pusta, "Nie masz jeszcze rezerwacji.")

        _, darmowy = utworz_seans(tytul="Bezpłatny", cena=0, sala=1)
        utworz_rezerwacje(darmowy, widz, ilosc_miejsc=2)
        _, drogi = utworz_seans(
            tytul="Najdroższy",
            cena=NAJWIEKSZA_CENA_GROSZE,
            sala=2,
            miejsca=5,
        )
        droga = utworz_rezerwacje(drogi, widz, ilosc_miejsc=3)
        self.assertEqual(droga.kwota_grosze, 3 * NAJWIEKSZA_CENA_GROSZE)
        _, granica = utworz_seans(
            tytul="Dokładnie teraz",
            start=timezone.now(),
            sala=3,
        )
        utworz_rezerwacje(granica, widz, ilosc_miejsc=1)

        odpowiedz = self.client.get(adres)
        self.assertEqual(odpowiedz.status_code, 200)
        self.assertContains(odpowiedz, "Kwota: Free")
        self.assertContains(
            odpowiedz,
            f"Kwota: {formatuj_kwote(3 * NAJWIEKSZA_CENA_GROSZE)}",
        )
        self.assertContains(odpowiedz, "Dokładnie teraz")
        self.assertContains(odpowiedz, "Status: Potwierdzona")
