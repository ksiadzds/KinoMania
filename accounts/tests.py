import re
from html import unescape
from urllib.parse import parse_qs, urlparse

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from django.urls import NoReverseMatch, reverse

from accounts.views import KOMUNIKAT_REJESTRACJI

HASLO = "Poprawne-haslo-19"
OGOLNY_BLAD_LOGOWANIA = (
    "Wprowadź poprawne wartości pól nazwa użytkownika oraz hasło. "
    "Uwaga: wielkość liter ma znaczenie."
)


def utworz_konto(username, *, staff=False, superuser=False):
    model = get_user_model()
    if superuser:
        konto = model.objects.create_superuser(
            username,
            "szef@example.com",
            HASLO,
        )
    else:
        konto = model.objects.create_user(username, password=HASLO)
        if staff:
            konto.is_staff = True
            konto.save(update_fields=["is_staff"])
    return konto


def ukryte_pole(html, nazwa):
    dopasowanie = re.search(
        rf'name="{re.escape(nazwa)}" value="([^"]*)"',
        html,
    )
    if dopasowanie is None:
        raise AssertionError(f"Brak pola {nazwa}.")
    return unescape(dopasowanie.group(1))


def blok_bledu_logowania(html):
    dopasowanie = re.search(
        r'<ul class="errorlist[^"]*">\s*<li>(.*?)</li>',
        html,
        re.S,
    )
    if dopasowanie is None:
        raise AssertionError("Brak ogólnego błędu logowania.")
    return unescape(re.sub(r"<[^>]+>", "", dopasowanie.group(1))).strip()


def nazwy_szablonow(odpowiedz):
    return [
        szablon.name
        for szablon in odpowiedz.templates
        if getattr(szablon, "name", None)
    ]


class RejestracjaTests(TestCase):
    def test_poprawna_rejestracja_tworzy_zwykle_konto_i_prowadzi_do_logowania(self):
        klient = Client()
        formularz = klient.get(reverse("accounts:register"))
        self.assertEqual(formularz.status_code, 200)
        self.assertContains(formularz, 'name="username"')
        self.assertContains(formularz, 'name="password1"')
        self.assertContains(formularz, 'name="password2"')
        self.assertNotContains(formularz, 'name="email"')
        przed = get_user_model().objects.count()

        odpowiedz = klient.post(
            reverse("accounts:register"),
            {
                "username": "nowa-osoba",
                "password1": HASLO,
                "password2": HASLO,
            },
            follow=True,
        )

        self.assertEqual(
            odpowiedz.redirect_chain,
            [(reverse("accounts:login"), 302)],
        )
        self.assertEqual(odpowiedz.status_code, 200)
        self.assertContains(odpowiedz, KOMUNIKAT_REJESTRACJI)
        self.assertContains(odpowiedz, "Zaloguj")
        self.assertNotContains(odpowiedz, "Zalogowano jako")
        self.assertNotIn("_auth_user_id", klient.session)
        self.assertEqual(get_user_model().objects.count(), przed + 1)
        konto = get_user_model().objects.get(username="nowa-osoba")
        self.assertFalse(konto.is_staff)
        self.assertFalse(konto.is_superuser)
        self.assertEqual(konto.email, "")
        self.assertTrue(konto.check_password(HASLO))

        odswiezenie = klient.get(reverse("accounts:login"))
        self.assertEqual(odswiezenie.status_code, 200)
        self.assertNotContains(odswiezenie, KOMUNIKAT_REJESTRACJI)
        self.assertEqual(get_user_model().objects.count(), przed + 1)

        logowanie = klient.post(
            reverse("accounts:login"),
            {"username": "nowa-osoba", "password": HASLO},
            follow=True,
        )
        self.assertEqual(logowanie.status_code, 200)
        self.assertRedirects(logowanie, reverse("catalog:strona_glowna"))
        self.assertContains(logowanie, "Wyloguj")
        self.assertEqual(logowanie.wsgi_request.user.pk, konto.pk)

    def test_zajeta_nazwa_uzytkownika_zostawia_liczbe_kont(self):
        utworz_konto("zajeta")
        przed = get_user_model().objects.count()

        odpowiedz = self.client.post(
            reverse("accounts:register"),
            {
                "username": "zajeta",
                "password1": HASLO,
                "password2": HASLO,
            },
        )

        self.assertEqual(odpowiedz.status_code, 200)
        self.assertContains(odpowiedz, "Użytkownik o tej nazwie już istnieje.")
        self.assertEqual(get_user_model().objects.count(), przed)

    def test_rozne_hasla_pokazuja_blad_i_nie_tworza_konta(self):
        przed = get_user_model().objects.count()

        odpowiedz = self.client.post(
            reverse("accounts:register"),
            {
                "username": "rozne-hasla",
                "password1": HASLO,
                "password2": f"{HASLO}-inne",
            },
        )

        self.assertEqual(odpowiedz.status_code, 200)
        self.assertContains(odpowiedz, "Hasła w obu polach nie są zgodne.")
        self.assertEqual(get_user_model().objects.count(), przed)
        self.assertFalse(
            get_user_model().objects.filter(username="rozne-hasla").exists()
        )

    def test_haslo_odrzucone_przez_walidator_nie_tworzy_konta(self):
        przed = get_user_model().objects.count()

        odpowiedz = self.client.post(
            reverse("accounts:register"),
            {
                "username": "widz",
                "password1": "password",
                "password2": "password",
            },
        )

        self.assertEqual(odpowiedz.status_code, 200)
        self.assertContains(odpowiedz, "To hasło jest zbyt powszechne.")
        self.assertEqual(get_user_model().objects.count(), przed)


