import struct
import tempfile
import zlib
from datetime import date
from importlib import import_module, reload
from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.staticfiles import finders
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, connection, transaction
from django.forms import modelform_factory
from django.test import TestCase, override_settings
from django.urls import NoReverseMatch, clear_url_caches, reverse
from PIL import Image

import config.urls
from catalog.models import Aktor, Film, Gatunek, Rezyser
from catalog.validators import MAX_IMAGE_SIZE_BYTES, validate_catalog_image

SLOWNIK_GATUNKOW = (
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


def _usun_slownik(apps):
    migracja = import_module(
        "catalog.migrations.0004_optional_poster_and_genre_dictionary"
    )
    migracja.usun_slownik(apps, None)


def _apps_po_migracji_slownika():
    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor

    executor = MigrationExecutor(connection)
    return executor.loader.project_state(
        ("catalog", "0004_optional_poster_and_genre_dictionary")
    ).apps


class ModeleKataloguTests(TestCase):
    def test_zapis_i_odczyt_czterech_modeli(self):
        aktor = Aktor(imie_nazwisko="Anna Aktor", zdjecie="aktorzy/anna.jpg")
        aktor.full_clean()
        aktor.save()
        rezyser = Rezyser(imie_nazwisko="Jan Reżyser", zdjecie="rezyserzy/jan.jpg")
        rezyser.full_clean()
        rezyser.save()
        gatunek = Gatunek.objects.get(nazwa="Dramat")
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
        dramat = Gatunek.objects.get(nazwa="Dramat")
        komedia = Gatunek.objects.get(nazwa="Komedia")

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

    def test_film_bez_plakatu_przechodzi_full_clean(self):
        film = Film(
            tytul="Bez plakatu",
            opis="Opis jest uzupełniony.",
            data_premiery=date(2026, 1, 15),
            czas_trwania_minut=90,
        )
        film.full_clean()
        film.save()
        self.assertFalse(Film.objects.get(pk=film.pk).plakat)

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
        self.assertTrue(Gatunek.objects.filter(nazwa="Dramat").exists())
        duplikat = Gatunek(nazwa="Dramat")

        with self.assertRaises(ValidationError) as ctx:
            duplikat.full_clean()
        self.assertIn("nazwa", ctx.exception.message_dict)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                duplikat.save()

    def test_migracje_tworza_dokladnie_slownik_przed_seedem(self):
        self.assertCountEqual(
            list(Gatunek.objects.values_list("nazwa", flat=True)),
            SLOWNIK_GATUNKOW,
        )

    def test_cofniecie_migracji_przerywa_przed_usunieciem_przypisanego_gatunku(self):
        dramat = Gatunek.objects.get(nazwa="Dramat")
        film = zapisz_film("Z przypisaniem")
        film.gatunki.add(dramat)

        with self.assertRaises(RuntimeError) as ctx:
            _usun_slownik(_apps_po_migracji_slownika())

        self.assertIn("przypisane do filmów", str(ctx.exception))
        self.assertCountEqual(
            list(Gatunek.objects.values_list("nazwa", flat=True)),
            SLOWNIK_GATUNKOW,
        )
        self.assertTrue(film.gatunki.filter(pk=dramat.pk).exists())

    def test_cofniecie_migracji_usuwa_slownik_bez_przypisan(self):
        self.assertFalse(Film.objects.exists())

        _usun_slownik(_apps_po_migracji_slownika())

        self.assertEqual(Gatunek.objects.count(), 0)

    def test_czy_archiwum_nowego_filmu_jest_false(self):
        film = zapisz_film("W repertuarze")

        self.assertFalse(film.czy_archiwum)
        self.assertFalse(Film.objects.get(pk=film.pk).czy_archiwum)
        self.assertIs(Film._meta.get_field("czy_archiwum").get_default(), False)


class GrafikaZastepczaTests(TestCase):
    def test_wspolna_grafika_jest_dostepna_przez_staticfiles(self):
        sciezka = finders.find("catalog/grafika-zastepcza.png")

        self.assertIsNotNone(sciezka)
        dane = Path(sciezka).read_bytes()
        self.assertTrue(dane.startswith(b"\x89PNG\r\n\x1a\n"))
        with Image.open(sciezka) as obraz:
            self.assertEqual(obraz.format, "PNG")
            self.assertEqual(obraz.size, (600, 900))


FilmFormularz = modelform_factory(
    Film,
    fields=[
        "tytul",
        "opis",
        "data_premiery",
        "czas_trwania_minut",
        "plakat",
        "zwiastun_url",
    ],
)


def _przywroc_urlconf():
    clear_url_caches()
    reload(config.urls)


def _plik(nazwa, dane, content_type):
    return SimpleUploadedFile(nazwa, dane, content_type=content_type)


def _bajty_obrazu(format_pillow, kolor):
    bufor = BytesIO()
    Image.new("RGB", (16, 16), kolor).save(bufor, format=format_pillow)
    return bufor.getvalue()


def _bajty_jpeg():
    return _bajty_obrazu("JPEG", (180, 40, 40))


def _bajty_png():
    return _bajty_obrazu("PNG", (20, 80, 160))


def _bajty_gif():
    bufor = BytesIO()
    Image.new("P", (4, 4), 1).save(bufor, format="GIF")
    return bufor.getvalue()


def _uciety_jpeg_z_naglowkiem():
    # verify() takiego pliku przechodzi, a pełne wczytanie już nie.
    dane = _bajty_jpeg()
    for dlugosc in range(len(dane) - 1, 3, -1):
        uciete = dane[:dlugosc]
        if not uciete.startswith(b"\xff\xd8\xff"):
            continue
        try:
            obraz = Image.open(BytesIO(uciete))
            if obraz.format != "JPEG":
                continue
            obraz.verify()
        except OSError:
            continue
        try:
            Image.open(BytesIO(uciete)).load()
        except OSError:
            return uciete
    raise AssertionError("Brak uciętego JPEG z rozpoznawalnym nagłówkiem.")


def _png_z_bledna_suma_idat():
    surowe = bytearray(_bajty_png())
    pozycja = surowe.find(b"IDAT")
    dlugosc = int.from_bytes(surowe[pozycja - 4 : pozycja], "big")
    suma = pozycja + 4 + dlugosc
    surowe[suma] ^= 0xFF
    return bytes(surowe)


def _png_o_dlugosci(docelowa):
    baza = _bajty_png()
    znacznik = b"\x00\x00\x00\x00IEND"
    poczatek = baza.rfind(znacznik)
    przedrostek = b"Comment\x00"
    narzut = 12 + len(przedrostek)
    brakuje = docelowa - len(baza)
    dane_chunku = przedrostek + (b"a" * (brakuje - narzut))
    surowe = b"tEXt" + dane_chunku
    chunk = (
        struct.pack(">I", len(dane_chunku))
        + surowe
        + struct.pack(">I", zlib.crc32(surowe) & 0xFFFFFFFF)
    )
    return baza[:poczatek] + chunk + baza[poczatek:]


def _obiekt_z_obrazem(model, pole, nazwa, dane, content_type):
    przeslany = _plik(nazwa, dane, content_type)
    if model is Film:
        return nowy_film(tytul=nazwa, **{pole: przeslany})
    return model(imie_nazwisko=nazwa, **{pole: przeslany})


def _dane_filmu(**nadpisania):
    dane = {
        "tytul": "Za kurtyną",
        "opis": "Historia ludzi kina.",
        "data_premiery": "2026-01-15",
        "czas_trwania_minut": "118",
        "zwiastun_url": "",
    }
    dane.update(nadpisania)
    return dane


class WalidacjaObrazowTests(TestCase):
    def setUp(self):
        self.katalog_mediow = tempfile.TemporaryDirectory()
        self.addCleanup(self.katalog_mediow.cleanup)
        self.addCleanup(_przywroc_urlconf)
        nadpisanie = override_settings(
            MEDIA_ROOT=self.katalog_mediow.name,
            DEBUG=True,
        )
        nadpisanie.enable()
        self.addCleanup(nadpisanie.disable)

    def _pliki_mediow(self):
        korzen = Path(self.katalog_mediow.name)
        return sorted(
            sciezka.relative_to(korzen).as_posix()
            for sciezka in korzen.rglob("*")
            if sciezka.is_file()
        )

    def test_wspolna_regula_jest_podpieta_do_trzech_pol(self):
        pola = (
            Film._meta.get_field("plakat"),
            Aktor._meta.get_field("zdjecie"),
            Rezyser._meta.get_field("zdjecie"),
        )
        for pole in pola:
            self.assertIn(validate_catalog_image, pole.validators)

    def test_jpeg_i_png_przechodza_dla_plakatu_i_zdjec(self):
        przypadki = (
            ("JPEG", _bajty_jpeg(), "jpg", "image/jpeg"),
            ("PNG", _bajty_png(), "png", "image/png"),
        )
        pola = (
            (Film, "plakat", "plakaty"),
            (Aktor, "zdjecie", "aktorzy"),
            (Rezyser, "zdjecie", "rezyserzy"),
        )
        for format_pillow, dane, rozszerzenie, content_type in przypadki:
            for model, pole, katalog in pola:
                nazwa = f"{model._meta.model_name}-{rozszerzenie}.{rozszerzenie}"
                with self.subTest(format=format_pillow, model=model.__name__):
                    obiekt = _obiekt_z_obrazem(
                        model, pole, nazwa, dane, content_type
                    )
                    obiekt.full_clean()
                    obiekt.save()
                    zapisany = model.objects.get(pk=obiekt.pk)
                    plik_pola = getattr(zapisany, pole)
                    self.assertEqual(plik_pola.name, f"{katalog}/{nazwa}")
                    with plik_pola.open("rb") as uchwyt:
                        self.assertEqual(uchwyt.read(), dane)

    def test_aktor_i_rezyser_bez_zdjecia_nie_tworza_pliku(self):
        aktor = Aktor(imie_nazwisko="Bez zdjęcia")
        aktor.full_clean()
        aktor.save()
        rezyser = Rezyser(imie_nazwisko="Bez zdjęcia")
        rezyser.full_clean()
        rezyser.save()

        self.assertFalse(Aktor.objects.get(pk=aktor.pk).zdjecie)
        self.assertFalse(Rezyser.objects.get(pk=rezyser.pk).zdjecie)
        self.assertEqual(self._pliki_mediow(), [])

    def test_gif_pod_nazwa_jpg_jest_odrzucany_na_kazdym_polu(self):
        dane = _bajty_gif()
        self.assertEqual(Image.open(BytesIO(dane)).format, "GIF")
        pola = (
            (Film, "plakat"),
            (Aktor, "zdjecie"),
            (Rezyser, "zdjecie"),
        )
        for model, pole in pola:
            with self.subTest(model=model.__name__):
                obiekt = _obiekt_z_obrazem(
                    model,
                    pole,
                    f"{model._meta.model_name}.jpg",
                    dane,
                    "image/jpeg",
                )
                with self.assertRaises(ValidationError) as ctx:
                    obiekt.full_clean()
                blad = ctx.exception.error_dict[pole][0]
                self.assertEqual(blad.code, "invalid_format")
                self.assertEqual(
                    blad.messages[0],
                    "Dozwolone są tylko pliki JPEG i PNG.",
                )

    def test_dane_niebedace_obrazem_sa_odrzucane_na_kazdym_polu(self):
        dane = b"to nie jest obraz"
        pola = (
            (Film, "plakat"),
            (Aktor, "zdjecie"),
            (Rezyser, "zdjecie"),
        )
        for model, pole in pola:
            with self.subTest(model=model.__name__):
                obiekt = _obiekt_z_obrazem(
                    model,
                    pole,
                    f"{model._meta.model_name}.jpg",
                    dane,
                    "image/jpeg",
                )
                with self.assertRaises(ValidationError) as ctx:
                    obiekt.full_clean()
                blad = ctx.exception.error_dict[pole][0]
                self.assertEqual(blad.code, "invalid_catalog_image")
                self.assertEqual(
                    blad.messages[0],
                    "Prześlij poprawny plik JPEG lub PNG.",
                )

    def test_uciety_jpeg_z_naglowkiem_jest_odrzucany_na_kazdym_polu(self):
        dane = _uciety_jpeg_z_naglowkiem()
        self.assertTrue(dane.startswith(b"\xff\xd8\xff"))
        rozpoznany = Image.open(BytesIO(dane))
        self.assertEqual(rozpoznany.format, "JPEG")
        rozpoznany.verify()
        with self.assertRaises(OSError):
            Image.open(BytesIO(dane)).load()

        pola = (
            (Film, "plakat"),
            (Aktor, "zdjecie"),
            (Rezyser, "zdjecie"),
        )
        for model, pole in pola:
            with self.subTest(model=model.__name__):
                obiekt = _obiekt_z_obrazem(
                    model,
                    pole,
                    f"{model._meta.model_name}.jpg",
                    dane,
                    "image/jpeg",
                )
                with self.assertRaises(ValidationError) as ctx:
                    obiekt.full_clean()
                blad = ctx.exception.error_dict[pole][0]
                self.assertEqual(blad.code, "invalid_catalog_image")
                self.assertEqual(
                    blad.messages[0],
                    "Prześlij poprawny plik JPEG lub PNG.",
                )

    def test_png_z_bledna_suma_idat_jest_odrzucany(self):
        dane = _png_z_bledna_suma_idat()
        rozpoznany = Image.open(BytesIO(dane))
        self.assertEqual(rozpoznany.format, "PNG")
        with self.assertRaises(SyntaxError):
            rozpoznany.verify()

        film = _obiekt_z_obrazem(
            Film,
            "plakat",
            "zla-suma.png",
            dane,
            "image/png",
        )
        with self.assertRaises(ValidationError) as ctx:
            film.full_clean()
        blad = ctx.exception.error_dict["plakat"][0]
        self.assertEqual(blad.code, "invalid_catalog_image")
        self.assertEqual(
            blad.messages[0],
            "Prześlij poprawny plik JPEG lub PNG.",
        )

    def test_maly_png_ponad_obnizonym_progiem_pillow_jest_odrzucany(self):
        dane = _bajty_png()
        rozpoznany = Image.open(BytesIO(dane))
        self.assertEqual(rozpoznany.format, "PNG")
        piksele = rozpoznany.size[0] * rozpoznany.size[1]
        self.assertLess(piksele, 1000)

        poprzedni_prog = Image.MAX_IMAGE_PIXELS
        self.addCleanup(setattr, Image, "MAX_IMAGE_PIXELS", poprzedni_prog)
        Image.MAX_IMAGE_PIXELS = 1
        self.assertGreater(piksele, 2 * Image.MAX_IMAGE_PIXELS)
        with self.assertRaises(Image.DecompressionBombError):
            Image.open(BytesIO(dane))

        film = _obiekt_z_obrazem(
            Film,
            "plakat",
            "ponad-prog.png",
            dane,
            "image/png",
        )
        with self.assertRaises(ValidationError) as ctx:
            film.full_clean()
        blad = ctx.exception.error_dict["plakat"][0]
        self.assertEqual(blad.code, "invalid_catalog_image")
        self.assertEqual(
            blad.messages[0],
            "Prześlij poprawny plik JPEG lub PNG.",
        )

    def test_granica_rozmiaru_5_mb(self):
        self.assertEqual(MAX_IMAGE_SIZE_BYTES, 5_000_000)
        rowny_limitowi = _png_o_dlugosci(5_000_000)
        ponad_limit = _png_o_dlugosci(5_000_001)
        self.assertEqual(len(rowny_limitowi), 5_000_000)
        self.assertEqual(len(ponad_limit), 5_000_001)
        for dane in (rowny_limitowi, ponad_limit):
            obraz = Image.open(BytesIO(dane))
            obraz.load()
            self.assertEqual(obraz.format, "PNG")

        film = _obiekt_z_obrazem(
            Film,
            "plakat",
            "granica.png",
            rowny_limitowi,
            "image/png",
        )
        film.full_clean()
        film.save()
        with Film.objects.get(pk=film.pk).plakat.open("rb") as uchwyt:
            self.assertEqual(uchwyt.read(), rowny_limitowi)

        pola = (
            (Film, "plakat"),
            (Aktor, "zdjecie"),
            (Rezyser, "zdjecie"),
        )
        for model, pole in pola:
            with self.subTest(model=model.__name__):
                obiekt = _obiekt_z_obrazem(
                    model,
                    pole,
                    f"{model._meta.model_name}-za-duzy.png",
                    ponad_limit,
                    "image/png",
                )
                with self.assertRaises(ValidationError) as ctx:
                    obiekt.full_clean()
                blad = ctx.exception.error_dict[pole][0]
                self.assertEqual(blad.code, "max_size")
                self.assertEqual(
                    blad.messages[0],
                    "Plik jest za duży. Maksymalny rozmiar to 5 MB.",
                )
        self.assertEqual(self._pliki_mediow(), ["plakaty/granica.png"])

    def test_formularz_odrzuca_wadliwy_upload_przed_zapisem(self):
        formularz = FilmFormularz(
            data=_dane_filmu(),
            files={
                "plakat": _plik("udawany.jpg", _bajty_gif(), "image/jpeg"),
            },
        )
        self.assertFalse(formularz.is_valid())
        self.assertEqual(
            formularz.errors.as_data()["plakat"][0].code,
            "invalid_format",
        )
        self.assertEqual(Film.objects.count(), 0)
        self.assertEqual(self._pliki_mediow(), [])

    def test_formularz_zapisuje_poprawny_plik(self):
        dane = _bajty_png()
        formularz = FilmFormularz(
            data=_dane_filmu(),
            files={"plakat": _plik("afisz.png", dane, "image/png")},
        )
        self.assertTrue(formularz.is_valid(), formularz.errors)
        film = formularz.save()

        self.assertEqual(film.plakat.name, "plakaty/afisz.png")
        self.assertEqual(
            (Path(self.katalog_mediow.name) / film.plakat.name).read_bytes(),
            dane,
        )

    def test_edycja_innego_pola_zachowuje_plik(self):
        dane = _bajty_jpeg()
        film = _obiekt_z_obrazem(
            Film, "plakat", "oryginal.jpg", dane, "image/jpeg"
        )
        film.full_clean()
        film.save()

        formularz = FilmFormularz(
            data=_dane_filmu(tytul="Nowy tytuł"),
            instance=film,
        )
        self.assertTrue(formularz.is_valid(), formularz.errors)
        zapisany = formularz.save()

        self.assertEqual(zapisany.tytul, "Nowy tytuł")
        self.assertEqual(zapisany.plakat.name, "plakaty/oryginal.jpg")
        self.assertEqual(
            (Path(self.katalog_mediow.name) / zapisany.plakat.name).read_bytes(),
            dane,
        )

    def test_formularz_odrzuca_wadliwy_zamiennik(self):
        dane = _bajty_png()
        film = _obiekt_z_obrazem(
            Film, "plakat", "oryginal.png", dane, "image/png"
        )
        film.full_clean()
        film.save()

        formularz = FilmFormularz(
            data=_dane_filmu(),
            files={
                "plakat": _plik(
                    "uciety.jpg",
                    _uciety_jpeg_z_naglowkiem(),
                    "image/jpeg",
                )
            },
            instance=film,
        )
        self.assertFalse(formularz.is_valid())
        blad = formularz.errors.as_data()["plakat"][0]
        self.assertEqual(blad.code, "invalid_catalog_image")
        self.assertEqual(blad.messages[0], "Prześlij poprawny plik JPEG lub PNG.")
        zapisany = Film.objects.get(pk=film.pk)
        self.assertEqual(zapisany.plakat.name, "plakaty/oryginal.png")
        self.assertEqual(
            (Path(self.katalog_mediow.name) / zapisany.plakat.name).read_bytes(),
            dane,
        )
        self.assertEqual(self._pliki_mediow(), ["plakaty/oryginal.png"])

    def test_zapis_do_podkatalogu_i_odczyt_pod_url(self):
        dane = _bajty_jpeg()
        film = _obiekt_z_obrazem(
            Film, "plakat", "przyklad.jpg", dane, "image/jpeg"
        )
        film.full_clean()
        film.save()
        self.assertEqual(film.plakat.name, "plakaty/przyklad.jpg")
        self.assertEqual(
            (Path(settings.MEDIA_ROOT) / film.plakat.name).read_bytes(),
            dane,
        )

        clear_url_caches()
        reload(config.urls)
        self.assertTrue(settings.DEBUG)
        odpowiedz = self.client.get("/" + film.plakat.url.lstrip("/"))
        self.assertEqual(odpowiedz.status_code, 200)
        tresc = (
            b"".join(odpowiedz.streaming_content)
            if odpowiedz.streaming
            else odpowiedz.content
        )
        self.assertEqual(tresc, dane)


def _konto(nazwa, *, personel, katalog):
    uzytkownik = get_user_model().objects.create_user(
        nazwa,
        password="haslo-testowe-k05",
    )
    if personel:
        uzytkownik.is_staff = True
        uzytkownik.save(update_fields=["is_staff"])
    if katalog:
        uzytkownik.user_permissions.set(
            Permission.objects.filter(content_type__app_label="catalog")
        )
    return uzytkownik


def _formset(prefix, wiersze):
    dane = {
        f"{prefix}-TOTAL_FORMS": str(len(wiersze)),
        f"{prefix}-INITIAL_FORMS": "0",
        f"{prefix}-MIN_NUM_FORMS": "0",
        f"{prefix}-MAX_NUM_FORMS": "1000",
    }
    for indeks, pola in enumerate(wiersze):
        dane[f"{prefix}-{indeks}-id"] = ""
        for klucz, wartosc in pola.items():
            dane[f"{prefix}-{indeks}-{klucz}"] = wartosc
    return dane


class AdminKataloguTests(TestCase):
    def setUp(self):
        self.katalog_mediow = tempfile.TemporaryDirectory()
        self.addCleanup(self.katalog_mediow.cleanup)
        nadpisanie = override_settings(MEDIA_ROOT=self.katalog_mediow.name)
        nadpisanie.enable()
        self.addCleanup(nadpisanie.disable)
        self.personel = _konto("personel", personel=True, katalog=True)
        self.zwykly = _konto("widz", personel=False, katalog=False)
        self.personel_bez_uprawnien = _konto(
            "stazysta",
            personel=True,
            katalog=False,
        )
        self.superuser = get_user_model().objects.create_superuser(
            "szef",
            "szef@example.com",
            "haslo-testowe-k06a",
        )

    def _pliki_mediow(self):
        korzen = Path(self.katalog_mediow.name)
        return sorted(
            sciezka.relative_to(korzen).as_posix()
            for sciezka in korzen.rglob("*")
            if sciezka.is_file()
        )

    def test_personel_z_uprawnieniami_widzi_liste_filmow(self):
        zapisz_film("Latarnia")
        self.client.force_login(self.personel)

        odpowiedz = self.client.get(reverse("admin:catalog_film_changelist"))

        self.assertEqual(odpowiedz.status_code, 200)
        self.assertContains(odpowiedz, "Latarnia")

    def test_zwykly_uzytkownik_nie_wchodzi_do_admina_katalogu(self):
        zapisz_film("Latarnia")
        self.client.force_login(self.zwykly)

        for nazwa in ("admin:catalog_film_changelist", "admin:catalog_film_add"):
            with self.subTest(nazwa=nazwa):
                odpowiedz = self.client.get(reverse(nazwa))
                self.assertEqual(odpowiedz.status_code, 302)
                self.assertIn("/admin/login/", odpowiedz.url)
                self.assertNotContains(odpowiedz, "Latarnia", status_code=302)

    def test_personel_bez_uprawnien_katalogu_dostaje_odmowe(self):
        zapisz_film("Latarnia")
        self.client.force_login(self.personel_bez_uprawnien)

        odpowiedz = self.client.get(reverse("admin:catalog_film_changelist"))

        self.assertEqual(odpowiedz.status_code, 403)
        self.assertNotContains(odpowiedz, "Latarnia", status_code=403)

    def test_wyszukiwanie_filmu_po_tytule_zostawia_tylko_pasujacy_rekord(self):
        zapisz_film("Latarnia")
        zapisz_film("Most")
        self.client.force_login(self.personel)

        odpowiedz = self.client.get(
            reverse("admin:catalog_film_changelist"),
            {"q": "Latarnia"},
        )

        self.assertContains(odpowiedz, "Latarnia")
        self.assertNotContains(odpowiedz, "Most")

    def test_filtr_gatunku_zostawia_tylko_pasujacy_film(self):
        dramat = Gatunek.objects.get(nazwa="Dramat")
        komedia = Gatunek.objects.get(nazwa="Komedia")
        latarnia = zapisz_film("Latarnia")
        latarnia.gatunki.add(dramat)
        most = zapisz_film("Most")
        most.gatunki.add(komedia)
        self.client.force_login(self.personel)

        odpowiedz = self.client.get(
            reverse("admin:catalog_film_changelist"),
            {"gatunki__id__exact": dramat.pk},
        )

        self.assertContains(odpowiedz, "Latarnia")
        self.assertNotContains(odpowiedz, "Most")

    def test_lista_filmow_pokazuje_czas_trwania_z_jednostka(self):
        zapisz_film("Latarnia")
        krotki = zapisz_film("Most")
        krotki.czas_trwania_minut = 95
        krotki.save(update_fields=["czas_trwania_minut"])
        self.client.force_login(self.personel)

        odpowiedz = self.client.get(reverse("admin:catalog_film_changelist"))

        self.assertContains(odpowiedz, "Czas trwania")
        self.assertContains(odpowiedz, "120 min")
        self.assertContains(odpowiedz, "95 min")

    def test_wyszukiwanie_aktora_po_imieniu_i_nazwisku(self):
        Aktor.objects.create(imie_nazwisko="Anna Kowalska")
        Aktor.objects.create(imie_nazwisko="Piotr Nowak")
        self.client.force_login(self.personel)
        adres = reverse("admin:catalog_aktor_changelist")

        po_nazwisku = self.client.get(adres, {"q": "Kowalska"})
        self.assertContains(po_nazwisku, "Anna Kowalska")
        self.assertNotContains(po_nazwisku, "Piotr Nowak")

        po_imieniu = self.client.get(adres, {"q": "Piotr"})
        self.assertContains(po_imieniu, "Piotr Nowak")
        self.assertNotContains(po_imieniu, "Anna Kowalska")

    def test_wyszukiwanie_rezysera_po_imieniu_i_nazwisku(self):
        Rezyser.objects.create(imie_nazwisko="Anna Kowalska")
        Rezyser.objects.create(imie_nazwisko="Piotr Nowak")
        self.client.force_login(self.personel)
        adres = reverse("admin:catalog_rezyser_changelist")

        po_nazwisku = self.client.get(adres, {"q": "Kowalska"})
        self.assertContains(po_nazwisku, "Anna Kowalska")
        self.assertNotContains(po_nazwisku, "Piotr Nowak")

        po_imieniu = self.client.get(adres, {"q": "Piotr"})
        self.assertContains(po_imieniu, "Piotr Nowak")
        self.assertNotContains(po_imieniu, "Anna Kowalska")

    def test_formularz_filmu_edytuje_relacje_tylko_przez_inline(self):
        self.client.force_login(self.personel)

        odpowiedz = self.client.get(reverse("admin:catalog_film_add"))

        self.assertEqual(odpowiedz.status_code, 200)
        self.assertNotContains(odpowiedz, 'name="aktorzy"')
        self.assertNotContains(odpowiedz, 'name="rezyserzy"')
        self.assertNotContains(odpowiedz, 'name="gatunki"')
        self.assertContains(odpowiedz, 'name="Film_aktorzy-0-aktor"')
        self.assertContains(odpowiedz, 'name="Film_rezyserzy-0-rezyser"')
        self.assertContains(odpowiedz, 'name="Film_gatunki-0-gatunek"')

    def test_zapis_filmu_przez_admin_przypisuje_relacje_i_plakat(self):
        aktor = Aktor.objects.create(imie_nazwisko="Anna Kowalska")
        rezyser = Rezyser.objects.create(imie_nazwisko="Adam Lis")
        gatunek = Gatunek.objects.get(nazwa="Dramat")
        dane_obrazu = _bajty_png()
        self.client.force_login(self.personel)
        dane = {
            "tytul": "Latarnia",
            "opis": "Opis filmu.",
            "data_premiery": "2026-01-15",
            "czas_trwania_minut": "120",
            "zwiastun_url": "",
            "plakat": _plik("afisz.png", dane_obrazu, "image/png"),
            "_save": "Zapisz",
        }
        dane.update(_formset("Film_aktorzy", [{"aktor": str(aktor.pk)}]))
        dane.update(_formset("Film_rezyserzy", [{"rezyser": str(rezyser.pk)}]))
        dane.update(_formset("Film_gatunki", [{"gatunek": str(gatunek.pk)}]))

        odpowiedz = self.client.post(reverse("admin:catalog_film_add"), dane)

        self.assertRedirects(odpowiedz, reverse("admin:catalog_film_changelist"))
        film = Film.objects.get()
        self.assertEqual(list(film.aktorzy.all()), [aktor])
        self.assertEqual(list(film.rezyserzy.all()), [rezyser])
        self.assertEqual(list(film.gatunki.all()), [gatunek])
        self.assertEqual(film.plakat.name, "plakaty/afisz.png")
        self.assertEqual(
            (Path(self.katalog_mediow.name) / film.plakat.name).read_bytes(),
            dane_obrazu,
        )

    def test_admin_odrzuca_wadliwy_plakat(self):
        self.client.force_login(self.personel)
        dane = {
            "tytul": "Latarnia",
            "opis": "Opis filmu.",
            "data_premiery": "2026-01-15",
            "czas_trwania_minut": "120",
            "zwiastun_url": "",
            "plakat": _plik("udawany.jpg", _bajty_gif(), "image/jpeg"),
            "_save": "Zapisz",
        }
        dane.update(_formset("Film_aktorzy", []))
        dane.update(_formset("Film_rezyserzy", []))
        dane.update(_formset("Film_gatunki", []))

        odpowiedz = self.client.post(reverse("admin:catalog_film_add"), dane)

        self.assertEqual(odpowiedz.status_code, 200)
        self.assertContains(odpowiedz, "Dozwolone są tylko pliki JPEG i PNG.")
        self.assertEqual(Film.objects.count(), 0)
        self.assertEqual(self._pliki_mediow(), [])

    def test_admin_zapisuje_osobe_bez_zdjecia(self):
        self.client.force_login(self.personel)

        aktor = self.client.post(
            reverse("admin:catalog_aktor_add"),
            {"imie_nazwisko": "Ewa Maj", "_save": "Zapisz"},
        )
        rezyser = self.client.post(
            reverse("admin:catalog_rezyser_add"),
            {"imie_nazwisko": "Adam Lis", "_save": "Zapisz"},
        )

        self.assertRedirects(aktor, reverse("admin:catalog_aktor_changelist"))
        self.assertRedirects(rezyser, reverse("admin:catalog_rezyser_changelist"))
        self.assertFalse(Aktor.objects.get(imie_nazwisko="Ewa Maj").zdjecie)
        self.assertFalse(Rezyser.objects.get(imie_nazwisko="Adam Lis").zdjecie)
        self.assertEqual(self._pliki_mediow(), [])

    def test_admin_zapisuje_film_bez_plakatu(self):
        self.client.force_login(self.personel)
        dane = {
            "tytul": "Bez afisza",
            "opis": "Opis filmu.",
            "data_premiery": "2026-01-15",
            "czas_trwania_minut": "90",
            "zwiastun_url": "",
            "_save": "Zapisz",
        }
        dane.update(_formset("Film_aktorzy", []))
        dane.update(_formset("Film_rezyserzy", []))
        dane.update(_formset("Film_gatunki", []))

        odpowiedz = self.client.post(reverse("admin:catalog_film_add"), dane)

        self.assertRedirects(odpowiedz, reverse("admin:catalog_film_changelist"))
        film = Film.objects.get(tytul="Bez afisza")
        self.assertFalse(film.plakat)
        self.assertEqual(self._pliki_mediow(), [])

    def test_personel_przypisuje_dwa_gatunki_i_usuwa_jedno(self):
        dramat = Gatunek.objects.get(nazwa="Dramat")
        komedia = Gatunek.objects.get(nazwa="Komedia")
        self.client.force_login(self.personel)
        dane = {
            "tytul": "Dwa gatunki",
            "opis": "Opis filmu.",
            "data_premiery": "2026-01-15",
            "czas_trwania_minut": "100",
            "zwiastun_url": "",
            "_save": "Zapisz",
        }
        dane.update(_formset("Film_aktorzy", []))
        dane.update(_formset("Film_rezyserzy", []))
        dane.update(
            _formset(
                "Film_gatunki",
                [
                    {"gatunek": str(dramat.pk)},
                    {"gatunek": str(komedia.pk)},
                ],
            )
        )

        odpowiedz = self.client.post(reverse("admin:catalog_film_add"), dane)

        self.assertRedirects(odpowiedz, reverse("admin:catalog_film_changelist"))
        film = Film.objects.get(tytul="Dwa gatunki")
        self.assertCountEqual(list(film.gatunki.all()), [dramat, komedia])
        self.assertEqual(Gatunek.objects.count(), len(SLOWNIK_GATUNKOW))

        wiersze = list(film.gatunki.through.objects.filter(film=film).order_by("pk"))
        usuwany, zostaje = wiersze
        edycja = {
            "tytul": film.tytul,
            "opis": film.opis,
            "data_premiery": "2026-01-15",
            "czas_trwania_minut": film.czas_trwania_minut,
            "zwiastun_url": "",
            "_save": "Zapisz",
            "Film_gatunki-TOTAL_FORMS": "2",
            "Film_gatunki-INITIAL_FORMS": "2",
            "Film_gatunki-MIN_NUM_FORMS": "0",
            "Film_gatunki-MAX_NUM_FORMS": "1000",
            "Film_gatunki-0-id": str(usuwany.pk),
            "Film_gatunki-0-gatunek": str(usuwany.gatunek_id),
            "Film_gatunki-0-DELETE": "on",
            "Film_gatunki-1-id": str(zostaje.pk),
            "Film_gatunki-1-gatunek": str(zostaje.gatunek_id),
        }
        edycja.update(_formset("Film_aktorzy", []))
        edycja.update(_formset("Film_rezyserzy", []))

        odpowiedz = self.client.post(
            reverse("admin:catalog_film_change", args=[film.pk]),
            edycja,
        )

        self.assertRedirects(odpowiedz, reverse("admin:catalog_film_changelist"))
        self.assertEqual(
            list(Film.objects.get(pk=film.pk).gatunki.all()),
            [Gatunek.objects.get(pk=zostaje.gatunek_id)],
        )
        self.assertEqual(Gatunek.objects.count(), len(SLOWNIK_GATUNKOW))

    def test_superuser_przypisuje_dwa_gatunki_przez_inline(self):
        dramat = Gatunek.objects.get(nazwa="Dramat")
        horror = Gatunek.objects.get(nazwa="Horror")
        self.client.force_login(self.superuser)
        dane = {
            "tytul": "Seans superusera",
            "opis": "Opis filmu.",
            "data_premiery": "2026-02-01",
            "czas_trwania_minut": "110",
            "zwiastun_url": "",
            "_save": "Zapisz",
        }
        dane.update(_formset("Film_aktorzy", []))
        dane.update(_formset("Film_rezyserzy", []))
        dane.update(
            _formset(
                "Film_gatunki",
                [
                    {"gatunek": str(dramat.pk)},
                    {"gatunek": str(horror.pk)},
                ],
            )
        )

        odpowiedz = self.client.post(reverse("admin:catalog_film_add"), dane)

        self.assertRedirects(odpowiedz, reverse("admin:catalog_film_changelist"))
        film = Film.objects.get(tytul="Seans superusera")
        self.assertCountEqual(list(film.gatunki.all()), [dramat, horror])
        self.assertEqual(Gatunek.objects.count(), len(SLOWNIK_GATUNKOW))

    def test_admin_i_superuser_nie_moga_zmieniac_slownika(self):
        dramat = Gatunek.objects.get(nazwa="Dramat")
        with self.assertRaises(NoReverseMatch):
            reverse("admin:catalog_gatunek_changelist")
        adresy = (
            "/admin/catalog/gatunek/",
            "/admin/catalog/gatunek/add/",
            f"/admin/catalog/gatunek/{dramat.pk}/change/",
            f"/admin/catalog/gatunek/{dramat.pk}/delete/",
        )
        for uzytkownik in (self.personel, self.superuser):
            self.client.force_login(uzytkownik)
            for adres in adresy:
                with self.subTest(uzytkownik=uzytkownik.username, adres=adres):
                    self.assertEqual(self.client.get(adres).status_code, 404)
            dopisanie = self.client.post(
                "/admin/catalog/gatunek/add/",
                {"nazwa": "Western", "_save": "Zapisz"},
            )
            self.assertEqual(dopisanie.status_code, 404)
            indeks = self.client.get("/admin/")
            self.assertEqual(indeks.status_code, 200)
            self.assertNotContains(indeks, "/admin/catalog/gatunek/")
        self.assertCountEqual(
            list(Gatunek.objects.values_list("nazwa", flat=True)),
            SLOWNIK_GATUNKOW,
        )

    def test_admin_edycja_bez_nowego_pliku_zachowuje_obraz(self):
        dane_obrazu = _bajty_jpeg()
        film = _obiekt_z_obrazem(
            Film,
            "plakat",
            "oryginal.jpg",
            dane_obrazu,
            "image/jpeg",
        )
        film.full_clean()
        film.save()
        self.client.force_login(self.personel)
        dane = {
            "tytul": "Nowy tytuł",
            "opis": film.opis,
            "data_premiery": "2026-01-15",
            "czas_trwania_minut": film.czas_trwania_minut,
            "zwiastun_url": "",
            "_save": "Zapisz",
        }
        dane.update(_formset("Film_aktorzy", []))
        dane.update(_formset("Film_rezyserzy", []))
        dane.update(_formset("Film_gatunki", []))

        odpowiedz = self.client.post(
            reverse("admin:catalog_film_change", args=[film.pk]),
            dane,
        )

        self.assertRedirects(odpowiedz, reverse("admin:catalog_film_changelist"))
        zapisany = Film.objects.get(pk=film.pk)
        self.assertEqual(zapisany.tytul, "Nowy tytuł")
        self.assertEqual(zapisany.plakat.name, "plakaty/oryginal.jpg")
        self.assertEqual(
            (Path(self.katalog_mediow.name) / zapisany.plakat.name).read_bytes(),
            dane_obrazu,
        )

    def test_personel_z_wylacznymi_uprawnieniami_katalogu_nie_ma_dostepu_do_seansow_ani_rezerwacji(
        self,
    ):
        self.client.force_login(self.personel)

        for adres in ("/admin/repertoire/seans/", "/admin/reservations/rezerwacja/"):
            with self.subTest(adres=adres):
                odpowiedz = self.client.get(adres)
                self.assertIn(odpowiedz.status_code, (403, 404))
