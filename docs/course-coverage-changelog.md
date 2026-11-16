# KinoMania — changelog pokrycia materiałami kursu

**Postęp:** 4/18 przyrostów ukończonych — **22%**
`████░░░░░░░░░░░░░░` 22%

**Legenda pokrycia**

- **A — bezpośrednio omawiane:** zagadnienie lub technologia występuje w materiałach kursu.
- **B — praktyczne rozszerzenie:** rozwiązanie wykorzystuje poznane mechanizmy w nowym zastosowaniu.
- **C — poza potwierdzonym zakresem:** materiały kursu zostały sprawdzone i nie potwierdzają danego zagadnienia.
- **D — niepotwierdzone:** dostępne odniesienia nie pozwalają ustalić, czy temat występował w kursie.

Wpisy ukończonych przyrostów dokumentują wyłącznie zmiany faktycznie obecne w kodzie.
Przyszłe przyrosty są widoczne jako lista statusów; sekcje weryfikacji i pokrycia
powstaną dopiero po ich realizacji.

Odniesienia i krótkie fragmenty do powtórki pochodzą z `.ai/course-coverage-map.md`.
Nie dopisuj mechanizmów na podstawie planu, jeśli nie ma ich w rzeczywistym diffie.
Dłuższe cytaty i materiały do nauki trzymaj w mapie, aby Grok nie musiał analizować PDF-ów.

## Przyrost K00 — Konfiguracja projektu

**Status:** ukończony
**Data:** 2026-11-15

| Zmiana w kodzie i lokalizacja | Faktycznie użyty mechanizm | Lekcja i strona | Pokrycie | Uwagi |
|---|---|---|---|---|
| `config/settings.py` — `DATABASES` z silnikiem `django.db.backends.postgresql` i parametrami ze środowiska | PostgreSQL z Django | L19, s. 4–5 | A | `connection.vendor` = `postgresql`, kursor Django `SELECT 1` zwrócił `1`. |
| `requirements.txt` — `psycopg[binary]==3.3.9` | adapter psycopg 3 | — | D | Mapa potwierdza PostgreSQL z Django, bez nazwy adaptera. Sterownik użyty przy połączeniu to moduł `psycopg`. |
| `config/settings.py` — `MEDIA_URL`, `MEDIA_ROOT`; `config/urls.py` — serwowanie przy `DEBUG` | lokalna obsługa mediów | L23, s. 7 i 12 | A | Obejmuje ścieżkę i serwowanie plików. W tym diffie brak `ImageField`. |
| `config/settings.py` — `TIME_ZONE = Europe/Warsaw` | strefa `Europe/Warsaw` | projekt L28, s. 10 | B | Samo ustawienie strefy. |
| `manage.py`, pakiet `config`, `requirements.txt` — `Django==6.1.3` | szkielet projektu Django | — | D | Wpis mapy o Django opisuje modele, ORM i migracje. Ten diff ich nie zawiera. |
| `config/settings.py` — `LANGUAGE_CODE = pl` | język interfejsu | — | D | Brak wpisu mapy. |
| `.env.example`, wczytywanie `.env` w `config/settings.py`, reguły w `.gitignore` | sekrety poza Gitem i środowisko wirtualne | — | D | Brak wpisu mapy. `.gitignore` pochodzi z `main` i w K00 pozostał bez zmian. |

### Fragment kursu do powtórki

**L19, s. 4–5 — PostgreSQL i konfiguracja Django**

- **Sekcja:** podłączenie PostgreSQL oraz konfiguracja bazy w `settings.py`.
- **Fragment:** `'ENGINE': 'django.db.backends.postgresql'`.
- **Zapamiętaj:** silnik bazy wskazuje backend Django; dane połączenia można pobierać ze środowiska, zamiast wpisywać sekrety w kodzie.

### Weryfikacja

- Uruchomione: `python manage.py check` — `System check identified no issues (0 silenced)`.
- Uruchomione: połączenie przez Django — `connection.vendor` = `postgresql`, `SELECT 1` = `1`, moduł sterownika `psycopg`.
- Uruchomione: `python manage.py migrate` — migracje `admin`, `auth`, `contenttypes`, `sessions`.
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
| `requirements.txt` — `Pillow==13.0.0` | biblioteka Pillow jako zależność obsługi obrazów | L29, s. 13 | B | Kurs używa Pillow do pracy z obrazem; w KinoManii biblioteka jest zależnością `ImageField`, bez kursowego przetwarzania obrazu. `manage.py check` kończy się błędem `fields.E210`, gdy Pillow nie jest zainstalowane. |