class LogowanieTests(TestCase):
    def test_to_samo_logowanie_obsluguje_widza_personel_i_superusera(self):
        zwykle = utworz_konto("widz")
        personel = utworz_konto("kasjer", staff=True)
        szef = utworz_konto("szef", superuser=True)
        klienci = []

        for konto, panel in ((zwykle, False), (personel, True), (szef, True)):
            with self.subTest(konto=konto.username):
                klient = Client()
                formularz = klient.get(reverse("accounts:login"))
                self.assertEqual(formularz.status_code, 200)
                logowanie = klient.post(
                    reverse("accounts:login"),
                    {"username": konto.username, "password": HASLO},
                )
                self.assertEqual(logowanie.status_code, 302)
                self.assertEqual(logowanie.url, reverse("catalog:strona_glowna"))
                stan = klient.get(reverse("accounts:login"))
                self.assertEqual(stan.status_code, 200)
                self.assertEqual(stan.wsgi_request.user.pk, konto.pk)
                self.assertContains(stan, konto.get_username())
                self.assertEqual(stan.wsgi_request.user.is_staff, konto.is_staff)
                self.assertEqual(
                    stan.wsgi_request.user.is_superuser,
                    konto.is_superuser,
                )
                panel_odpowiedz = klient.get("/admin/")
                if panel:
                    self.assertEqual(panel_odpowiedz.status_code, 200)
                    self.assertContains(panel_odpowiedz, "Ostatnie działania")
                else:
                    self.assertEqual(panel_odpowiedz.status_code, 302)
                    self.assertIn("/admin/login/", panel_odpowiedz.url)
                    self.assertNotContains(
                        panel_odpowiedz,
                        "Ostatnie działania",
                        status_code=302,
                    )
                klienci.append(klient)

        self.assertEqual(len({klient.session.session_key for klient in klienci}), 3)
        self.assertEqual(
            [int(klient.session["_auth_user_id"]) for klient in klienci],
            [zwykle.pk, personel.pk, szef.pk],
        )
        self.assertContains(klienci[2].get("/admin/"), "Katalog")

    def test_nieistniejacy_login_i_zle_haslo_daja_ten_sam_ogolny_blad(self):
        utworz_konto("anna")
        przypadki = (
            {"username": "nie-ma-takiego", "password": HASLO},
            {"username": "anna", "password": "zle-haslo"},
        )
        tresci = []

        for dane in przypadki:
            with self.subTest(username=dane["username"]):
                klient = Client()
                odpowiedz = klient.post(reverse("accounts:login"), dane)
                self.assertEqual(odpowiedz.status_code, 200)
                self.assertContains(odpowiedz, OGOLNY_BLAD_LOGOWANIA)
                self.assertNotContains(odpowiedz, "nie istnieje")
                self.assertFalse(odpowiedz.wsgi_request.user.is_authenticated)
                tresci.append(blok_bledu_logowania(odpowiedz.content.decode()))

        self.assertEqual(tresci[0], tresci[1])
        self.assertEqual(tresci[0], OGOLNY_BLAD_LOGOWANIA)


