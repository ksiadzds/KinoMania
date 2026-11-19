# KinoMania — changelog pokrycia materiałami kursu

**Postęp:** 19/20 przyrostów ukończonych — **95%**
`███████████████████░` 95%

**Legenda pokrycia**

- **A — bezpośrednio omawiane:** zagadnienie lub technologia występuje w materiałach kursu.
- **B — praktyczne rozszerzenie:** rozwiązanie wykorzystuje poznane mechanizmy w nowym zastosowaniu.
- **C — poza potwierdzonym zakresem:** materiały kursu zostały sprawdzone i nie potwierdzają danego zagadnienia.
- **D — niepotwierdzone:** dostępne materiały nie pozwalają ustalić, czy temat występował w kursie.

Wpisy ukończonych przyrostów opisują zmiany faktycznie zrealizowane i zweryfikowane.
Nierozpoczęte zadania mają tylko nagłówek, status i datę; ich pozostałe sekcje powstaną po realizacji.

Odniesienia do tematów i krótkie fragmenty w sekcji „Baza wiedzy” pochodzą z `.ai/course-coverage-map.md`.
Zrzut ekranu stosuj wyłącznie wtedy, gdy materiału nie da się sensownie przedstawić tekstem.
Nie dopisuj mechanizmów na podstawie planu, jeśli nie ma ich w rzeczywistym diffie.

## K00 — Konfiguracja projektu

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

### Baza wiedzy

**Lekcja 19 — Wprowadzenie do Django, s. 1 (akapit pod tytułem)**
> „Skupimy się na strukturze projektu, konfiguracji, zarządzaniu bazą danych i wbudowanym panelu administratora.”

**Powiązanie z przyrostem:** konfiguracja `settings.py`, połączenie Django z PostgreSQL i lokalne ustawienia projektu.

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

---

## K01 — Modele katalogu

**Status:** ukończony
**Data:** 2026-11-16

| Zmiana w kodzie i lokalizacja | Faktycznie użyty mechanizm | Lekcja i strona | Pokrycie | Uwagi |
|---|---|---|---|---|
| `catalog/models.py` — `Film`, `Aktor`, `Rezyser`, `Gatunek`; `catalog/migrations/0001_initial.py`; `config/settings.py` — `catalog.apps.CatalogConfig` | Django, modele, relacje ORM i migracje | L19, s. 6 i 10; L20, s. 7 i 15; L22, s. 2–3; projekt L28, s. 10 | A | Trzy automatyczne tabele M2M: `catalog_film_aktorzy`, `catalog_film_rezyserzy`, `catalog_film_gatunki`. `Gatunek.nazwa` ma `unique=True`. |
| `catalog/models.py` — `Film.plakat`, `Aktor.zdjecie`, `Rezyser.zdjecie` | `ImageField` | L23, s. 7 i 12; wymaganie wspólne L28, s. 9 | A | Pole i wymagalność: plakat wymagany przy `full_clean()`, zdjęcia z `blank=True`. Bez walidacji JPEG/PNG i limitu 5 MB. |
| `catalog/tests.py` — testy zapisu, relacji i walidacji | testy podstawowych funkcji | wymaganie wspólne L28, s. 8; przypomnienie L28, s. 15 | A | 15 testów aplikacji `catalog`, wynik OK. |
| `catalog/tests.py` — `django.test.TestCase` | `TestCase` | brak potwierdzonego przykładu w lekcjach 1–34 | C | Mapa wprost nie przypisuje `TestCase` do kursu. |
| `catalog/models.py` — `MinValueValidator(1)` na `czas_trwania_minut` | walidator pola modelu | — | D | Mapa obejmuje modele, ale nie wymienia `MinValueValidator` ani `full_clean`. |
| `requirements.txt` — `Pillow==13.0.0` | Pillow jako zależność obsługi obrazów | L29, s. 13 | B | Kurs używa Pillow do pracy z obrazem; w KinoManii biblioteka jest zależnością `ImageField`, bez kursowego przetwarzania obrazu. `python manage.py check` przy `ImageField` kończy się błędem `fields.E210`, gdy Pillow nie jest zainstalowane. |

### Baza wiedzy

**Lekcja 22 — Zaawansowana Praca z Bazą Danych w Django, s. 1 (akapit pod tytułem)**
> „jak projektować strukturę danych w sposób profesjonalny (normalizacja)”

**Powiązanie z przyrostem:** modele katalogu i ich relacje ORM są zapisane jako struktura danych Django.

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

---

## K02 — Model seansu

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

### Baza wiedzy

**Lekcja 20 — Django - Widoki, Modele i Szablony, s. 1 (akapit pod tytułem)**
> „jak Django obsługuje zapytania od użytkowników, jak komunikuje się z bazą danych”

**Powiązanie z przyrostem:** model `Seans` zapisuje dane domenowe powiązane z filmem; wymagania projektu określają jego datę i czas.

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

---

## K03 — Model rezerwacji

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

### Baza wiedzy

**Lekcja 24 — Uwierzytelnianie i Autoryzacja Użytkowników w Django, s. 1 (akapit pod tytułem)**
> „systemem logowania, rejestracji i zarządzania sesją użytkownika”

**Powiązanie z przyrostem:** model rezerwacji jest powiązany z domyślnym użytkownikiem Django Auth.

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

---

## K04 — Lokalne media i walidacja obrazów

**Status:** ukończony
**Data:** 2026-11-16

| Zmiana w kodzie i lokalizacja | Faktycznie użyty mechanizm | Lekcja i strona | Pokrycie | Uwagi |
|---|---|---|---|---|
| `catalog/validators.py` — `validate_catalog_image` i `MAX_IMAGE_SIZE_BYTES`; `catalog/models.py` — ta sama reguła na `Film.plakat`, `Aktor.zdjecie`, `Rezyser.zdjecie`; `catalog/migrations/0002_image_validators.py` — trzy `AlterField` | Walidacja JPEG/PNG i limit 5 MB | brak potwierdzonego przykładu w lekcjach 1–34 | C | Mapa wprost oddziela te ograniczenia od `ImageField`. Format jest sprawdzany przed dekodowaniem. Dla JPEG i PNG: `verify()`, ponowne otwarcie i `load()`. Plik równy 5 000 000 B przechodzi, 5 000 001 B jest odrzucany. Puste zdjęcie nie tworzy pliku. |
| `catalog/validators.py` — `PIL.Image.open`, `format`, `verify`, `load` oraz `Image.DecompressionBombError` | Pillow w walidacji pliku obrazu | L29, s. 13 | B | Kurs używa Pillow do pracy z obrazem; walidacja formatu i integralności uploadu w KinoManii jest praktycznym rozszerzeniem. `requirements.txt` bez zmian; Pillow 13.0.0 jest od K01. |
| `catalog/tests.py` — `modelform_factory` i standardowy `ModelForm` | formularze Django | L20, s. 10–13; L21, s. 8 | A | W tym diffie brak szablonu, CSRF i widoku. Formularz odrzuca wadliwy upload przed zapisem, zachowuje plik przy edycji innego pola i odrzuca wadliwy zamiennik. |
| `catalog/migrations/0002_image_validators.py` | Django, modele, relacje ORM i migracje | L19, s. 6 i 10; L20, s. 7 i 15; L22, s. 2–3; projekt L28, s. 10 | A | `sqlmigrate catalog 0002` to trzy operacje `(no-op)`. Kolumny i `upload_to` bez zmian. `0001_initial` zostaje. |
| `catalog/tests.py` — odczyt zapisanego pliku pod jego URL-em przy `DEBUG=True` i tymczasowym `MEDIA_ROOT` | `ImageField` i lokalna obsługa mediów | L23, s. 7 i 12; wymaganie wspólne L28, s. 9 | A | `config/settings.py` i `config/urls.py` bez zmian. Serwowanie mediów jest od K00. Test przeładowuje URLconf, bo `static()` wiąże `document_root` przy imporcie. |
| `catalog/tests.py` — `django.test.TestCase` | `TestCase` | brak potwierdzonego przykładu w lekcjach 1–34 | C | Mapa wprost nie przypisuje `TestCase` do kursu. 14 testów walidacji obrazów, w tym zła suma CRC PNG i obniżony próg Pillow. |

### Baza wiedzy

**Lekcja 20 — Django - Widoki, Modele i Szablony, s. 1 (akapit pod tytułem)**
> „jak Django obsługuje zapytania od użytkowników”

**Powiązanie z przyrostem:** walidacja formularza modelowego sprawdza upload przed zapisem; ograniczenia JPEG/PNG i 5 MB są rozszerzeniem projektu, nie treścią kursowego wstępu.

### Weryfikacja

- Uruchomione: `python manage.py makemigrations catalog --name image_validators` — utworzono `catalog/migrations/0002_image_validators.py` z trzema `AlterField`.
- Uruchomione: `python manage.py check` — `System check identified no issues (0 silenced)`.
- Uruchomione: `python manage.py makemigrations --check --dry-run` — `No changes detected`.
- Uruchomione: `python manage.py sqlmigrate catalog 0002` — trzy operacje `(no-op)` w transakcji. Brak zmiany kolumn.
- Uruchomione: `python manage.py test catalog -v 1` — 27 testów, `OK`, w 0,182 s. Baza `test_kinomania`, potem usunięta.
- Uruchomione: `python manage.py test -v 1` — 61 testów, `OK`, w 3,432 s. Baza `test_kinomania`, potem usunięta. Brak pominiętych testów.
- Po review PR #6: `python manage.py check` — `System check identified no issues (0 silenced)`.
- Po review PR #6: `python manage.py makemigrations --check --dry-run` — `No changes detected`.
- Po review PR #6: `python manage.py test catalog -v 1` — 29 testów, `OK`, w 0,199 s. Baza `test_kinomania`, potem usunięta.
- Po review PR #6: `python manage.py test -v 1` — 63 testy, `OK`, w 3,295 s. Baza `test_kinomania`, potem usunięta. Brak pominiętych testów.
- Pominięte: przegląd w przeglądarce. Przyrost nie zmienia ekranu. Odczyt URL zrobił klient testowy Django.
- Pominięte: Django Admin, endpoint uploadu, UI, `seed_db` i zewnętrzny storage. Należą do późniejszych przyrostów.
- Pominięte: zmiany `config/settings.py` i `config/urls.py`. Istniejąca konfiguracja mediów wystarczyła.

### Poza potwierdzonym zakresem kursu

- Walidacja JPEG/PNG i limit 5 MB — kategoria C w tabeli.
- `django.test.TestCase` — kategoria C w tabeli.

### Niepotwierdzone

- 

---

## K05 — Admin katalogu

**Status:** ukończony
**Data:** 2026-11-16