### Fragment kursu do powtórki

**L22, s. 2–3 — relacje modeli; L19, s. 6 i L20, s. 7 — migracje**

- **Sekcja:** ForeignKey i relacje ORM.
- **Fragment:** `material = models.ForeignKey(Material, on_delete=models.CASCADE)`.
- **Zapamiętaj:** klucz obcy opisuje relację między rekordami; migracje przenoszą deklarację modelu do schematu bazy. W KinoManii kursowy mechanizm ORM został użyty do encji katalogu.
- **L23, s. 7 i 12 — pliki obrazów:** `ImageField` oraz ustawienia `MEDIA_ROOT` / `MEDIA_URL`.
- **Zapamiętaj:** pole plikowe w modelu i lokalne serwowanie mediów są osobnymi elementami konfiguracji.

### Weryfikacja

- Uruchomione: `python manage.py makemigrations catalog` — utworzono `catalog/migrations/0001_initial.py`.
- Uruchomione: `python manage.py check` — `System check identified no issues (0 silenced)`.
- Uruchomione: `python manage.py makemigrations --check --dry-run` — `No changes detected`.
- Uruchomione: `python manage.py sqlmigrate catalog 0001` — tabele `catalog_film_aktorzy`, `catalog_film_rezyserzy`, `catalog_film_gatunki` oraz `UNIQUE` na `catalog_gatunek.nazwa`. Brak `CHECK` dla `czas_trwania_minut`.
- Uruchomione: `python manage.py test catalog -v 2` — 15 testów, `OK`. Na bazie `test_kinomania` zastosowano `catalog.0001_initial`, potem baza testowa została usunięta.
- Pominięte: walidacja JPEG/PNG, limit 5 MB i testy przesyłania plików. Należą do K04.
- Pominięte: przegląd w przeglądarce. Przyrost nie zmienia ekranu.

### Poza potwierdzonym zakresem kursu

- `django.test.TestCase` — kategoria C w tabeli.

### Niepotwierdzone

- `MinValueValidator` — kategoria D w tabeli.

## Przyrost K02 — Model seansu

**Status:** ukończony
**Data:** 2026-11-16

| Zmiana w kodzie i lokalizacja | Faktycznie użyty mechanizm | Lekcja i strona | Pokrycie | Uwagi |
|---|---|---|---|---|
| `repertoire/models.py` — model `Seans`, FK do `catalog.Film`; `repertoire/migrations/0001_initial.py` zależna od `catalog.0001_initial`; `config/settings.py` — `repertoire.apps.RepertoireConfig` | Django, modele, relacje ORM i migracje | L19, s. 6 i 10; L20, s. 7 i 15; L22, s. 2–3; projekt L28, s. 10 | A | `on_delete=PROTECT` i `related_name="seanse"`. Jeden film, wiele seansów. |
| `repertoire/models.py` — `czas_rozpoczecia` oraz właściwość `czas_zakonczenia`; `repertoire/tests.py` — porównanie pełnej daty i godziny, w tym zmian czasu | praca z datą i czasem; reguła strefy `Europe/Warsaw` | projekt L28, s. 10 | A dla arytmetyki daty i czasu; B dla reguły `Europe/Warsaw` | Koniec liczy rzeczywiste minuty: start w UTC, dodanie czasu filmu, powrót do strefy startu. Obejmuje północ oraz zmiany czasu 2026-03-29 i 2026-10-25. Brak kolumny końca i kopii czasu trwania. |
| `repertoire/tests.py` — zapis, relacja, walidacja, ograniczenia i ochrona filmu | testy podstawowych funkcji | wymaganie wspólne L28, s. 8; przypomnienie L28, s. 15 | A | 18 testów aplikacji `repertoire` oraz 15 z `catalog`, wynik OK. |
| `repertoire/tests.py` — `django.test.TestCase` | `TestCase` | brak potwierdzonego przykładu w lekcjach 1–34 | C | Mapa wprost nie przypisuje `TestCase` do kursu. |
| `repertoire/models.py` — `MinValueValidator` na `ilosc_miejsc` i `cena_grosze` | walidator pola modelu | — | D | Mapa obejmuje modele, ale nie wymienia `MinValueValidator` ani `full_clean`. |
| `repertoire/models.py` i migracja — `CheckConstraint` dla pojemności i ceny | ograniczenie CHECK modelu | — | D | Mapa nie wymienia `CheckConstraint`. W SQL jest po jednym `CHECK`, bez dubla z `PositiveIntegerField`. |

