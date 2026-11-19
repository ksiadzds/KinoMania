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

## K02 — Model seansu

**Data akceptacji:** 2026-11-16
**Branch:** `feat/K02-screening-model`
**Tag:** `v0.3.0`

### Co działa

- Aplikacja `repertoire` jest zarejestrowana w `INSTALLED_APPS`.
- Model `Seans` zapisuje film, czas rozpoczęcia, pojemność i cenę w groszach. Dwa seanse mogą wskazywać ten sam film. Pole `film` jest wymagane.
- Seans historyczny można zapisać. Koniec seansu jest właściwością `czas_zakonczenia`: start w UTC, dodany czas trwania filmu i powrót do strefy startu. Wynik przechodzi przez północ oraz przez zmianę czasu w `Europe/Warsaw`.
- Pojemność `1` i cena `0` przechodzą `full_clean()` oraz zapis. Pojemność `0` i `−1` oraz cena `−1` są odrzucane przez walidację modelu, a bezpośredni zapis narusza ograniczenie bazy.
- Film bez seansów można usunąć. Film z przyszłym seansem oraz film mający wyłącznie zakończony seans są chronione przez `ProtectedError`. Po zablokowanej próbie oba rekordy nadal istnieją.

### Decyzje i wersje

- Python 3.12.13, Django 6.1.3, PostgreSQL, psycopg 3.3.9 i Pillow 13.0.0 bez zmian względem K01.
- `film` to wymagany `ForeignKey` do `catalog.Film` z `on_delete=PROTECT` i `related_name="seanse"`. Ochrona obowiązuje także po zakończeniu pokazu.
- `ilosc_miejsc` ma minimum 1, `cena_grosze` minimum 0. Wartość `0` oznacza bezpłatny pokaz, a `2499` oznacza 24,99 zł.
- Dolne granice sprawdzają `MinValueValidator` przy `full_clean()` oraz po jednym `CheckConstraint` w PostgreSQL.
- Koniec seansu i kopia czasu trwania filmu nie są kolumnami tabeli.
- Poza automatycznym indeksem klucza obcego nie dodano indeksu na czasie rozpoczęcia.
- Klucz główny to domyślny `BigAutoField`.

### Pliki

Nowe:

- `repertoire/__init__.py`
- `repertoire/apps.py`
- `repertoire/models.py`
- `repertoire/tests.py`
- `repertoire/migrations/__init__.py`
- `repertoire/migrations/0001_initial.py`

Zmienione:

- `config/settings.py`
- `docs/course-coverage-changelog.md`
- `docs/implementation-changelog.md`
- `README.md`

### Weryfikacja

- `./venv/bin/python manage.py makemigrations repertoire` — utworzono `repertoire/migrations/0001_initial.py`.
- `./venv/bin/python manage.py check` — `System check identified no issues (0 silenced)`.
- `./venv/bin/python manage.py makemigrations --check --dry-run` — `No changes detected`, także po poprawce wyliczenia końca.
- `./venv/bin/python manage.py sqlmigrate repertoire 0001` — FK `film_id` do `catalog_film`, `CHECK ("ilosc_miejsc" >= 1)` i `CHECK ("cena_grosze" >= 0)`. Brak kolumny zakończenia.
- `./venv/bin/python manage.py test repertoire catalog -v 2` — po poprawce zmian czasu 33 testy, wynik OK, w 0,170 s. Migracja `repertoire.0001_initial` została zastosowana na bazie `test_kinomania`.

Pominięte: rezerwacje, liczenie wolnych miejsc, Admin, seed, HTML i API. Należą do kolejnych przyrostów. Przegląd w przeglądarce pominięty, bo przyrost nie zmienia ekranu.

### Poprawki po przeglądzie

`czas_zakonczenia` przelicza świadomy start na UTC, dodaje czas trwania filmu i wraca do strefy startu. Dla filmu 120-minutowego testy na obiekcie przed odczytem z bazy sprawdzają 2026-03-29 01:30 CET → 04:30 CEST (02:30 UTC) oraz 2026-10-25 01:30 CEST → drugie 02:30 CET (01:30 UTC).

### Pokrycie kursu

`docs/course-coverage-changelog.md`, przyrost K02.

## K03 — Model rezerwacji

**Data akceptacji:** 2026-11-16
**Branch:** `feat/K03-reservation-model`
**Wersja:** `v0.4.0`
**Tag:** `v0.4.0` wskazuje `898192c`, commit scalenia PR #4 do `main`.

### Co działa

- Aplikacja `reservations` jest zarejestrowana w `INSTALLED_APPS`.
- Model `Rezerwacja` zapisuje seans, użytkownika Django Auth, liczbę miejsc i status. Po odczycie rezerwacja wskazuje ten sam seans i to samo konto. Oba klucze obce są wymagane.
- Ten sam użytkownik może mieć dwie rezerwacje tego samego seansu.
- Liczba miejsc `1` przechodzi zapis. Wartości `0` i `−1` odrzuca `full_clean()` oraz ograniczenie bazy przy zapisie z pominięciem `full_clean()`.
- Zapis bez statusu daje `potwierdzona`. Zmiana na `anulowana` zostawia ten sam rekord. Status `nieznany` odrzucają walidacja modelu i ograniczenie bazy.
- Właściwość `kwota_grosze` dla dwóch miejsc po 2499 groszy zwraca 4998. Po zmianie ceny seansu na 2000 ponowny odczyt tej rezerwacji zwraca 4000.
- Usunięcie przyszłego seansu usuwa jego rezerwacje potwierdzone i anulowane. Konta, film, drugi seans i rezerwacja tego drugiego seansu zostają.
- Usunięcie konta usuwa rezerwacje tej osoby w obu statusach, także potwierdzoną na przyszły seans. Seans i rezerwacja innego użytkownika na ten sam seans zostają.

### Decyzje i wersje

- Python 3.12.13, Django 6.1.3, PostgreSQL, psycopg 3.3.9 i Pillow 13.0.0 bez zmian względem K02.
- Zamykana wersja tego przyrostu to `v0.4.0`.
- `seans` i `uzytkownik` mają `on_delete=CASCADE` oraz `related_name="rezerwacje"`. Kaskada obejmuje oba statusy, także potwierdzoną rezerwację przyszłego seansu. `uzytkownik` wskazuje `settings.AUTH_USER_MODEL`. Własnego modelu użytkownika nie ma.
- Django wykonuje `CASCADE` w ORM. SQL kluczy obcych nie zawiera klauzuli `ON DELETE CASCADE`. Oba klucze są `DEFERRABLE INITIALLY DEFERRED`.
- Relacja `Seans.film` z `PROTECT` pozostaje bez zmian.
- `ilosc_miejsc` ma `MinValueValidator(1)` i `CheckConstraint`. `status` to `TextChoices` o wartościach `potwierdzona` i `anulowana`, z domyślną `potwierdzona`, kolumną o długości 12 i drugim `CheckConstraint`.
- Pary użytkownik–seans nie są unikalne. Cena i kwota nie są kolumnami rezerwacji.
- Poza automatycznymi indeksami kluczy obcych nie dodano indeksów z rekomendacji planu bazy.
- Klucz główny to domyślny `BigAutoField`.
- `save()`, `clean()`, sygnały i serwis nie składają rezerwacji. Transakcja, blokada, czas rozpoczęcia i dostępność należą do K12. Anulowanie w Adminie i ochrona pojemności należą do K06. Formularz i potwierdzenie należą do K13.

### Pliki

Nowe:

- `reservations/__init__.py`
- `reservations/apps.py`
- `reservations/models.py`
- `reservations/tests.py`
- `reservations/migrations/__init__.py`
- `reservations/migrations/0001_initial.py`

Zmienione:

- `config/settings.py`
- `docs/course-coverage-changelog.md`
- `docs/implementation-changelog.md`

### Weryfikacja

- `./venv/bin/python manage.py makemigrations reservations` — utworzono `reservations/migrations/0001_initial.py`.
- `./venv/bin/python manage.py check` — `System check identified no issues (0 silenced)`.
- `./venv/bin/python manage.py makemigrations --check --dry-run` — `No changes detected`.
- `./venv/bin/python manage.py sqlmigrate reservations 0001` — FK `seans_id` do `repertoire_seans`, FK `uzytkownik_id` do `auth_user`, `CHECK ("ilosc_miejsc" >= 1)` i `CHECK ("status" IN ('potwierdzona', 'anulowana'))`. Kolumny: `id`, `ilosc_miejsc`, `status`, `seans_id`, `uzytkownik_id`.
- `./venv/bin/python manage.py test -v 2` — 49 testów, wynik OK, w 3,147 s. Migracja `reservations.0001_initial` została zastosowana na bazie `test_kinomania`, a baza testowa została usunięta.
- Po poprawce asercji usuwania: `./venv/bin/python manage.py test -v 2` — 49 testów, wynik OK, w 3,245 s. Baza `test_kinomania` została utworzona i usunięta.

Pominięte: przegląd w przeglądarce, bo przyrost nie zmienia ekranu. Transakcja rezerwacji, `select_for_update()`, czas rozpoczęcia, dostępność i współbieżność należą do K12. Anulowanie w Adminie i ochrona pojemności należą do K06. Formularz i potwierdzenie należą do K13. Widoki, API, seed i dodatkowe modele są poza tym przyrostem.

### Poprawki po przeglądzie

Test usunięcia seansu zapamiętuje `seans_id = usuwany.pk` przed `usuwany.delete()` i sprawdza brak rekordu przez `Seans.objects.filter(pk=seans_id)`. Test usunięcia konta zapamiętuje `uzytkownik_id = anna.pk` przed `anna.delete()` i używa tego identyfikatora w asercji. Po `delete()` Django ustawia `pk` usuniętej instancji na `None`, więc odczyt `pk` z tej instancji nie wskazywał pierwotnego rekordu.

### Pokrycie kursu

`docs/course-coverage-changelog.md`, przyrost K03.