| Zmiana w kodzie i lokalizacja | Faktycznie użyty mechanizm | Lekcja i strona | Pokrycie | Uwagi |
|---|---|---|---|---|
| `catalog/admin.py` — `FilmAdmin`, `AktorAdmin`, `RezyserAdmin`, `GatunekAdmin`; `search_fields`, `list_filter`, metoda `czas_trwania` w `list_display`, trzy `TabularInline` na automatycznych tabelach M2M i `exclude` tych relacji | Django Admin: wyszukiwanie, filtry, `list_display` i inline’y | L23, s. 3–8 i 12–14; wymaganie wspólne L28, s. 8 | A | Personel z uprawnieniami katalogu przegląda listy i zapisuje obsadę, reżyserów oraz gatunek przez inline. Zwykły użytkownik trafia na logowanie. Personel bez uprawnień dostaje 403. Formularz filmu nie pokazuje drugiego edytora M2M. Kod walidatora JPEG/PNG z K04 bez zmian. |
| `catalog/models.py` — polskie `verbose_name`; `catalog/migrations/0003_admin_labels.py` — `AlterModelOptions` i `AlterField` | Django, modele, relacje ORM i migracje | L19, s. 6 i 10; L20, s. 7 i 15; L22, s. 2–3; projekt L28, s. 10 | A | `sqlmigrate catalog 0003` to same operacje `(no-op)`. Kolumny, relacje M2M i walidatory bez zmian. |
| `catalog/tests.py` — `AdminKataloguTests` | testy podstawowych funkcji | wymaganie wspólne L28, s. 8; przypomnienie L28, s. 15 | A | 15 testów rzeczywistych widoków Admina klientem Django. `MEDIA_ROOT` wskazuje katalog tymczasowy. |
| `catalog/tests.py` — `django.test.TestCase` | `TestCase` | brak potwierdzonego przykładu w lekcjach 1–34 | C | Mapa wprost nie przypisuje `TestCase` do kursu. |

### Baza wiedzy

**Lekcja 23 — Konfiguracja panelu administracyjnego Django, s. 1 (akapit pod tytułem)**
> „w możliwościach dostosowania go do własnych potrzeb”

**Powiązanie z przyrostem:** Django Admin udostępnia personelowi zarządzanie katalogiem przez wyszukiwanie, filtry, `list_display` i inline’y.

### Weryfikacja

- Uruchomione: `python manage.py check` — `System check identified no issues (0 silenced)`.
- Uruchomione: `python manage.py makemigrations catalog --name admin_labels` — utworzono `catalog/migrations/0003_admin_labels.py`.
- Uruchomione: `python manage.py sqlmigrate catalog 0003` — wszystkie operacje `(no-op)`.
- Uruchomione: `python manage.py makemigrations --check --dry-run` — `No changes detected`.
- Uruchomione: `python manage.py test catalog -v 1` — 44 testy, `OK`, w 8,825 s. Baza `test_kinomania`, potem usunięta.
- Uruchomione: `python manage.py test -v 1` — 78 testów, `OK`, w 11,864 s. Baza `test_kinomania`, potem usunięta. Brak pominiętych testów.
- `git diff --check` nie zgłasza błędów białych znaków.
- Pominięte: przegląd w przeglądarce. Widoki Admina sprawdził klient testowy Django.
- Pominięte: `migrate` na roboczej bazie `kinomania`. `showmigrations catalog` pokazuje `0001_initial`, `0002_image_validators` i `0003_admin_labels` jako niezaaplikowane. Stan `0001` i `0002` był taki przed tym przyrostem.
- Pominięte: testy granicy 5 000 000 B i szczegółowe przypadki uszkodzonych bajtów. Zostają w K04.
- Pominięte: Admin seansów i rezerwacji, anulowanie oraz ochrona pojemności. Należą do K06. Seeder, API i publiczne widoki pozostają poza K05.

### Poza potwierdzonym zakresem kursu

- `django.test.TestCase` — kategoria C w tabeli.

### Niepotwierdzone

- Brak.

---

## K06 — Admin seansów i rezerwacji

**Status:** ukończony
**Data:** 2026-11-16

| Zmiana w kodzie i lokalizacja | Faktycznie użyty mechanizm | Lekcja i strona | Pokrycie | Uwagi |
|---|---|---|---|---|
| `repertoire/admin.py` — `SeansAdmin`: `search_fields`, `list_filter`, metody `koniec`, `zajete_miejsca` i `cena` w `list_display`; `reservations/admin.py` — `RezerwacjaAdmin`: wyszukiwanie, filtry, metody `opis_seansu`, `status_rezerwacji` i `kwota`, adres POST `anuluj`, odmowa zwykłego POST w `change_view` | Django Admin: wyszukiwanie, filtry, `list_display` i inline’y | L23, s. 3–8 i 12–14; wymaganie wspólne L28, s. 8 | A | Personel z uprawnieniami seansu dodaje i zmienia seans. Rezerwację można obejrzeć i anulować. Zwykły POST szczegółów odpada przed zapisem Admina: bez uprawnienia 403, z uprawnieniem 405. Metody `save_model` nie ma. Ten diff nie dodaje inline’a. |
| `reservations/templates/admin/reservations/rezerwacja/change_form.html` — `{% extends "admin/change_form.html" %}`, blok `submit_buttons_bottom`, przycisk z `formaction` | Szablony Django, formularze, CSRF i pliki statyczne | L20, s. 10–13; L21, s. 8 | A | Przycisk jest w istniejącym formularzu Admina. Ten szablon nie dokłada własnego `{% csrf_token %}` ani pliku CSS. |
| `repertoire/models.py`, `reservations/models.py` — polskie `verbose_name`; `repertoire/migrations/0002_admin_labels.py`, `reservations/migrations/0002_admin_labels.py` | Django, modele, relacje ORM i migracje | L19, s. 6 i 10; L20, s. 7 i 15; L22, s. 2–3; projekt L28, s. 10 | A | `sqlmigrate` obu migracji to same operacje `(no-op)`. Ograniczenia, `on_delete` i walidatory bez zmian. |
| `repertoire/zajetosc.py` — `Sum` z `filter=Q(...)` i `Coalesce`; `reservations/admin.py` — `filter(status=potwierdzona).update(...)`; filtry list Admina | QuerySet, filtrowanie i paginacja stron | L20, s. 12–13; L21, s. 3; projekt L28, s. 10 | A | Zajętość liczy tylko status `potwierdzona`. Anulowanie jest warunkowym `update`. Ten diff nie dodaje własnej paginacji. |
| `repertoire/zajetosc.py` — `select_for_update()` przed ponownym `Sum`; `repertoire/admin.py` — `SeansAdminForm.clean` łapie `Seans.DoesNotExist` | Transakcje i blokowanie rekordów | L18, s. 21–24; `transaction.atomic` w L29, s. 13 | B | Pojęcie transakcji i blokady jest w kursie (A). Django `select_for_update()` jest adaptacją przykładu SQLAlchemy (B). Komentarz w `zajete_miejsca_po_blokadzie` mówi, że zajętość czytamy dopiero po blokadzie. Brak wiersza daje komunikat „Ten seans został już usunięty.” i nie tworzy rekordu ponownie. Produkcyjny kod nie woła `transaction.atomic()` sam; POST zmiany w Adminie otacza zapis własną transakcją. |
| `repertoire/admin.py` — `select_related("film")` i `annotate`; `reservations/admin.py` — `select_related("seans", "seans__film", "uzytkownik")` | Unikanie problemu N+1 | L18, s. 14–15; przykłady ORM w L33, s. 27 i 30 | B | Test listy seansów porównuje liczbę zapytań dla 1 i 3 wierszy. Lista rezerwacji ma `select_related` w kodzie, bez osobnego testu liczby zapytań. |
| `reservations/admin.py` — `opis_seansu` woła `localize(template_localtime(...))`; `repertoire/tests.py` i `reservations/tests.py` — filtry daty z granicami `Europe/Warsaw` | Daty i czas seansów | Projekt KinoMania L28, s. 10 | B | Praca z datą i czasem jest w kursie (A). Strefa `Europe/Warsaw` jest rozszerzeniem (B). Testy podają świadome północne granice przez `isoformat()`. Dla 20 listopada 2026 przesunięcie wynosi +01:00. `TIME_ZONE` w ustawieniach bez zmian od K00. |
| `repertoire/tests.py` — `BlokadaSeansuTests` sprawdza `connection.vendor == "postgresql"` | PostgreSQL z Django | L19, s. 4–5 | A | Blokada wiersza jest sprawdzona na PostgreSQL. Robocza baza `kinomania` nie dostała `migrate`. |
| `repertoire/tests.py` — `AdminSeansowTests`, `BlokadaSeansuTests`; `reservations/tests.py` — `AdminRezerwacjiTests` | testy podstawowych funkcji | wymaganie wspólne L28, s. 8; przypomnienie L28, s. 15 | A | 25 testów rzeczywistych adresów Admina klientem Django, w tym usunięcie seansu przed blokadą i odmowa POST szczegółów rezerwacji. Po odrzuconym POST test sprawdza brak nowego `LogEntry`. |
| `repertoire/tests.py`, `reservations/tests.py` — `django.test.TestCase` i `django.test.TransactionTestCase` | `TestCase`, `TransactionTestCase`, `APIClient` i test współbieżności | brak potwierdzonego przykładu w lekcjach 1–34 | C | Mapa wprost nie przypisuje tych klas do kursu. `APIClient` nie występuje w tym diffie. |
| `repertoire/tests.py` — `psycopg.errors.LockNotAvailable` jako `__cause__` błędu `OperationalError` | klasa wyjątku psycopg dla niedostępnej blokady | — | D | Mapa potwierdza PostgreSQL z Django, bez tej klasy. |
| `repertoire/tests.py` — `threading.Thread` trzyma drugie połączenie | wątek w teście blokady | — | D | Brak wpisu mapy. |
| `repertoire/tests.py` — `CaptureQueriesContext` | pomiar liczby zapytań SQL | — | D | Mapa omawia unikanie N+1, bez tej klasy Django. |
| `repertoire/tests.py` — `unittest.mock.patch` przy `SeansAdmin.get_object` | podstawienie metody w teście | — | D | Brak wpisu mapy. Test usuwa seans po pobraniu obiektu, a przed blokadą wiersza. |

### Baza wiedzy

**Lekcja 23 — Konfiguracja panelu administracyjnego Django, s. 1 (akapit pod tytułem)**
> „modyfikować wygląd i działanie panelu admina”

**Powiązanie z przyrostem:** konfiguracja Admina obsługuje seanse i rezerwacje, w tym bezpieczne anulowanie oraz kontrolę pojemności.

### Weryfikacja

