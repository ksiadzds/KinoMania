# KinoMania — mapa plików i odpowiedzialności

Dokument powstał z przejścia przez kod przed prezentacją. Dla każdej funkcjonalności podaje pliki, za co odpowiadają, oraz kluczowe funkcje i fragmenty. Ścieżki są względem głównego katalogu repozytorium.

Pokrewne dokumenty: [diagram bazy](diagram-bazy.md), [przewodnik po projekcie](project-guide.md), [kluczowe fragmenty do prezentacji](prezentacja-kod.md).

## Spis funkcjonalności

1. [Konfiguracja](#1-konfiguracja)
2. [Konta: rejestracja, logowanie, wylogowanie](#2-konta-rejestracja-logowanie-wylogowanie)
3. [Moje rezerwacje](#3-moje-rezerwacje)
4. [Rezerwacja miejsc](#4-rezerwacja-miejsc)
5. [Repertuar i filtry](#5-repertuar-i-filtry)
6. [Harmonogram seansów i blokada](#6-harmonogram-seansów-i-blokada)
7. [Modele danych](#7-modele-danych)
8. [Katalog filmów i strona filmu](#8-katalog-filmów-i-strona-filmu)
9. [Publiczne API i Swagger](#9-publiczne-api-i-swagger)
10. [Seeder (dane testowe)](#10-seeder-dane-testowe)
11. [Panel administracyjny](#11-panel-administracyjny)
12. [Testy](#12-testy)

## 1. Konfiguracja

| Plik | Za co odpowiada | Kluczowe elementy |
|---|---|---|
| `config/settings.py` | ustawienia projektu: baza z `.env`, aplikacje, DRF, OpenAPI, strefa czasu, media | `INSTALLED_APPS` (m.in. `rest_framework`, `drf_spectacular`), `AUTH_PASSWORD_VALIDATORS`, `LOGIN_URL`, `LOGIN_REDIRECT_URL`, `REST_FRAMEWORK`, `SPECTACULAR_SETTINGS`, `TIME_ZONE = "Europe/Warsaw"`, `MEDIA_ROOT` |
| `config/urls.py` | główny podział adresów | `/` (katalog), `repertuar/`, `api/v1/`, `api/schema/`, `api/docs/`, `rezerwacje/`, `konto/`, `admin/`; pliki mediów tylko przy `DEBUG` |
| `.env`, `.env.example` | sekrety i dane połączenia z PostgreSQL | `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `DB_*`; `.env` jest ignorowany przez Git |
| `requirements.txt` | zależności z przypiętymi wersjami | Django, psycopg, Pillow, Faker, DRF, drf-spectacular, python-dotenv |
| `templates/base.html` | wspólny szablon: nawigacja zależna od zalogowania, komunikaty Django | dziedziczą go wszystkie strony |
| `templates/403.html`, `404.html` | polskie strony błędów | |

## 2. Konta: rejestracja, logowanie, wylogowanie

| Plik | Za co odpowiada | Kluczowe elementy |
|---|---|---|
| `accounts/urls.py` | adresy kont pod `/konto/` | `rejestracja/`, `logowanie/`, `wylogowanie/`, `rezerwacje/` |
| `accounts/views.py` | widok rejestracji | `register`: `UserCreationForm`, `messages.success`, przekierowanie na logowanie; dekoratory `sensitive_post_parameters`, `never_cache` |
| (wbudowane Django) | logowanie i wylogowanie | `LoginView`, `LogoutView` skonfigurowane w `accounts/urls.py`; wylogowanie działa tylko przez POST |
| `accounts/templates/accounts/` | szablony | `register.html`, `login.html`, `logged_out.html` |
| `config/settings.py` | walidacja haseł i przekierowania | `AUTH_PASSWORD_VALIDATORS` (podobieństwo do loginu, długość, popularne hasła, same cyfry), `LOGIN_URL`, `LOGIN_REDIRECT_URL` |
| `accounts/tests.py` | testy kont | `RejestracjaTests`, `LogowanieTests`, `PowrotPrzezNextTests`, `CsrfIWylogowanieTests` |

Własnej walidacji rejestracji nie ma: całość to gotowe elementy Django (`UserCreationForm`).

## 3. Moje rezerwacje

| Plik | Za co odpowiada | Kluczowe elementy |
|---|---|---|
| `accounts/views.py` | lista własnych rezerwacji pod `/konto/rezerwacje/` | `moje_rezerwacje`: `login_required`, filtr po `request.user`, `select_related("seans__film")`, sortowanie od najnowszych; `csrf_exempt` + `require_http_methods(["GET", "HEAD"])` dają 405 dla innych metod |
| `repertoire/kwoty.py` | format kwoty | `formatuj_kwote`: grosze → `24,99 zł`, 0 → `Free` |
| `accounts/templates/accounts/moje_rezerwacje.html` | wygląd listy | film bez linku dla archiwum, pusty stan z linkiem do repertuaru |
| `accounts/test_rezerwacje.py` | testy | izolacja rezerwacji, 405 dla metod zapisu, liczba zapytań |

## 4. Rezerwacja miejsc

| Plik | Za co odpowiada | Kluczowe elementy |
|---|---|---|
| `reservations/urls.py` | adresy | `seans/<id>/` → `rezerwuj`, `<pk>/potwierdzenie/` → `potwierdzenie` |
| `reservations/views.py` | strona rezerwacji i potwierdzenie | `rezerwuj` (GET formularz, POST wywołuje `zarezerwuj`), `potwierdzenie` (tylko właściciel, inaczej 404), `_stan` (rozpoczęty / pełny / dostępny), `_pobierz_seans` |
| `reservations/forms.py` | walidacja formatu liczby miejsc | `FormularzRezerwacji`: `IntegerField` od 1 do granicy kolumny; nie sprawdza dostępności |
| `reservations/uslugi.py` | logika biznesowa | `zarezerwuj`: w jednej transakcji blokuje seans, liczy wolne miejsca i zapisuje rezerwację; błąd gdy seans rozpoczęty lub brak miejsc |
| `repertoire/zajetosc.py` | liczenie zajętości i blokada wiersza | `wyrazenie_zajetych_miejsc` (`Sum` + `Coalesce`), `seans_i_zajetosc_po_blokadzie` (`select_for_update`) |
| `reservations/models.py` | model rezerwacji | `Rezerwacja`, status, `CheckConstraint`, `kwota_grosze` |
| `reservations/templates/reservations/` | szablony | `rezerwuj.html` (formularz tylko w stanie „dostępny”), `potwierdzenie.html` |
| `reservations/tests.py`, `test_views.py` | testy | m.in. współbieżność (`WspolbiezneRezerwacjeTests`) |

## 5. Repertuar i filtry

| Plik | Za co odpowiada | Kluczowe elementy |
|---|---|---|
| `repertoire/urls.py` | adres `/repertuar/` | |
| `repertoire/views.py` | strona repertuaru | `repertuar` (formularz filtrów z GET, paginacja po 12 kart), `_strona` (zły numer strony to 404) |
| `repertoire/forms.py` | walidacja filtrów | `RepertuarFiltrForm` (data, tytuł, gatunek, dostępność, czas trwania), `FiltrDostepnosci`, `clean_genre` (jeden gatunek), `clean` (min ≤ max) |
| `repertoire/repertuar.py` | zapytania do bazy | `seanse_repertuaru` (filtry i zajętość), `filmy_repertuaru` (jedna karta na film), `seans_publiczny`, `_granice_dnia` |
| `repertoire/templates/repertoire/` | szablony | `repertuar.html`, `_karta_filmu.html`, `_paginacja.html` |
| `repertoire/test_views.py` | testy | sortowanie kart, filtry, liczba zapytań |

## 6. Harmonogram seansów i blokada

| Plik | Za co odpowiada | Kluczowe elementy |
|---|---|---|
| `repertoire/harmonogram.py` | zasady planowania seansów | `koniec_pokazu` (koniec liczony w UTC), `znajdz_kolizje` (nakładanie w tej samej sali, przedziały półotwarte), `sprawdz_seans`, `sprawdz_film` (zmiana długości i archiwizacja), `zablokuj_harmonogram` (`pg_advisory_xact_lock`), `zapisz_seans_w_harmonogramie` |
| `repertoire/admin.py` | użycie harmonogramu w Adminie | `SeansAdminForm.clean`: blokada, kontrola kolizji, ochrona pojemności |
| `catalog/admin.py` | użycie harmonogramu przy zmianie filmu | `FilmAdminForm`: kontrola zmiany czasu trwania i archiwizacji |
| `repertoire/test_harmonogram.py` | testy | kolizje, zmiana czasu, archiwum, współbieżność (`WspolbieznyHarmonogramTests`) |

Blokada jest jedna dla całego harmonogramu, bo pusta sala nie ma wiersza do zablokowania, a koniec pokazu jest wyliczany.

## 7. Modele danych

| Plik | Za co odpowiada | Kluczowe elementy |
|---|---|---|
| `catalog/models.py` | katalog | `Film`, `Aktor`, `Rezyser`, `Gatunek`; relacje wiele do wielu: `Film.aktorzy`, `Film.rezyserzy`, `Film.gatunki` |
| `repertoire/models.py` | seanse | `Seans` (sala 1–3, pojemność, cena w groszach), `czas_zakonczenia` |
| `reservations/models.py` | rezerwacje | `Rezerwacja`, `Status`, `kwota_grosze` |
| `catalog/validators.py` | walidacja obrazów | `validate_catalog_image`: JPEG/PNG do 5 MB |
| `catalog/migrations/0004_...py` | słownik gatunków | stała `NAZWY_GATUNKOW` (13 gatunków), `RunPython(utworz_slownik, usun_slownik)` |

Pełny diagram: [diagram-bazy.md](diagram-bazy.md).

## 8. Katalog filmów i strona filmu

| Plik | Za co odpowiada | Kluczowe elementy |
|---|---|---|
| `catalog/urls.py` | adresy | `/` → `strona_glowna`, `filmy/<id>/` → `film` |
| `catalog/views.py` | strona główna i szczegóły filmu | `strona_glowna`, `film` (film z archiwum daje 404) |
| `catalog/templates/catalog/` | szablony | `strona_glowna.html`, `film.html` (zwiastun, seanse, „Zarezerwuj”), `osoby.html` |
| `catalog/static/catalog/grafika-zastepcza.png` | wspólna grafika, gdy brak plakatu lub zdjęcia | |
| `catalog/test_views.py` | testy | media, archiwum, przyszłe seanse |

## 9. Publiczne API i Swagger

| Plik | Za co odpowiada | Kluczowe elementy |
|---|---|---|
| `repertoire/api_urls.py` | adresy API | `/api/v1/screenings/` i `/api/v1/screenings/<id>/` |
| `repertoire/api_views.py` | widoki tylko do odczytu | `ListaSeansow`, `SzczegolySeansu`, `PaginacjaSeansow` (zła strona to 400), `_identyfikator_seansu` |
| `repertoire/api_filtry.py` | ręczna walidacja parametrów | `odczytaj_filtry` (powtórzone parametry i złe wartości dają 400) |
| `repertoire/serializers.py` | kształt odpowiedzi JSON | serializery filmu i seansu, `available_seats`, `bookable`, `poster_url` |
| `repertoire/api_bledy.py` | jednolity format błędów | `obsluz_wyjatek`, `BladZapytania`; format `{"error": {"code", "message"}}` |
| `repertoire/api_negocjacja.py` | zawsze JSON | `NegocjacjaJson` ignoruje `Accept` i `format` |
| `repertoire/api_schema.py` | dokumentacja OpenAPI | `schemat_listy`, `schemat_szczegolow`, serializery błędów, `przygotuj_sciezki` (`seans_id` → `id`) |
| `config/settings.py`, `config/urls.py` | włączenie Swaggera | `DEFAULT_SCHEMA_CLASS`, `SPECTACULAR_SETTINGS`; `/api/schema/` i `/api/docs/` |
| `repertoire/test_api.py`, `test_api_szczegoly.py`, `test_openapi.py` | testy | lista, szczegóły, schemat |

## 10. Seeder (dane testowe)

| Plik | Za co odpowiada | Kluczowe elementy |
|---|---|---|
| `catalog/management/commands/seed_db.py` | komenda `python manage.py seed_db` | flagi `--reset` i `--yes`; `--yes` bez `--reset` to błąd |
| `catalog/seed.py` | cała logika generatora | `przygotuj_zestaw` (Faker `pl_PL`, stałe ziarno), `wypelnij_baze`, `zresetuj_baze`, `usun_dane_domenowe`, harmonogram slotów, rezerwacje demo |
| `catalog/test_seed.py` | testy | idempotencja, sale, archiwum, reset |

Konto `widz_demo` jest właścicielem rezerwacji demonstracyjnych i nie ma użytecznego hasła.

## 11. Panel administracyjny

| Plik | Za co odpowiada | Kluczowe elementy |
|---|---|---|
| `catalog/admin.py` | filmy, aktorzy, reżyserzy | `FilmAdmin` z inline'ami (`ObsadaInline`, `RezyserzyInline`, `GatunkiInline`), wyszukiwanie i filtry |
| `repertoire/admin.py` | seanse | `SeansAdmin`, `SeansAdminForm` (kolizje, pojemność), cena w złotych |
| `reservations/admin.py` | rezerwacje | `RezerwacjaAdmin`: tylko podgląd i anulowanie, bez dodawania i usuwania |

## 12. Testy

Uruchomienie: `python manage.py test` (wymaga PostgreSQL). Zestaw liczy 319 testów.

| Obszar | Pliki |
|---|---|
| konta | `accounts/tests.py`, `accounts/test_rezerwacje.py`, `accounts/test_urls.py` |
| katalog i seeder | `catalog/tests.py`, `catalog/test_views.py`, `catalog/test_seed.py` |
| repertuar, harmonogram, API | `repertoire/tests.py`, `test_views.py`, `test_harmonogram.py`, `test_api.py`, `test_api_szczegoly.py`, `test_openapi.py` |
| rezerwacje | `reservations/tests.py`, `test_views.py`, `test_admin_stronicowanie.py` |
