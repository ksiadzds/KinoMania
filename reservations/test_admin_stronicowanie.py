from datetime import date

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from catalog.models import Aktor, Film, Rezyser
from repertoire.models import Seans
from reservations.models import Rezerwacja

MODELE_LIST = (Film, Aktor, Rezyser, Seans, Rezerwacja)


def liczba_wierszy_listy(html):
    poczatek = html.find('id="result_list"')
    tbody = html.find("<tbody>", poczatek)
    koniec = html.find("</tbody>", tbody)
    return html[tbody:koniec].count("<tr")


class StronicowanieAdminaTests(TestCase):
    def test_piec_list_ma_dziesiec_pozycji_na_strone(self):
        znalezione = {
            model: model_admin
            for model, model_admin in admin.site._registry.items()
            if model in MODELE_LIST
        }
        self.assertEqual(set(znalezione), set(MODELE_LIST))
        for model in MODELE_LIST:
            with self.subTest(model=model._meta.label):
                self.assertEqual(znalezione[model].list_per_page, 10)

    def test_jedenascie_filmow_dzieli_sie_na_dwie_strony(self):
        szef = get_user_model().objects.create_superuser(
            "szef",
            "szef@example.com",
            "Haslo-admina-19",
        )
        self.client.force_login(szef)
        for numer in range(1, 12):
            Film.objects.create(
                tytul=f"Film {numer:02d}",
                opis="Opis filmu do stronicowania.",
                data_premiery=date(2024, 1, numer),
                czas_trwania_minut=90,
            )
        adres = reverse("admin:catalog_film_changelist")
        pierwsza = self.client.get(adres)
        self.assertEqual(pierwsza.status_code, 200)
        self.assertEqual(liczba_wierszy_listy(pierwsza.content.decode()), 10)
        self.assertContains(pierwsza, "Film 11")
        self.assertNotContains(pierwsza, "Film 01")

        druga = self.client.get(adres, {"p": 2})
        self.assertEqual(druga.status_code, 200)
        self.assertEqual(liczba_wierszy_listy(druga.content.decode()), 1)
        self.assertContains(druga, "Film 01")
        self.assertNotContains(druga, "Film 11")