## K04 — Lokalne media i walidacja obrazów

**Data akceptacji:** 2026-11-16
**Branch:** `feat/K04-local-media-validation`
**Wersja:** `v0.5.0`
**Tag:** `v0.5.0` wskazuje `e81f00c`, commit scalenia PR #6 do `main`.

### Co działa

- Film bez plakatu nie przechodzi `full_clean()`; błąd jest na polu `plakat`.
- Poprawny JPEG i poprawny PNG przechodzą dla plakatu oraz dla opcjonalnych zdjęć aktora i reżysera. Po zapisie plik leży w `plakaty/`, `aktorzy/` albo `rezyserzy/` i ma te same bajty.
- Aktor i reżyser bez zdjęcia przechodzą walidację, zapis i ponowny odczyt. Pole zostaje puste i nie powstaje plik zastępczy.
- GIF zapisany pod nazwą `.jpg` z deklaracją `image/jpeg` jest odrzucany na wszystkich trzech polach po rozpoznaniu formatu, przed dekodowaniem. Odrzucane są też dane niebędące obrazem oraz ucięty JPEG z nagłówkiem `FF D8 FF`. Przy tym ucięciu Pillow przechodzi `verify()`, a odpada przy `load()`.
- PNG ze złą sumą CRC bloku IDAT jest odrzucany na polu `plakat`. Mały poprawny PNG jest odrzucany na tym samym polu, gdy tymczasowo obniżony próg Pillow jest przekroczony ponad dwukrotność.
- Poprawny PNG o długości 5 000 000 B przechodzi i daje się zapisać w całości. Poprawny PNG o długości 5 000 001 B jest odrzucany z powodu rozmiaru na plakacie i na obu zdjęciach. Testy sprawdzają rzeczywistą długość obu plików.
- Standardowy `ModelForm` odrzuca wadliwy upload przed zapisem. Edycja innego pola bez nowego pliku zostawia dotychczasowe bajty. Wadliwy zamiennik jest odrzucany, a stary plik zostaje.
- W tymczasowym `MEDIA_ROOT`, przy `DEBUG=True`, przykładowy plik jest w podkatalogu `plakaty/` i wraca pod swoim URL-em z tymi samymi bajtami.

### Decyzje i wersje

- Python 3.12.13, Django 6.1.3, PostgreSQL, psycopg 3.3.9 i Pillow 13.0.0 bez zmian względem K03. Nowej zależności nie ma.
- Zamykana wersja tego przyrostu to `v0.5.0`.
- Jedna reguła `validate_catalog_image` obsługuje trzy istniejące `ImageField`. `upload_to`, `blank`, `max_length=255` i lokalny storage bez zmian.
- Limit to nazwana stała `MAX_IMAGE_SIZE_BYTES = 5_000_000`. Plik równy limitowi jest dozwolony. Większy jest odrzucany.
- Format jest odczytywany z treści przy `Image.open`, przed dekodowaniem. Rozszerzenie, deklarowany `Content-Type` i sama sygnatura nie wystarczają. Dla `JPEG` i `PNG` walidator woła `verify()`, otwiera te same bajty ponownie i woła `load()`. Inny rozpoznany format, na przykład GIF, kończy kontrolę bez dekodowania.
- Kod błędu nieczytelnego obrazu to `invalid_catalog_image`. Kod `invalid_image` pokrywa się z `forms.ImageField`, a `ModelForm` podmienia wtedy komunikat.
- W Django 6.1 walidator modelu nie jest kopiowany na pole formularza. Standardowy `ModelForm` i tak go uruchamia, bo przed zapisem woła `full_clean()`.
- Sama nazwa zapisanej ścieżki, bez przekazanej treści pliku, nie jest otwierana. Dlatego istniejące `full_clean()` ze ścieżkami tekstowymi w katalogu, repertuarze i rezerwacjach nie wymagały nowych danych.
- `config/settings.py` i `config/urls.py` bez zmian. `sqlmigrate catalog 0002` to trzy operacje `(no-op)`. Kolumny bazy się nie zmieniają.
- Poza zakresem zostają Admin (K05), endpoint uploadu, UI, `seed_db` i zewnętrzny storage.
- `migrate` na roboczej bazie `kinomania` nie był uruchamiany.

### Pliki

Nowe:

- `catalog/validators.py`
- `catalog/migrations/0002_image_validators.py`

Zmienione:

- `catalog/models.py`
- `catalog/tests.py`
- `docs/course-coverage-changelog.md`
- `docs/implementation-changelog.md`

### Weryfikacja

- `./venv/bin/python manage.py makemigrations catalog --name image_validators` — utworzono `catalog/migrations/0002_image_validators.py` z trzema `AlterField`.
- `./venv/bin/python manage.py check` — `System check identified no issues (0 silenced)`.
- `./venv/bin/python manage.py makemigrations --check --dry-run` — `No changes detected`.
- `./venv/bin/python manage.py sqlmigrate catalog 0002` — trzy operacje `(no-op)`.
- `./venv/bin/python manage.py test catalog -v 1` — 27 testów, wynik OK, w 0,182 s. Baza `test_kinomania` została utworzona i usunięta.
- `./venv/bin/python manage.py test -v 1` — 61 testów, wynik OK, w 3,432 s. Baza `test_kinomania` została utworzona i usunięta. Żaden test nie został pominięty.
- `git diff --check` bez uwag. Katalog `media/` projektu nie dostał nowych plików.

Po poprawkach z review PR #6, nadal na PostgreSQL i bazie `test_kinomania`:

- `./venv/bin/python manage.py check` — `System check identified no issues (0 silenced)`.
- `./venv/bin/python manage.py makemigrations --check --dry-run` — `No changes detected`.
- `./venv/bin/python manage.py test catalog -v 1` — 29 testów, wynik OK, w 0,199 s. Baza testowa została utworzona i usunięta.
- `./venv/bin/python manage.py test -v 1` — 63 testy, wynik OK, w 3,295 s. Baza testowa została utworzona i usunięta. Żaden test nie został pominięty.

Pominięte: przegląd w przeglądarce, bo przyrost nie zmienia ekranu. Odczyt URL zrobił klient testowy Django. Admin, endpoint uploadu, UI, `seed_db` i zewnętrzny storage są poza K04.

### Poprawki po przeglądzie

Review PR #6, bez nowego brancha:

- `validate_catalog_image` sprawdza rozpoznany format przed dekodowaniem. Dla JPEG i PNG wykonuje `verify()`, ponownie otwiera obraz i wykonuje `load()`. Odczyt uploadu nadal wraca na początek, więc zapis dostaje wszystkie bajty.
- Identyfikacja, weryfikacja i dekodowanie zamieniają `OSError`, `SyntaxError`, `EOFError`, `zlib.error` i `Image.DecompressionBombError` na `ValidationError` pola `invalid_catalog_image`. Nie ma ogólnego `except Exception`. `SyntaxError` obejmuje złą sumę CRC bloku PNG.
- Dwa testy `full_clean()`: PNG ze zmienioną sumą CRC bloku IDAT oraz PNG 16×16 przy `Image.MAX_IMAGE_PIXELS = 1`. Błąd jest na polu `plakat`. Test uciętego JPEG oraz granice 5 000 000 B i 5 000 001 B zostają.

### Pokrycie kursu

`docs/course-coverage-changelog.md`, przyrost K04.

## K05 — Admin katalogu

**Data akceptacji:** 2026-11-16
**Branch:** `feat/K05-catalog-admin`
**Wersja:** `v0.6.0`
**Tag:** `v0.6.0` wskazuje `8e99d27`, commit scalenia PR #7 do `main`.

Tytuł wydania: „v0.6.0 — Admin katalogu”. Opis wydania ma sekcje „Co się zmieniło” i „Weryfikacja”.

### Co działa

- Personel z uprawnieniami katalogu otwiera listę filmów i widzi tytuł rekordu.
- Zwykły użytkownik przy liście i formularzu filmu dostaje przekierowanie na logowanie Admina i nie widzi tytułu filmu.
- Personel bez uprawnień katalogu dostaje 403 i nie widzi tytułu filmu.
- Wyszukiwanie `Latarnia` pokazuje ten film i ukrywa film `Most`. Filtr gatunku `Dramat` zostawia `Latarnia` i ukrywa film gatunku `Komedia`.
- Lista filmów ma kolumnę „Czas trwania”. Film 120-minutowy pokazuje `120 min`, film 95-minutowy pokazuje `95 min`.
- Wyszukiwanie aktora i reżysera po członie nazwiska `Kowalska` oraz po imieniu `Piotr` zostawia tylko pasującą osobę. Wyszukiwanie gatunku `Dramat` ukrywa `Komedia`.
- Formularz filmu nie ma pól `aktorzy`, `rezyserzy` ani `gatunki`. Relacje są w inline: `Film_aktorzy-0-aktor`, `Film_rezyserzy-0-rezyser` i `Film_gatunki-0-gatunek`.
- Zapis filmu przez Admina przypisuje aktora, reżysera i gatunek oraz zapisuje przesłany PNG w `plakaty/` z tymi samymi bajtami.
- GIF pod nazwą `.jpg` jest odrzucany komunikatem „Dozwolone są tylko pliki JPEG i PNG.”. Film nie powstaje i plik nie zostaje w tymczasowym `MEDIA_ROOT`.
- Aktor i reżyser zapisani bez zdjęcia mają puste pole i nie tworzą pliku.
- Zmiana tytułu bez nowego plakatu zostawia nazwę `plakaty/oryginal.jpg` i dotychczasowe bajty.
- Personel mający wyłącznie uprawnienia katalogu nie wchodzi na `/admin/repertoire/seans/` ani `/admin/reservations/rezerwacja/`. Odpowiedź to 403 albo 404.

### Decyzje i wersje