@override_settings(ROOT_URLCONF="accounts.test_urls")
class PowrotPrzezNextTests(TestCase):
    def test_udane_logowanie_wraca_pod_adres_z_parametrami_po_blednej_probie(self):
        utworz_konto("anna")
        klient = Client()
        cel = "/chroniony/?sala=2&film=Incepcja"

        wejscie = klient.get(cel)
        self.assertEqual(wejscie.status_code, 302)
        lokalizacja = urlparse(wejscie.url)
        self.assertEqual(lokalizacja.path, reverse("accounts:login"))
        self.assertEqual(parse_qs(lokalizacja.query)["next"], [cel])

        formularz = klient.get(wejscie.url)
        self.assertEqual(ukryte_pole(formularz.content.decode(), "next"), cel)

        bledny = klient.post(
            reverse("accounts:login"),
            {
                "username": "anna",
                "password": "zle-haslo",
                "next": ukryte_pole(formularz.content.decode(), "next"),
            },
        )
        self.assertEqual(bledny.status_code, 200)
        self.assertFalse(bledny.wsgi_request.user.is_authenticated)
        self.assertEqual(ukryte_pole(bledny.content.decode(), "next"), cel)

        poprawny = klient.post(
            reverse("accounts:login"),
            {
                "username": "anna",
                "password": HASLO,
                "next": ukryte_pole(bledny.content.decode(), "next"),
            },
        )
        self.assertEqual(poprawny.status_code, 302)
        self.assertEqual(poprawny.url, cel)
        docelowy = klient.get(poprawny.url)
        self.assertEqual(
            docelowy.content.decode(),
            "cel:anna:sala=2&film=Incepcja",
        )
        self.assertTrue(docelowy.wsgi_request.user.is_authenticated)
        self.assertEqual(docelowy.wsgi_request.user.get_username(), "anna")

    def test_brak_next_prowadzi_na_strone_glowna_ze_stanem_sesji(self):
        utworz_konto("anna")
        klient = Client()

        odpowiedz = klient.post(
            reverse("accounts:login"),
            {"username": "anna", "password": HASLO},
            follow=True,
        )

        self.assertEqual(odpowiedz.redirect_chain, [(reverse("catalog:strona_glowna"), 302)])
        self.assertEqual(odpowiedz.status_code, 200)
        self.assertContains(odpowiedz, "Wyloguj")
        self.assertEqual(odpowiedz.wsgi_request.user.get_username(), "anna")
        self.assertNotContains(odpowiedz, 'name="password"')

    def test_zewnetrzny_cel_i_obcy_host_nie_opuszczaja_serwisu(self):
        utworz_konto("anna")
        for adres in ("https://evil.example/phish", "//evil.example/phish"):
            with self.subTest(adres=adres):
                klient = Client()
                odpowiedz = klient.post(
                    reverse("accounts:login"),
                    {
                        "username": "anna",
                        "password": HASLO,
                        "next": adres,
                    },
                    follow=True,
                )
                self.assertEqual(
                    odpowiedz.redirect_chain,
                    [(reverse("catalog:strona_glowna"), 302)],
                )
                self.assertEqual(odpowiedz.status_code, 200)
                self.assertContains(odpowiedz, "Wyloguj")
                self.assertEqual(odpowiedz.wsgi_request.user.get_username(), "anna")
                self.assertNotContains(odpowiedz, "evil.example")


