import re
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from queue import Queue
from threading import Event
from unittest.mock import patch

from django.contrib.admin.models import LogEntry
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser, Permission
from django.core.exceptions import ValidationError
from django.db import IntegrityError, OperationalError, close_old_connections, connection, transaction
from django.test import TestCase, TransactionTestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import localize
from django.utils.timezone import template_localtime
from psycopg.errors import LockNotAvailable

from catalog.models import Film
from repertoire.admin import SeansAdminForm
from repertoire.models import Seans
from repertoire.zajetosc import policz_zajete_miejsca, zajete_miejsca_po_blokadzie
from reservations.models import Rezerwacja
from reservations.uslugi import zarezerwuj


def zapisz_film(tytul="Przykładowy tytuł"):
    film = Film(
        tytul=tytul,
        opis="Opis przykładowego filmu.",
        data_premiery=date(2026, 1, 15),
        czas_trwania_minut=110,
        plakat=f"plakaty/{tytul}.jpg",
    )
    film.full_clean()
    film.save()
    return film


def zapisz_seans(
    film, czas_rozpoczecia, ilosc_miejsc=80, cena_grosze=2499, numer_sali=1
):
    seans = Seans(
        film=film,
        czas_rozpoczecia=czas_rozpoczecia,
        ilosc_miejsc=ilosc_miejsc,
        cena_grosze=cena_grosze,
        numer_sali=numer_sali,
    )
    seans.full_clean()
    seans.save()
    return seans


def zapisz_uzytkownika(username):
    return get_user_model().objects.create_user(
        username=username,
        password="haslo-testowe",
    )


def zapisz_rezerwacje(seans, uzytkownik, ilosc_miejsc=1, status=None):
    dane = {
        "seans": seans,
        "uzytkownik": uzytkownik,
        "ilosc_miejsc": ilosc_miejsc,
    }
    if status is not None:
        dane["status"] = status
    rezerwacja = Rezerwacja(**dane)
    rezerwacja.full_clean()
    rezerwacja.save()
    return rezerwacja


def przyszly_seans(dni):
    return timezone.now() + timedelta(days=dni)


def poczatek_dnia(rok, miesiac, dzien):
    return datetime(rok, miesiac, dzien, tzinfo=timezone.get_current_timezone())


def swiadomy(rok, miesiac, dzien, godzina, minuta):
    return datetime(
        rok,
        miesiac,
        dzien,
        godzina,
        minuta,
        tzinfo=timezone.get_current_timezone(),
    )


