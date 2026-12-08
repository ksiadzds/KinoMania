# KinoMania

Aplikacja webowa do rezerwacji miejsc w kinie – projekt zaliczeniowy (Django + PostgreSQL).

Wersja: `v1.0.0`

## Opis i funkcje

KinoMania pokazuje repertoire kina, pozwala rezerwować miejsca na seanse i daje obsłudze panel do zarządzania danymi. Interfejs i komunikaty są po polsku (strefa czasowa `Europe/Warsaw`), ceny biletów są w złotych.

**Gość (bez logowania)**
- strona główna z paskiem „Teraz gramy”, repertuarem dnia (`?date=`, `?film=`) i kilkoma aktorami,
- lista filmów (filtry `?genre=` i `?actor=`) oraz szczegóły filmu z obsadą, reżyserami, gatunkami i seansami,
- lista aktorów („gwiazdy”),
- repertuar na wybrany dzień (`?date=`, `?film=`),
- rejestracja i logowanie.

**Użytkownik zalogowany**
- rezerwacja miejsc na seans (liczba miejsc sprawdzana względem pojemności sali i już zarezerwowanych miejsc),
- lista własnych rezerwacji z łączną ceną.

**Panel administratora (`/admin/`)**
- zarządzanie aktorami, reżyserami, gatunkami, filmami (z plakatem), salami, seansami i rezerwacjami,
- wyszukiwanie, filtry, seanse edytowane w formularzu filmu (inline), własne kolumny na listach (m.in. podgląd plakatu, zajęte miejsca),
- walidacja seansów: seans nie może zaczynać się w przeszłości (dla nowych seansów) i nie może kolidować z innym seansem w tej samej sali (wymagana przerwa 15 minut).

**API (REST, JWT)** – filmy, seanse na dany dzień i rezerwacje zalogowanego użytkownika; dokumentacja w Swaggerze (patrz niżej).

## Wymagania i wersje

- Python 3.12 (plik `.python-version`: 3.12.13),
- PostgreSQL (testy były uruchamiane na PostgreSQL 17; projekt nie wspiera SQLite),
- pakiety z `requirements.txt`:
  Django 6.1.3, psycopg[binary] 3.3.9, Pillow 13.0.0, Faker 40.54.0, djangorestframework 3.18.3, drf-spectacular 0.30.0, python-dotenv 1.2.4, djangorestframework-simplejwt 5.5.1, PyJWT 2.15.1.

## Instalacja i konfiguracja

1. Utwórz i aktywuj środowisko wirtualne, zainstaluj pakiety:

   ```bash
   python -m venv venv
   source venv/bin/activate        # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. Utwórz pustą bazę PostgreSQL (nazwa i użytkownik według własnego wyboru, np. `kinomania`).

3. Skopiuj `.env.example` do `.env` i uzupełnij wartości lokalnie (pliku `.env` nie dodawaj do repozytorium):

   | Zmienna | Znaczenie |
   |---|---|
   | `SECRET_KEY` | klucz Django (wymagana) |
   | `DEBUG` | `True` / `False` (domyślnie `False`; pliki z `media/` są serwowane tylko przy `True`) |
   | `ALLOWED_HOSTS` | lista hostów po przecinku (domyślnie `localhost,127.0.0.1`) |
   | `DB_NAME` | nazwa bazy (wymagana) |
   | `DB_USER` | użytkownik bazy (wymagana) |
   | `DB_PASSWORD` | hasło do bazy |
   | `DB_HOST` | host bazy (przykład w `.env.example`: `localhost`) |
   | `DB_PORT` | port bazy (przykład w `.env.example`: `5432`) |
   | `TMDB_ACCESS_TOKEN` lub `TMDB_API_KEY` | opcjonalne, tylko dla polecenia `update_from_tmdb` |

## Uruchomienie

```bash
python manage.py migrate        # tworzy tabele oraz sale 1–3 i słownik 13 gatunków
python manage.py seed_db        # dane przykładowe (Faker), bez fixtures
python manage.py runserver
```

Aplikacja działa pod `http://127.0.0.1:8000/`.

Dane przykładowe tworzy polecenie `seed_db` (Faker, język `pl_PL`, stały seed): aktorów, reżyserów, filmy, seanse od tygodnia wstecz do 14 dni naprzód i kilka rezerwacji. Polecenie najpierw czyści dane kina i rezerwacje; kont użytkowników nie usuwa. Pozostałe polecenia:

- `python manage.py clear_seed_db` – usuwa dane przykładowe,
- `python manage.py update_from_tmdb` – pobiera 10 filmów z TMDB (wymaga internetu i klucza TMDB w `.env`; dane z TMDB oznaczone są w stopce strony).

## Dane i obrazy z TMDB

Repozytorium nie zawiera danych, plakatów ani zdjęć z TMDB. Polecenie `update_from_tmdb` jest opcjonalne i pobiera je wyłącznie lokalnie (baza i katalog `media/`, ignorowany przez git). Korzystając z niego:

- używasz własnego klucza TMDB, wpisanego tylko do `.env`,
- akceptujesz [warunki API TMDB](https://www.themoviedb.org/api-terms-of-use): bez zgody TMDB wolno ich używać tylko niekomercyjnie,
- nie przechowujesz pobranych danych i obrazów dłużej niż 6 miesięcy (po tym czasie pobierz je ponownie albo usuń),
- nie publikujesz i nie udostępniasz zawartości `media/` ani zrzutów bazy z danymi z TMDB.

Logo i nota o TMDB są w stopce strony.

## Struktura projektu

- `accounts/` – rejestracja, „moje rezerwacje”, wylogowanie,
- `catalog/` – aktorzy, reżyserzy, gatunki i filmy (modele, strona główna, lista i szczegóły filmu, lista aktorów) oraz polecenia `seed_db`, `clear_seed_db`, `update_from_tmdb`,
- `repertoire/` – sale i seanse (czas zakończenia, walidacja kolizji) oraz widok repertuaru,
- `reservations/` – rezerwacje i logika rezerwowania miejsc (`services.py`: dostępność miejsc, transakcja z blokadą seansu),
- `api/` – widoki, serializery i adresy API REST,
- `config/` – ustawienia Django i główna konfiguracja adresów,
- `templates/` – szablony HTML (`base.html`, strony błędów 403/404 oraz szablony po aplikacjach).

## API i Swagger

Dokumentacja interaktywna: `http://127.0.0.1:8000/api/schema/swagger-ui/` (schemat OpenAPI: `/api/schema/`).

| Adres | Metody | Opis |
|---|---|---|
| `/api/films/`, `/api/films/<id>/` | GET | filmy (bez zarchiwizowanych), publiczne |
| `/api/screenings/`, `/api/screenings/<id>/` | GET | seanse na wybrany dzień: `?date=RRRR-MM-DD`, domyślnie dziś; szczegóły seansu z innego dnia zwracają 404, jeśli nie podasz `?date=` |
| `/api/reservations/` | GET, POST | rezerwacje zalogowanego użytkownika; wymaga JWT; POST przyjmuje `screening_id` i `seats_count` |
| `/api/token/` | POST | zwraca tokeny JWT dla `username` i `password` |

**Jak użyć JWT w Swaggerze**
1. W Swagger UI otwórz `POST /api/token/`, kliknij „Try it out”, podaj `username` i `password` konta (patrz niżej) i wykonaj żądanie.
2. Skopiuj wartość `access` z odpowiedzi.
3. Kliknij „Authorize”, wklej token (sam token, bez słowa `Bearer`, jeśli Swagger sam go nie dopisuje) i potwierdź.
4. Wywołaj `GET /api/reservations/` (lista własnych rezerwacji) albo `POST /api/reservations/` (np. `{"screening_id": 1, "seats_count": 2}`).

Token dostępu jest ważny 1 godzinę. Endpoint odświeżania (`/api/token/refresh/`) nie jest udostępniony – po wygaśnięciu trzeba pobrać nowy token.

## Konta testowe

Komenda `seed_db` tworzy dwa konta testowe:
- `user_test` – zwykły użytkownik (rezerwacje),
- `admin_test` – konto pracownika z dostępem do panelu `/admin/`; zwykły `seed_db` dodaje je do grupy „Obsługa kina”, jeśli taka grupa istnieje.

Konta testowe mają stałe hasło zapisane w kodzie (`TEST_PASSWORD` w `seed_db.py`), przeznaczone tylko do lokalnych danych testowych; `seed_db` wypisuje je po uruchomieniu. Nie używaj tych kont na serwerze dostępnym z internetu. Grupę „Obsługa kina” trzeba utworzyć ręcznie w panelu admina i nadać jej uprawnienia do modeli (bez niej `seed_db` ostrzega, że `admin_test` nie ma uprawnień). Własne konto administratora tworzy się poleceniem `python manage.py createsuperuser`.

## Testy

```bash
python manage.py test
```

Testy wymagają PostgreSQL (Django tworzy tymczasową bazę testową; użytkownik z `.env` musi mieć prawo tworzenia baz). Jest 74 testów: `accounts` (4), `api` (11), `catalog` (22), `repertoire` (21), `reservations` (16). Pokrywają m.in. logowanie i rejestrację, filtrowanie filmów i seansów, walidację seansów (przeszłość, kolizje, przerwa 15 minut), dostępność miejsc i rezerwowanie, a także endpointy API (w tym JWT).

Pojedynczy moduł: `python manage.py test reservations`.

## Znane ograniczenia

- Brak `favicon` (celowo wyciszony w `base.html`, żeby przeglądarka nie zgłaszała 404).
- Błąd CSRF pokazuje domyślną, angielską stronę 403.
- Brak `/api/token/refresh/` – po wygaśnięciu tokenu trzeba zalogować się ponownie.
- Parametr `?q=` na listach jest ignorowany.
- Pliki z `media/` (plakaty, zdjęcia aktorów) serwuje tylko serwer deweloperski przy `DEBUG=True`.
- Użytkownik nie może sam anulować rezerwacji; robi to administrator w panelu.
- Nowy film dodany razem z seansem w formularzu inline omija sprawdzanie kolizji.
- Reguła „seans nie w przeszłości” dotyczy tylko nowych seansów.
- Tabela na stronie `/repertuar/` jest ucięta na ekranach ok. 375 px.
- Ekran potwierdzenia usunięcia pokazuje nazwę relacji gatunków jako „Film_genres object”.