@override_settings(ROOT_URLCONF="accounts.test_urls")
class CsrfIWylogowanieTests(TestCase):
    def test_post_bez_waznego_tokena_nie_zmienia_stanu(self):
        klient = Client(enforce_csrf_checks=True)
        przed = get_user_model().objects.count()

        bez_rejestracji = klient.post(
            reverse("accounts:register"),
            {
                "username": "bez-tokena",
                "password1": HASLO,
                "password2": HASLO,
            },
        )
        self.assertEqual(bez_rejestracji.status_code, 403)
        self.assertEqual(get_user_model().objects.count(), przed)

        formularz = klient.get(reverse("accounts:register"))
        token_rejestracji = ukryte_pole(
            formularz.content.decode(),
            "csrfmiddlewaretoken",
        )
        utworzenie = klient.post(
            reverse("accounts:register"),
            {
                "username": "z-tokenem",
                "password1": HASLO,
                "password2": HASLO,
                "csrfmiddlewaretoken": token_rejestracji,
            },
        )
        self.assertRedirects(utworzenie, reverse("accounts:login"))
        self.assertTrue(
            get_user_model().objects.filter(username="z-tokenem").exists()
        )

        bez_logowania = klient.post(
            reverse("accounts:login"),
            {"username": "z-tokenem", "password": HASLO},
        )
        self.assertEqual(bez_logowania.status_code, 403)
        self.assertFalse(bez_logowania.wsgi_request.user.is_authenticated)

        formularz_logowania = klient.get(reverse("accounts:login"))
        token_logowania = ukryte_pole(
            formularz_logowania.content.decode(),
            "csrfmiddlewaretoken",
        )
        logowanie = klient.post(
            reverse("accounts:login"),
            {
                "username": "z-tokenem",
                "password": HASLO,
                "csrfmiddlewaretoken": token_logowania,
            },
        )
        self.assertEqual(logowanie.status_code, 302)
        self.assertEqual(logowanie.wsgi_request.user.get_username(), "z-tokenem")

        odmowa_starym_tokenem = klient.post(
            reverse("accounts:logout"),
            {"csrfmiddlewaretoken": token_logowania},
        )
        self.assertEqual(odmowa_starym_tokenem.status_code, 403)
        self.assertEqual(
            klient.get(reverse("accounts:login")).wsgi_request.user.get_username(),
            "z-tokenem",
        )

        bez_wylogowania = klient.post(reverse("accounts:logout"), {})
        self.assertEqual(bez_wylogowania.status_code, 403)
        self.assertTrue(
            klient.get(reverse("accounts:login")).wsgi_request.user.is_authenticated
        )

        get_wylogowania = klient.get(reverse("accounts:logout"))
        self.assertEqual(get_wylogowania.status_code, 405)
        self.assertEqual(
            klient.get(reverse("accounts:login")).wsgi_request.user.get_username(),
            "z-tokenem",
        )

        stan = klient.get(reverse("accounts:login"))
        token_wylogowania = ukryte_pole(
            stan.content.decode(),
            "csrfmiddlewaretoken",
        )
        wylogowanie = klient.post(
            reverse("accounts:logout"),
            {"csrfmiddlewaretoken": token_wylogowania},
        )
        self.assertEqual(wylogowanie.status_code, 200)
        self.assertContains(wylogowanie, "Wylogowano")
        self.assertFalse(wylogowanie.wsgi_request.user.is_authenticated)

        chroniony = klient.get("/chroniony/?sala=1")
        self.assertEqual(chroniony.status_code, 302)
        self.assertEqual(urlparse(chroniony.url).path, reverse("accounts:login"))
        self.assertIn("next=", chroniony.url)


