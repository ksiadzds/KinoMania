# KinoMania — changelog zaakceptowanych przyrostów

Ten plik opisuje końcowy stan przyrostów po wyraźnej akceptacji użytkownika.
Każdy przyrost ma jeden wpis. Przy kolejnej akceptacji tego samego ID uaktualnij
istniejący wpis i zachowaj wcześniejsze.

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