- Python 3.12.13, Django 6.1.3, PostgreSQL, psycopg 3.3.9 i Pillow 13.0.0 bez zmian względem K04. Nowej zależności nie ma.
- Zamykana wersja tego przyrostu to `v0.6.0`.
- Uprawnienia są standardowymi uprawnieniami modeli Django. Testy używają personelu z uprawnieniami aplikacji `catalog`, nie superużytkownika.
- Relacje M2M są edytowane przez `TabularInline` na automatycznych tabelach łącznikowych. Te same trzy pola są wyłączone z formularza filmu.
- Lista filmów filtruje po gatunku i dacie premiery. Własna kolumna bierze `czas_trwania_minut` i dopisuje jednostkę `min`.
- Walidator obrazów z K04 pozostaje bez zmian w kodzie. Formularz Admina korzysta z niego przy nowym pliku.
- Polskie `verbose_name` modeli i pól zapisuje migracja `catalog/0003_admin_labels`. `sqlmigrate catalog 0003` to same operacje `(no-op)`. Kolumny, relacje i walidatory bez zmian.
- Poza zakresem zostają Admin seansów i rezerwacji, anulowanie oraz ochrona pojemności (K06), a także seeder, API i publiczne widoki.
- `migrate` na roboczej bazie `kinomania` nie był uruchamiany. `showmigrations catalog` pokazuje `0001_initial`, `0002_image_validators` i `0003_admin_labels` jako niezaaplikowane. Stan dwóch pierwszych był taki przed K05.

### Pliki

Nowe:

- `catalog/admin.py`
- `catalog/migrations/0003_admin_labels.py`

Zmienione:

- `catalog/models.py`
- `catalog/tests.py`
- `README.md`
- `docs/course-coverage-changelog.md`
- `docs/implementation-changelog.md`

### Weryfikacja

- `./venv/bin/python manage.py check` — `System check identified no issues (0 silenced)`.
- `./venv/bin/python manage.py makemigrations catalog --name admin_labels` — utworzono `catalog/migrations/0003_admin_labels.py`.
- `./venv/bin/python manage.py sqlmigrate catalog 0003` — wszystkie operacje `(no-op)`.
- `./venv/bin/python manage.py makemigrations --check --dry-run` — `No changes detected`.
- `./venv/bin/python manage.py test catalog -v 1` — 44 testy, wynik OK, w 8,825 s. Baza `test_kinomania` została utworzona i usunięta.
- `./venv/bin/python manage.py test -v 1` — 78 testów, wynik OK, w 11,864 s. Baza `test_kinomania` została utworzona i usunięta. Żaden test nie został pominięty.
- Po poprawce asercji dostępu personelu katalogu: `./venv/bin/python manage.py test -v 1` — 78 testów, wynik OK, w 11,723 s. Baza `test_kinomania` została utworzona i usunięta. Żaden test nie został pominięty.
- `git diff --check` bez uwag.

Pominięte: przegląd w przeglądarce. Widoki Admina sprawdził klient testowy Django, na tymczasowym `MEDIA_ROOT`. Testy granicy 5 000 000 B i uszkodzonych bajtów zostają w K04. Admin seansów i rezerwacji należy do K06. Seeder, API i publiczne widoki są poza K05.

### Pokrycie kursu

`docs/course-coverage-changelog.md`, przyrost K05.

### Poprawki po przeglądzie

Test `test_personel_z_wylacznymi_uprawnieniami_katalogu_nie_ma_dostepu_do_seansow_ani_rezerwacji` loguje personel z wyłącznie uprawnieniami aplikacji `catalog`. Dla `/admin/repertoire/seans/` i `/admin/reservations/rezerwacja/` akceptuje status 403 albo 404.

## K06 — Admin seansów i rezerwacji

**Data akceptacji:** 2026-11-16
**Branch:** `feat/K06-screenings-reservations-admin`
**Status:** zaakceptowany
**Wersja:** `v0.7.0`
**Tag:** `v0.7.0`

Tag `v0.7.0` wskazuje commit scalenia PR #8: `42c48b8edcc3acb433d6797fc156d778406b3fe8`. Wydanie: https://github.com/ksiadzds/KinoMania/releases/tag/v0.7.0

### Co działa

- Personel z uprawnieniami seansu, bez superużytkownika, dodaje seans i zmienia jego cenę oraz pojemność.
- Lista seansów pokazuje film, początek, koniec, pojemność, zajęte miejsca i cenę w groszach. Seans A o pojemności 8, z rezerwacjami 3 i 2 potwierdzonymi oraz 4 anulowaną, a także z potwierdzoną rezerwacją na innym seansie, pokazuje dokładnie 5 zajętych miejsc. Seans z samymi anulowanymi rezerwacjami pokazuje 0.
- Wyszukiwanie tytułu `Latarnia` zostawia ten seans. Wyszukiwanie `Brak` nie zostawia żadnego. Filtr filmu zostawia tylko pasujący rekord.
- Filtr daty używa granic północy w strefie `Europe/Warsaw`. Dla 20 listopada 2026 obie granice mają przesunięcie +01:00. Seans o 23:30 dnia poprzedniego i seans o północy dnia następnego odpadają. Seans o północy 20 listopada oraz seans o 00:30 tego dnia zostają. Parametry zapytania są świadomymi datetime w ISO, więc filtr nie dostaje naiwnej daty.
- Formularz dodania i edycji seansu nie zawiera inline’a rezerwacji.
- POST pojemności 4 przy zajętości 5 wraca do formularza z komunikatem „Nie można ustawić pojemności na 4. Na ten seans zarezerwowano już 5 miejsc.” i zostawia pojemność 8. POST pojemności 5 zapisuje 5. Na pustym seansie pojemność 0 zostaje odrzucona, a 1 zapisana.
- W odrzuconym POST-cie zapytanie `FOR UPDATE` występuje przed późniejszym `SUM` po `reservations_rezerwacja`. Formularz pokazany przy zajętości 3, po dopisaniu rezerwacji do 6, odrzuca stary POST pojemności 5 i zostawia 8.
- Gdy seans znika po pobraniu obiektu przez widok zmiany, a przed `select_for_update()`, formularz wraca ze statusem 200 i komunikatem „Ten seans został już usunięty.”. Rekord nie powstaje ponownie. Film zostaje.
- Personel z `change_rezerwacja` anuluje rezerwację na 3 miejsca. Ten sam klucz główny zostaje, status to `anulowana`, druga potwierdzona rezerwacja bez zmian, zajętość spada z 5 do 2. Drugie anulowanie zostawia 2. Formularz seansu przyjmuje wtedy pojemność 2.
- Lista rezerwacji pokazuje seans, użytkownika, liczbę miejsc, status i kwotę z aktualnej ceny seansu. Po zmianie ceny z 2499 na 1000 gr kwota rezerwacji na 2 miejsca zmienia się z 4998 gr na 2000 gr. Filtr statusu oraz wyszukiwanie loginu i tytułu zostawiają tylko pasujący rekord. Filtr daty seansu stosuje te same granice północy `Europe/Warsaw` co lista seansów.
- GET adresu anulowania zwraca 405 i nie zmienia statusu. Personel z samym `view_rezerwacja` widzi szczegóły, nie widzi przycisku „Anuluj”, a POST anulowania zwraca 403.
- Personel katalogu nadal widzi katalog. Na indeksie Admina nie ma ścieżek seansów ani rezerwacji. Bezpośrednie listy, formularze, zapis i anulowanie zwracają 403, a dane zostają.
- Zwykły użytkownik przy liście, szczegółach, POST szczegółów i POST anulowania dostaje przekierowanie na `/admin/login/`. Dane rezerwacji zostają.
- Personel z pełnymi uprawnieniami modeli `repertoire` i `reservations` nie dodaje rezerwacji, nie usuwa jej pojedynczo ani zbiorczo. Zwykły POST szczegółów dostaje 405, zanim Admin wejdzie w zapis. Seans, użytkownik, liczba miejsc i status zostają. Przywrócenie potwierdzenia też dostaje 405. Po tych próbach nie powstaje nowy `LogEntry`. Zajętość zostaje 3. GET szczegółów i osobny POST „Anuluj” zostają.
- Usunięcie seansu w Adminie przez personel z `delete_seans`, `change_seans` i `delete_rezerwacja` usuwa seans i jego rezerwacje. Film zostaje. Personel bez `delete_seans` dostaje 403, a rekordy zostają.
- Test blokady na PostgreSQL trzyma `select_for_update()` w jednej transakcji. Drugie połączenie, z innym PID-em, dostaje `OperationalError` spowodowany przez `psycopg.errors.LockNotAvailable`. Po zakończeniu pierwszej transakcji bierze ten sam wiersz.

### Decyzje i wersje