class SzablonyINawigacjaTests(TestCase):
    def test_ustawienia_i_trasy_kont_zostawiaja_admina(self):
        self.assertEqual(settings.LOGIN_URL, "accounts:login")
        self.assertEqual(settings.LOGIN_REDIRECT_URL, "catalog:strona_glowna")
        self.assertEqual(reverse("accounts:register"), "/konto/rejestracja/")
        self.assertEqual(reverse("accounts:login"), "/konto/logowanie/")
        self.assertEqual(reverse("accounts:logout"), "/konto/wylogowanie/")
        self.assertEqual(reverse("admin:index"), "/admin/")
        with self.assertRaises(NoReverseMatch):
            reverse("password_reset")
        with self.assertRaises(NoReverseMatch):
            reverse("password_change")

    def test_widoki_rozszerzaja_baze_i_nawigacja_zalezy_od_sesji(self):
        gosc_rejestracja = self.client.get(reverse("accounts:register"))
        gosc_logowanie = self.client.get(reverse("accounts:login"))

        for odpowiedz, szablon in (
            (gosc_rejestracja, "accounts/register.html"),
            (gosc_logowanie, "accounts/login.html"),
        ):
            with self.subTest(szablon=szablon):
                self.assertEqual(odpowiedz.status_code, 200)
                nazwy = nazwy_szablonow(odpowiedz)
                self.assertIn("base.html", nazwy)
                self.assertIn(szablon, nazwy)
                self.assertContains(odpowiedz, 'lang="pl"')
                self.assertContains(odpowiedz, "viewport")
                self.assertContains(odpowiedz, ":focus-visible")
                self.assertContains(
                    odpowiedz,
                    f'href="{reverse("accounts:register")}"',
                )
                self.assertContains(
                    odpowiedz,
                    f'href="{reverse("accounts:login")}"',
                )
                self.assertNotContains(
                    odpowiedz,
                    f'action="{reverse("accounts:logout")}"',
                )
                self.assertContains(odpowiedz, "csrfmiddlewaretoken")
                self.assertContains(odpowiedz, 'method="post"')

        self.assertContains(gosc_rejestracja, "Nazwa użytkownika")
        self.assertContains(gosc_rejestracja, "Potwierdzenie hasła")
        self.assertNotContains(gosc_rejestracja, 'name="email"')

        utworz_konto("anna")
        self.client.post(
            reverse("accounts:login"),
            {"username": "anna", "password": HASLO},
        )
        zalogowany = self.client.get(reverse("accounts:login"))
        self.assertIn("accounts/login.html", nazwy_szablonow(zalogowany))
        self.assertIn("base.html", nazwy_szablonow(zalogowany))
        self.assertContains(zalogowany, "Zalogowano jako")
        self.assertContains(zalogowany, "anna")
        self.assertContains(
            zalogowany,
            f'action="{reverse("accounts:logout")}"',
        )
        self.assertContains(zalogowany, 'method="post"')
        self.assertContains(zalogowany, "csrfmiddlewaretoken")
        self.assertContains(zalogowany, "Wyloguj")
        self.assertNotContains(zalogowany, 'name="password"')
        self.assertNotContains(
            zalogowany,
            f'href="{reverse("accounts:register")}"',
        )

        wylogowanie = self.client.post(reverse("accounts:logout"))
        self.assertEqual(wylogowanie.status_code, 200)
        self.assertIn("accounts/logged_out.html", nazwy_szablonow(wylogowanie))
        self.assertIn("base.html", nazwy_szablonow(wylogowanie))
        self.assertContains(wylogowanie, "Wylogowano")
        self.assertContains(wylogowanie, "Sesja została zakończona.")
        self.assertContains(
            wylogowanie,
            f'href="{reverse("accounts:login")}"',
        )
        self.assertContains(
            wylogowanie,
            f'href="{reverse("accounts:register")}"',
        )
        self.assertNotContains(
            wylogowanie,
            f'action="{reverse("accounts:logout")}"',
        )
        self.assertFalse(wylogowanie.wsgi_request.user.is_authenticated)