### Fragment kursu do powtórki

**L22, s. 2–3 — relacja ForeignKey**

- **Sekcja:** relacje modeli i normalizacja danych.
- **Fragment:** `models.ForeignKey(Material, on_delete=models.CASCADE)`.
- **Zapamiętaj:** relacja przechowuje powiązanie do rekordu, a zachowanie przy usuwaniu wynika z `on_delete`. W K02 pojęcie relacji wykorzystano w modelu seansu.
- **Projekt KinoMania, L28, s. 10 — data i czas seansu:** materiał obejmuje wymagania domenowe projektu; konkretne obliczanie końca seansu jest implementacją tych wymagań.

### Weryfikacja

- Uruchomione: `python manage.py makemigrations repertoire` — utworzono `repertoire/migrations/0001_initial.py`.
- Uruchomione: `python manage.py check` — `System check identified no issues (0 silenced)`.
- Uruchomione: `python manage.py makemigrations --check --dry-run` — `No changes detected`. Ponowione po poprawce `czas_zakonczenia`: nadal `No changes detected`, bez nowej migracji.
- Uruchomione: `python manage.py sqlmigrate repertoire 0001` — FK `film_id` do `catalog_film`, `CHECK ("ilosc_miejsc" >= 1)`, `CHECK ("cena_grosze" >= 0)`. Brak kolumny `czas_zakonczenia`.
- Uruchomione: `python manage.py test repertoire catalog -v 2` — po poprawce zmian czasu 33 testy, `OK`, w 0,170 s. Na bazie `test_kinomania` zastosowano `repertoire.0001_initial`, potem baza testowa została usunięta.
- Pominięte: przegląd w przeglądarce. Przyrost nie zmienia ekranu.
- Pominięte: rezerwacje, wolne miejsca, Admin, seed, HTML i API. Należą do kolejnych przyrostów.

### Poza potwierdzonym zakresem kursu

- `django.test.TestCase` — kategoria C w tabeli.

### Niepotwierdzone

- `MinValueValidator` i `CheckConstraint` — kategoria D w tabeli.

## Przyrost K03 — Model rezerwacji

**Status:** ukończony
**Data:** 2026-11-16

| Zmiana w kodzie i lokalizacja | Faktycznie użyty mechanizm | Lekcja i strona | Pokrycie | Uwagi |
|---|---|---|---|---|
| `reservations/models.py` — model `Rezerwacja`, FK do `repertoire.Seans` i `settings.AUTH_USER_MODEL`; `reservations/migrations/0001_initial.py` zależna od `repertoire.0001_initial` i wymiennego modelu użytkownika; `config/settings.py` — `reservations.apps.ReservationsConfig` | Django, modele, relacje ORM i migracje | L19, s. 6 i 10; L20, s. 7 i 15; L22, s. 2–3; projekt L28, s. 10 | A | Oba `on_delete=CASCADE`, `related_name="rezerwacje"`. Brak unikalności pary użytkownik–seans. SQL ma FK do `repertoire_seans` i `auth_user` oraz indeksy tych kluczy. Django nie zapisuje w SQL klauzuli `ON DELETE CASCADE`; usuwanie potwierdza ORM. `Seans.film` z `PROTECT` bez zmian. |
| `reservations/tests.py` — zapis, relacje, status, liczba miejsc, kwota i usuwanie | testy podstawowych funkcji | wymaganie wspólne L28, s. 8; przypomnienie L28, s. 15 | A | 16 testów aplikacji `reservations` oraz 33 wcześniejsze, wynik OK. Rekordy na PostgreSQL, w tym `create_user` domyślnego użytkownika. |
| `reservations/tests.py` — `django.test.TestCase` | `TestCase` | brak potwierdzonego przykładu w lekcjach 1–34 | C | Mapa wprost nie przypisuje `TestCase` do kursu. |
| `reservations/models.py` — `Status` jako `TextChoices` | `TextChoices` i `choices` | — | D | Mapa nie wymienia `TextChoices`. Wartości `potwierdzona` i `anulowana`, domyślnie `potwierdzona`. |
| `reservations/models.py` — właściwość `kwota_grosze` | wyliczana kwota bez kolumny | — | D | Mapa nie wymienia właściwości modelu. 2 × 2499 = 4998; po zmianie ceny seansu na 2000 ta sama rezerwacja zwraca 4000. Brak kolumn ceny i kwoty. |
| `reservations/models.py` — `MinValueValidator(1)` na `ilosc_miejsc` | walidator pola modelu | — | D | Mapa obejmuje modele, ale nie wymienia `MinValueValidator` ani `full_clean`. |
| `reservations/models.py` i migracja — `CheckConstraint` dla liczby miejsc i statusu | ograniczenie CHECK modelu | — | D | Mapa nie wymienia `CheckConstraint`. W SQL: `CHECK ("ilosc_miejsc" >= 1)` i `CHECK ("status" IN ('potwierdzona', 'anulowana'))`. |