- Uruchomione: `python manage.py shell -c "from django.db import connection; connection.ensure_connection(); print(connection.vendor)"` — `postgresql`.
- Uruchomione: `python manage.py check` — `System check identified no issues (0 silenced)`.
- Uruchomione: `python manage.py makemigrations --check --dry-run` — `No changes detected`.
- Uruchomione: `python manage.py sqlmigrate repertoire 0002` i `python manage.py sqlmigrate reservations 0002` — wszystkie operacje `(no-op)`.
- Po review PR #8: `python manage.py check` — `System check identified no issues (0 silenced)`.
- Po review PR #8: `python manage.py makemigrations --check --dry-run` — `No changes detected`.
- Po review PR #8: `python -W error::RuntimeWarning manage.py test repertoire reservations -v 2` — 59 testów, `OK`, w 16,464 s. Baza `test_kinomania`, potem usunięta. Brak `RuntimeWarning`.
- Po review PR #8: `python manage.py test -v 1` — 103 testy, `OK`, w 25,331 s. Baza `test_kinomania`, potem usunięta. Brak pominiętych testów.
- Po review PR #8: `git diff --check` nie zgłasza błędów białych znaków.
- `showmigrations repertoire reservations` — `0001_initial` i `0002_admin_labels` obu aplikacji są niezaaplikowane na roboczej bazie `kinomania`. Stan `0001` był taki przed tym przyrostem.
- Pominięte: przegląd w przeglądarce. Widoki Admina sprawdził klient testowy Django.
- Pominięte: `migrate` na roboczej bazie `kinomania`.
- Pominięte: publiczne widoki, API, `seed_db` i tworzenie rezerwacji przez widza. Wyścig dwóch klientów o ostatnie miejsce należy do K12.

### Poza potwierdzonym zakresem kursu

- `django.test.TestCase` i `django.test.TransactionTestCase` — kategoria C w tabeli.

### Niepotwierdzone

- `psycopg.errors.LockNotAvailable`, `threading.Thread`, `CaptureQueriesContext` i `unittest.mock.patch` — kategoria D w tabeli.

---

## K06A — Katalog i pliki graficzne

**Status:** ukończony
**Data:** 2026-11-17

| Zmiana w kodzie i lokalizacja | Faktycznie użyty mechanizm | Lekcja i strona | Pokrycie | Uwagi |
|---|---|---|---|---|
| `catalog/models.py` — `Film.plakat` z `blank=True`; `catalog/migrations/0004_optional_poster_and_genre_dictionary.py` — `AlterField` | `ImageField` i lokalna obsługa mediów | L23, s. 7 i 12; wymaganie wspólne L28, s. 9 | A | Pole może być puste. `null` bez zmian. `sqlmigrate catalog 0004` pokazuje dla tej operacji `(no-op)`. Walidator JPEG/PNG z K04 bez zmian w tym diffie. |
| `catalog/migrations/0004_optional_poster_and_genre_dictionary.py` — `RunPython` `utworz_slownik` i `usun_slownik` | migracja danych `RunPython` | — | D | Mapa potwierdza migracje Django, bez osobnego wpisu o `RunPython`. Po migracjach test widzi dokładnie 13 nazw z PRD i nie uruchamia seeda. Cofnięcie zgłasza `RuntimeError` przed `delete()`, gdy gatunek jest przypisany do filmu. |
| `catalog/admin.py` — usunięty `GatunekAdmin`; zostają `GatunkiInline`, `list_filter` gatunku i `exclude` relacji | Django Admin: wyszukiwanie, filtry, `list_display` i inline’y | L23, s. 3–8 i 12–14; wymaganie wspólne L28, s. 8 | A | Personel i superuser przypisują co najmniej dwa gatunki przez inline i nie mają adresów listy, dodawania, zmiany ani usuwania gatunku. Jeden przepływ usuwa samo przypisanie. |
| `catalog/static/catalog/grafika-zastepcza.png`; `catalog/tests.py` — `finders.find("catalog/grafika-zastepcza.png")` | Szablony Django, formularze, CSRF i pliki statyczne | L20, s. 10–13; L21, s. 8 | A | Jeden plik PNG 600×900 w static aplikacji, wspólny później dla plakatu i zdjęcia. Ten diff nie dodaje szablonu ani CSS. |
| `catalog/tests.py` — słownik, opcjonalny plakat, inline i brak listy gatunków | testy podstawowych funkcji | wymaganie wspólne L28, s. 8; przypomnienie L28, s. 15 | A | Moduł `catalog` ma 50 testów. Pełny zestaw ma 109. |
| `catalog/tests.py` — `django.test.TestCase` | `TestCase`, `TransactionTestCase`, `APIClient` i test współbieżności | brak potwierdzonego przykładu w lekcjach 1–34 | C | Mapa wprost nie przypisuje `TestCase` do kursu. Ten diff nie dodaje `TransactionTestCase` ani `APIClient`. |

### Baza wiedzy

**Lekcja 22 — Zaawansowana Praca z Bazą Danych w Django, s. 1 (akapit pod tytułem)**
> „strukturę danych w sposób profesjonalny”

**Powiązanie z przyrostem:** Admin przypisuje gatunki przez inline, a słownik pozostaje poza osobnym widokiem edycji.

### Weryfikacja

- Uruchomione: `python manage.py check` — `System check identified no issues (0 silenced)`.
- Uruchomione: `python manage.py makemigrations --check --dry-run` — `No changes detected`.
- Uruchomione: `python manage.py sqlmigrate catalog 0004` — `Alter field plakat on film` to `(no-op)`; `RunPython` jest opisany jako operacja, której nie da się zapisać jako SQL.
- Uruchomione: `python manage.py test catalog -v 1` — 50 testów, `OK`, w 13,771 s. Baza `test_kinomania`, potem usunięta. Test grafiki sprawdza PNG 600×900.
- Uruchomione: `python manage.py test -v 1` — 109 testów, `OK`, w 29,907 s. Baza `test_kinomania`, potem usunięta. Brak pominiętych testów.
- `git diff --check` nie zgłasza błędów białych znaków.
- Pominięte: `migrate` na roboczej bazie `kinomania`. Zostaje na osobną zgodę.
- Pominięte: przegląd w przeglądarce. Publiczne szablony bez zmian. Admin sprawdził klient testowy Django.
- Pominięte: `seed_db`, HTML i API. Grafika zastępcza nie jest jeszcze podpięta do stron ani do `poster_url`.

### Poza potwierdzonym zakresem kursu

- `django.test.TestCase` — kategoria C w tabeli.

### Niepotwierdzone

- `RunPython` — kategoria D w tabeli.

---

## K06B — Harmonogram, archiwum i kwoty w Adminie

**Status:** zaakceptowany
**Data:** 2026-11-17

Etap A zaakceptowano wcześniej (commit d860e8c). Etapy B–D (harmonogram, archiwum, kwoty) są w tym diffie. Przyrost nie jest zaakceptowany.

| Zmiana w kodzie i lokalizacja | Faktycznie użyty mechanizm | Lekcja i strona | Pokrycie | Uwagi |
|---|---|---|---|---|
| `catalog/models.py` — `Film.czy_archiwum`; `repertoire/models.py` — `Seans.numer_sali`; `catalog/migrations/0005_film_czy_archiwum.py`; `repertoire/migrations/0004_seans_numer_sali.py` | Django, modele, relacje ORM i migracje | L19, s. 6 i 10; L20, s. 7 i 15; L22, s. 2–3; projekt L28, s. 10 | A | Flaga ma domyślnie `False`. Sala jest wymagana, ze stałymi 1, 2 i 3, bez trwałego defaultu. `0004` używa `preserve_default=False`: SQL dodaje kolumnę z `DEFAULT 1` i od razu robi `DROP DEFAULT`. |
| `catalog/tests.py`, `repertoire/tests.py`, `reservations/tests.py` — flaga, sale, dane istniejących testów | testy podstawowych funkcji | wymaganie wspólne L28, s. 8; przypomnienie L28, s. 15 | A | Po etapie A: 118 testów, wynik OK. Po etapach B–D i scaleniu `main` z K09/K12: 177 testów, wynik OK. |
| `repertoire/harmonogram.py`, `repertoire/admin.py` (`SeansAdminForm.clean`), `catalog/admin.py` (`FilmAdminForm.clean`) — kontrola kolizji w sali dla dodania i zmiany seansu oraz zmiany czasu trwania filmu | walidacja formularza ModelForm, zapytania ORM (`filter`, `exclude`, `select_related`), praca z datą i czasem | L20, s. 7 i 15; L23, s. 3–8 i 12–14; projekt L28, s. 10 | A | Przedziały półotwarte liczone w rzeczywistych minutach (UTC). Błąd wskazuje kolidujące pokazy i salę. Reguły z `Europe/Warsaw` (północ, obie zmiany czasu) to rozszerzenie kursu, kategoria B. |
| `repertoire/harmonogram.py` — `zablokuj_harmonogram()`, `zapisz_seans_w_harmonogramie()`; `transaction.atomic` (widok Admina i funkcja serwisowa) | transakcje i blokowanie, jedna blokada `pg_advisory_xact_lock` dla zapisów harmonogramu | L18, s. 21–24; L29, s. 13 | B (pojęcie transakcji i blokady), D (`pg_advisory_xact_lock`) | Mapa potwierdza transakcje i blokowanie rekordów, nie ma wpisu o blokadach doradczych PostgreSQL. |
| `catalog/admin.py` — `czy_archiwum` w formularzu, `list_display` i `list_filter`; `repertoire/harmonogram.py` — `sprawdz_film`, reguła archiwizacji | Django Admin: `list_display`, `list_filter`, formularz modelu | L23, s. 3–8 i 12–14; wymaganie wspólne L28, s. 8 | A | Archiwizacja przechodzi tylko bez trwających i przyszłych pokazów (koniec równy chwili sprawdzenia = zakończony). Nowy pokaz archiwalnego filmu jest odrzucany do przywrócenia. |
| `repertoire/kwoty.py` — `formatuj_kwote`; `repertoire/admin.py` — pole `cena_zl` (`DecimalField`) i kolumna `cena`; `reservations/admin.py` — kolumna `kwota` | własne metody w `list_display`, formularze Django, arytmetyka `Decimal` | L23, s. 3–8 i 12–14; L20, s. 10–13 | A (`list_display`, formularz), D (`Decimal` i przeliczanie zł→grosze) | Wejście w złotych, zapis w groszach, bez cichego zaokrąglania. Format `24,99 zł` lub `Free`. |
| `repertoire/test_harmonogram.py` — `TransactionTestCase`, dwa połączenia PostgreSQL w wątkach (`ThreadPoolExecutor`, `pg_locks`) | test współbieżności | brak potwierdzonego przykładu w lekcjach 1–34 | C | Test dwóch zapisów w początkowo pustej sali i wspólnej blokady archiwizacji z dodaniem pokazu. |
| `repertoire/tests.py` — `TestCase` i `TransactionTestCase` przy migracji wstecz | `TestCase`, `TransactionTestCase`, `APIClient` i test współbieżności | brak potwierdzonego przykładu w lekcjach 1–34 | C | Mapa wprost nie przypisuje tych klas do kursu. Etapy B–D dodają test współbieżności (osobny wiersz). `APIClient` nie jest używany. |
| `repertoire/models.py` i `0004` — `CheckConstraint` `numer_sali IN (1, 2, 3)` | ograniczenie CHECK modelu | — | D | Mapa nie wymienia `CheckConstraint`. Zostają dotychczasowe CHECK pojemności i ceny. |
| `repertoire/models.py` — `Seans.Sala` jako `IntegerChoices` | `IntegerChoices` | — | D | Mapa obejmuje modele, bez osobnego wpisu o `choices`. |
| `repertoire/migrations/0003_przerwij_gdy_sa_seanse.py` — `RunPython` | migracja danych `RunPython` | — | D | Mapa potwierdza migracje Django, bez osobnego wpisu o `RunPython`. Przy niepustej tabeli seansów migracja zgłasza `RuntimeError` i nie zapisuje zmian. |

