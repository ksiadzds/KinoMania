# KinoMania — changelog pokrycia materiałami kursu

Ten changelog opisuje mechanizmy i technologie faktycznie dodane lub zmienione
w kolejnych przyrostach. Nie jest listą planowanych funkcji.

Odniesienia do lekcji muszą pochodzić z `.ai/course-coverage-map.md`.
Nie dopisuj zagadnień na podstawie planu przyrostu, jeśli nie ma ich w rzeczywistym diffie.

## Przyrost K00 — Konfiguracja projektu

**Status:** ukończony
**Data:** 2026-11-15

| Zmiana w kodzie i lokalizacja | Faktycznie użyty mechanizm | Lekcja i strona | Pokrycie | Uwagi |
|---|---|---|---|---|
| `config/settings.py` — `DATABASES` z silnikiem `django.db.backends.postgresql` i parametrami ze środowiska | PostgreSQL z Django | L19, s. 4; także L18 i L32 | A | `connection.vendor` = `postgresql`, kursor Django `SELECT 1` zwrócił `1`. |
| `requirements.txt` — `psycopg[binary]==3.3.9` | adapter psycopg 3 | — | D | Mapa potwierdza PostgreSQL z Django, bez nazwy adaptera. Sterownik użyty przy połączeniu to moduł `psycopg`. |
| `config/settings.py` — `MEDIA_URL`, `MEDIA_ROOT`; `config/urls.py` — serwowanie przy `DEBUG` | lokalna obsługa mediów | L23, s. 7 i 12 | A | Obejmuje ścieżkę i serwowanie plików. W tym diffie brak `ImageField`. |
| `config/settings.py` — `TIME_ZONE = Europe/Warsaw` | strefa `Europe/Warsaw` | projekt L28, s. 10 | B | Samo ustawienie strefy. |
| `manage.py`, pakiet `config`, `requirements.txt` — `Django==6.1.3` | szkielet projektu Django | — | D | Wpis mapy o Django opisuje modele, ORM i migracje. Ten diff ich nie zawiera. |
| `config/settings.py` — `LANGUAGE_CODE = pl` | język interfejsu | — | D | Brak wpisu mapy. |
| `.env.example`, wczytywanie `.env` w `config/settings.py`, reguły w `.gitignore` | sekrety poza Gitem i środowisko wirtualne | — | D | Brak wpisu mapy. `.gitignore` pochodzi z `main` i w K00 pozostał bez zmian. |

### Weryfikacja

- Uruchomione: `.venv/bin/python manage.py check` — `System check identified no issues (0 silenced)`.
- Uruchomione: połączenie przez Django — `connection.vendor` = `postgresql`, `SELECT 1` = `1`, moduł sterownika `psycopg`.
- Uruchomione: `.venv/bin/python manage.py migrate` — migracje `admin`, `auth`, `contenttypes`, `sessions`.
- Uruchomione: `git check-ignore` — `.env`, `.venv/` i `media/` są ignorowane, `.env.example` jest widoczny dla Gita. Skan plików poza `.env` nie znalazł lokalnego klucza.
- Pominięte: ponowne `grok inspect`. Pliki instrukcji są tym samym commitem co wcześniejszy wynik Grok 1.0.77: instrukcja główna oraz reguły backend, frontend, shared i testing, bez plików `.mdc`.
- Pominięte: testy automatyczne. Odbiór K00 opiera się na `check` i połączeniu z PostgreSQL.

### Poza potwierdzonym zakresem kursu

- Brak.

### Niepotwierdzone

- Adapter psycopg 3, szkielet projektu Django, `LANGUAGE_CODE`, plik `.env` i środowisko wirtualne — kategoria D w tabeli.

## Przyrost K01 — Modele katalogu

**Status:** ukończony
**Data:** 2026-11-16

| Zmiana w kodzie i lokalizacja | Faktycznie użyty mechanizm | Lekcja i strona | Pokrycie | Uwagi |
|---|---|---|---|---|
| `catalog/models.py` — `Film`, `Aktor`, `Rezyser`, `Gatunek`; `catalog/migrations/0001_initial.py`; `config/settings.py` — `catalog.apps.CatalogConfig` | Django, modele, relacje ORM i migracje | L19, s. 6 i 10; L20, s. 7 i 15; L22, s. 2–3; projekt L28, s. 10 | A | Trzy automatyczne tabele M2M: `catalog_film_aktorzy`, `catalog_film_rezyserzy`, `catalog_film_gatunki`. `Gatunek.nazwa` ma `unique=True`. |
| `catalog/models.py` — `Film.plakat`, `Aktor.zdjecie`, `Rezyser.zdjecie` | `ImageField` | L23, s. 7 i 12; wymaganie wspólne L28, s. 9 | A | Pole i wymagalność: plakat wymagany przy `full_clean()`, zdjęcia z `blank=True`. Bez walidacji JPEG/PNG i limitu 5 MB. |
| `catalog/tests.py` — testy zapisu, relacji i walidacji | testy podstawowych funkcji | wymaganie wspólne L28, s. 8; przypomnienie L28, s. 15 | A | 15 testów aplikacji `catalog`, wynik OK. |
| `catalog/tests.py` — `django.test.TestCase` | `TestCase` | brak potwierdzonego przykładu w lekcjach 1–34 | C | Mapa wprost nie przypisuje `TestCase` do kursu. |
| `catalog/models.py` — `MinValueValidator(1)` na `czas_trwania_minut` | walidator pola modelu | — | D | Mapa obejmuje modele, ale nie wymienia `MinValueValidator` ani `full_clean`. |
| `requirements.txt` — `Pillow==13.0.0` | biblioteka Pillow | — | D | Mapa potwierdza `ImageField`, bez nazwy Pillow. `manage.py check` przy `ImageField` kończy się błędem `fields.E210`, gdy Pillow nie jest zainstalowane. |

### Weryfikacja

- Uruchomione: `./venv/bin/python manage.py makemigrations catalog` — utworzono `catalog/migrations/0001_initial.py`.
- Uruchomione: `./venv/bin/python manage.py check` — `System check identified no issues (0 silenced)`.
- Uruchomione: `./venv/bin/python manage.py makemigrations --check --dry-run` — `No changes detected`.
- Uruchomione: `./venv/bin/python manage.py sqlmigrate catalog 0001` — tabele `catalog_film_aktorzy`, `catalog_film_rezyserzy`, `catalog_film_gatunki` oraz `UNIQUE` na `catalog_gatunek.nazwa`. Brak `CHECK` dla `czas_trwania_minut`.
- Uruchomione: `./venv/bin/python manage.py test catalog -v 2` — 15 testów, `OK`. Na bazie `test_kinomania` zastosowano `catalog.0001_initial`, potem baza testowa została usunięta.
- Pominięte: walidacja JPEG/PNG, limit 5 MB i testy przesyłania plików. Należą do K04.
- Pominięte: przegląd w przeglądarce. Przyrost nie zmienia ekranu.

### Poza potwierdzonym zakresem kursu

- `django.test.TestCase` — kategoria C w tabeli.

### Niepotwierdzone

- `MinValueValidator` i Pillow — kategoria D w tabeli.