### Fragment kursu do powtórki

**L22, s. 2–3 — relacje modeli**

- **Sekcja:** ForeignKey i relacje ORM.
- **Fragment:** `models.ForeignKey(Material, on_delete=models.CASCADE)`.
- **Zapamiętaj:** FK łączy rekordy i kieruje zachowaniem usuwania. W K03 mechanizm został użyty do powiązania rezerwacji z seansem i użytkownikiem.

### Weryfikacja

- Uruchomione: `python manage.py makemigrations reservations` — utworzono `reservations/migrations/0001_initial.py`.
- Uruchomione: `python manage.py check` — `System check identified no issues (0 silenced)`.
- Uruchomione: `python manage.py makemigrations --check --dry-run` — `No changes detected`.
- Uruchomione: `python manage.py sqlmigrate reservations 0001` — FK `seans_id` do `repertoire_seans`, FK `uzytkownik_id` do `auth_user`, oba `DEFERRABLE INITIALLY DEFERRED`. `CHECK ("ilosc_miejsc" >= 1)` i `CHECK ("status" IN ('potwierdzona', 'anulowana'))`. Kolumny: `id`, `ilosc_miejsc`, `status`, `seans_id`, `uzytkownik_id`. Brak kolumn ceny i kwoty oraz brak `ON DELETE CASCADE` w SQL.
- Uruchomione: `python manage.py test -v 2` — 49 testów, `OK`, w 3,147 s. Na bazie `test_kinomania` zastosowano `reservations.0001_initial`, potem baza testowa została usunięta.
- Pominięte: przegląd w przeglądarce. Przyrost nie zmienia ekranu.
- Pominięte: transakcja rezerwacji, `select_for_update()`, czas rozpoczęcia, dostępność i test współbieżności. Należą do K12.
- Pominięte: anulowanie w Adminie i ochrona pojemności. Należą do K06.
- Pominięte: formularz i potwierdzenie. Należą do K13.
- Pominięte: widoki, API, seed i dodatkowe modele.
- Pominięte: indeksy rekomendowane w planie bazy poza automatycznymi indeksami kluczy obcych. K03 nie dodaje zapytań listy.

### Poza potwierdzonym zakresem kursu

- `django.test.TestCase` — kategoria C w tabeli.

### Niepotwierdzone

- `TextChoices`, właściwość `kwota_grosze`, `MinValueValidator` i `CheckConstraint` — kategoria D w tabeli.
## Przyrost K04 — Lokalne media i walidacja obrazów

**Status:** czeka na realizację
**Data:** -

## Przyrost K05 — Admin katalogu

**Status:** czeka na realizację
**Data:** -

## Przyrost K06 — Admin seansów i rezerwacji

**Status:** czeka na realizację
**Data:** -

## Przyrost K07 — Zwykły seed_db

**Status:** czeka na realizację
**Data:** -

## Przyrost K08 — Tryb resetu seedera

**Status:** czeka na realizację
**Data:** -

## Przyrost K09 — Rejestracja, logowanie i wylogowanie

**Status:** czeka na realizację
**Data:** -

## Przyrost K10 — Strona filmu i nawigacja

**Status:** czeka na realizację
**Data:** -

## Przyrost K11 — HTML-owy repertuar

**Status:** czeka na realizację
**Data:** -

## Przyrost K12 — Transakcyjna logika rezerwacji

**Status:** czeka na realizację
**Data:** -

## Przyrost K13 — Formularz i potwierdzenie rezerwacji

**Status:** czeka na realizację
**Data:** -

## Przyrost K14 — Moje rezerwacje

**Status:** czeka na realizację
**Data:** -

## Przyrost K15 — API — konfiguracja i lista

**Status:** czeka na realizację
**Data:** -

## Przyrost K16 — API — szczegóły seansu i dokumentacja

**Status:** czeka na realizację
**Data:** -

## Przyrost K17 — Przegląd końcowy MVP

**Status:** czeka na realizację
**Data:** -