### Baza wiedzy

**Lekcja 23 — Konfiguracja panelu administracyjnego Django, s. 1 (akapit pod tytułem)**
> „modyfikować wygląd i działanie panelu admina”

**Powiązanie z przyrostem:** formularze `FilmAdminForm` i `SeansAdminForm`, kolumny sali, archiwum i ceny oraz filtry są dostosowaniem panelu Admina.

**Lekcja 22 — Zaawansowana Praca z Bazą Danych w Django, s. 1 (akapit pod tytułem)**
> „jak projektować strukturę danych w sposób profesjonalny (normalizacja)”

**Powiązanie z przyrostem:** `Film.czy_archiwum` i `Seans.numer_sali` są polami modeli, a nowe migracje zapisują je w schemacie.

**Lekcja 28, s. 1–9**
> „wspólne wymagania dotyczące testów oraz mediów”

**Powiązanie z przyrostem:** testy sprawdzają domyślną flagę, dozwolone sale i przerwanie migracji przy istniejących seansach.

### Weryfikacja

- Uruchomione: `python manage.py check` — `System check identified no issues (0 silenced)`.
- Uruchomione: `python manage.py makemigrations --check --dry-run` — `No changes detected`.
- Uruchomione: `python manage.py showmigrations catalog repertoire reservations` — na roboczej bazie `kinomania_k06b` migracje tych aplikacji są niezaaplikowane, łącznie z `catalog.0005_film_czy_archiwum`, `repertoire.0003_przerwij_gdy_sa_seanse` i `repertoire.0004_seans_numer_sali`.
- Uruchomione: `python manage.py migrate --plan` — plan zawiera dodanie `czy_archiwum`, strażnik `RunPython` i dodanie `numer_sali` z CHECK. Plan nie został zastosowany.
- Uruchomione: `python manage.py sqlmigrate catalog 0005` — `ADD COLUMN "czy_archiwum" boolean DEFAULT false NOT NULL`, potem `DROP DEFAULT`.
- Uruchomione: `python manage.py sqlmigrate repertoire 0003` — operacja `RunPython` nie da się zapisać jako SQL.
- Uruchomione: `python manage.py sqlmigrate repertoire 0004` — `ADD COLUMN "numer_sali" integer DEFAULT 1 NOT NULL`, `DROP DEFAULT`, potem `CHECK ("numer_sali" IN (1, 2, 3))`.
- Uruchomione: `python manage.py test catalog.tests.ModeleKataloguTests.test_czy_archiwum_nowego_filmu_jest_false repertoire.tests.SchematSaliTests repertoire.tests.MigracjaNumeruSaliTests -v 2` — 9 testów, `OK`, w 0,343 s, baza `test_kinomania_k06b`.
- Uruchomione: `python manage.py test -v 1` — 118 testów, `OK`, w 30,768 s. Brak pominiętych testów. Baza testowa z `DB_NAME=kinomania_k06b`.
- `git diff --check` nie zgłasza błędów białych znaków.
- Pominięte: `migrate` na roboczej bazie `kinomania_k06b`.
- Etapy B–D: scalono `origin/main` (K09, K12). Uruchomione: `python manage.py test -v 1` — 177 testów, `OK`, w 44 s, baza `test_kinomania_k06b`. Dopisano 35 testów w `repertoire/test_harmonogram.py`, w tym 2 współbieżne na PostgreSQL. Po scaleniu `main` jeden istniejący test K12 (`formularz_pojemnosci`) wymagał dopisania `numer_sali` i `cena_zl`. Testy K06/K12 dostosowano do jednostki złotych w formularzu.
- Uruchomione: `python manage.py check` — bez uwag; `makemigrations --check --dry-run` — `No changes detected` (etapy B–D nie dodają migracji); `git diff --check` — bez błędów.
- Pominięte: `migrate` na roboczej bazie `kinomania_k06b` i ręczne sprawdzenie w przeglądarce.
- Kod tworzący seanse poza Adminem (np. generator K07) powinien używać `repertoire.harmonogram.zapisz_seans_w_harmonogramie()`. Sama metoda `Seans.save()` nie sprawdza kolizji.

### Poza potwierdzonym zakresem kursu

- `django.test.TestCase` i `django.test.TransactionTestCase` oraz test współbieżności na dwóch połączeniach — kategoria C w tabeli.

### Niepotwierdzone

- `CheckConstraint`, `IntegerChoices`, `RunPython`, `pg_advisory_xact_lock` i `Decimal` — kategoria D w tabeli.

---

## K07 — Zwykły `seed_db`

**Status** — zaakceptowany.

**Data** — 2026-11-18.

### Zmiany i pliki

- `catalog/seed.py` buduje stały zestaw danych z Fakera (`pl_PL`, stałe ziarno): 16 filmów spoza archiwum i 3 archiwalne, 36 aktorów, 10 reżyserów, część plakatów i zdjęć jako lokalne pliki JPEG/PNG z Pillow. Rekordy zestawu są rozpoznawane po tytule filmu i imieniu i nazwisku osoby, a seanse po filmie, sali i godzinie.
- Harmonogram obejmuje 5 dni od jutra, sale 1–3 i godziny 11:00, 15:00 i 19:00. Film w slocie zależy od daty kalendarzowej, więc uruchomienie w kolejnym dniu trafia w istniejące pokazy. Seanse zapisuje `zapisz_seans_w_harmonogramie`, rezerwacje konta `widz_demo` tworzy `zarezerwuj`, a archiwizację sprawdza `sprawdz_film`. Gdy wszystkie przyszłe pokazy zestawu są pełne, powstaje jeden zastępczy pokaz o 22:30 następnego dnia.
- `catalog/management/commands/seed_db.py` udostępnia komendę `python manage.py seed_db` i wypisuje podsumowanie.
- `catalog/test_seed.py` zawiera 12 testów K07. `requirements.txt` dodaje Faker. `README.md` i `docs/project-guide.md` opisują uruchomienie.

### Weryfikacja

| Polecenie | Wynik na Django 6.1.3, Faker 40.54.0 i PostgreSQL |
|---|---|
| `python manage.py check` | 0 problemów |
| `python manage.py makemigrations --check --dry-run` | Brak zmian |
| `python manage.py test` | 196/196 (w tym 12 testów K07) |

### Pokrycie materiałami kursu

| Kategoria | Mechanizm i miejsce w kodzie | Odniesienie |
|---|---|---|
| A | Faker w generatorze `catalog/seed.py` i własna komenda dziedzicząca po `BaseCommand` w `catalog/management/commands/seed_db.py`. | L22, s. 6–7; wymaganie wspólne L28, s. 8 |
| B | Idempotentny zapis zestawu przez klucze naturalne, `get_or_create` i aktualizację rekordów ORM w `catalog/seed.py`. | Rozszerzenie wpisu „Django, modele, relacje ORM i migracje”, L19, s. 6 i 10; L20, s. 7 i 15; L22, s. 2–3 |
| A | Testy komendy i generatora w `catalog/test_seed.py`. | Wymaganie wspólne L28, s. 8 (wymóg pisania testów) |
| D | Generowanie plików JPEG/PNG przez Pillow w `catalog/seed.py`. | Wskazane wpisy mapy nie dokumentują tworzenia obrazów w kodzie. |

### Baza wiedzy

- **L22 — Zaawansowana Praca z Bazą Danych w Django, s. 6–7.** Kotwica „Faker i własna komenda Django dziedzicząca po `BaseCommand`” odpowiada komendzie `seed_db` i generatorowi danych opartemu na Fakerze.

---

## K08 — Tryb resetu seedera

**Status:** zaakceptowany
**Data:** 2026-11-19

### Zmiany i pliki

- `catalog/seed.py` — `usun_dane_domenowe()` usuwa w kolejności rezerwacje, seanse, filmy, aktorów i reżyserów. Liczy rekordy przed `delete()`. `zresetuj_baze()` obejmuje blokadę harmonogramu, sprawdzenie słownika gatunków, usunięcie i `wypelnij_baze()` jedną transakcją `transaction.atomic()`. Brak gatunków podnosi `BladSeedera` przed usunięciem. `Statystyki.podsumowanie()` dopisuje wiersz „Usunięto” tylko przy resecie.
- `catalog/management/commands/seed_db.py` — flagi `--reset` i `--yes`. Samo `--reset` albo samo `--yes` kończy się `CommandError` i nic nie kasuje. Po resecie wynik podaje nazwę bazy. Zwykłe `seed_db` woła dalej tylko `wypelnij_baze()`.
- `catalog/test_seed.py` — klasa `SeedDbResetTests` i `SeedDbResetTransakcjaTests` (`TransactionTestCase`; słownik gatunków tworzony w `setUp`, bez `serialized_rollback`). Istniejące testy K07 bez zmian zachowania.
- Modele, migracje, repertuar, rezerwacje, konta, szablony i zależności bez zmian. Pliki w `MEDIA_ROOT` nie są kasowane. Sekwencje identyfikatorów nie są zerowane. Nie ma straży `DEBUG`.

### Weryfikacja

Wyniki na Django 6.1.3 i PostgreSQL, branch `feat/K08-seed-reset`. Baza testowa `test_kinomania`. `runserver` i `seed_db` na bazie roboczej nie były uruchamiane.

| Polecenie | Wynik |
|---|---|
| `python manage.py test catalog.test_seed -v 1` | 24/24 OK w 14,393 s |
| `python manage.py check` | 0 problemów |
| `python manage.py makemigrations --check --dry-run` | Brak zmian |
| `python manage.py test -v 1` | 319/319 OK w 72,685 s |

Do 307 testów z `main` po K16 doszło 12 w `catalog/test_seed.py`. `git diff --check` nie zgłosił błędów białych znaków.

Skrajne przypadki są w testach: reset pustej bazy, film archiwalny z seansem w przeszłości i w przyszłości, dwa resety z rzędu, brak słownika, błąd w trakcie odtwarzania, rezerwacje kilku użytkowników (w tym anulowana) na jednym seansie oraz film ze wszystkimi gatunkami, czterema aktorami i trzema reżyserami.

### Pokrycie materiałami kursu