- Python 3.12.13, Django 6.1.3, PostgreSQL i psycopg 3.3.9 bez zmian względem K05. Nowej zależności nie ma.
- Personel zarządza seansami: dodaje je i edytuje. Rezerwację można obejrzeć i anulować. Anulowany rekord zostaje, a status zmienia się na `anulowana`.
- Zajętość to suma `ilosc_miejsc` rezerwacji o statusie `potwierdzona`. Pusta suma daje 0. Ta sama reguła jest na liście i przy zapisie.
- Sprawdzenie pojemności jest w `SeansAdminForm.clean`. Woła `zajete_miejsca_po_blokadzie()`, które najpierw blokuje wiersz seansu przez `select_for_update()`, a potem liczy zajętość. Komentarz w `repertoire/zajetosc.py` mówi, że odczyt sprzed blokady mógłby pominąć rezerwację zatwierdzoną wcześniej. POST zmiany w Adminie otacza zapis własną transakcją, więc blokada trwa do zapisu albo odrzucenia. Produkcyjny kod nie woła `transaction.atomic()` sam.
- Brak wiersza przy tej blokadzie kończy się błędem formularza „Ten seans został już usunięty.”. Widok nie zwraca HTTP 500 i nie zapisuje seansu od nowa.
- Pojemność równa zajętości przechodzi, gdy jest nie mniejsza niż 1. Pojemność 0 odrzuca walidacja modelu.
- Anulowanie to warunkowy `QuerySet.update` ze statusu `potwierdzona`. Powtórzenie nie zmienia wiersza drugi raz.
- `has_add_permission` rezerwacji zwraca fałsz. `actions` jest puste. `delete_view`, `delete_model` i `delete_queryset` odmawiają dostępu. `has_delete_permission` zwraca rzeczywiste uprawnienie, żeby usunięcie seansu albo konta mogło kaskadowo zabrać rezerwacje.
- Zwykły POST widoku szczegółów rezerwacji jest odrzucany w `change_view` przed `super()`. Brak `change_rezerwacja` daje 403. Personel z tym uprawnieniem dostaje 405. Metody `save_model` nie ma. Anulowanie zostaje osobnym POST-em.
- Formularz seansu nie ma inline’a rezerwacji. Inline’y katalogu z K05 zostają.
- Polskie `verbose_name` zapisują migracje `repertoire/0002_admin_labels` i `reservations/0002_admin_labels`. `sqlmigrate` obu to same operacje `(no-op)`. Ograniczenia, `on_delete` i walidatory bez zmian.
- Poza zakresem zostają publiczne widoki, API, `seed_db` i tworzenie rezerwacji przez widza. Wyścig dwóch klientów o ostatnie miejsce należy do K12.
- `migrate` na roboczej bazie `kinomania` nie był uruchamiany. `showmigrations repertoire reservations` pokazuje `0001_initial` i `0002_admin_labels` obu aplikacji jako niezaaplikowane. Stan `0001` był taki przed K06.

### Pliki

Nowe:

- `repertoire/admin.py`
- `repertoire/zajetosc.py`
- `repertoire/migrations/0002_admin_labels.py`
- `reservations/admin.py`
- `reservations/migrations/0002_admin_labels.py`
- `reservations/templates/admin/reservations/rezerwacja/change_form.html`

Zmienione:

- `repertoire/models.py`
- `repertoire/tests.py`
- `reservations/models.py`
- `reservations/tests.py`
- `README.md`
- `docs/course-coverage-changelog.md`
- `docs/implementation-changelog.md`

### Weryfikacja

- `./venv/bin/python manage.py shell -c "from django.db import connection; connection.ensure_connection(); print(connection.vendor)"` — `postgresql`.
- `./venv/bin/python manage.py check` — `System check identified no issues (0 silenced)`.
- `./venv/bin/python manage.py makemigrations --check --dry-run` — `No changes detected`.
- `./venv/bin/python manage.py sqlmigrate repertoire 0002` i `./venv/bin/python manage.py sqlmigrate reservations 0002` — wszystkie operacje `(no-op)`.
- Po review PR #8: `./venv/bin/python manage.py check` — `System check identified no issues (0 silenced)`.
- Po review PR #8: `./venv/bin/python manage.py makemigrations --check --dry-run` — `No changes detected`.
- Po review PR #8: `./venv/bin/python -W error::RuntimeWarning manage.py test repertoire reservations -v 2` — 59 testów, wynik OK, w 16,464 s. Baza `test_kinomania` została utworzona i usunięta. Ostrzeżenie o naiwnym `datetime` nie wystąpiło.
- Po review PR #8: `./venv/bin/python manage.py test -v 1` — 103 testy, wynik OK, w 25,331 s. Baza `test_kinomania` została utworzona i usunięta. Żaden test nie został pominięty.
- Po review PR #8: `git diff --check` bez uwag.

Pominięte: przegląd w przeglądarce. Widoki Admina sprawdził klient testowy Django. `migrate` na roboczej bazie `kinomania` nie był uruchamiany. Publiczne widoki, API, `seed_db` i wyścig ostatniego miejsca z K12 są poza tym przyrostem.

### Pokrycie kursu

`docs/course-coverage-changelog.md`, przyrost K06.

### Poprawki w trakcie implementacji

Pierwszy przebieg 24 nowych testów miał dwie porażki. Test liczby zapytań listy seansów wymagał stałej liczby zapytań przy 1 i 3 wierszach oraz `SUM(` w zapytaniu o rezerwacje. Pułap „co najwyżej dwa zapytania o rezerwacje” odpadł, bo lista wykonuje trzy takie zapytania niezależnie od liczby wierszy. Test kaskady dostał u kasjera także `change_seans`, bo po udanym usunięciu Django odsyła na listę seansów tylko użytkownika z uprawnieniem zmiany. Bez niego udane usunięcie wracało na indeks Admina.

### Poprawki po przeglądzie PR #8

- `SeansAdminForm.clean` łapie `Seans.DoesNotExist` przy blokadzie wiersza usuniętego po pobraniu obiektu. Personel widzi komunikat, odpowiedź nie jest HTTP 500 i seans nie powstaje ponownie. Test `test_usuniety_seans_przed_blokada_daje_komunikat_i_nie_powstaje_ponownie` usuwa rekord wewnątrz podstawionego `get_object`.
- `RezerwacjaAdmin.change_view` odrzuca zwykły POST przed ścieżką zapisu Admina. Personel bez `change_rezerwacja` dostaje 403, personel z tym uprawnieniem dostaje 405. GET szczegółów i POST „Anuluj” zostają. Pustego `save_model` nie ma. Test pełnych uprawnień sprawdza brak zmian danych i brak nowego `LogEntry`. Zwykły użytkownik przy POST szczegółów nadal trafia na logowanie Admina.
- Testy filtrów daty seansu i rezerwacji podają świadome granice północy w `Europe/Warsaw` przez `isoformat()`. Samo `2026-11-20` Django zamieniało na naiwny `datetime` i zgłaszało `RuntimeWarning`. Ostrzeżenia nie są wyciszane. Przebieg z `-W error::RuntimeWarning` zakończył się wynikiem OK.

---

## K06A — Katalog i pliki graficzne

**Data akceptacji:** 2026-11-17
**Wersja:** `v0.8.0`
**Tag:** `v0.8.0` wskazuje `f7388bc`, commit scalenia PR #10 do `main`.
**Branch:** `feat/K06A-catalog-files`
**Status:** zaakceptowany i scalony

