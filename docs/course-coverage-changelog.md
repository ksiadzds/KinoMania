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