| Kategoria | Mechanizm i miejsce w kodzie | Odniesienie |
|---|---|---|
| A | Komenda dziedzicząca po `BaseCommand` z argumentami `--reset` i `--yes` w `catalog/management/commands/seed_db.py`. | L22, s. 6–7 |
| A | `count()` i `delete()` w `usun_dane_domenowe()` w `catalog/seed.py`. | L19, s. 6 i 10; L20, s. 7 i 15; L22, s. 2–3 |
| A | `transaction.atomic()` w `zresetuj_baze()` w `catalog/seed.py`. Ta sama transakcja bierze istniejącą blokadę harmonogramu. | L18, s. 21–24; `transaction.atomic` w L29, s. 13 |
| A | Testy komendy resetu w `catalog/test_seed.py`. | Wymaganie wspólne L28, s. 8; przypomnienie L28, s. 15 |
| C | `django.test.TestCase` i `TransactionTestCase` w `catalog/test_seed.py`. | Brak potwierdzonego przykładu w lekcjach 1–34 |
| D | Wypisanie `connection.settings_dict["NAME"]` po resecie w `catalog/management/commands/seed_db.py`. | Mapa nie opisuje wypisywania nazwy bazy. |

### Baza wiedzy

- **L22 — Zaawansowana Praca z Bazą Danych w Django, s. 6–7.** Kotwica „Faker i własna komenda Django dziedzicząca po `BaseCommand`”. `seed_db` dostaje flagi `--reset` i `--yes`, a odtworzenie zestawu nadal idzie przez generator K07.
- **L19, s. 6 i 10; L20, s. 7 i 15; L22, s. 2–3.** Kotwica „Modele, migracje i `models.ForeignKey(...)`; relacje ORM.” Reset liczy i usuwa rekordy ORM w kolejności wymuszonej przez `PROTECT` na `Seans.film`.
- **L18, s. 21–24; L29, s. 13.** Kotwica „Transakcje, blokowanie rekordu i `transaction.atomic`.” Usunięcie i odtworzenie zestawu są w jednej transakcji, więc błąd odtwarzania przywraca ręcznie dodane rekordy.

---

## K09 — Rejestracja, logowanie i wylogowanie

**Status:** zaakceptowany
**Data:** 2026-11-17

| Zmiana w kodzie i lokalizacja | Faktycznie użyty mechanizm | Lekcja i strona | Pokrycie | Uwagi |
|---|---|---|---|---|
| `accounts/views.py` — `register` zapisuje `UserCreationForm` i nie woła `login()`; `accounts/urls.py` — `LoginView` z `redirect_authenticated_user=False` oraz `LogoutView`; `config/settings.py` — `LOGIN_URL` i `LOGIN_REDIRECT_URL` wskazują `accounts:login`; `accounts/test_urls.py` — `login_required` | Django Auth, rejestracja, logowanie i ochrona widoków | L24, s. 2–7; kotwica L24, s. 2–8 | A | Formularz ma nazwę użytkownika i dwa hasła, bez e-maila. Po zapisie jest komunikat i przekierowanie do logowania. Bez `next` zostaje jedno przekierowanie i odpowiedź 200 ze stanem sesji. GET wylogowania zwraca 405 i nie kończy sesji. Chroniony cel jest tylko w testowym URLconf. |
| `templates/base.html` — bloki `title` i `content`, nawigacja i pętla Messages; `accounts/templates/accounts/register.html`, `login.html`, `logged_out.html` — formularze z `{% csrf_token %}` | Szablony Django, formularze, CSRF i pliki statyczne | L20, s. 10–13; L21, s. 8 | A | Szablony kont rozszerzają `base.html`. Każdy POST ma token CSRF. Krótki CSS jest w szablonie, nie w osobnym pliku. Ta sama kotwica wspomina filtrowanie QuerySet i paginację; ten diff ich nie używa. |
| `accounts/tests.py` — 12 testów klienta Django | testy podstawowych funkcji | wymaganie wspólne L28, s. 8; przypomnienie L28, s. 15 | A | Rejestracja, błędy formularza, trzy role, ogólny błąd logowania, `next`, CSRF, wylogowanie POST i nawigacja. |
| `accounts/tests.py` — `django.test.TestCase` | `TestCase`, `TransactionTestCase`, `APIClient` i test współbieżności | brak potwierdzonego przykładu w lekcjach 1–34 | C | Mapa wprost nie przypisuje `TestCase` do kursu. Ten diff nie dodaje `TransactionTestCase` ani `APIClient`. |
| `templates/base.html` — `viewport`, zawijanie nawigacji, `:focus-visible` i etykiety pól | Responsywność i dostępność interfejsu | brak potwierdzonego pokrycia w lekcjach 1–34 | C | Mapa potwierdza brak tego zagadnienia. Układ nie jest zatwierdzonym design systemem. |
| `accounts/views.py` — `messages.success`; `templates/base.html` — pętla `messages` | Django Messages | — | D | Mapa nie opisuje frameworka komunikatów. |
| `accounts/views.py` — `sensitive_post_parameters` i `never_cache` | ukrywanie parametrów POST i wyłączenie cache widoku | — | D | Mapa nie opisuje tych dekoratorów. CSRF jest osobno jako A. |
| `accounts/tests.py` — `Client(enforce_csrf_checks=True)` | wymuszenie CSRF w kliencie testowym | — | D | Mapa omawia CSRF, bez tej flagi klienta. |

### Baza wiedzy

**Lekcja 24 — Uwierzytelnianie i Autoryzacja Użytkowników w Django, s. 1 (akapit pod tytułem)**
> „systemem logowania, rejestracji i zarządzania sesją użytkownika”

**Powiązanie z przyrostem:** rejestracja, logowanie i wylogowanie korzystają z Django Auth i sesji, bez własnego modelu użytkownika.

**Lekcja 20, s. 10–13, i lekcja 21, s. 8 (kotwica mapy)**
> „Szablony i formularze Django, `{% csrf_token %}`”

**Powiązanie z przyrostem:** formularze rejestracji, logowania i wylogowania są w szablonach rozszerzających `base.html` i wysyłają token CSRF.

### Weryfikacja

- Uruchomione: `./venv/bin/python manage.py check` — `System check identified no issues (0 silenced)`.
- Uruchomione: `./venv/bin/python manage.py makemigrations --check --dry-run` — `No changes detected`.
- Uruchomione: `./venv/bin/python manage.py test accounts -v 2` — 12 testów, `OK`, w 4,935 s. Baza `test_kinomania_k09`, potem usunięta.
- Uruchomione: `./venv/bin/python manage.py test -v 1` — 121 testów, `OK`, w 36,309 s. Przy `-v 1` runner nie wypisał nazwy bazy; to ta sama konfiguracja `DB_NAME=kinomania_k09`, a przebieg `accounts` w tym samym poleceniu utworzył i usunął `test_kinomania_k09`. Brak pominiętych testów.
- Pominięte: `migrate`, reset, seed i tworzenie kont na roboczej bazie `kinomania_k09`.
- Pominięte: przegląd w przeglądarce. Strony sprawdził klient testowy Django.
- Pominięte: ponowne `grok inspect`. Sesja dostała `Agents.md` oraz reguły backend, frontend, shared i testing.

### Poza potwierdzonym zakresem kursu

- `django.test.TestCase` — kategoria C w tabeli.
- Responsywność i dostępność interfejsu — kategoria C w tabeli.

### Niepotwierdzone

- Django Messages, `sensitive_post_parameters`, `never_cache` i `Client(enforce_csrf_checks=True)` — kategoria D w tabeli.

---

## K10 — Strona główna, film i nawigacja

**Status** — zaakceptowany.

**Data** — 2026-11-18.

### Zmiany i pliki

- `catalog/urls.py`, `catalog/views.py`, `config/urls.py` udostępniają stronę główną i szczegóły filmu spoza archiwum. Widok pobiera relacje katalogu oraz przyszłe seanse posortowane po czasie. Korzysta ze wspólnych funkcji zajętości i formatowania cen.
- `catalog/templates/catalog/strona_glowna.html`, `film.html` i `osoby.html` prezentują kino, dane filmu, portrety, opcjonalny zwiastun i pokazy z salą, czasem warszawskim, ceną i oznaczeniem pełnego seansu. Brak pliku uruchamia wspólną grafikę zastępczą.
- `templates/base.html` zawiera wspólną nawigację. W `config/settings.py` domyślny cel logowania wskazuje `/`. Bezpieczny `next` nadal ma pierwszeństwo.
- `catalog/test_views.py` zawiera siedem testów K10. `accounts/tests.py` i `accounts/test_urls.py` uwzględniają nowy cel i nawigację. Instrukcje sprawdzenia stron są w `README.md` i `docs/project-guide.md`.

### Weryfikacja

| Polecenie | Wynik na Django 6.1.3 i PostgreSQL 17.11 |
|---|---|
| `python manage.py check` | 0 problemów |
| `python manage.py makemigrations --check --dry-run` | Brak zmian |
| `python manage.py test catalog accounts -v 2` | 70/70 |
| `python manage.py test -v 1` | 184/184 |

W Chromium przy szerokościach 360 i 1280 px sprawdzono stronę główną, szczegóły filmu i logowanie. Nawigacja była widoczna, obrazy filmu wczytały się, a układ mieścił się w szerokości ekranu.

Gość otwierający stronę filmu generuje pięć zapytań zarówno przy jednym, jak i pięciu aktorach, reżyserach i seansach. Test seansów obejmuje dokładną granicę rozpoczęcia, zmianę daty po przeliczeniu UTC na czas warszawski i anulowaną rezerwację. Archiwalny film zwraca 404 dla wszystkich czterech ról.

### Pokrycie materiałami kursu

| Kategoria | Mechanizm i miejsce w kodzie | Odniesienie |
|---|---|---|
| A | Renderowanie stron i szablony Django w `catalog/views.py` i `catalog/templates/catalog/`. | L20, s. 10–13 i L21, s. 8 |
| A | Użycie wspólnej grafiki zastępczej przez tag `static` w `catalog/templates/catalog/film.html`. | Wpis mapy „Szablony Django, formularze, CSRF i pliki statyczne”, L20, s. 10–13 i L21, s. 8 |
| A | Filtrowanie QuerySet po archiwizacji i czasie rozpoczęcia w `catalog/views.py`. | L20, s. 12–13 i L21, s. 3 |
| B | Zastosowanie QuerySet do pobrania relacji filmu i obliczenia zajętości grupy seansów w `catalog/views.py`. | Rozszerzenie filtrowania QuerySet z L20, s. 12–13 i L21, s. 3 |
| D | Pomiar zapytań przez `assertNumQueries` w `catalog/test_views.py`. | Wskazane wpisy mapy nie dokumentują tej asercji. |

### Baza wiedzy

- **L20 — Django - Widoki, Modele i Szablony, s. 10–13 oraz L21, s. 8.** Kotwica „Szablony i formularze Django” odpowiada renderowaniu strony filmu i odziedziczonej nawigacji. Formularz wylogowania w tej nawigacji zachowuje `{% csrf_token %}`.
- **L20, s. 12–13 oraz L21, s. 3.** Kotwica „filtrowanie QuerySet” odpowiada doborowi dostępnego filmu i przyszłych seansów w `catalog/views.py`.

---

## K11 — HTML-owy repertuar

**Status:** zaakceptowany
**Data:** 2026-11-19

### Zmiany i pliki