PR [#10](https://github.com/ksiadzds/KinoMania/pull/10) scalono do `main` w commicie `f7388bc40c3814a5ed15318d382a9fc3695225b9`. Przegląd kodu objął commit `ab9e123a55c1c76ff881fccc7543ea96cda36396`.

### Co działa

- Migracja katalogu udostępnia na pustej bazie dokładnie 13 gatunków o nazwach z PRD 1.1, przed uruchomieniem generatora danych testowych.
- Administrator i superuser przypisują filmowi wiele gatunków przez inline oraz usuwają pojedyncze przypisania. Osobna pozycja „Gatunki” została usunięta z Django Admin. Filtr gatunku na liście filmów korzysta ze stałego słownika.
- Plakat filmowy jest opcjonalny. Film bez plakatu przechodzi walidację modelu i zapis przez formularz Admina. Przesłane pliki podlegają walidacji JPEG/PNG do 5 000 000 bajtów włącznie.
- Wspólna grafika zastępcza PNG 600 × 900 jest dostępna przez staticfiles pod nazwą `catalog/grafika-zastepcza.png`.
- Cofnięcie migracji sprawdza przypisania przed usunięciem danych. Przy przypisanym gatunku zgłasza `RuntimeError`, zachowując cały słownik i powiązanie z filmem.

### Pliki

- `catalog/models.py` — opcjonalny plakat.
- `catalog/admin.py` — usunięta rejestracja gatunków.
- `catalog/migrations/0004_optional_poster_and_genre_dictionary.py` — zmiana pola i migracja danych.
- `catalog/static/catalog/grafika-zastepcza.png` — wspólny zasób.
- `catalog/tests.py` — słownik, cofanie migracji, zapis bez plakatu, przypisania i ograniczenia Admina oraz staticfiles.
- `README.md` — opis migracji, opcjonalnego plakatu i przypisywania gatunków.
- `docs/course-coverage-changelog.md` — pokrycie kursu i wyniki weryfikacji.

### Weryfikacja

Wyniki uruchomień Groka na PostgreSQL, zapisane we wpisie pokrycia kursu K06A:

- `./venv/bin/python manage.py check` — brak problemów.
- `./venv/bin/python manage.py makemigrations --check --dry-run` — `No changes detected`.
- `./venv/bin/python manage.py sqlmigrate catalog 0004` — zmiana pola daje `(no-op)`; operacja `RunPython` jest wykonywana jako Python.
- `./venv/bin/python manage.py test catalog -v 1` — 50 testów, wynik OK.
- `./venv/bin/python manage.py test -v 1` — 109 testów, wynik OK.
- `git diff --check` — bez uwag.

ChatGPT wykonał przegląd diffu, asercji testów, dokumentacji i podglądu PNG. Testy aplikacji uruchomił Grok. Migracja roboczej bazy `kinomania` pozostaje do wykonania po osobnej zgodzie. Wyświetlanie grafiki na stronach HTML i w `poster_url` należy do K10 i K15.

### Pokrycie kursu

[Wpis K06A](course-coverage-changelog.md#przyrost-k06a--katalog-i-pliki-graficzne).

## K06B — Harmonogram, archiwum i kwoty w Adminie

**Data akceptacji:** 2026-11-17
**Wersja:** `v0.11.0`
**Tag:** `v0.11.0`
**Branch:** `feat/K06B-schedule-archive-prices`
**Status:** zaakceptowany i scalony

PR [#11](https://github.com/ksiadzds/KinoMania/pull/11) scalono do `main` w commicie `54ecf5839ba9d2db823b132b9493588f07b2f6d9`. Zmiany etapu B to commit `53b5160`.

### Co działa

- `Seans.numer_sali` (sale 1, 2, 3) i `Film.czy_archiwum` istnieją jako pola z migracjami (`repertoire/0004`, `catalog/0005`). Migracja sali przerywa się, gdy w bazie są już seanse.
- Zapis seansu w Adminie (dodanie i zmiana filmu, godziny lub sali) oraz zmiana czasu trwania lub archiwum filmu biorą wspólną blokadę `pg_advisory_xact_lock`, a film jest czytany ponownie już pod blokadą.
- Kolizja to nakładanie się pokazów w tej samej sali na przedziale `[start, koniec)`. Koniec jednego pokazu może być początkiem następnego, a różne sale mogą grać równolegle. Błąd wskazuje kolidujące pokazy. Koniec liczony jest w rzeczywistych minutach (UTC), więc zmiana czasu nie przesuwa go.
- Zmiana czasu trwania filmu jest odrzucana, gdy powoduje kolizję pokazów. Kolizje liczone są jednym zapytaniem, żeby nie przedłużać globalnej blokady.
- Film można zarchiwizować tylko bez trwających i przyszłych pokazów. Nowy pokaz archiwalnego filmu wymaga najpierw jego przywrócenia.
- `zapisz_seans_w_harmonogramie` daje tę samą ochronę zapisom spoza Admina (np. generator K07). Brak filmu zgłasza jako `ValidationError`.
- Cena seansu jest wpisywana w Adminie w złotych (`cena_zl`, np. `24,99`) i zapisywana w groszach. Listy Admina pokazują kwoty jako `24,99 zł` lub `Free`, także kwotę rezerwacji.
- Ochrona pojemności seansu z K06 działa po zmianie.

### Pliki

- `repertoire/harmonogram.py` — blokada, kontrola kolizji i archiwum, `zapisz_seans_w_harmonogramie`.
- `repertoire/kwoty.py` — przeliczanie i formatowanie kwot.
- `repertoire/admin.py`, `catalog/admin.py`, `reservations/admin.py` — formularze i listy Admina.
- `repertoire/test_harmonogram.py` — testy kwot, dodawania i edycji seansów, czasu, archiwum, ceny w Adminie oraz współbieżności.
- `repertoire/tests.py`, `reservations/tests.py` — dostosowane do pola `cena_zl` i nowego formatu kwot.
- `.gitignore` — `*.swp`.
- `docs/course-coverage-changelog.md` — pokrycie kursu.

### Weryfikacja

Uruchomione po przeglądzie kodu, na PostgreSQL:

- `./venv/bin/python manage.py check` — brak problemów.
- `./venv/bin/python manage.py makemigrations --check --dry-run` — `No changes detected`.
- `./venv/bin/python manage.py test` — 177 testów, wynik OK.
- Powtórna kontrola koordynatora na `main` po scaleniu (`54ecf58`): `python manage.py test` — 177 testów, wynik OK. Przegląd `repertoire/harmonogram.py` bez uwag.

Nie sprawdzano ręcznie Admina w przeglądarce.

### Znane ograniczenia

- Ochrona harmonogramu działa tylko przez Admin i `zapisz_seans_w_harmonogramie`. Zwykłe `Seans.save()` jej nie ma, bo baza nie ma ograniczenia wykluczającego.
- Korekta czasu trwania filmu jest blokowana także kolizją z seansami dawno zakończonymi. Czy tak ma zostać, wymaga rozstrzygnięcia w PRD.

### Pokrycie kursu

[Wpis K06B](course-coverage-changelog.md#k06b--harmonogram-archiwum-i-kwoty-w-adminie).

## K12 — Transakcyjna logika rezerwacji

**Data akceptacji:** 2026-11-17
**Wersja:** `v0.9.0`
**Branch:** `feat/K12-reservation-service`
**Status:** zaakceptowany i scalony

PR [#13](https://github.com/ksiadzds/KinoMania/pull/13) scalono do `main` w commicie `79e812188366883509742161db1b5689a5fa85ab`.
**Tag:** `v0.9.0`

### Co działa

- Funkcja `zarezerwuj(uzytkownik, seans_id, ilosc_miejsc)` tworzy rezerwację ze statusem `potwierdzona` w jednej transakcji. Odrzuca gościa, konto nieaktywne lub niezapisane, liczbę miejsc nie będącą dodatnią liczbą całkowitą, nieistniejący seans, seans już rozpoczęty i przekroczenie dostępności. Błędy to `ValidationError` z kodami (`uzytkownik_niezalogowany`, `nieprawidlowa_liczba`, `seans_nie_istnieje`, `seans_rozpoczety`, `brak_miejsc`).
- Blokada wiersza seansu (`select_for_update()`) poprzedza odczyt zajętości. Czas rozpoczęcia jest sprawdzany po uzyskaniu blokady, więc seans, który zaczął się podczas oczekiwania, jest odrzucany. Miniony seans jest odrzucany wcześniej, bez czekania na blokadę.
- Ta sama osoba może mieć kilka rezerwacji na ten sam seans. Konta administratora i superusera rezerwują na tych samych zasadach.
- Zajętość i blokada są wspólne z walidacją pojemności w Adminie z K06: zmiana pojemności i rezerwacja nie liczą zajętości równocześnie.

### Pliki

- `reservations/uslugi.py` — funkcja `zarezerwuj`.
- `repertoire/zajetosc.py` — `seans_i_zajetosc_po_blokadzie` (zwraca seans i zajętość); `zajete_miejsca_po_blokadzie` zachowana jako nakładka dla Admina.
- `reservations/tests.py` — testy usługi (`UslugaRezerwacjiTests`) i współbieżności na PostgreSQL (`WspolbiezneRezerwacjeTests`).
- `docs/course-coverage-changelog.md` — pokrycie kursu i weryfikacja.
- `docs/project-guide.md`, `docs/implementation-dependencies.md`, `.ai/implementation-roadmap.md` — przewodnik, graf i roadmapa po K12.

### Weryfikacja

- Review kodu i uruchomienie testów po stronie koordynatora na PostgreSQL 17.11: `python manage.py test` — 121 testów, wynik OK.
- Testy współbieżności (`TransactionTestCase`): dwie próby o ostatnie miejsce, rezerwacja po zmianie pojemności, odrzucenie przez Admin zbyt małej pojemności po rezerwacji, blokada wiersza przed liczeniem zajętości.
- Poza zakresem pozostają formularz, strona i potwierdzenie rezerwacji (K13).

### Pokrycie kursu

[Wpis K12](course-coverage-changelog.md#k12--transakcyjna-logika-rezerwacji).

## K09 — Rejestracja, logowanie i wylogowanie

**Data akceptacji:** 2026-11-17
**Wersja:** `v0.10.0`
**Tag:** `v0.10.0`
**Branch:** `feat/K09-accounts-auth`
**Status:** zaakceptowany i scalony

PR [#12](https://github.com/ksiadzds/KinoMania/pull/12) scalono do `main` w commicie `a0604558c895b2d31fb3915e1b1036a9d4368b18`.

### Co działa

- `/konto/rejestracja/` tworzy konto przez `UserCreationForm` (nazwa użytkownika i dwa hasła, bez e-maila). Błędy są przy polach. Po zapisie jest komunikat i przekierowanie na logowanie; użytkownik nie jest logowany automatycznie.
- `/konto/logowania/` korzysta z `LoginView`. Użytkownik, administrator i superuser logują się tym samym formularzem. Błędne dane dają ogólny komunikat bez ujawniania, czy login istnieje. Parametr `next` wraca tylko na bezpieczny adres wewnętrzny.
- `/konto/wylogowanie/` korzysta z `LogoutView` i działa tylko przez POST z tokenem CSRF. GET zwraca 405 i nie kończy sesji.
- Wspólny `templates/base.html` ma nawigację zależną od `user.is_authenticated`, komunikaty Django Messages i krótki responsywny CSS z widocznym focusem.
- `LOGIN_URL` wskazuje logowanie. `LOGIN_REDIRECT_URL` wskazuje tymczasowo to samo logowanie, bo strona główna powstanie w K10.

### Pliki

- `accounts/` — aplikacja (`views.py`, `urls.py`, `apps.py`, szablony `register.html`, `login.html`, `logged_out.html`, testy `tests.py` i `test_urls.py`).
- `templates/base.html` — szablon bazowy.
- `config/settings.py`, `config/urls.py` — rejestracja aplikacji, szablony, `LOGIN_URL`, `LOGIN_REDIRECT_URL`, prefiks `/konto/`.
- `README.md`, `docs/course-coverage-changelog.md` — opis i pokrycie kursu.
- `docs/project-guide.md`, `docs/implementation-dependencies.md`, `.ai/implementation-roadmap.md` — przewodnik, graf i roadmapa po K09.
- `.grok/prompts/KinoMania-K09-prompt-Grok.md` — prompt przeniesiony z `.grok/rules/`, żeby Grok nie ładował go jako reguły.

### Weryfikacja

- Review kodu i testy po stronie koordynatora na PostgreSQL 17.11: `python manage.py test` — 133 testy (12 nowych), wynik OK, `check` bez uwag.
- Testy sprawdzają m.in. trzy role, ogólny błąd logowania, bezpieczne i niebezpieczne `next`, wymuszony CSRF oraz brak wylogowania przez GET.
- Poza zakresem: strona główna, repertuar i ochrona widoków rezerwacji (K10, K11, K13, K14). Chroniony adres istnieje tylko w testowym URLconf.

### Pokrycie kursu

[Wpis K09](course-coverage-changelog.md#k09--rejestracja-logowanie-i-wylogowanie).

## K10 — Strona główna, szczegóły filmu i nawigacja

**Data akceptacji:** 2026-11-18
**Wersja:** `v0.12.0`
**Tag:** `v0.12.0` wskazuje `eda8e13`, commit scalenia PR #15 do `main`.
**Branch:** `feat/K10-home-film-pages`
**Status:** ukończony i zaakceptowany
**Implementacja:** `321f5b9` w [PR #15](https://github.com/ksiadzds/KinoMania/pull/15).

### Co działa

- Gość i zalogowany widz mają dostęp do strony głównej pod `/` i szczegółów filmu pod `/filmy/<id>/`. Dla archiwalnego filmu wszystkie role otrzymują 404.
- Szczegóły zawierają plakat, opis, datę premiery, czas trwania, gatunki, obsadę, reżyserów i opcjonalny zwiastun. W razie braku plakatu lub portretu szablon pobiera wspólną grafikę zastępczą.
- Przyszłe seanse filmu są uporządkowane po godzinie. Widz widzi datę i czas w Warszawie, salę, cenę i informację o pełnym seansie. Anulowane rezerwacje zwalniają miejsca.
- Wspólna nawigacja prowadzi na stronę główną i pod `/repertuar/`. Działający widok repertuaru dostarczył K11, a odnośnik rezerwacji przy wolnym seansie dostarczył K13. Po logowaniu użytkownik trafia na stronę główną albo pod bezpieczny adres z `next`.

### Pliki i weryfikacja

- Implementacja obejmuje `catalog/views.py`, `catalog/urls.py`, `catalog/templates/catalog/`, `templates/base.html` oraz konfigurację tras i logowania w `config/`.
- `catalog/test_views.py`, `accounts/tests.py` i `accounts/test_urls.py` weryfikują katalog i nawigację konta. Przy odbiorze na PostgreSQL 17.11 przeszło 70/70 testów katalogu i kont oraz 184/184 w pełnym zestawie. Django nie zgłosiło problemów ani zmian migracji.
- Strona filmu dla gościa wykonała pięć zapytań przy jednej i pięciu pozycjach w każdej z badanych kolekcji (aktorzy, reżyserzy, seanse). Strony główną, filmu i logowania sprawdzono w Chromium przy szerokościach 360 i 1280 px.

### Pokrycie kursu

Użycie Django staticfiles do wyświetlenia grafiki zastępczej ma kategorię A. Szczegóły i odniesienia do lekcji zawiera [wpis K10](course-coverage-changelog.md#k10--strona-główna-film-i-nawigacja).

## K07 — Zwykły `seed_db` z Fakerem

**Data akceptacji:** 2026-11-18
**Wersja:** `v0.13.0`
**Tag:** `v0.13.0` wskazuje `22562ae`, commit scalenia PR #16 do `main`.
**Branch:** `feat/K07-seed-db`
**Status:** ukończony i zaakceptowany
**Implementacja:** `3500fae` i `5b48d51` w [PR #16](https://github.com/ksiadzds/KinoMania/pull/16).

### Co działa

- `python manage.py seed_db` tworzy albo aktualizuje stały zestaw z Fakera (`pl_PL`, stałe ziarno): 16 filmów spoza archiwum i 3 archiwalne, 36 aktorów i 10 reżyserów z gatunkami ze słownika. Część filmów i osób ma lokalny plakat lub zdjęcie JPEG/PNG, pozostałe korzystają z grafiki zastępczej.
- Harmonogram obejmuje 5 dni od jutra, sale 1–3 i godziny 11:00, 15:00 i 19:00: pokazy równoległe, pełne, częściowo zajęte, wolne i darmowy. Filmy archiwalne mają wyłącznie zakończone pokazy z 2025 r.
- Powtórka, także w kolejnym dniu, nie tworzy duplikatów ani kolizji. Film w slocie zależy od daty kalendarzowej. Rekordy spoza zestawu i inne konta pozostają bez zmian. Gdy wszystkie przyszłe pokazy zestawu są pełne, seeder dodaje jeden zastępczy pokaz o 22:30 następnego dnia.
- Seanse, rezerwacje i archiwizacja przechodzą przez `zapisz_seans_w_harmonogramie`, `zarezerwuj` i `sprawdz_film`. Rezerwacje demonstracyjne należą do konta `widz_demo` z nieużywalnym hasłem. `wypelnij_baze()` w `catalog/seed.py` jest punktem wejścia dla K08.

### Pliki i weryfikacja

- Implementacja: `catalog/seed.py`, `catalog/management/commands/seed_db.py`, `requirements.txt` (`Faker==40.54.0`). Testy: `catalog/test_seed.py` (12).
- Przy odbiorze na PostgreSQL: `check` bez problemów, brak zmian migracji, 196/196 testów. Komendę uruchomiono lokalnie na bazie roboczej.

### Pokrycie kursu

Faker i własna komenda Django mają kategorię A (L22, s. 6–7). Szczegóły zawiera [wpis K07](course-coverage-changelog.md#k07--zwykły-seed_db).

## K11 — HTML-owy repertuar

**Data akceptacji:** 2026-11-19
**Wersja:** `v0.14.0`
**Tag:** `v0.14.0` wskazuje `8f58e3a`, commit scalenia PR #18 do `main`.
**Branch:** `feat/K11-repertoire-page`
**Status:** ukończony i zaakceptowany
**Implementacja:** `4968079`, `7a0f9b7`, `aa19b0f` i `31f8d46` w [PR #18](https://github.com/ksiadzds/KinoMania/pull/18).

### Co działa

- Gość i zalogowany użytkownik otwierają `/repertuar/` z nawigacji i ze strony głównej. Oba odnośniki „Repertuar” używają `{% url 'repertoire:repertuar' %}`.
- Filtry GET mają nazwy jak w API: data, tytuł, jeden gatunek, dostępność oraz minimalny i maksymalny czas trwania. Pusta wartość oznacza brak filtra. Bez daty lista pokazuje przyszłe seanse. Wybrana data to doba `Europe/Warsaw`, łącznie z już rozpoczętymi seansami.
- Błędny filtr zwraca 200 z błędem przy polu i bez listy. Data musi pochodzić z lat 1900–2999; `9999-12-31` nie kończy się błędem serwera. Zły numer strony zwraca 404.
- Jedna karta odpowiada jednemu filmowi i pokazuje tylko pasujące seanse, z godziną warszawską i numerem sali. Karty są sortowane według najwcześniejszego pasującego seansu. Strona mieści 12 kart i zachowuje filtry. Archiwum jest wykluczone, także dla administratora i daty przeszłej. Nie ma ceny ani akcji rezerwacji.

### Pliki i weryfikacja

- Implementacja: `repertoire/views.py`, `repertoire/forms.py`, `repertoire/repertuar.py`, `repertoire/urls.py`, `repertoire/templates/repertoire/`, trasa w `config/urls.py` oraz odnośniki w `templates/base.html` i `catalog/templates/catalog/strona_glowna.html`.
- `repertoire/test_views.py` zawiera 18 nowych testów strony. Przy odbiorze na PostgreSQL 17.11 pełny zestaw przeszedł 214/214 (196 poprzednich oraz te 18). `python manage.py test repertoire` przeszedł 94/94. Check i kontrola migracji nie wykazały problemów.

### Pokrycie kursu

Szablony, formularz GET, filtrowanie QuerySet i paginacja mają kategorię A. Szczegóły zawiera [wpis K11](course-coverage-changelog.md#k11--html-owy-repertuar).

## K13 — Formularz i potwierdzenie rezerwacji

**Data akceptacji:** 2026-11-19
**Wersja:** `v0.15.0`
**Tag:** `v0.15.0` wskazuje `cb7b518`, commit scalenia PR #20 do `main`.
**Branch:** `feat/K13-reservation-form`
**Status:** ukończony i zaakceptowany
**Implementacja:** `6c167bc`, `2af1a6d`, `6598765` i `c25cb91` w [PR #20](https://github.com/ksiadzds/KinoMania/pull/20).

### Co działa

- Zalogowany użytkownik, także konto z `is_staff` i superuser, rezerwuje miejsca dla siebie ze strony filmu. Odnośnik „Zarezerwuj” jest przy przyszłym seansie z wolnymi miejscami i prowadzi na `/rezerwacje/seans/<id>/`. Pełny seans zostaje przy etykiecie „Brak wolnych miejsc”, bez odnośnika. Karty repertuaru nie mają akcji rezerwacji.
- Gość trafia na `/konto/logowanie/?next=...` i po zalogowaniu wraca do formularza tego samego seansu. POST gościa nie tworzy rezerwacji. Właścicielem zapisu jest zawsze `request.user`.
- Formularz przyjmuje dodatnią liczbę całkowitą mieszczącą się w kolumnie. Błędna liczba zostaje błędem pola. Zapis woła wyłącznie `zarezerwuj`. Po sukcesie jest przekierowanie na `/rezerwacje/<pk>/potwierdzenie/` z komunikatem „Rezerwacja potwierdzona.” Odświeżenie potwierdzenia nie tworzy drugiej rezerwacji. Dwa poprawne POST-y dają dwie rezerwacje.
- Seans rozpoczęty, także dokładnie o bieżącej chwili, oraz seans pełny pokazują komunikat i odnośnik do filmu, bez formularza, ze statusem 200. Brak seansu i seans filmu archiwalnego dają 404.
- Potwierdzenie pokazuje tytuł, termin w `Europe/Warsaw`, salę, liczbę miejsc, status i kwotę z aktualnej ceny seansu, w tym `Free` dla zera. Cudze potwierdzenie daje 404 także administratorowi i superuserowi. Po archiwizacji filmu właściciel nadal widzi swoje potwierdzenie.

### Pliki i weryfikacja

- Implementacja: `reservations/views.py`, `reservations/forms.py`, `reservations/urls.py`, `reservations/templates/reservations/`, trasa w `config/urls.py` oraz odnośnik w `catalog/templates/catalog/film.html`. Testy: `reservations/test_views.py` (22) i uzupełnione asercje w `catalog/test_views.py`.
- Przy odbiorze na PostgreSQL 17.11 pełny zestaw przeszedł 236/236 w 59,827 s (214 na `main` oraz 22 nowe). Po poprawce z przeglądu `python manage.py test reservations catalog` przeszedł 130/130. Check i kontrola migracji nie wykazały problemów. `runserver` i `seed_db` nie były uruchamiane.

### Pokrycie kursu

`login_required`, formularz z `{% csrf_token %}` i filtrowanie QuerySet mają kategorię A. Szczegóły zawiera [wpis K13](course-coverage-changelog.md#k13--formularz-i-potwierdzenie-rezerwacji).

## K14 — Moje rezerwacje

**Data akceptacji:** 2026-11-19
**Wersja:** `v0.16.0`
**Tag:** `v0.16.0` wskazuje `5cefe72`, commit scalenia PR #22 do `main`.
**Branch:** `feat/K14-my-reservations`
**Status:** ukończony i zaakceptowany
**Implementacja:** `fe7d646`, `d94de52` oraz dokumentacja `ddb63bb` i `41cf465` w [PR #22](https://github.com/ksiadzds/KinoMania/pull/22).

### Co działa

- Zalogowany użytkownik, także administrator i superuser, otwiera `/konto/rezerwacje/` (`accounts:moje_rezerwacje`). Odnośnik „Moje rezerwacje” jest w nawigacji, przed wylogowaniem, oraz na potwierdzeniu rezerwacji. Gość trafia na `/konto/logowanie/?next=/konto/rezerwacje/`.
- Lista zawiera wyłącznie rezerwacje `request.user`, obu statusów, także po późniejszej archiwizacji filmu. Nie ma paginacji i parametr GET jej nie zmienia. Najnowsza rezerwacja jest na górze (`czas_utworzenia`, potem `pk`). Pusta lista pokazuje „Nie masz jeszcze rezerwacji.” i odnośnik do repertuaru.
- Wiersz pokazuje tytuł, termin seansu i datę rezerwacji w `Europe/Warsaw`, salę, liczbę miejsc, status i kwotę z aktualnej ceny (`Free` albo format `24,99 zł`). Tytuł filmu spoza archiwum prowadzi do strony filmu. Tytuł filmu archiwalnego jest zwykłym tekstem. Strona nie ma przycisku anulowania.
- Widok przyjmuje tylko GET i HEAD. POST, PUT, PATCH i DELETE zwracają 405 także przy włączonym sprawdzaniu CSRF, bo widok ma `@csrf_exempt`. Komentarz nad dekoratorem mówi, że dodanie metody POST wymaga usunięcia tego zwolnienia.
- `Rezerwacja.czas_utworzenia` jest ustawiane przy pierwszym zapisie (`auto_now_add`). Migracja `reservations.0003` nadaje istniejącym wierszom czas wykonania migracji i zdejmuje wartość domyślną (`preserve_default=False`). Starsze rezerwacje mają więc datę przybliżoną. Indeksu nie dodano. Zapis rezerwacji z K12 nie był zmieniany.
- Listy Admina filmu, aktora, reżysera, seansu i rezerwacji pokazują 10 pozycji na stronie. Lista rezerwacji w Adminie ma kolumnę `czas_utworzenia`. Anulowanie w Adminie bez zmian.

### Pliki i weryfikacja

- Implementacja: `accounts/views.py`, `accounts/urls.py`, `accounts/templates/accounts/moje_rezerwacje.html`, `templates/base.html`, `reservations/templates/reservations/potwierdzenie.html`, `reservations/models.py`, `reservations/migrations/0003_rezerwacja_czas_utworzenia.py`, `reservations/admin.py`, `catalog/admin.py`, `repertoire/admin.py`.
- Testy: `accounts/test_rezerwacje.py` (16), `reservations/test_admin_stronicowanie.py` (2) oraz pole i migracja w `reservations/tests.py` (2). Uzupełnione asercje: `reservations/test_views.py` i `repertoire/test_views.py`.
- Przy odbiorze na PostgreSQL 17.11 pełny zestaw przeszedł 256/256 w 65,721 s (236 na `main` po K13 oraz 20 nowych). `python manage.py test accounts reservations` przeszedł 92/92 w 27,800 s. Check i kontrola migracji nie wykazały problemów. `runserver` i `seed_db` nie były uruchamiane. Baza `kinomania` nie była migrowana.

### Pokrycie kursu

`login_required`, szablon listy, filtrowanie QuerySet i pole z migracją mają kategorię A. Szczegóły zawiera [wpis K14](course-coverage-changelog.md#k14--moje-rezerwacje).

## K15 — API — konfiguracja i lista

**Data akceptacji:** 2026-11-19
**Wersja:** `v0.17.0`
**Tag:** `v0.17.0` wskazuje `227ed0c`, commit scalenia PR #23 do `main`.
**Branch:** `feat/K15-screenings-list-api`
**Status:** ukończony i zaakceptowany
**Implementacja:** `2d95c9b`, `4ba2162` i `80ae43e` oraz dokumentacja `3579987`, `c84de78` i `0a33557` w [PR #23](https://github.com/ksiadzds/KinoMania/pull/23).

### Co działa

- Publiczny odczyt `GET /api/v1/screenings/` (`api_v1:screenings`) nie wymaga logowania. Szczegółów seansu, OpenAPI i Swagger UI nie ma. Django REST Framework jest w wersji 3.18.3.
- Lista ma 20 seansów na stronę oraz pola `count`, `next`, `previous` i `results`. Filtry to `date`, `search`, `genre`, `available_only`, `min_duration_minutes`, `max_duration_minutes` i `page`. Aktywne filtry łączą się przez `AND`, a linki stron je zachowują. Bez daty lista pokazuje przyszłe seanse. Archiwum jest wykluczone przed count, filtrami i paginacją.
- Element ma `room_number` (1, 2 lub 3), `price_in_grosze` jako liczbę całkowitą (także 0) i `movie.genres` jako obiekty `{id, name}`. Brak plakatu daje bezwzględny `poster_url` grafiki zastępczej. Czasy są w `Europe/Warsaw`.
- Błędy mają JSON `{"error": {"code", "message", "details"?}}`. Złe parametry, powtórzony znany parametr, NUL w `search`, data spoza lat 1900–2999, strona poza zakresem i więcej niż 1000 parametrów (`TooManyFieldsSent`) dają `400` `invalid_query`. Nieznane parametry są ignorowane. Obsługa `404` `not_found` jest gotowa, ale żadna trasa K15 jej nie wywołuje. Realne `404` pojawia się od K16. Metody inne niż GET, także HEAD i OPTIONS, dają `405` `method_not_allowed`. Nieoczekiwany wyjątek daje `500` `internal_error` bez treści wyjątku i bez śladu stosu. Nagłówek `Accept` i parametr `format` są ignorowane.
- Negocjacja treści jest w `repertoire/api_negocjacja.py`, więc import `rest_framework.views` albo `rest_framework.generics` przed widokami nie zrywa konfiguracji. Znany `OverflowError` dla seansu w ostatniej godzinie roku 9999 UTC nie był naprawiany.

### Pliki i weryfikacja

- Implementacja: `requirements.txt`, `config/settings.py`, `config/urls.py`, `repertoire/api_urls.py`, `repertoire/api_views.py`, `repertoire/api_negocjacja.py`, `repertoire/api_filtry.py`, `repertoire/api_bledy.py`, `repertoire/serializers.py`. Testy: `repertoire/test_api.py` (24). Modele, migracje, `repertuar.py`, `forms.py`, widoki HTML, Admin i seeder bez zmian.
- Przy odbiorze na PostgreSQL 17.11 pełny zestaw przeszedł 280/280 w 65,509 s (256 na `main` po K14 oraz 24 w `repertoire/test_api.py`). `python manage.py test repertoire.test_api -v 1` przeszedł 24/24 w 0,902 s. Check i kontrola migracji nie wykazały problemów. `runserver` i `seed_db` nie były uruchamiane. Baza `kinomania` nie była migrowana.

### Pokrycie kursu

Django REST Framework, serializery i parametry zapytania mają kategorię A. `select_related` i `Prefetch` oraz czasy w `Europe/Warsaw` mają kategorię B. Szczegóły zawiera [wpis K15](course-coverage-changelog.md#k15--api--konfiguracja-i-lista).

## K16 — API — szczegóły i dokumentacja

**Data akceptacji:** 2026-11-19
**Wersja:** `v0.18.0`
**Tag:** `v0.18.0` wskazuje `99d8277`, commit scalenia PR #24 do `main`.
**Branch:** `feat/K16-screening-detail-openapi`
**Status:** ukończony i zaakceptowany
**Implementacja:** `ff01b44`, `fdbe498` oraz dokumentacja `16c3562` w [PR #24](https://github.com/ksiadzds/KinoMania/pull/24).

### Co działa

- Publiczny odczyt `GET /api/v1/screenings/{id}/` (`api_v1:screening-detail`) nie wymaga logowania. Zwraca te same pola seansu co element listy. `movie` dokłada `description`, `release_date`, `actors`, `directors` i `trailer_url`. Pusty zwiastun daje `null`. Lista nadal ma w `movie` tylko cztery pola z K15.
- Identyfikator w adresie jest tekstem. Poprawna wartość to dodatnia liczba bez zer wiodących. Inna postać, nieistniejący seans i seans filmu archiwalnego dają JSON-owe `404` `not_found`. Wartość większa niż maksimum `BigAutoField` nie trafia do bazy. Seans rozpoczęty lub przeszły filmu spoza archiwum daje `200` i `bookable=false`. Parametry zapytania w szczegółach są ignorowane.
- Pole `details` występuje wyłącznie w błędzie `invalid_query`, zawsze jako słownik. `404`, `405` i `500` go nie mają. `TooManyFieldsSent` zostaje `400` `invalid_query` z `details: {}`.
- `/api/schema/` zwraca schemat OpenAPI, domyślnie YAML, a przy `Accept: application/vnd.oai.openapi+json` JSON. `/api/docs/` to Swagger UI i ładuje zasoby z CDN. Nieobsługiwany `Accept` na tych dwóch widokach daje `406`, bez wpisu `logger.exception`. Lista i szczegóły nadal ignorują `Accept` i zwracają JSON. `drf-spectacular` jest w wersji 0.30.0. Wydanie nie deklaruje Django 6.1 ani DRF 3.18. Na tym projekcie testy i walidacja schematu przeszły.

### Pliki i weryfikacja

- Implementacja: `requirements.txt`, `config/settings.py`, `config/urls.py`, `repertoire/api_urls.py`, `repertoire/api_views.py`, `repertoire/api_schema.py`, `repertoire/serializers.py`, `repertoire/repertuar.py`, `repertoire/api_bledy.py`, `repertoire/api_filtry.py`. Testy: `repertoire/test_api.py` (25), `repertoire/test_api_szczegoly.py` (17) i `repertoire/test_openapi.py` (9). Modele, migracje, `forms.py`, widoki HTML, Admin i seeder bez zmian.
- Przy odbiorze na PostgreSQL 17.11 pełny zestaw przeszedł 307/307 w 67,417 s (280 na `main` po K15 oraz 27 nowych). Testy celowane `repertoire.test_api`, `repertoire.test_api_szczegoly` i `repertoire.test_openapi` przeszły 51/51 w 1,462 s, także z `--reverse`, `--shuffle=3` i `--shuffle=4`. Samotny test prywatności przeszedł. Check, kontrola migracji i `spectacular --validate --fail-on-warn` nie wykazały problemów. `runserver` i `seed_db` nie były uruchamiane. Baza `kinomania` nie była migrowana.

### Pokrycie kursu

OpenAPI, Swagger UI i `drf-spectacular` oraz widok i serializery szczegółów mają kategorię A. `select_related` i `Prefetch` mają kategorię B. Szczegóły zawiera [wpis K16](course-coverage-changelog.md#k16--api--szczegóły-i-dokumentacja).

## K08 — Tryb resetu seedera

**Data akceptacji:** 2026-11-19
**Wersja:** `v0.19.0`
**Branch:** `feat/K08-seed-reset`
**Status:** ukończony i zaakceptowany
**Implementacja:** `e928e31` i `96eec6d` na branchu `feat/K08-seed-reset`.

### Co działa

- `python manage.py seed_db --reset --yes` usuwa dane domenowe KinoManii: rezerwacje, seanse, filmy, aktorów i reżyserów, także rekordy dodane ręcznie, i od razu odtwarza zestaw przez `wypelnij_baze()`. Powiązania ManyToMany filmów znikają razem z filmami.
- `--reset` bez `--yes` oraz `--yes` bez `--reset` kończą się `CommandError` i nic nie usuwają. Bez tych flag komenda działa jak w K07 i nie wypisuje wiersza „Usunięto”.
- Reset zachowuje konta Django Auth, w tym zwykłego użytkownika, personel, superusera i `widz_demo`, oraz pełny słownik 13 gatunków z tymi samymi identyfikatorami. Zostają też sesje, uprawnienia i wpisy `LogEntry`.
- Usunięcie i odtworzenie są w jednej transakcji, razem z blokadą harmonogramu. Brak słownika gatunków przerywa reset przed usunięciem. Błąd podczas odtwarzania wycofuje także usunięcie, więc nieudany reset nie zostawia pustej bazy.
- Pliki w `MEDIA_ROOT` zostają, także pliki dodane ręcznie w Adminie. Sekwencje identyfikatorów nie są zerowane. Nie ma straży `DEBUG`. Wynik resetu wypisuje nazwę bazy, na której go wykonano.
- Reset wymaga niepustego słownika gatunków. Przy niepełnym słowniku (możliwym tylko po ręcznym usunięciu gatunków w bazie, bo Admin ich nie zmienia) zestaw powstaje z gatunków, które istnieją, więc tytuły filmów mogą się różnić od zestawu przy pełnym słowniku, tak jak w K07. Kod nie sprawdza, czy są dokładnie 13 nazw.

### Pliki i weryfikacja

- Implementacja: `catalog/seed.py`, `catalog/management/commands/seed_db.py`. Testy: `catalog/test_seed.py` (12 nowych; moduł ma 24). Modele, migracje, repertuar, rezerwacje, konta, szablony i zależności bez zmian.
- Przy odbiorze na PostgreSQL 17.11 pełny zestaw przeszedł 319/319 w 75,354 s, a z `--reverse` 319/319 w 74,407 s (307 na `main` po K16 oraz 12 nowych). `python manage.py test catalog.test_seed -v 1` przeszedł 24/24 w 14,939 s. Zestaw `BlokadaSeansuTests` i `SeedDbResetTransakcjaTests` przeszedł 2/2 w 0,902 s. Cztery klasy transakcyjne (`SeedDbResetTransakcjaTests`, `BlokadaSeansuTests`, `WspolbiezneRezerwacjeTests`, `MigracjaNumeruSaliTests`) przeszły 8/8 w 2,342 s. Check i kontrola migracji przy implementacji nie wykazały problemów. `runserver` i `seed_db` nie były uruchamiane. Baza `kinomania` nie była migrowana.

### Pokrycie kursu

Komenda `BaseCommand`, `count()`, `delete()` i `transaction.atomic()` mają kategorię A. `TestCase` i `TransactionTestCase` mają kategorię C. Szczegóły zawiera [wpis K08](course-coverage-changelog.md#k08--tryb-resetu-seedera).


## R — Refaktor: usunięcie nadmiarowości

Refaktor po K08, poza roadmapą K00–K17. Upraszcza kod do wzorców z materiałów kursu i prac domowych i zachowuje zachowanie przy poprawnym użyciu. Każdy etap (P1–P8) ma osobny branch z `main`. Wpis jest uzupełniany po akceptacji kolejnych etapów.

### P1 — Drobne uproszczenia

**Data akceptacji:** 2026-11-19
**Branch:** `refactor/drobne-uproszczenia`
**Implementacja:** `06ba15c` (refaktor) i `d47dc9c` (poprawka testu K08).

- `config/settings.py` wczytuje `.env` przez `load_dotenv(BASE_DIR / ".env")` z `python-dotenv` zamiast własnego parsera. Zmienne obecne w środowisku nadal mają pierwszeństwo, a `_require_env` nadal zgłasza `ImproperlyConfigured` przy braku `SECRET_KEY`, `DB_NAME` lub `DB_USER`. Usunięte nieużywane ustawienie `MAILERS`.
- `requirements.txt` dostaje `python-dotenv==1.2.4`.
- `Seans.czas_zakonczenia` wywołuje `koniec_pokazu` z `repertoire/harmonogram.py` zamiast powielać obliczenie w UTC. `koniec_pokazu` zostaje, bo harmonogram liczy koniec także dla seansu przed zapisem i dla nowej długości filmu. Pola i migracje bez zmian.
- `register` w `accounts/views.py` nie ma już `csrf_protect`; ochronę daje `CsrfViewMiddleware`.
- Szablony (`film.html`, `_karta_filmu.html`, `rezerwuj.html`, `potwierdzenie.html`, `moje_rezerwacje.html`) nie mają `{% timezone "Europe/Warsaw" %}`, a `repertoire/repertuar.py` liczy granice dnia przez `timezone.make_aware` zamiast jawnego `ZoneInfo`. Strefę daje `TIME_ZONE = "Europe/Warsaw"`; kod nigdzie nie aktywuje innej strefy, więc wynik jest ten sam.
- `catalog/test_seed.py`: pomocnicze `wywolaj_seed` i `wywolaj_reset` przekazują `no_color=True`. `self.style.SUCCESS` dodawał kody ANSI, gdy testy szły w kolorowym terminalu, i dwa testy K08 nie przechodziły (także na `main`).
- `repertoire/test_api_szczegoly.py` i `repertoire/test_openapi.py`: wywołania z celowym błędem 500 są w `assertLogs("repertoire.api_bledy", level="ERROR")`, tak jak test listy w `repertoire/test_api.py`. Wyjście testów nie zawiera już śladów „Nieobsłużony wyjątek API”, a test szczegółów sprawdza dodatkowo, że szczegół trafia do logu serwera.
- Poprawki po testach manualnych (`00d648d`): `Seans.__str__` pokazuje czas lokalny (`timezone.localtime`) zamiast surowej wartości UTC, np. w Adminie rezerwacji. W formularzu seansu w Adminie filmy archiwalne są na końcu listy z dopiskiem „(archiwum)”; zapis seansu filmu archiwalnego nadal blokuje `sprawdz_seans`. Nowe `templates/404.html` i `templates/403.html` dziedziczą po `base.html` i pokazują polski komunikat, gdy `DEBUG=False`. API zachowuje własny format błędów JSON.

### Weryfikacja P1

- `python manage.py check`: 0 problemów.
- Pełny zestaw w terminalu na branchu przed poprawką testu: 317/319; dwa błędy `SeedDbResetTests` (kody ANSI). Te same dwa błędy na `main`. `SeedDbResetTests` z wyjściem przekierowanym do potoku: 11/11.
- Pozostałe testy bez zmian.
- Po poprawce testu (`d47dc9c`), 19 listopada 2026, w kolorowym terminalu na PostgreSQL: `check` 0 problemów, pełny zestaw 319/319 w 76,986 s. Po przechwyceniu logów w testach błędu 500: `repertoire.test_api_szczegoly` i `repertoire.test_openapi` 26/26 w 0,491 s, pełny zestaw 319/319 w 75,964 s, bez śladów błędu w wyjściu.
- Po poprawkach z testów manualnych (`00d648d`): `check` 0 problemów, pełny zestaw 319/319 w 72,156 s. Ręcznie sprawdzone: godzina warszawska w Adminie, oznaczenie „(archiwum)” w formularzu seansu, polska strona 404 przy `DEBUG=False`.
- Testy manualne z `docs/testy-manualne.md`: przeszły P1–P8, B1–B7, A1–A3, A5–A7 i API1–API7. A4 pominięty. S1 przeszedł; S2 (`--reset` bez `--yes`) niesprawdzony, bazę zresetowano przez `seed_db --reset --yes`.