class ModelRezerwacjiTests(TestCase):
    def test_zapis_i_odczyt_wskazuje_seans_i_uzytkownika(self):
        film = zapisz_film()
        seans = zapisz_seans(film, przyszly_seans(2))
        anna = zapisz_uzytkownika("anna")
        pierwsza = zapisz_rezerwacje(seans, anna, ilosc_miejsc=2)
        druga = zapisz_rezerwacje(seans, anna, ilosc_miejsc=1)

        odczytana = Rezerwacja.objects.get(pk=pierwsza.pk)
        self.assertEqual(odczytana.seans, seans)
        self.assertEqual(odczytana.uzytkownik, anna)
        self.assertEqual(Rezerwacja.objects.get(pk=druga.pk).seans, seans)
        self.assertEqual(Rezerwacja.objects.get(pk=druga.pk).uzytkownik, anna)
        self.assertNotEqual(pierwsza.pk, druga.pk)
        self.assertEqual(seans.rezerwacje.count(), 2)
        self.assertEqual(anna.rezerwacje.count(), 2)

    def test_seans_jest_wymagany_przy_full_clean(self):
        rezerwacja = Rezerwacja(
            uzytkownik=zapisz_uzytkownika("anna"),
            ilosc_miejsc=1,
        )
        with self.assertRaises(ValidationError) as ctx:
            rezerwacja.full_clean()
        self.assertIn("seans", ctx.exception.message_dict)

    def test_uzytkownik_jest_wymagany_przy_full_clean(self):
        rezerwacja = Rezerwacja(
            seans=zapisz_seans(zapisz_film(), przyszly_seans(2)),
            ilosc_miejsc=1,
        )
        with self.assertRaises(ValidationError) as ctx:
            rezerwacja.full_clean()
        self.assertIn("uzytkownik", ctx.exception.message_dict)

    def test_zapis_bez_seansu_narusza_ograniczenie_bazy(self):
        rezerwacja = Rezerwacja(
            uzytkownik=zapisz_uzytkownika("anna"),
            ilosc_miejsc=1,
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                rezerwacja.save()
        self.assertEqual(Rezerwacja.objects.count(), 0)

    def test_zapis_bez_uzytkownika_narusza_ograniczenie_bazy(self):
        rezerwacja = Rezerwacja(
            seans=zapisz_seans(zapisz_film(), przyszly_seans(2)),
            ilosc_miejsc=1,
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                rezerwacja.save()
        self.assertEqual(Rezerwacja.objects.count(), 0)

    def test_ilosc_miejsc_rowna_1_przechodzi(self):
        rezerwacja = zapisz_rezerwacje(
            zapisz_seans(zapisz_film(), przyszly_seans(2)),
            zapisz_uzytkownika("anna"),
            ilosc_miejsc=1,
        )
        self.assertEqual(Rezerwacja.objects.get(pk=rezerwacja.pk).ilosc_miejsc, 1)

    def test_ilosc_miejsc_rowna_0_nie_przechodzi_full_clean(self):
        rezerwacja = Rezerwacja(
            seans=zapisz_seans(zapisz_film(), przyszly_seans(2)),
            uzytkownik=zapisz_uzytkownika("anna"),
            ilosc_miejsc=0,
        )
        with self.assertRaises(ValidationError) as ctx:
            rezerwacja.full_clean()
        self.assertIn("ilosc_miejsc", ctx.exception.message_dict)

    def test_ilosc_miejsc_ujemna_nie_przechodzi_full_clean(self):
        rezerwacja = Rezerwacja(
            seans=zapisz_seans(zapisz_film(), przyszly_seans(2)),
            uzytkownik=zapisz_uzytkownika("anna"),
            ilosc_miejsc=-1,
        )
        with self.assertRaises(ValidationError) as ctx:
            rezerwacja.full_clean()
        self.assertIn("ilosc_miejsc", ctx.exception.message_dict)

    def test_zapis_ilosc_miejsc_0_narusza_ograniczenie_bazy(self):
        rezerwacja = Rezerwacja(
            seans=zapisz_seans(zapisz_film(), przyszly_seans(2)),
            uzytkownik=zapisz_uzytkownika("anna"),
            ilosc_miejsc=0,
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                rezerwacja.save()
        self.assertEqual(Rezerwacja.objects.count(), 0)

    def test_zapis_ilosc_miejsc_ujemnej_narusza_ograniczenie_bazy(self):
        rezerwacja = Rezerwacja(
            seans=zapisz_seans(zapisz_film(), przyszly_seans(2)),
            uzytkownik=zapisz_uzytkownika("anna"),
            ilosc_miejsc=-1,
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                rezerwacja.save()
        self.assertEqual(Rezerwacja.objects.count(), 0)

    def test_zapis_bez_statusu_daje_potwierdzona_a_anulowanie_zachowuje_rekord(self):
        rezerwacja = zapisz_rezerwacje(
            zapisz_seans(zapisz_film(), przyszly_seans(2)),
            zapisz_uzytkownika("anna"),
            ilosc_miejsc=2,
        )

        odczytana = Rezerwacja.objects.get(pk=rezerwacja.pk)
        self.assertEqual(odczytana.status, Rezerwacja.Status.POTWIERDZONA)

        odczytana.status = Rezerwacja.Status.ANULOWANA
        odczytana.full_clean()
        odczytana.save()

        po_zmianie = Rezerwacja.objects.get(pk=rezerwacja.pk)
        self.assertEqual(po_zmianie.status, Rezerwacja.Status.ANULOWANA)
        self.assertEqual(po_zmianie.pk, rezerwacja.pk)
        self.assertEqual(Rezerwacja.objects.count(), 1)

    def test_nieznany_status_nie_przechodzi_full_clean(self):
        rezerwacja = Rezerwacja(
            seans=zapisz_seans(zapisz_film(), przyszly_seans(2)),
            uzytkownik=zapisz_uzytkownika("anna"),
            ilosc_miejsc=1,
            status="nieznany",
        )
        with self.assertRaises(ValidationError) as ctx:
            rezerwacja.full_clean()
        self.assertIn("status", ctx.exception.message_dict)

    def test_zapis_nieznanego_statusu_narusza_ograniczenie_bazy(self):
        rezerwacja = Rezerwacja(
            seans=zapisz_seans(zapisz_film(), przyszly_seans(2)),
            uzytkownik=zapisz_uzytkownika("anna"),
            ilosc_miejsc=1,
            status="nieznany",
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                rezerwacja.save()
        self.assertEqual(Rezerwacja.objects.count(), 0)

    def test_kwota_grosze_bierze_aktualna_cene_seansu(self):
        seans = zapisz_seans(
            zapisz_film(),
            przyszly_seans(2),
            cena_grosze=2499,
        )
        rezerwacja = zapisz_rezerwacje(
            seans,
            zapisz_uzytkownika("anna"),
            ilosc_miejsc=2,
        )

        odczytana = Rezerwacja.objects.get(pk=rezerwacja.pk)
        self.assertEqual(odczytana.kwota_grosze, 4998)

        seans.cena_grosze = 2000
        seans.save()
        po_zmianie = Rezerwacja.objects.get(pk=rezerwacja.pk)
        self.assertEqual(po_zmianie.kwota_grosze, 4000)
        self.assertFalse(
            any(
                pole.name in {"kwota_grosze", "cena_grosze"}
                for pole in Rezerwacja._meta.fields
            )
        )
        with connection.cursor() as cursor:
            opisy = connection.introspection.get_table_description(
                cursor, "reservations_rezerwacja"
            )
        kolumny = {opis.name for opis in opisy}
        self.assertEqual(
            kolumny,
            {
                "id",
                "ilosc_miejsc",
                "seans_id",
                "status",
                "uzytkownik_id",
                "czas_utworzenia",
            },
        )

    def test_czas_utworzenia_ustawia_sie_raz_i_nie_wchodzi_do_formularza(self):
        from reservations.forms import FormularzRezerwacji

        przed = timezone.now()
        rezerwacja = zapisz_rezerwacje(
            zapisz_seans(zapisz_film(), przyszly_seans(2)),
            zapisz_uzytkownika("anna"),
        )
        po = timezone.now()
        self.assertGreaterEqual(rezerwacja.czas_utworzenia, przed)
        self.assertLessEqual(rezerwacja.czas_utworzenia, po)
        pole = Rezerwacja._meta.get_field("czas_utworzenia")
        self.assertTrue(pole.auto_now_add)
        self.assertFalse(pole.editable)
        self.assertNotIn("czas_utworzenia", FormularzRezerwacji().fields)

        zapamietany = rezerwacja.czas_utworzenia
        rezerwacja.ilosc_miejsc = 2
        rezerwacja.save()
        odczytana = Rezerwacja.objects.get(pk=rezerwacja.pk)
        self.assertEqual(odczytana.czas_utworzenia, zapamietany)
        self.assertEqual(odczytana.ilosc_miejsc, 2)

    def test_usuniecie_przyszlego_seansu_usuwa_rezerwacje_obu_statusow(self):
        film = zapisz_film()
        usuwany = zapisz_seans(film, przyszly_seans(2), cena_grosze=2499)
        zostaje = zapisz_seans(film, przyszly_seans(5), cena_grosze=1800)
        self.assertGreater(usuwany.czas_rozpoczecia, timezone.now())
        anna = zapisz_uzytkownika("anna")
        bartek = zapisz_uzytkownika("bartek")
        potwierdzona = zapisz_rezerwacje(usuwany, anna, ilosc_miejsc=2)
        anulowana = zapisz_rezerwacje(
            usuwany,
            anna,
            ilosc_miejsc=1,
            status=Rezerwacja.Status.ANULOWANA,
        )
        obca = zapisz_rezerwacje(zostaje, bartek, ilosc_miejsc=3)
        seans_id = usuwany.pk

        usuwany.delete()

        self.assertFalse(Seans.objects.filter(pk=seans_id).exists())
        self.assertFalse(Rezerwacja.objects.filter(pk=potwierdzona.pk).exists())
        self.assertFalse(Rezerwacja.objects.filter(pk=anulowana.pk).exists())
        self.assertTrue(get_user_model().objects.filter(pk=anna.pk).exists())
        self.assertTrue(get_user_model().objects.filter(pk=bartek.pk).exists())
        self.assertTrue(Film.objects.filter(pk=film.pk).exists())
        self.assertTrue(Seans.objects.filter(pk=zostaje.pk).exists())
        self.assertEqual(Rezerwacja.objects.get(pk=obca.pk).seans, zostaje)

    def test_usuniecie_konta_usuwa_rezerwacje_obu_statusow(self):
        film = zapisz_film()
        seans = zapisz_seans(film, przyszly_seans(4), cena_grosze=2499)
        self.assertGreater(seans.czas_rozpoczecia, timezone.now())
        anna = zapisz_uzytkownika("anna")
        bartek = zapisz_uzytkownika("bartek")
        potwierdzona = zapisz_rezerwacje(seans, anna, ilosc_miejsc=2)
        anulowana = zapisz_rezerwacje(
            seans,
            anna,
            ilosc_miejsc=1,
            status=Rezerwacja.Status.ANULOWANA,
        )
        obca = zapisz_rezerwacje(seans, bartek, ilosc_miejsc=1)
        uzytkownik_id = anna.pk

        anna.delete()

        self.assertFalse(
            get_user_model().objects.filter(pk=uzytkownik_id).exists()
        )
        self.assertFalse(Rezerwacja.objects.filter(pk=potwierdzona.pk).exists())
        self.assertFalse(Rezerwacja.objects.filter(pk=anulowana.pk).exists())
        zostawiony = Seans.objects.get(pk=seans.pk)
        self.assertEqual(zostawiony.film, film)
        zostawiona = Rezerwacja.objects.get(pk=obca.pk)
        self.assertEqual(zostawiona.uzytkownik, bartek)
        self.assertEqual(zostawiona.seans, seans)
        self.assertEqual(zostawiona.status, Rezerwacja.Status.POTWIERDZONA)


def konto_personelu(nazwa, kody=None, *, aplikacje=None):
    uzytkownik = get_user_model().objects.create_user(
        username=nazwa,
        password="haslo-testowe-k06",
    )
    uzytkownik.is_staff = True
    uzytkownik.save(update_fields=["is_staff"])
    uprawnienia = Permission.objects.none()
    if kody:
        uprawnienia = uprawnienia | Permission.objects.filter(codename__in=list(kody))
    if aplikacje:
        uprawnienia = uprawnienia | Permission.objects.filter(
            content_type__app_label__in=list(aplikacje)
        )
    uzytkownik.user_permissions.set(uprawnienia)
    return uzytkownik


def dane_formularza_seansu(seans, **nadpisania):
    lokalny = timezone.localtime(seans.czas_rozpoczecia)
    dane = {
        "film": str(seans.film_id),
        "czas_rozpoczecia_0": lokalny.strftime("%d.%m.%Y"),
        "czas_rozpoczecia_1": lokalny.strftime("%H:%M:%S"),
        "ilosc_miejsc": str(seans.ilosc_miejsc),
        "cena_zl": f"{seans.cena_grosze // 100},{seans.cena_grosze % 100:02d}",
        "numer_sali": str(seans.numer_sali),
        "_save": "Zapisz",
    }
    for klucz, wartosc in nadpisania.items():
        dane[klucz] = str(wartosc)
    return dane


def html_wynikow(odpowiedz):
    html = odpowiedz.content.decode()
    poczatek = html.find('id="result_list"')
    if poczatek < 0:
        return ""
    koniec = html.find("changelist-footer", poczatek)
    if koniec < 0:
        return html[poczatek:]
    return html[poczatek:koniec]


def tekst_komorki(wiersz, pole):
    dopasowanie = re.search(
        rf'class="field-{re.escape(pole)}(?: [^"]*)?">(.*?)</t[dh]>',
        wiersz,
        flags=re.S,
    )
    if dopasowanie is None:
        return ""
    return re.sub(r"<[^>]+>", "", dopasowanie.group(1)).strip()


def wiersz_zawierajacy(odpowiedz, tekst):
    for kawalek in html_wynikow(odpowiedz).split("<tr"):
        if tekst in re.sub(r"<[^>]+>", "", kawalek):
            return kawalek
    return ""


def stan_rezerwacji(rezerwacja):
    rezerwacja.refresh_from_db()
    return (
        rezerwacja.pk,
        rezerwacja.seans_id,
        rezerwacja.uzytkownik_id,
        rezerwacja.ilosc_miejsc,
        rezerwacja.status,
    )


class AdminRezerwacjiTests(TestCase):
    def setUp(self):
        self.personel = konto_personelu(
            "bileter",
            [
                "view_rezerwacja",
                "change_rezerwacja",
                "view_seans",
                "change_seans",
            ],
        )
        self.client.force_login(self.personel)

    def test_lista_pokazuje_powiazania_status_i_aktualna_kwote(self):
        film = zapisz_film("Latarnia")
        seans = zapisz_seans(film, przyszly_seans(2), cena_grosze=2499)
        anna = zapisz_uzytkownika("anna")
        rezerwacja = zapisz_rezerwacje(seans, anna, ilosc_miejsc=2)

        odpowiedz = self.client.get(reverse("admin:reservations_rezerwacja_changelist"))

        self.assertEqual(odpowiedz.status_code, 200)
        wiersz = wiersz_zawierajacy(odpowiedz, "anna")
        self.assertIn("Latarnia", tekst_komorki(wiersz, "opis_seansu"))
        self.assertIn(
            localize(template_localtime(seans.czas_rozpoczecia)),
            tekst_komorki(wiersz, "opis_seansu"),
        )
        self.assertEqual(tekst_komorki(wiersz, "uzytkownik"), "anna")
        self.assertEqual(tekst_komorki(wiersz, "ilosc_miejsc"), "2")
        self.assertEqual(tekst_komorki(wiersz, "status_rezerwacji"), "Potwierdzona")
        self.assertEqual(tekst_komorki(wiersz, "kwota"), "49,98 zł")

        seans.cena_grosze = 1000
        seans.save(update_fields=["cena_grosze"])
        po_zmianie = self.client.get(reverse("admin:reservations_rezerwacja_changelist"))
        self.assertEqual(
            tekst_komorki(wiersz_zawierajacy(po_zmianie, "anna"), "kwota"),
            "20,00 zł",
        )
        rezerwacja.refresh_from_db()
        self.assertEqual(rezerwacja.ilosc_miejsc, 2)
        self.assertEqual(rezerwacja.kwota_grosze, 2000)

    def test_filtr_statusu_zostawia_tylko_pasujacy_rekord(self):
        film = zapisz_film()
        seans = zapisz_seans(film, przyszly_seans(2))
        anna = zapisz_uzytkownika("anna")
        bartek = zapisz_uzytkownika("bartek")
        zapisz_rezerwacje(seans, anna, ilosc_miejsc=1)
        zapisz_rezerwacje(
            seans,
            bartek,
            ilosc_miejsc=1,
            status=Rezerwacja.Status.ANULOWANA,
        )

        potwierdzone = self.client.get(
            reverse("admin:reservations_rezerwacja_changelist"),
            {"status__exact": Rezerwacja.Status.POTWIERDZONA},
        )
        anulowane = self.client.get(
            reverse("admin:reservations_rezerwacja_changelist"),
            {"status__exact": Rezerwacja.Status.ANULOWANA},
        )

        self.assertIn("anna", html_wynikow(potwierdzone))
        self.assertNotIn("bartek", html_wynikow(potwierdzone))
        self.assertIn("bartek", html_wynikow(anulowane))
        self.assertNotIn("anna", html_wynikow(anulowane))

    def test_filtr_daty_seansu_zostawia_tylko_pasujacy_rekord(self):
        self.assertEqual(timezone.get_current_timezone_name(), "Europe/Warsaw")
        poczatek = poczatek_dnia(2026, 11, 20)
        koniec = poczatek_dnia(2026, 11, 21)
        self.assertEqual(poczatek.utcoffset(), timedelta(hours=1))
        self.assertEqual(koniec.utcoffset(), timedelta(hours=1))
        film = zapisz_film("Latarnia")
        pary = (
            ("widz-przed", swiadomy(2026, 11, 19, 23, 30)),
            ("widz-poczatek", poczatek),
            ("widz-wczesny", swiadomy(2026, 11, 20, 0, 30)),
            ("widz-nastepny", koniec),
        )
        for login, czas in pary:
            seans = zapisz_seans(film, czas)
            zapisz_rezerwacje(seans, zapisz_uzytkownika(login), ilosc_miejsc=1)

        odpowiedz = self.client.get(
            reverse("admin:reservations_rezerwacja_changelist"),
            {
                "seans__czas_rozpoczecia__gte": poczatek.isoformat(),
                "seans__czas_rozpoczecia__lt": koniec.isoformat(),
            },
        )

        wyniki = html_wynikow(odpowiedz)
        self.assertIn("widz-poczatek", wyniki)
        self.assertIn("widz-wczesny", wyniki)
        self.assertNotIn("widz-przed", wyniki)
        self.assertNotIn("widz-nastepny", wyniki)

    def test_wyszukiwanie_loginu_i_tytulu_zostawia_tylko_pasujacy_rekord(self):
        latarnia = zapisz_film("Latarnia")
        most = zapisz_film("Most")
        pierwszy = zapisz_seans(latarnia, przyszly_seans(2))
        drugi = zapisz_seans(most, przyszly_seans(3))
        zapisz_rezerwacje(pierwszy, zapisz_uzytkownika("anna"), ilosc_miejsc=1)
        zapisz_rezerwacje(drugi, zapisz_uzytkownika("bartek"), ilosc_miejsc=1)
        adres = reverse("admin:reservations_rezerwacja_changelist")

        po_loginie = self.client.get(adres, {"q": "anna"})
        self.assertIn("anna", html_wynikow(po_loginie))
        self.assertNotIn("bartek", html_wynikow(po_loginie))

        po_tytule = self.client.get(adres, {"q": "Most"})
        self.assertIn("bartek", html_wynikow(po_tytule))
        self.assertNotIn("anna", html_wynikow(po_tytule))

        brak = self.client.get(adres, {"q": "nikt"})
        self.assertNotIn("anna", html_wynikow(brak))
        self.assertNotIn("bartek", html_wynikow(brak))

    def test_anulowanie_zostawia_rekord_i_obniza_zajetosc_tylko_raz(self):
        film = zapisz_film("Latarnia")
        seans_a = zapisz_seans(film, przyszly_seans(3), ilosc_miejsc=8, cena_grosze=2499)
        inny_film = zapisz_film("Most")
        seans_b = zapisz_seans(inny_film, przyszly_seans(4), ilosc_miejsc=8)
        anna = zapisz_uzytkownika("anna")
        bartek = zapisz_uzytkownika("bartek")
        celina = zapisz_uzytkownika("celina")
        dawid = zapisz_uzytkownika("dawid")
        na_trzy = zapisz_rezerwacje(seans_a, anna, ilosc_miejsc=3)
        na_dwa = zapisz_rezerwacje(seans_a, bartek, ilosc_miejsc=2)
        anulowana = zapisz_rezerwacje(
            seans_a,
            celina,
            ilosc_miejsc=4,
            status=Rezerwacja.Status.ANULOWANA,
        )
        obca = zapisz_rezerwacje(seans_b, dawid, ilosc_miejsc=1)
        self.assertEqual(policz_zajete_miejsca(seans_a.pk), 5)
        klucz = na_trzy.pk
        seans_id = na_trzy.seans_id
        uzytkownik_id = na_trzy.uzytkownik_id

        szczegoly = self.client.get(
            reverse("admin:reservations_rezerwacja_change", args=[klucz])
        )
        self.assertEqual(szczegoly.status_code, 200)
        self.assertContains(szczegoly, "anna")
        self.assertContains(szczegoly, 'value="Anuluj"')

        pierwsze = self.client.post(
            reverse("admin:reservations_rezerwacja_anuluj", args=[klucz])
        )
        self.assertRedirects(
            pierwsze,
            reverse("admin:reservations_rezerwacja_change", args=[klucz]),
        )
        na_trzy.refresh_from_db()
        na_dwa.refresh_from_db()
        self.assertEqual(na_trzy.pk, klucz)
        self.assertEqual(na_trzy.seans_id, seans_id)
        self.assertEqual(na_trzy.uzytkownik_id, uzytkownik_id)
        self.assertEqual(na_trzy.ilosc_miejsc, 3)
        self.assertEqual(na_trzy.status, Rezerwacja.Status.ANULOWANA)
        self.assertEqual(na_dwa.status, Rezerwacja.Status.POTWIERDZONA)
        self.assertEqual(na_dwa.ilosc_miejsc, 2)
        self.assertEqual(policz_zajete_miejsca(seans_a.pk), 2)

        przed_powtorzeniem = stan_rezerwacji(na_trzy)
        drugie = self.client.post(
            reverse("admin:reservations_rezerwacja_anuluj", args=[klucz])
        )
        self.assertRedirects(
            drugie,
            reverse("admin:reservations_rezerwacja_change", args=[klucz]),
        )
        self.assertEqual(stan_rezerwacji(na_trzy), przed_powtorzeniem)
        na_trzy.refresh_from_db()
        self.assertEqual(na_trzy.status, Rezerwacja.Status.ANULOWANA)
        self.assertEqual(na_trzy.ilosc_miejsc, 3)
        na_dwa.refresh_from_db()
        self.assertEqual(na_dwa.status, Rezerwacja.Status.POTWIERDZONA)
        self.assertEqual(policz_zajete_miejsca(seans_a.pk), 2)
        anulowana.refresh_from_db()
        self.assertEqual(anulowana.status, Rezerwacja.Status.ANULOWANA)
        obca.refresh_from_db()
        self.assertEqual(obca.status, Rezerwacja.Status.POTWIERDZONA)
        self.assertEqual(obca.ilosc_miejsc, 1)

        zapis_pojemnosci = self.client.post(
            reverse("admin:repertoire_seans_change", args=[seans_a.pk]),
            dane_formularza_seansu(seans_a, ilosc_miejsc=2),
        )
        self.assertRedirects(
            zapis_pojemnosci,
            reverse("admin:repertoire_seans_changelist"),
        )
        seans_a.refresh_from_db()
        self.assertEqual(seans_a.ilosc_miejsc, 2)

    def test_get_nie_anuluje_rezerwacji(self):
        film = zapisz_film()
        seans = zapisz_seans(film, przyszly_seans(2))
        rezerwacja = zapisz_rezerwacje(seans, zapisz_uzytkownika("anna"), ilosc_miejsc=3)

        odpowiedz = self.client.get(
            reverse("admin:reservations_rezerwacja_anuluj", args=[rezerwacja.pk])
        )

        self.assertEqual(odpowiedz.status_code, 405)
        rezerwacja.refresh_from_db()
        self.assertEqual(rezerwacja.status, Rezerwacja.Status.POTWIERDZONA)
        self.assertEqual(policz_zajete_miejsca(seans.pk), 3)

    def test_podglad_bez_change_nie_anuluje(self):
        film = zapisz_film(tytul="Latarnia")
        seans = zapisz_seans(film, przyszly_seans(2), cena_grosze=2499)
        rezerwacja = zapisz_rezerwacje(seans, zapisz_uzytkownika("anna"), ilosc_miejsc=3)
        self.client.force_login(konto_personelu("archiwista", ["view_rezerwacja"]))

        szczegoly = self.client.get(
            reverse("admin:reservations_rezerwacja_change", args=[rezerwacja.pk])
        )
        self.assertEqual(szczegoly.status_code, 200)
        self.assertContains(szczegoly, "anna")
        self.assertContains(szczegoly, "Latarnia")
        self.assertContains(szczegoly, "3")
        self.assertNotContains(szczegoly, 'value="Anuluj"')

        odmowa = self.client.post(
            reverse("admin:reservations_rezerwacja_anuluj", args=[rezerwacja.pk])
        )
        self.assertEqual(odmowa.status_code, 403)
        rezerwacja.refresh_from_db()
        self.assertEqual(rezerwacja.status, Rezerwacja.Status.POTWIERDZONA)
        self.assertEqual(rezerwacja.ilosc_miejsc, 3)
        self.assertEqual(policz_zajete_miejsca(seans.pk), 3)

    def test_personel_katalogu_nie_widzi_rezerwacji_i_nie_zmienia_danych(self):
        film = zapisz_film(tytul="Latarnia")
        seans = zapisz_seans(film, przyszly_seans(2))
        rezerwacja = zapisz_rezerwacje(seans, zapisz_uzytkownika("anna"), ilosc_miejsc=3)
        przed = stan_rezerwacji(rezerwacja)
        self.client.force_login(konto_personelu("katalog", aplikacje=["catalog"]))

        indeks = self.client.get(reverse("admin:index"))
        self.assertContains(indeks, "/admin/catalog/film/")
        self.assertNotContains(indeks, "/admin/repertoire/seans/")
        self.assertNotContains(indeks, "/admin/reservations/rezerwacja/")
        self.assertEqual(
            self.client.get(reverse("admin:catalog_film_changelist")).status_code,
            200,
        )
        for nazwa, args in (
            ("admin:reservations_rezerwacja_changelist", []),
            ("admin:reservations_rezerwacja_add", []),
            ("admin:reservations_rezerwacja_change", [rezerwacja.pk]),
            ("admin:reservations_rezerwacja_delete", [rezerwacja.pk]),
        ):
            with self.subTest(nazwa=nazwa):
                self.assertEqual(
                    self.client.get(reverse(nazwa, args=args)).status_code,
                    403,
                )
        self.assertEqual(
            self.client.post(
                reverse("admin:reservations_rezerwacja_add"),
                {
                    "seans": str(seans.pk),
                    "uzytkownik": str(rezerwacja.uzytkownik_id),
                    "ilosc_miejsc": "1",
                    "status": Rezerwacja.Status.POTWIERDZONA,
                },
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                reverse("admin:reservations_rezerwacja_change", args=[rezerwacja.pk]),
                {"ilosc_miejsc": "9", "status": Rezerwacja.Status.ANULOWANA, "_save": "Zapisz"},
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                reverse("admin:reservations_rezerwacja_delete", args=[rezerwacja.pk]),
                {"post": "yes"},
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                reverse("admin:reservations_rezerwacja_anuluj", args=[rezerwacja.pk])
            ).status_code,
            403,
        )
        self.assertEqual(stan_rezerwacji(rezerwacja), przed)
        self.assertEqual(Rezerwacja.objects.count(), 1)
        self.assertEqual(policz_zajete_miejsca(seans.pk), 3)

    def test_zwykly_uzytkownik_trafia_na_logowanie_admina(self):
        film = zapisz_film(tytul="Latarnia")
        seans = zapisz_seans(film, przyszly_seans(2))
        rezerwacja = zapisz_rezerwacje(seans, zapisz_uzytkownika("anna"), ilosc_miejsc=2)
        self.client.force_login(
            get_user_model().objects.create_user("widz", password="haslo-testowe-k06")
        )

        for nazwa, args in (
            ("admin:reservations_rezerwacja_changelist", []),
            ("admin:reservations_rezerwacja_change", [rezerwacja.pk]),
        ):
            with self.subTest(nazwa=nazwa):
                odpowiedz = self.client.get(reverse(nazwa, args=args))
                self.assertEqual(odpowiedz.status_code, 302)
                self.assertIn("/admin/login/", odpowiedz.url)
                self.assertNotContains(odpowiedz, "Latarnia", status_code=302)
        zapis = self.client.post(
            reverse("admin:reservations_rezerwacja_change", args=[rezerwacja.pk]),
            {
                "ilosc_miejsc": "9",
                "status": Rezerwacja.Status.ANULOWANA,
                "_save": "Zapisz",
            },
        )
        self.assertEqual(zapis.status_code, 302)
        self.assertIn("/admin/login/", zapis.url)
        rezerwacja.refresh_from_db()
        self.assertEqual(rezerwacja.status, Rezerwacja.Status.POTWIERDZONA)
        self.assertEqual(rezerwacja.ilosc_miejsc, 2)
        odmowa = self.client.post(
            reverse("admin:reservations_rezerwacja_anuluj", args=[rezerwacja.pk])
        )
        self.assertEqual(odmowa.status_code, 302)
        self.assertIn("/admin/login/", odmowa.url)
        rezerwacja.refresh_from_db()
        self.assertEqual(rezerwacja.status, Rezerwacja.Status.POTWIERDZONA)

    def test_pelne_uprawnienia_modeli_nie_zmieniaja_rezerwacji_przez_post(self):
        film = zapisz_film()
        seans = zapisz_seans(film, przyszly_seans(2), ilosc_miejsc=20)
        inny = zapisz_seans(film, przyszly_seans(5), ilosc_miejsc=20)
        anna = zapisz_uzytkownika("anna")
        bartek = zapisz_uzytkownika("bartek")
        potwierdzona = zapisz_rezerwacje(seans, anna, ilosc_miejsc=3)
        anulowana = zapisz_rezerwacje(
            seans,
            bartek,
            ilosc_miejsc=2,
            status=Rezerwacja.Status.ANULOWANA,
        )
        przed_potwierdzona = stan_rezerwacji(potwierdzona)
        przed_anulowana = stan_rezerwacji(anulowana)
        logi_przed = LogEntry.objects.count()
        self.client.force_login(
            konto_personelu(
                "kierownik",
                aplikacje=["repertoire", "reservations"],
            )
        )
        self.assertFalse(
            get_user_model().objects.get(username="kierownik").is_superuser
        )
        podglad = self.client.get(
            reverse("admin:reservations_rezerwacja_change", args=[potwierdzona.pk])
        )
        self.assertNotContains(
            podglad,
            reverse("admin:reservations_rezerwacja_delete", args=[potwierdzona.pk]),
        )
        self.assertContains(podglad, 'value="Anuluj"')

        dodanie = self.client.post(
            reverse("admin:reservations_rezerwacja_add"),
            {
                "seans": str(seans.pk),
                "uzytkownik": str(anna.pk),
                "ilosc_miejsc": "1",
                "status": Rezerwacja.Status.POTWIERDZONA,
                "_save": "Zapisz",
            },
        )
        self.assertEqual(dodanie.status_code, 403)
        self.assertEqual(Rezerwacja.objects.count(), 2)

        usuniecie = self.client.post(
            reverse("admin:reservations_rezerwacja_delete", args=[potwierdzona.pk]),
            {"post": "yes"},
        )
        self.assertEqual(usuniecie.status_code, 403)

        zbiorczo = self.client.post(
            reverse("admin:reservations_rezerwacja_changelist"),
            {
                "action": "delete_selected",
                "_selected_action": [str(potwierdzona.pk), str(anulowana.pk)],
                "post": "yes",
            },
        )
        self.assertEqual(zbiorczo.status_code, 200)

        zmiana_miejsc = self.client.post(
            reverse("admin:reservations_rezerwacja_change", args=[potwierdzona.pk]),
            {
                "seans": str(inny.pk),
                "uzytkownik": str(bartek.pk),
                "ilosc_miejsc": "9",
                "status": Rezerwacja.Status.ANULOWANA,
                "_save": "Zapisz",
            },
        )
        self.assertEqual(zmiana_miejsc.status_code, 405)

        przywrocenie = self.client.post(
            reverse("admin:reservations_rezerwacja_change", args=[anulowana.pk]),
            {
                "seans": str(seans.pk),
                "uzytkownik": str(bartek.pk),
                "ilosc_miejsc": "2",
                "status": Rezerwacja.Status.POTWIERDZONA,
                "_save": "Zapisz",
            },
        )
        self.assertEqual(przywrocenie.status_code, 405)

        self.assertEqual(stan_rezerwacji(potwierdzona), przed_potwierdzona)
        self.assertEqual(stan_rezerwacji(anulowana), przed_anulowana)
        self.assertEqual(policz_zajete_miejsca(seans.pk), 3)
        self.assertEqual(Rezerwacja.objects.count(), 2)
        self.assertEqual(LogEntry.objects.count(), logi_przed)


class UslugaRezerwacjiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.osoba = zapisz_uzytkownika("anna")
        cls.seans = zapisz_seans(zapisz_film(), przyszly_seans(1), ilosc_miejsc=3)

    def test_osobne_rezerwacje_do_ostatniego_miejsca(self):
        pierwsza = zarezerwuj(self.osoba, self.seans.pk, 2)
        druga = zarezerwuj(self.osoba, self.seans.pk, 1)
        pierwsza.refresh_from_db()
        self.assertEqual(pierwsza.status, Rezerwacja.Status.POTWIERDZONA)
        self.assertEqual(pierwsza.uzytkownik, self.osoba)
        self.assertEqual(pierwsza.seans, self.seans)
        self.assertEqual(pierwsza.kwota_grosze, 4998)
        self.assertNotEqual(pierwsza.pk, druga.pk)
        self.assertEqual(policz_zajete_miejsca(self.seans.pk), 3)
        self.sprawdz_brak_miejsc(1, dostepne=0)
        self.assertEqual(self.seans.rezerwacje.count(), 2)

    def sprawdz_brak_miejsc(self, liczba, dostepne):
        with self.assertRaises(ValidationError) as blad:
            zarezerwuj(self.osoba, self.seans.pk, liczba)
        self.assertEqual(blad.exception.code, "brak_miejsc")
        self.assertEqual(blad.exception.params, {"dostepne": dostepne})
        self.assertEqual(blad.exception.messages, [
            f"Brak wystarczającej liczby wolnych miejsc. Dostępne: {dostepne}."
        ])

    def test_anulowanie_zwraca_miejsca_na_bezplatny_seans(self):
        rezerwacja = zarezerwuj(self.osoba, self.seans.pk, 2)
        self.sprawdz_brak_miejsc(2, dostepne=1)
        self.assertEqual(self.seans.rezerwacje.count(), 1)
        self.seans.rezerwacje.filter(pk=rezerwacja.pk).update(status=Rezerwacja.Status.ANULOWANA)
        Seans.objects.filter(pk=self.seans.pk).update(cena_grosze=0)
        nowa = zarezerwuj(self.osoba, self.seans.pk, 3)
        self.assertEqual(nowa.kwota_grosze, 0)

    def test_bledne_dane_wejsciowe(self):
        for osoba in (None, AnonymousUser()):
            with self.subTest(osoba=osoba), self.assertRaises(ValidationError) as blad:
                zarezerwuj(osoba, self.seans.pk, 1)
            self.assertEqual(blad.exception.code, "uzytkownik_niezalogowany")
        for liczba in (0, -1, True, False, "1", 1.0, None):
            with self.subTest(liczba=liczba), self.assertRaises(ValidationError) as blad:
                zarezerwuj(self.osoba, self.seans.pk, liczba)
            self.assertEqual(blad.exception.code, "nieprawidlowa_liczba")
        with self.assertRaises(ValidationError) as blad:
            zarezerwuj(self.osoba, -1, 1)
        self.assertEqual(blad.exception.code, "seans_nie_istnieje")
        self.assertFalse(Rezerwacja.objects.exists())

    def test_nieprawidlowe_seans_id_daje_kod_braku_seansu(self):
        for seans_id in ("abc", None):
            with self.subTest(seans_id=seans_id), self.assertRaises(ValidationError) as blad:
                zarezerwuj(self.osoba, seans_id, 1)
            self.assertEqual(blad.exception.code, "seans_nie_istnieje")
            self.assertFalse(hasattr(blad.exception, "error_dict"))
        self.assertFalse(Rezerwacja.objects.exists())

    def test_nieaktywny_i_niezapisany_uzytkownik_sa_odrzucani(self):
        nieaktywny = zapisz_uzytkownika("nieaktywny")
        nieaktywny.is_active = False
        nieaktywny.save(update_fields=["is_active"])
        niezapisany = get_user_model()(username="niezapisany", is_active=True)
        self.assertIsNone(niezapisany.pk)
        for osoba in (nieaktywny, niezapisany):
            with self.subTest(osoba=osoba), self.assertRaises(ValidationError) as blad:
                zarezerwuj(osoba, self.seans.pk, 1)
            self.assertEqual(blad.exception.code, "uzytkownik_niezalogowany")
            self.assertFalse(hasattr(blad.exception, "error_dict"))
        self.assertFalse(Rezerwacja.objects.exists())

    def test_miniony_seans_konczy_sie_bez_blokady(self):
        for opoznienie in (timedelta(), timedelta(seconds=1)):
            teraz = self.seans.czas_rozpoczecia + opoznienie
            with patch("reservations.uslugi.timezone.now", return_value=teraz):
                with CaptureQueriesContext(connection) as zapytania:
                    with self.assertRaises(ValidationError) as blad:
                        zarezerwuj(self.osoba, self.seans.pk, 1)
            self.assertEqual(blad.exception.code, "seans_rozpoczety")
            self.assertFalse(hasattr(blad.exception, "error_dict"))
            self.assertTrue(zapytania.captured_queries)
            self.assertFalse(
                any(
                    "FOR UPDATE" in zapytanie["sql"].upper()
                    for zapytanie in zapytania.captured_queries
                )
            )
        self.assertFalse(Rezerwacja.objects.exists())

    def test_w_chwili_startu_i_po_starcie(self):
        for opoznienie in (timedelta(), timedelta(seconds=1)):
            teraz = self.seans.czas_rozpoczecia + opoznienie
            with patch("reservations.uslugi.timezone.now", return_value=teraz):
                with self.assertRaises(ValidationError) as blad:
                    zarezerwuj(self.osoba, self.seans.pk, 1)
                self.assertEqual(blad.exception.code, "seans_rozpoczety")
        self.assertFalse(Rezerwacja.objects.exists())

    def test_konta_administracyjne_rezerwuja_dla_siebie_z_tymi_samymi_limitami(self):
        for superuser in (False, True):
            osoba = get_user_model().objects.create(
                username=f"admin-{superuser}", is_staff=True, is_superuser=superuser
            )
            self.assertEqual(zarezerwuj(osoba, self.seans.pk, 1).uzytkownik, osoba)
            with self.assertRaises(ValidationError) as blad:
                zarezerwuj(osoba, self.seans.pk, 3)
            self.assertEqual(blad.exception.code, "brak_miejsc")
            with patch("reservations.uslugi.timezone.now", return_value=self.seans.czas_rozpoczecia):
                with self.assertRaises(ValidationError) as blad:
                    zarezerwuj(osoba, self.seans.pk, 1)
                self.assertEqual(blad.exception.code, "seans_rozpoczety")


class WspolbiezneRezerwacjeTests(TransactionTestCase):
    def setUp(self):
        self.assertEqual(connection.vendor, "postgresql")
        self.osoba = zapisz_uzytkownika("anna")
        self.seans = zapisz_seans(zapisz_film(), przyszly_seans(1), ilosc_miejsc=2)

    @contextmanager
    def drugie_polaczenie(self):
        pid = Queue()

        def wykonaj(operacja):
            close_old_connections()
            try:
                with connection.cursor() as cursor:
                    cursor.execute("SET statement_timeout = '15s'")
                    cursor.execute("SELECT pg_backend_pid()")
                    pid.put(cursor.fetchone()[0])
                return operacja()
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=1) as pula:
            def uruchom(operacja):
                return pula.submit(wykonaj, operacja)

            yield uruchom, pid

    def potwierdz_oczekiwanie(self, pid):
        # PostgreSQL wskazuje faktycznego blokującego, niezależnie od kolejności startu wątków.
        koniec = time.monotonic() + 5
        with connection.cursor() as cursor:
            while time.monotonic() < koniec:
                cursor.execute("SELECT pg_backend_pid() = ANY(pg_blocking_pids(%s))", [pid])
                if cursor.fetchone()[0]:
                    return
                time.sleep(0.01)
        self.fail("Drugie połączenie nie czekało na blokadę pierwszego.")

    def formularz_pojemnosci(self, pojemnosc):
        return SeansAdminForm(instance=Seans.objects.get(pk=self.seans.pk), data={
            "film": self.seans.film_id,
            "czas_rozpoczecia": self.seans.czas_rozpoczecia,
            "ilosc_miejsc": pojemnosc,
            "numer_sali": self.seans.numer_sali,
            "cena_zl": f"{self.seans.cena_grosze // 100},{self.seans.cena_grosze % 100:02d}",
        })

    def test_dwie_proby_o_ostatnie_miejsce(self):
        zarezerwuj(self.osoba, self.seans.pk, 1)
        with self.drugie_polaczenie() as (uruchom, pid):
            with transaction.atomic():
                zajete_miejsca_po_blokadzie(self.seans.pk)
                druga = uruchom(lambda: zarezerwuj(self.osoba, self.seans.pk, 1))
                self.potwierdz_oczekiwanie(pid.get(timeout=5))
                zarezerwuj(self.osoba, self.seans.pk, 1)
            with self.assertRaises(ValidationError) as blad:
                druga.result(timeout=5)
        self.assertEqual(blad.exception.code, "brak_miejsc")
        self.assertEqual(blad.exception.params, {"dostepne": 0})
        self.assertEqual(policz_zajete_miejsca(self.seans.pk), 2)

    def test_rezerwacja_po_zmianie_pojemnosci(self):
        with self.drugie_polaczenie() as (uruchom, pid):
            with transaction.atomic():
                formularz = self.formularz_pojemnosci(1)
                self.assertTrue(formularz.is_valid(), formularz.errors)
                druga = uruchom(lambda: zarezerwuj(self.osoba, self.seans.pk, 2))
                self.potwierdz_oczekiwanie(pid.get(timeout=5))
                formularz.save()
            with self.assertRaises(ValidationError) as blad:
                druga.result(timeout=5)
        self.assertEqual(blad.exception.code, "brak_miejsc")
        self.assertEqual(blad.exception.params, {"dostepne": 1})
        self.assertFalse(Rezerwacja.objects.exists())

    def test_admin_po_rezerwacji_odrzuca_zbyt_mala_pojemnosc(self):
        def sprawdz_formularz():
            with transaction.atomic():
                formularz = self.formularz_pojemnosci(1)
                return formularz.errors.as_data()

        with self.drugie_polaczenie() as (uruchom, pid):
            with transaction.atomic():
                zarezerwuj(self.osoba, self.seans.pk, 2)
                druga = uruchom(sprawdz_formularz)
                self.potwierdz_oczekiwanie(pid.get(timeout=5))
            bledy = druga.result(timeout=5)
        self.assertIn("zarezerwowano już 2 miejsca", bledy["ilosc_miejsc"][0].messages[0])
        self.assertEqual(policz_zajete_miejsca(self.seans.pk), 2)

    def test_wiersz_juz_zablokowany_przed_liczeniem_zajetosci(self):
        przed_odczytem = Event()
        kontynuuj = Event()

        def odczytaj(seans_id):
            przed_odczytem.set()
            if not kontynuuj.wait(timeout=10):
                self.fail("Nie zwolniono odczytu zajętości.")
            return policz_zajete_miejsca(seans_id)

        with self.drugie_polaczenie() as (uruchom, _):
            with patch("repertoire.zajetosc.policz_zajete_miejsca", side_effect=odczytaj):
                pierwsza = uruchom(lambda: zarezerwuj(self.osoba, self.seans.pk, 1))
                try:
                    self.assertTrue(przed_odczytem.wait(timeout=5))
                    with self.assertRaises(OperationalError) as blad:
                        with transaction.atomic():
                            Seans.objects.select_for_update(nowait=True).get(pk=self.seans.pk)
                    self.assertIsInstance(blad.exception.__cause__, LockNotAvailable)
                finally:
                    kontynuuj.set()
                self.assertIsNotNone(pierwsza.result(timeout=5).pk)


class MigracjaCzasuUtworzeniaTests(TransactionTestCase):
    def test_istniejace_rezerwacje_dostaja_date_przy_migracji(self):
        from django.db.migrations.executor import MigrationExecutor

        self.assertEqual(connection.vendor, "postgresql")
        film = zapisz_film(tytul="Przed znacznikiem")
        seans = zapisz_seans(film, przyszly_seans(3))
        uzytkownik = zapisz_uzytkownika("przed")
        try:
            MigrationExecutor(connection).migrate(
                [("reservations", "0002_admin_labels")]
            )
            executor = MigrationExecutor(connection)
            executor.loader.build_graph()
            stary = executor.loader.project_state(
                ("reservations", "0002_admin_labels")
            ).apps.get_model("reservations", "Rezerwacja")
            utworzona = stary.objects.create(
                seans_id=seans.pk,
                uzytkownik_id=uzytkownik.pk,
                ilosc_miejsc=2,
                status="potwierdzona",
            )
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT column_name FROM information_schema.columns
                    WHERE table_name = 'reservations_rezerwacja'
                      AND column_name = 'czas_utworzenia'
                    """
                )
                self.assertIsNone(cursor.fetchone())

            przed = timezone.now()
            executor.loader.build_graph()
            executor.migrate([("reservations", "0003_rezerwacja_czas_utworzenia")])
            po = timezone.now()

            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT czas_utworzenia FROM reservations_rezerwacja
                    WHERE id = %s
                    """,
                    [utworzona.pk],
                )
                (znacznik,) = cursor.fetchone()
                cursor.execute(
                    """
                    SELECT is_nullable FROM information_schema.columns
                    WHERE table_name = 'reservations_rezerwacja'
                      AND column_name = 'czas_utworzenia'
                    """
                )
                (nullable,) = cursor.fetchone()
            self.assertIsNotNone(znacznik)
            self.assertGreaterEqual(znacznik, przed - timedelta(seconds=5))
            self.assertLessEqual(znacznik, po + timedelta(seconds=5))
            self.assertEqual(nullable, "NO")
        finally:
            connection.rollback()
            MigrationExecutor(connection).migrate(
                MigrationExecutor(connection).loader.graph.leaf_nodes()
            )