- `repertoire/urls.py` i `config/urls.py` udostępniają `/repertuar/` pod nazwą `repertoire:repertuar`. `repertoire/views.py` bierze jedno `now()` na żądanie i renderuje stronę.
- `repertoire/forms.py` czyta filtry GET. Pusta wartość oznacza brak filtra. Błędna wartość zostaje błędem pola i nie uruchamia listy. `repertoire/repertuar.py` stosuje już sprawdzone filtry: wyklucza archiwum, dobiera przyszłe seanse albo dobę `Europe/Warsaw`, liczy zajętość przez `wyrazenie_zajetych_miejsc()` i grupuje karty po filmie.
- `repertoire/templates/repertoire/repertuar.html`, `_karta_filmu.html` i `_paginacja.html` pokazują formularz, jedną kartę na film, sale, czas warszawski i strony po 12 kart. Formularz jest typu GET i nie zawiera tokena CSRF. Nie ma ceny ani akcji rezerwacji.
- `templates/base.html` i `catalog/templates/catalog/strona_glowna.html` prowadzą do repertuaru tagiem `{% url %}`. W `base.html` doszło kilka reguł układu kart i filtrów. `accounts/test_urls.py` dołącza tę samą trasę, żeby testy logowania mogły wyrenderować nawigację.
- `repertoire/test_views.py` zawiera 18 testów strony. `catalog/test_views.py` sprawdza odnośnik przez `reverse`.

### Weryfikacja

| Polecenie | Wynik na Django 6.1.3 i PostgreSQL, baza `test_kinomania` |
|---|---|
| `python manage.py check` | 0 problemów |
| `python manage.py makemigrations --check --dry-run` | Brak zmian |
| `python manage.py test repertoire` | 94/94 w 16,155 s |
| `python manage.py test -v 1` | 214/214 w 53,635 s |

Do istniejących 196 testów doszło 18. `git diff --check` nie zgłosił błędów białych znaków.

Na roboczej bazie `kinomania` `migrate --check` nie wykazało zaległych migracji. `seed_db` zaktualizował 19 filmów i konto demo oraz dopisał 9 seansów i 1 rezerwację. Serwer deweloperski pod `http://127.0.0.1:8000/`:

- Gość: strona główna ma dwa odnośniki do `/repertuar/`. Repertuar zwraca 200, 12 kart na stronie 1 z 2 (42 seanse) i 4 karty na stronie 2 (12 seansów). Razem 16 filmów. Lista gatunków ma 13 pozycji i opcję „Wszystkie gatunki”.
- Pusty wynik dla nieistniejącego tytułu i dla daty 1999-01-01. `genre=abc` zwraca 200 z błędem pola i bez listy. `page=99` zwraca 404. Gatunek Akcja z `available_only=true` zostawia 1 kartę i 3 seanse, a formularz zachowuje wybór.
- Po zalogowaniu na `widz_demo` nawigacja pokazuje „Wyloguj”, a repertuar nadal ma 12 kart i stronę 1 z 2. Odnośnik ze strony filmu zwraca 200. Hasło konta demo wróciło do stanu nieużywalnego, tak jak po `seed_db`.

Szerokości 360 i 1280 px nie były sprawdzane w przeglądarce. W tej sesji nie ma narzędzi przeglądarki.

### Pokrycie materiałami kursu

| Kategoria | Mechanizm i miejsce w kodzie | Odniesienie |
|---|---|---|
| A | Szablony repertuaru i formularz GET w `repertoire/templates/repertoire/` oraz `repertoire/forms.py`. | L20, s. 10–13 i L21, s. 8 |
| A | Filtrowanie QuerySet i paginacja po 12 filmach w `repertoire/repertuar.py` i `repertoire/views.py`. | L20, s. 12–13 i L21, s. 3 |
| B | `prefetch_related` i `Prefetch` gatunków oraz pasujących seansów z zajętością w `repertoire/repertuar.py`. | L18, s. 14–15 |
| B | Dobowa granica i prezentacja godziny w `Europe/Warsaw` w `repertoire/repertuar.py` i `_karta_filmu.html`. | Projekt L28, s. 10 |
| C | `django.test.TestCase` w `repertoire/test_views.py`. | Brak przykładu w lekcjach 1–34 |
| C | Kilka reguł CSS w `templates/base.html` i `aria-label` paginacji. | Responsywność i dostępność: brak pokrycia w lekcjach 1–34 |
| D | Porównanie liczby zapytań dla 1 i 12 filmów przez `CaptureQueriesContext`. | Wskazane wpisy mapy nie dokumentują tej asercji. |

### Baza wiedzy

- **L20 — Django - Widoki, Modele i Szablony, s. 10–13 oraz L21, s. 3 i 8.** Kotwica „Szablony i formularze Django, `{% csrf_token %}`, filtrowanie QuerySet i paginacja.” Szablon repertuaru rozszerza bazę, formularz GET przekazuje filtry, a `Paginator` dzieli karty filmów. Logika zapytania jest w `seanse_repertuaru` i `filmy_repertuaru`.
- **L18, s. 14–15.** Kotwica „Problem N+1 i ładowanie powiązanych danych.” `Prefetch` ładuje gatunki i przefiltrowane seanse razem z adnotacją zajętości, więc liczba zapytań nie rośnie z liczbą kart.
- **Projekt L28, s. 10.** Mapa: praca z datą i czasem jest kategorią A, a reguła strefy `Europe/Warsaw` jest rozszerzeniem B. Doba filtra jest liczona od lokalnej północy do następnej, a karta pokazuje godzinę w tej strefie.

---

## K12 — Transakcyjna logika rezerwacji

**Status:** zaakceptowany
**Data:** 2026-11-17

### Weryfikacja

Django 6.1.3. `manage.py check` zakończone bez uwag. Pełny zestaw: 121/121 OK w 32,482 s na PostgreSQL 17.11, baza testowa `test_kinomania_k12rev`. Pierwszy przebieg na `test_kinomania` przerwał się, bo równoległy proces usunął tę bazę w trakcie; nie był to błąd asercji.

Poprzednia weryfikacja współbieżności zostaje ważna: dwa połączenia rywalizowały o ostatnie miejsce oraz o zmianę pojemności, PostgreSQL wskazał blokującą transakcję przez `pg_blocking_pids()`, a osobny test uzyskał `LockNotAvailable` przed odczytem zajętości. Te testy weszły w zestaw 121 i przeszły ponownie. Ta poprawka nie zmienia modeli; `makemigrations` nie było ponawiane.

### Pokrycie

| Mechanizm | Lokalizacja | Kategoria i źródło |
| --- | --- | --- |
| Jedna transakcja obejmuje kontrolę i zapis rezerwacji | `reservations/uslugi.py`, `zarezerwuj` | A — L18, s. 21–24, oraz L29, s. 13 |
| Blokada wiersza przed sumowaniem miejsc | `repertoire/zajetosc.py`, `seans_i_zajetosc_po_blokadzie` | B — adaptacja blokady z SQLAlchemy do ORM Django, L18, s. 21–24 |
| Odczyt seansu bez `select_for_update` przed odrzuceniem minionego pokazu | `reservations/uslugi.py`, `zarezerwuj` | D — mapa nie ma osobnej kotwicy dla odczytu poprzedzającego blokadę |
| TestCase, TransactionTestCase i testy równoległych transakcji | `reservations/tests.py` | C — mapa, wiersz „TestCase, TransactionTestCase, APIClient i test współbieżności”: „Brak potwierdzonego przykładu w lekcjach 1–34”; „Nie przypisuj tych konkretnych technik do kursu.” |
| Kody ValidationError, w tym mapowanie `ValueError` i `TypeError` oraz sprawdzenie `is_active` i zapisanego użytkownika | `reservations/uslugi.py`, `zarezerwuj` | D — brak potwierdzonej kotwicy dla tego kontraktu |

### Baza wiedzy

L18, s. 21–24, i L29, s. 13. Kotwica mapy: „Transakcje, blokowanie rekordu i `transaction.atomic`”. W K12 blokada konkretnego seansu poprzedza odczyt miejsc, a transakcja obejmuje także zapis rezerwacji. Miniony seans jest odrzucany wcześniejszym odczytem, bez tej blokady. Druga transakcja może podjąć decyzję po zwolnieniu wiersza.

---

## K13 — Formularz i potwierdzenie rezerwacji

**Status:** zaakceptowany
**Data:** 2026-11-19

### Zmiany i pliki

- `reservations/urls.py` i `config/urls.py` udostępniają `/rezerwacje/seans/<id>/` (`reservations:rezerwuj`) oraz `/rezerwacje/<pk>/potwierdzenie/` (`reservations:potwierdzenie`).
- `reservations/forms.py` ma jedno pole `ilosc_miejsc`. Formularz zamienia tekst na `int` z zakresu kolumny i nie sprawdza dostępności ani czasu seansu.
- `reservations/views.py` chroni oba widoki przez `login_required`. Zapis woła wyłącznie `zarezerwuj` z K12. Po błędzie strona pokazuje aktualny stan seansu. Sukces robi przekierowanie na potwierdzenie. Potwierdzenie czyta tylko rezerwację `request.user`, także po archiwizacji filmu.
- `reservations/templates/reservations/rezerwuj.html` i `potwierdzenie.html` rozszerzają `base.html`. Termin jest w `Europe/Warsaw`, kwota pochodzi z `formatuj_kwote`, a formularz ma `{% csrf_token %}`.
- `catalog/templates/catalog/film.html` prowadzi „Zarezerwuj” do formularza przy przyszłym seansie z wolnymi miejscami. Pełny seans zostaje przy etykiecie bez odnośnika. Karty repertuaru bez zmian.
- `reservations/test_views.py` ma 22 testy widoków. `catalog/test_views.py` uwzględnia odnośnik na stronie filmu.

### Weryfikacja

Wyniki sprzed poprawki, na `2af1a6d`:

| Polecenie | Wynik na Django 6.1.3 i PostgreSQL |
|---|---|
| `python manage.py test reservations catalog.test_views -v 1` | 67/67 OK w 17,597 s |
| `python manage.py check` | 0 problemów |
| `python manage.py makemigrations --check --dry-run` | Brak zmian |

Wyniki po poprawce, zapisane na `c25cb91`:

| Polecenie | Wynik na Django 6.1.3 i PostgreSQL |
|---|---|
| `python manage.py test reservations catalog -v 1` | 130/130 OK w 39,576 s |
| `python manage.py test -v 1` | 236/236 OK w 59,827 s |

Pełny przebieg na `c25cb91` obejmował też `check` (0 problemów) i `makemigrations --check --dry-run` (brak zmian). Do istniejących 214 testów doszło 22. `git diff --check` nie zgłosił błędów białych znaków. Modeli ani migracji nie zmieniano. Serwer deweloperski i `seed_db` nie były uruchamiane.

