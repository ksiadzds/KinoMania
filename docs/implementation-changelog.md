# KinoMania — changelog zaakceptowanych przyrostów

Ten plik opisuje końcowy stan przyrostów po wyraźnej akceptacji użytkownika.
Każdy przyrost ma jeden wpis. Przy kolejnej akceptacji tego samego ID uaktualnij
istniejący wpis i zachowaj wcześniejsze.

Od K01 pod nagłówkiem przyrostu podawaj numer taga Git nadanego temu przyrostowi,
w formacie `v0.x.y`. Dopisz go po utworzeniu taga. Nie uzupełniaj numeru wstecz
przy przyrostach, które taga nie dostały.

Pokrycie kursu jest w `docs/course-coverage-changelog.md`.

## K00 — Konfiguracja projektu

**Data akceptacji:** 2026-11-15
**Branch:** `feat/K00-project-setup`

### Co działa

- Projekt Django uruchamia się z pakietu `config`.
- Aplikacja łączy się z lokalną bazą PostgreSQL `kinomania`.
- Media są lokalne. `MEDIA_URL` ma wartość `media/`, a pliki trafiają do katalogu `media/` w korzeniu repozytorium. Przy `DEBUG=True` serwuje je `config/urls.py`.
- Migracje wbudowane Django są zastosowane: konta, sesje, panel administracyjny i typy treści.
- Sekrety są w lokalnym pliku `.env`. W repozytorium zostaje `.env.example` z wartościami przykładowymi. `.gitignore` pomija `.env`, `.venv/` i `media/`.

### Decyzje i wersje

- Python 3.12.13
- Django 6.1.3
- PostgreSQL 17.11
- Adapter psycopg 3.3.9, pakiet `psycopg[binary]`
- Manifest K00: Django i psycopg
- `LANGUAGE_CODE` = `pl`, `TIME_ZONE` = `Europe/Warsaw`
- Lokalne połączenie z PostgreSQL używa gniazda systemowego i konta systemu operacyjnego. Host, port i hasło w lokalnym `.env` są puste.

### Pliki

Nowe:

- `config/` — `__init__.py`, `asgi.py`, `settings.py`, `urls.py`, `wsgi.py`
- `manage.py`
- `requirements.txt`
- `.python-version`
- `.env.example`

Zmienione:

- `README.md`
- `docs/course-coverage-changelog.md`

`.gitignore` w tym przyroście pozostał bez zmian.

### Weryfikacja

Kontrole Groka:

- `python manage.py migrate` — zastosowane migracje `admin`, `auth`, `contenttypes` i `sessions`.
- Połączenie przez Django: `connection.vendor` = `postgresql`, kursor `SELECT 1` zwrócił `1`, moduł sterownika `psycopg`.

Po zmianie nazwy pakietu użytkownik ręcznie uruchomił `python manage.py check`. Wynik: `System check identified no issues (0 silenced).`

Ograniczenia: `grok inspect` nie był powtarzany. Obowiązuje wcześniejszy wynik Grok 1.0.77: instrukcja główna oraz reguły backend, frontend, shared i testing, bez plików `.mdc`. Ten przyrost nie obejmuje testów automatycznych.

### Poprawki po przeglądzie

Pakiet Django zmieniono z `kinomania/` na `config/`. Zaktualizowane zostały odwołania w `manage.py`, plikach pakietu `config/`, `README.md` i `docs/course-coverage-changelog.md`. Nazwa bazy `kinomania` została taka sama.

### Pokrycie kursu

`docs/course-coverage-changelog.md`, przyrost K00.

## K01 — Modele katalogu

**Data akceptacji:** 2026-11-16
**Branch:** `feat/K01-catalog-models`
**Tag:** `v0.2.0`

### Co działa

- Aplikacja `catalog` jest zarejestrowana w `INSTALLED_APPS`.
- Modele `Film`, `Aktor`, `Rezyser` i `Gatunek` zapisują się i odczytują przez ORM.
- Film ma trzy relacje ManyToMany: aktorzy, reżyserzy i gatunki. Django tworzy automatyczne tabele `catalog_film_aktorzy`, `catalog_film_rezyserzy` i `catalog_film_gatunki`.
- `Film.opis` jest wymagany. `full_clean()` odrzuca pusty opis.
- `Film.czas_trwania_minut` równy 1 przechodzi `full_clean()`. Wartości 0 i −1 są odrzucane przez walidację modelu.
- Brak plakatu nie przechodzi `full_clean()`. Film bez zwiastuna przechodzi walidację. Aktor i reżyser przechodzą walidację bez zdjęcia.
- Drugi gatunek o nazwie `Dramat` narusza unikalność bazy. `Dramat` i `dramat` mogą współistnieć.

### Decyzje i wersje

- Python 3.12.13, Django 6.1.3, PostgreSQL i psycopg 3.3.9 bez zmian względem K00.
- Pillow 13.0.0. `ImageField` wymaga tej biblioteki przy `manage.py check`. Walidacja JPEG/PNG i limit 5 MB pozostają w K04.
- Długości pól: tytuł oraz imię i nazwisko 200, nazwa gatunku 100, URL zwiastuna 200, ścieżka obrazu 255.
- Katalogi plików: `plakaty/`, `aktorzy/`, `rezyserzy/`.
- Klucz główny to domyślny `BigAutoField`.
- Relacje ManyToMany mają `blank=True` i `related_name="filmy"`.
- Dodatniość czasu trwania sprawdza `MinValueValidator(1)` przy `full_clean()`. Migracja nie dodaje ograniczenia `CHECK`.
- Opcjonalne zdjęcie ma `blank=True` i kolumnę `NOT NULL`. Brak pliku zapisuje się jako pusty ciąg.
- `Gatunek.nazwa` ma `unique=True` bez normalizacji wielkości liter.

### Pliki

Nowe:

- `catalog/__init__.py`
- `catalog/apps.py`
- `catalog/models.py`
- `catalog/tests.py`
- `catalog/migrations/__init__.py`
- `catalog/migrations/0001_initial.py`

Zmienione:

- `config/settings.py`
- `requirements.txt`
- `docs/course-coverage-changelog.md`
- `README.md`

### Weryfikacja

- `python manage.py makemigrations catalog` — utworzono `catalog/migrations/0001_initial.py`.
- `python manage.py check` — `System check identified no issues (0 silenced)`.
- `python manage.py makemigrations --check --dry-run` — `No changes detected`.
- `python manage.py sqlmigrate catalog 0001` — trzy automatyczne tabele M2M i `UNIQUE` na `catalog_gatunek.nazwa`.
- `python manage.py test catalog -v 2` — 15 testów, wynik OK. Migracja `catalog.0001_initial` została zastosowana na bazie `test_kinomania`.

Pominięte: walidacja formatu i rozmiaru obrazów oraz testy przesyłania plików. Należą do K04.

### Poprawki po przeglądzie

Po akceptacji dopisano w tym wpisie tag `v0.2.0` oraz uzupełniono `README.md` o Pillow i uruchamianie testów.

### Pokrycie kursu

`docs/course-coverage-changelog.md`, przyrost K01.
