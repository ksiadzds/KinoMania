# KinoMania

Lokalny monolit Django dla serwisu repertuaru kina. Ta konfiguracja obejmuje środowisko Pythona, projekt Django, połączenie z PostgreSQL i lokalny katalog mediów.

## Wersje sprawdzone w tym środowisku

| Element | Wersja |
|---|---|
| Python | 3.12.13 |
| Django | 6.1.3 |
| PostgreSQL | 17.11 (Homebrew) |
| Adapter | psycopg 3.3.9, pakiet `psycopg[binary]` |

Django 6.1 działa z Pythonem 3.12 lub nowszym i z PostgreSQL 15 lub nowszym. Dokumentacja Django zaleca adapter psycopg 3.

## Odtworzenie konfiguracji

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Wpisz wygenerowany klucz jako `SECRET_KEY` w pliku `.env`. Git ignoruje `.env`. W repozytorium zostaje tylko `.env.example` z wartościami przykładowymi.

Na tym komputerze PostgreSQL 17 nasłuchuje na gnieździe w `/tmp`, port 5432. Lokalne połączenie używa konta systemu operacyjnego i uwierzytelnienia gniazda. W `.env` hasło, host i port zostają puste:

```text
DB_NAME=kinomania
DB_USER=<nazwa użytkownika systemu>
DB_PASSWORD=
DB_HOST=
DB_PORT=
```

Utworzenie bazy i uruchomienie projektu:

```bash
createdb kinomania
python manage.py migrate
python manage.py check
```

`migrate` zakłada tabele wbudowane Django: konta, sesje i panel administracyjny.

## Media

`MEDIA_URL` ma wartość `media/`, a pliki trafiają do katalogu `media/` w korzeniu repozytorium. Katalog jest wpisany w `.gitignore`. Przy `DEBUG=True` aplikacja serwuje te pliki z `config/urls.py`.