Skrajne liczby miejsc (0, ujemna, pusta, nieliczbowa, ułamkowa, większa niż kolumna `integer`, powtórzony parametr POST) dają 200 i nie tworzą rezerwacji. Nieistniejący oraz skrajny identyfikator dają 404, a seans rozpoczęty dokładnie o bieżącej chwili pokazuje stronę bez formularza. Żaden z tych przypadków nie daje odpowiedzi 500.

### Pokrycie materiałami kursu

| Kategoria | Mechanizm i miejsce w kodzie | Odniesienie |
|---|---|---|
| A | `login_required` na formularzu i potwierdzeniu w `reservations/views.py`. Powrót gościa używa istniejącego logowania i parametru `next`. | L24, s. 2–8 |
| A | Formularz liczby miejsc, szablony rezerwacji i `{% csrf_token %}` w `reservations/forms.py` oraz `reservations/templates/reservations/`. | L20, s. 10–13 i L21, s. 8 |
| A | QuerySet seansu wyklucza film archiwalny w `reservations/views.py`. | L20, s. 12–13 i L21, s. 3 |
| B | `select_related` filmu przy formularzu i potwierdzeniu w `reservations/views.py`. | L18, s. 14–15 |
| B | Prezentacja terminu w `{% timezone "Europe/Warsaw" %}` w szablonach rezerwacji i w `aria-label` odnośnika na stronie filmu. Od refaktoru P1 bez znacznika: strefę daje `TIME_ZONE`. | Projekt L28, s. 10 |
| C | `django.test.TestCase` i klient Django w `reservations/test_views.py`. | Brak przykładu w lekcjach 1–34 |
| C | `aria-label` odnośnika „Zarezerwuj” w `catalog/templates/catalog/film.html`. | Responsywność i dostępność: brak pokrycia w lekcjach 1–34 |
| D | `messages.success` po zapisie w `reservations/views.py`. | Wskazane wpisy mapy nie dokumentują Django Messages. |

### Baza wiedzy

- **L24, s. 2–8.** Kotwica „`UserCreationForm`, `LoginView`, `LogoutView`, sesja i `login_required`.” Oba widoki rezerwacji mają `login_required`. Gość dostaje adres logowania z `next` i po zalogowaniu wraca do formularza tego samego seansu.
- **L20, s. 10–13 oraz L21, s. 8.** Kotwica „Szablony i formularze Django, `{% csrf_token %}`, filtrowanie QuerySet i paginacja.” Szablony rozszerzają bazę, formularz POST ma token CSRF, a widok odrzuca seans filmu archiwalnego filtrem QuerySet.
- **L18, s. 14–15.** Kotwica „Problem N+1 i ładowanie powiązanych danych.” `select_related("film")` oraz `select_related("seans__film")` pobierają tytuł razem z seansem albo rezerwacją.
- **Projekt L28, s. 10.** Mapa: praca z datą i czasem jest kategorią A, a reguła strefy `Europe/Warsaw` jest rozszerzeniem B. Szablony pokazują godzinę seansu w tej strefie, także gdy zapis w bazie jest w UTC.

---

## K14 — Moje rezerwacje

**Status:** zaakceptowany
**Data:** 2026-11-19

### Zmiany i pliki

- `accounts/views.py` dodaje `moje_rezerwacje`. Widok wymaga zalogowania, przyjmuje tylko GET i HEAD, a zapytanie jest ograniczone do `request.user` z `select_related("seans__film")`. Kolejność to najnowsza rezerwacja na górze (`-czas_utworzenia`, potem `-pk`). Kwota powstaje przez `formatuj_kwote`, tak jak na potwierdzeniu z K13. Szablon nie ma własnego filtra. Komentarz nad `@csrf_exempt` mówi, że zwolnienie jest potrzebne dla odpowiedzi 405 przy włączonym sprawdzaniu CSRF i że metoda POST wymaga usunięcia zwolnienia.
- `accounts/urls.py` dodaje `/konto/rezerwacje/` pod nazwą `accounts:moje_rezerwacje`.
- `accounts/templates/accounts/moje_rezerwacje.html` pokazuje tytuł, termin i datę rezerwacji w `Europe/Warsaw`, salę, liczbę miejsc, status i aktualną kwotę. Film archiwalny nie ma odnośnika do strony filmu. Pusta lista prowadzi do repertuaru. Strona nie ma formularza anulowania.
- `templates/base.html` pokazuje „Moje rezerwacje” tylko zalogowanemu, przed formularzem wylogowania. `reservations/templates/reservations/potwierdzenie.html` dostaje ten sam odnośnik.
- `reservations/models.py` dodaje `czas_utworzenia` (`auto_now_add`). Migracja `reservations/migrations/0003_rezerwacja_czas_utworzenia.py` nadaje istniejącym wierszom czas wykonania migracji i zdejmuje domyślną wartość (`preserve_default=False`). Starsze rezerwacje mają więc datę przybliżoną. Indeksu nie dodano.
- Pięć klas Admina (`Film`, `Aktor`, `Rezyser`, `Seans`, `Rezerwacja`) ma `list_per_page = 10`. Lista rezerwacji w Adminie pokazuje też kolumnę `czas_utworzenia`. Reguły anulowania i blokad bez zmian.
- Testy: `accounts/test_rezerwacje.py`, `reservations/test_admin_stronicowanie.py`, pole i migracja w `reservations/tests.py`. Asercja K13 o braku odnośnika na potwierdzeniu sprawdza teraz jego obecność. Asercja repertuaru o braku słowa „rezerw” pomija odnośnik w nawigacji.

### Weryfikacja

Wyniki na Django 6.1.3 i PostgreSQL, branch `feat/K14-my-reservations`:

| Polecenie | Wynik |
|---|---|
| `python manage.py test accounts reservations -v 1` | 92/92 OK w 27,800 s |
| `python manage.py check` | 0 problemów |
| `python manage.py makemigrations --check --dry-run` | Brak zmian |
| `python manage.py test -v 1` | 256/256 OK w 65,721 s |

Do 236 testów z `main` po K13 doszło 20. `git diff --check` nie zgłosił błędów białych znaków. `sqlmigrate reservations 0003` pokazuje `ADD COLUMN ... NOT NULL` i `DROP DEFAULT`; nie nakłada migracji. Test `MigracjaCzasuUtworzeniaTests` cofa migrację na bazie testowej, wstawia rezerwację bez kolumny i nakłada `0003`: wiersz dostaje znacznik z chwili migracji, kolumna jest `NOT NULL`. Baza `kinomania` nie była migrowana. Serwer deweloperski i `seed_db` nie były uruchamiane.

Skrajne dane nie dają 500: pusta lista, cena `0` (`Free`), iloczyn `3 × NAJWIEKSZA_CENA_GROSZE`, tytuł ze znakami specjalnymi, film archiwalny, powtórzone i puste parametry GET oraz seans rozpoczęty w chwili odczytu.

### Pokrycie materiałami kursu

| Kategoria | Mechanizm i miejsce w kodzie | Odniesienie |
|---|---|---|
| A | `login_required` na `moje_rezerwacje` w `accounts/views.py`. Gość wraca przez `next` istniejącego logowania. | L24, s. 2–8 |
| A | Szablon listy i filtrowanie `Rezerwacja.objects.filter(uzytkownik=request.user)` w `accounts/views.py` oraz `accounts/templates/accounts/moje_rezerwacje.html`. | L20, s. 10–13; L21, s. 3 i 8 |
| A | Pole `czas_utworzenia` i migracja `0003` w `reservations/models.py`. | L19, s. 6 i 10; L20, s. 7 i 15; L22, s. 2–3 |
| B | `select_related("seans__film")` w `accounts/views.py`. | L18, s. 14–15 |
| B | `{% timezone "Europe/Warsaw" %}` dla terminu seansu i daty rezerwacji w `accounts/templates/accounts/moje_rezerwacje.html`. Od refaktoru P1 bez znacznika: strefę daje `TIME_ZONE`. | Projekt L28, s. 10 |
| C | `django.test.TestCase` i klient Django w `accounts/test_rezerwacje.py`. | Brak przykładu w lekcjach 1–34 |
| D | `list_per_page = 10` w pięciu klasach Admina. | Mapa opisuje `list_display` i filtry, nie rozmiar strony listy. |
| D | `require_http_methods` i `csrf_exempt` na widoku listy. | Wskazane wpisy mapy nie nazywają tych dekoratorów. |

### Baza wiedzy

- **L24, s. 2–8.** Kotwica „`UserCreationForm`, `LoginView`, `LogoutView`, sesja i `login_required`.” Widok listy ma `login_required`. Gość dostaje `/konto/logowanie/?next=/konto/rezerwacje/` i po zalogowaniu wraca na listę.
- **L20, s. 10–13 oraz L21, s. 3 i 8.** Kotwica „Szablony i formularze Django, `{% csrf_token %}`, filtrowanie QuerySet i paginacja.” Szablon rozszerza bazę, a QuerySet jest ograniczony do bieżącego użytkownika. Lista własnych rezerwacji nie ma paginacji.
- **L19, s. 6 i 10; L20, s. 7 i 15; L22, s. 2–3.** Kotwica „Modele, migracje i `models.ForeignKey(...)`; relacje ORM.” `DateTimeField` z `auto_now_add` i migracja `AddField` zapisują czas utworzenia rezerwacji.
- **L18, s. 14–15.** Kotwica „Problem N+1 i ładowanie powiązanych danych.” `select_related("seans__film")` pobiera seans i film razem z rezerwacją. Liczba zapytań jest taka sama dla 1 i dla 12 rezerwacji.
- **Projekt L28, s. 10.** Mapa: praca z datą i czasem jest kategorią A, a reguła strefy `Europe/Warsaw` jest rozszerzeniem B. Szablon pokazuje termin seansu i datę rezerwacji w tej strefie, także gdy zapis w bazie jest w UTC.

---

## K15 — API — konfiguracja i lista

**Status:** zaakceptowany
**Data:** 2026-11-19

### Zmiany i pliki

- `requirements.txt` dopina `djangorestframework==3.18.3`. Klasyfikatory PyPI tej wersji wymieniają Django 6.1 i Pythona 3.12. Wersja 3.17.2 kończy listę na Django 6.0.
- `config/settings.py` dodaje `rest_framework` i słownik `REST_FRAMEWORK`: puste uwierzytelnianie, `AllowAny`, tylko JSON, `URL_FORMAT_OVERRIDE` wyłączone, własna negocjacja treści i handler wyjątków.
- `config/urls.py` dołącza `repertoire.api_urls` pod `api/v1/`. `repertoire/api_urls.py` nazywa listę `api_v1:screenings` (`/api/v1/screenings/`). Szczegółów seansu nie ma.
- `repertoire/api_filtry.py` sprawdza parametry przed zapytaniem i zbiera błędy naraz. Wzorce używają `re.fullmatch` i `[0-9]`. Granice kolumn pochodzą z `NAJWIEKSZE_ID_GATUNKU` i `NAJWIEKSZY_CZAS_MINUT`.
- `repertoire/api_negocjacja.py` trzyma klasę negocjacji treści. Ignoruje nagłówek `Accept` i parametr `format`.
- `repertoire/api_views.py` zostawia widok i paginację. Woła `seanse_repertuaru` raz na żądanie, z jednym `timezone.now()`. Dokłada `select_related("film")` i `Prefetch` gatunków. Strona poza zakresem daje `400`, nie `404`. Widok przyjmuje tylko GET.
- `repertoire/serializers.py` buduje element listy. Brak plakatu wskazuje `catalog/grafika-zastepcza.png` przez `static()`, potem adres bezwzględny. Czasy idą w `Europe/Warsaw`.
- `repertoire/api_bledy.py` zwraca JSON dla `invalid_query`, `not_found`, `method_not_allowed` i `internal_error`. Błąd 500 nie zawiera treści wyjątku. Wyjątek trafia do logu. `TooManyFieldsSent` daje `400` `invalid_query`.
- Testy są w `repertoire/test_api.py`. Modele, migracje, `repertuar.py`, `forms.py`, widoki HTML, Admin i seeder bez zmian.

