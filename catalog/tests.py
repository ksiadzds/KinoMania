from datetime import date

from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, transaction
from django.test import TestCase

from catalog.models import Aktor, Film, Gatunek, Rezyser


def nowy_film(**nadpisania):
    dane = {
        "tytul": "Przykładowy tytuł",
        "opis": "Opis przykładowego filmu.",
        "data_premiery": date(2026, 1, 15),
        "czas_trwania_minut": 120,
        "plakat": "plakaty/przyklad.jpg",
    }
    dane.update(nadpisania)
    return Film(**dane)


def zapisz_film(tytul):
    film = nowy_film(tytul=tytul, plakat=f"plakaty/{tytul}.jpg")
    film.full_clean()
    film.save()
    return film


class ModeleKataloguTests(TestCase):
    def test_zapis_i_odczyt_czterech_modeli(self):
        aktor = Aktor(imie_nazwisko="Anna Aktor", zdjecie="aktorzy/anna.jpg")
        aktor.full_clean()
        aktor.save()
        rezyser = Rezyser(imie_nazwisko="Jan Reżyser", zdjecie="rezyserzy/jan.jpg")
        rezyser.full_clean()
        rezyser.save()
        gatunek = Gatunek(nazwa="Dramat")
        gatunek.full_clean()
        gatunek.save()
        film = nowy_film(
            tytul="Za kurtyną",
            opis="Historia ludzi kina.",
            data_premiery=date(2026, 11, 16),
            czas_trwania_minut=118,
            plakat="plakaty/za-kurtyna.jpg",
            zwiastun_url="https://example.com/zwiastun",
        )
        film.full_clean()
        film.save()

        odczytany_aktor = Aktor.objects.get(pk=aktor.pk)
        odczytany_rezyser = Rezyser.objects.get(pk=rezyser.pk)
        odczytany_gatunek = Gatunek.objects.get(pk=gatunek.pk)
        odczytany_film = Film.objects.get(pk=film.pk)

        self.assertEqual(odczytany_aktor.imie_nazwisko, "Anna Aktor")
        self.assertEqual(odczytany_aktor.zdjecie.name, "aktorzy/anna.jpg")
        self.assertEqual(odczytany_rezyser.imie_nazwisko, "Jan Reżyser")
        self.assertEqual(odczytany_rezyser.zdjecie.name, "rezyserzy/jan.jpg")
        self.assertEqual(odczytany_gatunek.nazwa, "Dramat")
        self.assertEqual(odczytany_film.tytul, "Za kurtyną")
        self.assertEqual(odczytany_film.opis, "Historia ludzi kina.")
        self.assertEqual(odczytany_film.data_premiery, date(2026, 11, 16))
        self.assertEqual(odczytany_film.czas_trwania_minut, 118)
        self.assertEqual(odczytany_film.plakat.name, "plakaty/za-kurtyna.jpg")
        self.assertEqual(odczytany_film.zwiastun_url, "https://example.com/zwiastun")

    def test_relacja_film_rezyser_dziala_w_obu_kierunkach(self):
        film_a = zapisz_film("film-a")
        film_b = zapisz_film("film-b")
        pierwszy = Rezyser.objects.create(imie_nazwisko="Ewa Reżyser")
        drugi = Rezyser.objects.create(imie_nazwisko="Adam Reżyser")

        film_a.rezyserzy.add(pierwszy, drugi)
        film_b.rezyserzy.add(pierwszy)

        self.assertCountEqual(film_a.rezyserzy.all(), [pierwszy, drugi])
        self.assertCountEqual(film_b.rezyserzy.all(), [pierwszy])
        self.assertCountEqual(pierwszy.filmy.all(), [film_a, film_b])
        self.assertCountEqual(drugi.filmy.all(), [film_a])

    def test_relacja_film_aktor_dziala_w_obu_kierunkach(self):
        film_a = zapisz_film("film-a")
        film_b = zapisz_film("film-b")
        pierwsza = Aktor.objects.create(imie_nazwisko="Ewa Aktor")
        drugi = Aktor.objects.create(imie_nazwisko="Adam Aktor")

        film_a.aktorzy.add(pierwsza, drugi)
        film_b.aktorzy.add(pierwsza)

        self.assertCountEqual(film_a.aktorzy.all(), [pierwsza, drugi])
        self.assertCountEqual(film_b.aktorzy.all(), [pierwsza])
        self.assertCountEqual(pierwsza.filmy.all(), [film_a, film_b])
        self.assertCountEqual(drugi.filmy.all(), [film_a])

    def test_relacja_film_gatunek_dziala_w_obu_kierunkach(self):
        film_a = zapisz_film("film-a")
        film_b = zapisz_film("film-b")
        dramat = Gatunek.objects.create(nazwa="Dramat")
        komedia = Gatunek.objects.create(nazwa="Komedia")

        film_a.gatunki.add(dramat, komedia)
        film_b.gatunki.add(dramat)

        self.assertCountEqual(film_a.gatunki.all(), [dramat, komedia])
        self.assertCountEqual(film_b.gatunki.all(), [dramat])
        self.assertCountEqual(dramat.filmy.all(), [film_a, film_b])
        self.assertCountEqual(komedia.filmy.all(), [film_a])

    def test_tabele_lacznikowe_sa_automatyczne(self):
        oczekiwane = {
            "aktorzy": "catalog_film_aktorzy",
            "rezyserzy": "catalog_film_rezyserzy",
            "gatunki": "catalog_film_gatunki",
        }
        tabele = set(connection.introspection.table_names())
        for nazwa_pola, nazwa_tabeli in oczekiwane.items():
            through = Film._meta.get_field(nazwa_pola).remote_field.through
            self.assertTrue(through._meta.auto_created)
            self.assertEqual(through._meta.db_table, nazwa_tabeli)
            self.assertIn(nazwa_tabeli, tabele)

    def test_czas_trwania_minut_rowny_1_przechodzi_full_clean(self):
        film = nowy_film(czas_trwania_minut=1)
        film.full_clean()
        film.save()
        self.assertEqual(Film.objects.get(pk=film.pk).czas_trwania_minut, 1)

    def test_czas_trwania_minut_rowny_0_nie_przechodzi_full_clean(self):
        film = nowy_film(czas_trwania_minut=0)
        with self.assertRaises(ValidationError) as ctx:
            film.full_clean()
        self.assertIn("czas_trwania_minut", ctx.exception.message_dict)

    def test_czas_trwania_minut_ujemny_nie_przechodzi_full_clean(self):
        film = nowy_film(czas_trwania_minut=-1)
        with self.assertRaises(ValidationError) as ctx:
            film.full_clean()
        self.assertIn("czas_trwania_minut", ctx.exception.message_dict)

    def test_pusty_opis_nie_przechodzi_full_clean(self):
        film = nowy_film(opis="")
        with self.assertRaises(ValidationError) as ctx:
            film.full_clean()
        self.assertIn("opis", ctx.exception.message_dict)

    def test_brak_plakatu_nie_przechodzi_full_clean(self):
        film = Film(
            tytul="Bez plakatu",
            opis="Opis jest uzupełniony.",
            data_premiery=date(2026, 1, 15),
            czas_trwania_minut=90,
        )
        with self.assertRaises(ValidationError) as ctx:
            film.full_clean()
        self.assertIn("plakat", ctx.exception.message_dict)

    def test_film_bez_zwiastuna_przechodzi_full_clean(self):
        film = nowy_film(tytul="Bez zwiastuna", zwiastun_url="")
        film.full_clean()
        film.save()
        self.assertEqual(Film.objects.get(pk=film.pk).zwiastun_url, "")

    def test_aktor_bez_zdjecia_przechodzi_full_clean(self):
        aktor = Aktor(imie_nazwisko="Bez zdjęcia")
        aktor.full_clean()
        aktor.save()
        self.assertFalse(Aktor.objects.get(pk=aktor.pk).zdjecie)

    def test_rezyser_bez_zdjecia_przechodzi_full_clean(self):
        rezyser = Rezyser(imie_nazwisko="Bez zdjęcia")
        rezyser.full_clean()
        rezyser.save()
        self.assertFalse(Rezyser.objects.get(pk=rezyser.pk).zdjecie)

    def test_zapis_drugiego_gatunku_dramat_narusza_ograniczenie_bazy(self):
        Gatunek.objects.create(nazwa="Dramat")
        duplikat = Gatunek(nazwa="Dramat")

        with self.assertRaises(ValidationError) as ctx:
            duplikat.full_clean()
        self.assertIn("nazwa", ctx.exception.message_dict)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                duplikat.save()

    def test_gatunek_dramat_i_dramat_mala_litera_wspolistnieja(self):
        Gatunek.objects.create(nazwa="Dramat")
        malymi = Gatunek(nazwa="dramat")
        malymi.full_clean()
        malymi.save()

        self.assertCountEqual(
            list(Gatunek.objects.values_list("nazwa", flat=True)),
            ["Dramat", "dramat"],
        )