### Weryfikacja

Wyniki na Django 6.1.3, Django REST Framework 3.18.3 i PostgreSQL, branch `feat/K15-screenings-list-api`:

| Polecenie | Wynik |
|---|---|
| `python manage.py test repertoire.test_api -v 1` | 24/24 OK |
| `python manage.py check` | 0 problemów |
| `python manage.py makemigrations --check --dry-run` | Brak zmian |
| `python manage.py test -v 1` | 280/280 OK w 65,509 s |

Do 256 testów z `main` po K14 doszły 24 w `repertoire/test_api.py`. `git diff --check` nie zgłosił błędów białych znaków. Serwer deweloperski i `seed_db` nie były uruchamiane. Baza `kinomania` nie była migrowana.

Skrajne dane nie dają 500: puste i powtórzone parametry, NUL w `search`, ciąg 5001 cyfr, ID i czas większe niż kolumna, daty spoza 1900–2999 i niepoprawne kalendarzowo, cyfry spoza ASCII, polskie znaki i znaki specjalne w `search`, seans w chwili `teraz` i na granicy doby lokalnej, seans nadrezerwowany, film bez gatunków oraz metody inne niż GET. Znany `OverflowError` dla seansu w ostatniej godzinie roku 9999 nie wystąpił w tych testach i nie był naprawiany.

### Pokrycie materiałami kursu

| Kategoria | Mechanizm i miejsce w kodzie | Odniesienie |
|---|---|---|
| A | Django REST Framework: konfiguracja w `config/settings.py`, serializery w `repertoire/serializers.py`, parametry zapytania w `repertoire/api_filtry.py`, widok i paginacja w `repertoire/api_views.py`. | L25, s. 1–10 |
| B | `select_related("film")` i `Prefetch("film__gatunki")` w `repertoire/api_views.py`. | L18, s. 14–15 |
| B | `starts_at` i `ends_at` w strefie `Europe/Warsaw` w `repertoire/serializers.py`. Dzień filtra `date` liczy istniejące `seanse_repertuaru`. | Projekt L28, s. 10 |
| C | `django.test.TestCase` i `rest_framework.test.APIClient` w `repertoire/test_api.py`. | Brak przykładu w lekcjach 1–34 |
| D | `logger.exception` w `repertoire/api_bledy.py`. | Mapa nie opisuje logowania wyjątków API. |

### Baza wiedzy

- **L25, s. 1–10.** Kotwica „DRF i serializery; parametry zapytania służą do filtrowania, ścieżka wskazuje konkretny obiekt.” Lista `GET /api/v1/screenings/` filtruje queryset parametrami zapytania i serializuje każdy seans. Ścieżka szczegółów należy do K16.
- **L18, s. 14–15.** Kotwica „Problem N+1 i ładowanie powiązanych danych.” Film jest dociągany `select_related`, a gatunki jednym `Prefetch`. Test porównuje liczbę zapytań dla 1 i dla 20 seansów i wymaga tej samej liczby.
- **Projekt L28, s. 10.** Mapa: praca z datą i czasem jest kategorią A, a reguła strefy `Europe/Warsaw` jest rozszerzeniem B. Serializer oddaje początek i koniec seansu z przesunięciem tej strefy, także zimą, latem i przy zmianie czasu.

---

## K16 — API — szczegóły i dokumentacja

**Status:** zaakceptowany
**Data:** 2026-11-19

### Zmiany i pliki

- `requirements.txt` dopina `drf-spectacular==0.30.0`. Wydanie nie deklaruje Django 6.1 ani DRF 3.18. Testy projektu i `spectacular --validate --fail-on-warn` przechodzą na Django 6.1.3 i DRF 3.18.3.
- `config/settings.py` usuwa globalną negocjację JSON. Zostaje ona na widokach listy i szczegółów. Dochodzi `drf_spectacular`, `DEFAULT_SCHEMA_CLASS` i `SPECTACULAR_SETTINGS`.
- `config/urls.py` dodaje `/api/schema/` i `/api/docs/`. Swagger UI ładuje zasoby z CDN.
- `repertoire/api_urls.py` dodaje `api_v1:screening-detail` (`/api/v1/screenings/<seans_id>/`). Parametr jest tekstem.
- `repertoire/api_views.py` ma wspólną klasę widoków, odczyt identyfikatora i szczegóły seansu. Identyfikator większy niż `BigAutoField` nie trafia do bazy.
- `repertoire/serializers.py` dokłada serializery szczegółów dziedziczące z listy. Pusty zwiastun daje `null`.
- `repertoire/api_schema.py` trzyma opisy OpenAPI, błędy, kopertę paginacji i przykłady. Hak zamienia `{seans_id}` na `{id}`.
- `repertoire/repertuar.py` wydziela `filmy_spoza_archiwum()`, `seanse_z_zajetoscia()` i `seans_publiczny()`.
- `repertoire/api_bledy.py` zostawia pole `details` tylko przy `invalid_query`. `NotAcceptable` na widokach dokumentacji zwraca `406` bez `logger.exception`.
- `repertoire/api_filtry.py` bierze wspólne komunikaty i granice dat z `repertoire.forms`.
- Testy: `repertoire/test_api.py`, `repertoire/test_api_szczegoly.py`, `repertoire/test_openapi.py`.
- Modele, migracje, `forms.py`, widoki HTML, Admin i seeder bez zmian.

### Weryfikacja

Wyniki na Django 6.1.3, Django REST Framework 3.18.3, `drf-spectacular` 0.30.0 i PostgreSQL, branch `feat/K16-screening-detail-openapi`:

| Polecenie | Wynik |
|---|---|
| `python manage.py test repertoire.test_api repertoire.test_api_szczegoly repertoire.test_openapi -v 1` | 51/51 OK w 1,462 s |
| `pip check` | Brak uszkodzonych wymagań |
| `python manage.py check` | 0 problemów |
| `python manage.py makemigrations --check --dry-run` | Brak zmian |
| `python manage.py spectacular --file /tmp/kinomania-schema.yml --validate --fail-on-warn` | Bez ostrzeżeń |
| `python manage.py test -v 1` | 307/307 OK w 67,417 s |

Do 280 testów z `main` po K15 doszło 27: jeden w `repertoire/test_api.py`, 17 w `repertoire/test_api_szczegoly.py` i 9 w `repertoire/test_openapi.py`. Po poprawce przeglądu te same testy celowane przeszły także z `--reverse`, `--shuffle=3` i `--shuffle=4`, a test prywatności przeszedł uruchomiony samotnie. Plik schematu jest poza repozytorium. Serwer deweloperski i `seed_db` nie były uruchamiane.

Skrajne dane nie dają 500: niepoprawny i zbyt długi identyfikator, maksimum `BigAutoField`, seans w chwili `teraz`, seans rozpoczęty i sprzed miesiąca, nadrezerwowanie, film bez gatunków, aktorów i reżyserów, wszystkie metody HTTP oraz schemat i Swagger dla gościa i zalogowanego. Znany `OverflowError` dla seansu w ostatniej godzinie roku 9999 nie wystąpił w tych testach i nie był naprawiany.

### Pokrycie materiałami kursu

| Kategoria | Mechanizm i miejsce w kodzie | Odniesienie |
|---|---|---|
| A | `drf-spectacular`: ustawienia w `config/settings.py`, schemat i Swagger w `config/urls.py`, opisy w `repertoire/api_schema.py`. | L28, s. 1–7 |
| A | Widok szczegółów w `repertoire/api_views.py` i serializery w `repertoire/serializers.py`. Ścieżka wskazuje jeden seans. | L25, s. 1–10 |
| B | `select_related("film")` oraz `Prefetch` gatunków, aktorów i reżyserów w `repertoire/repertuar.py` (`seans_publiczny`). | L18, s. 14–15 |
| C | `django.test.TestCase` i `rest_framework.test.APIClient` w `repertoire/test_api_szczegoly.py` i `repertoire/test_openapi.py`. | Brak przykładu w lekcjach 1–34 |

### Baza wiedzy

- **L28, s. 1–7.** Kotwica mapy (tabela kotwic: L28, s. 1–9) „OpenAPI i Swagger UI; wspólne wymagania dotyczące testów oraz mediów.” `GET /api/schema/` oddaje schemat obu endpointów, a `GET /api/docs/` stronę Swagger UI.
- **L25, s. 1–10.** Kotwica „DRF i serializery; parametry zapytania służą do filtrowania, ścieżka wskazuje konkretny obiekt.” `GET /api/v1/screenings/{id}/` serializuje jeden seans. Lista nadal filtruje queryset parametrami zapytania.
- **L18, s. 14–15.** Kotwica „Problem N+1 i ładowanie powiązanych danych.” Szczegóły dociągają film, gatunki, aktorów i reżyserów zapytaniami niezależnymi od liczby powiązań. Test porównuje film z jedną relacją i film z wieloma.

---

## R — Refaktor: usunięcie nadmiarowości

**Status:** w realizacji (P1 zaakceptowany)
**Data:** 2026-11-19

Refaktor poza roadmapą; nie zmienia licznika postępu.

### P1 — Drobne uproszczenia

| Kategoria | Mechanizm i miejsce w kodzie | Odniesienie |
|---|---|---|
| B | `TIME_ZONE = "Europe/Warsaw"` jako jedyne źródło strefy: szablony bez `{% timezone %}`, `timezone.make_aware` w `repertoire/repertuar.py`. | Projekt L28, s. 10 |
| D | `load_dotenv` z `python-dotenv` w `config/settings.py`. | Mapa nie ma wpisu o wczytywaniu `.env`. |
| D | `no_color=True` w `call_command` w `catalog/test_seed.py`. | Brak wpisu mapy. |

### Baza wiedzy

- **Projekt L28, s. 10.** Mapa: praca z datą i czasem jest kategorią A, a reguła strefy `Europe/Warsaw` jest rozszerzeniem B. Strefa jest ustawiona raz w `settings.py`, a szablony i granice dnia repertuaru z niej korzystają.

---

## K17 — Odbiór MVP

**Status:** czeka na realizację  
**Data:** -
