# KinoMania

KinoMania to aplikacja Django z PostgreSQL do przeglądania repertuaru kina i rezerwowania miejsc na seanse. Projekt końcowy kursu, temat 1 z lekcji 28.

Co działa:

- strona główna, szczegóły filmu z obsadą, reżyserami, plakatem lub grafiką zastępczą i przyszłymi seansami;
- repertuar z filtrami (data, tytuł, gatunek, dostępność, czas trwania) i paginacją po 12 kart;
- rejestracja, logowanie i wylogowanie (Django Auth);
- rezerwacja liczby miejsc dla zalogowanych, w transakcji z blokadą wiersza seansu, potwierdzenie i lista „Moje rezerwacje”;
- Django Admin: katalog z inline'ami, seanse w salach 1–3 z kontrolą kolizji, archiwum filmów, podgląd i anulowanie rezerwacji;
- komenda `seed_db` z Fakerem oraz tryb `--reset --yes`;
- publiczne API tylko do odczytu: lista i szczegóły seansów, schemat OpenAPI i Swagger UI.

Stan kodu: przyrosty K00–K16 oraz pierwszy etap refaktoru P1 (branch `refactor/drobne-uproszczenia`). Zestaw automatyczny liczy 319 testów na PostgreSQL.

## Dokumentacja

| Plik | Zawartość |
|---|---|
| [docs/project-guide.md](docs/project-guide.md) | Przewodnik: co sprawdzić ręcznie, mapa kodu, model danych, rezerwacja, testy |
| [docs/testy-manualne.md](docs/testy-manualne.md) | Przypadki testów manualnych |
| [docs/prezentacja-kod.md](docs/prezentacja-kod.md) | Kluczowe fragmenty kodu do prezentacji |
| [docs/mapa-plikow.md](docs/mapa-plikow.md) | Mapa plików: funkcjonalność → pliki → kluczowe funkcje |
| [docs/diagram-bazy.md](docs/diagram-bazy.md) | Diagram bazy danych (Mermaid), relacje, ograniczenia, wartości wyliczane |
| [docs/implementation-changelog.md](docs/implementation-changelog.md) | Zaakceptowane przyrosty K00–K16 i refaktor |
| [docs/course-coverage-changelog.md](docs/course-coverage-changelog.md) | Pokrycie materiałów kursu |
| [docs/implementation-dependencies.md](docs/implementation-dependencies.md) | Graf i macierz zależności przyrostów |
| [.ai/KinoMania_PRD_MVP.md](.ai/KinoMania_PRD_MVP.md) | Wymagania produktu (PRD) |

## Wersje użyte w projekcie

| Element | Wersja |
|---|---|
| Python | 3.12.13 |
| Django | 6.1.3 |
| PostgreSQL | 17.11 |
| Adapter PostgreSQL | psycopg 3.3.9 (`psycopg[binary]`) |
| Pillow | 13.0.0 |
| Faker | 40.54.0 |
| Django REST Framework | 3.18.3 |
| drf-spectacular | 0.30.0 |
| python-dotenv | 1.2.4 |

## Struktura projektu

| Katalog | Odpowiada za |
|---|---|
| `config/` | ustawienia (baza z `.env`, DRF, OpenAPI, strefa czasu, media) i główne adresy URL |
| `catalog/` | filmy, aktorzy, reżyserzy, gatunki; strona główna i strona filmu; walidacja obrazów; seeder (`seed_db`) |
| `repertoire/` | seanse, repertuar z filtrami, harmonogram sal i blokada, publiczne API tylko do odczytu |
| `reservations/` | rezerwacje miejsc: formularz, usługa `zarezerwuj`, potwierdzenie, anulowanie w Adminie |
| `accounts/` | rejestracja, logowanie, wylogowanie, „Moje rezerwacje” |
| `templates/` | wspólny `base.html` oraz strony błędów 403 i 404 |
| `docs/` | dokumentacja projektu (tabela wyżej) |
| `.ai/` | wymagania (PRD) i plany implementacji |

Szczegółowa mapa plików z kluczowymi funkcjami: [docs/mapa-plikow.md](docs/mapa-plikow.md).

## Adresy aplikacji

| Adres | Co tam jest |
|---|---|
| `/` | strona główna |
| `/repertuar/` | repertuar z filtrami i paginacją |
| `/filmy/<id>/` | szczegóły filmu (film z archiwum daje 404) |
| `/rezerwacje/seans/<id>/` | formularz rezerwacji (tylko zalogowani) |
| `/rezerwacje/<pk>/potwierdzenie/` | potwierdzenie własnej rezerwacji |
| `/konto/rejestracja/`, `/konto/logowanie/`, `/konto/wylogowanie/` | konta |
| `/konto/rezerwacje/` | „Moje rezerwacje” |
| `/admin/` | panel administracyjny Django |
| `/api/v1/screenings/`, `/api/v1/screenings/<id>/` | publiczne API seansów (tylko GET) |
| `/api/docs/`, `/api/schema/` | Swagger UI i schemat OpenAPI |

## Model danych

Pełny diagram z polami i ograniczeniami: [docs/diagram-bazy.md](docs/diagram-bazy.md). Relacje w skrócie:

~~~mermaid
erDiagram
    FILM }o--o{ AKTOR : obsada
    FILM }o--o{ REZYSER : rezyseria
    FILM }o--o{ GATUNEK : gatunki
    FILM ||--o{ SEANS : ma_seanse
    SEANS ||--o{ REZERWACJA : ma_rezerwacje
    AUTH_USER ||--o{ REZERWACJA : tworzy
~~~

## Najważniejsze mechanizmy

- **Rezerwacja miejsc.** `reservations/uslugi.py` (`zarezerwuj`) w jednej transakcji blokuje wiersz seansu (`select_for_update`), liczy zajęte miejsca (suma potwierdzonych rezerwacji) i zapisuje rezerwację. Formularz sprawdza tylko format liczby, dostępność i czas seansu sprawdza usługa.
- **Harmonogram sal.** `repertoire/harmonogram.py` pilnuje, żeby pokazy w jednej sali się nie nakładały (koniec jednego może być początkiem następnego). Zapisy biorą jedną blokadę doradczą PostgreSQL, więc zachowanie jest poprawne także przy równoczesnych zapisach. Filmu z seansami nie da się usunąć, a archiwizacja jest możliwa tylko bez trwających i przyszłych pokazów.
- **Czas.** `TIME_ZONE = "Europe/Warsaw"`, a koniec seansu jest liczony w UTC, więc zmiana czasu nie przesuwa końca pokazu.
- **Ceny.** Cena seansu jest w groszach (`cena_grosze`), `0` oznacza pokaz bezpłatny (wyświetlany jako `Free`). Kwota rezerwacji jest liczona, a nie zapisana.
- **API.** Publiczne, tylko do odczytu. Błędy `400`, `404`, `405` i `500` mają jeden format `{"error": {"code", "message"}}`, a `details` występuje tylko przy `invalid_query`. Dokumentacja OpenAPI jest generowana przez drf-spectacular.
- **Seeder.** `seed_db` działa na stałym ziarnie Fakera i jest idempotentny. Seanse i rezerwacje przechodzą przez te same reguły co Admin i strony kina.

## Uruchomienie lokalne

Wykonaj poniższe kroki w głównym katalogu repozytorium, obok `manage.py`.

### 1. Przygotuj środowisko Pythona

Sprawdź wersję interpretera poleceniem `python --version`. Wersję używaną w projekcie wskazuje również plik `.python-version`.

~~~bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
~~~

Na Windows w PowerShell środowisko aktywujesz poleceniem `.\.venv\Scripts\Activate.ps1`.

Gdy w repozytorium zmieni się `requirements.txt`, powtórz `python -m pip install -r requirements.txt` w aktywnym środowisku. Od refaktoru P1 lista zawiera `python-dotenv` 1.2.4, które wczytuje plik `.env`; po przejściu na ten branch zainstaluj zależności ponownie.

### 2. Przygotuj bazę PostgreSQL

Uruchom PostgreSQL i utwórz bazę dla aplikacji. Jeśli masz już bazę i rolę z uprawnieniami do tworzenia tabel w jej schemacie, przejdź do następnego kroku.

Przykładowe polecenia `psql` dla konta z uprawnieniami do tworzenia ról i baz:

~~~sql
CREATE ROLE kinomania_user LOGIN;
\password kinomania_user
CREATE DATABASE kinomania OWNER kinomania_user;
~~~

Polecenie `\password` poprosi o hasło. Tego samego hasła użyjesz w konfiguracji połączenia.

### 3. Uzupełnij plik `.env`

Skopiuj `.env.example` do `.env`. Możesz to zrobić w edytorze lub w terminalu:

~~~bash
cp .env.example .env
~~~

Wygeneruj klucz Django:

~~~bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
~~~

Wklej wynik jako wartość `SECRET_KEY` w `.env`. Uzupełnij również dane połączenia z PostgreSQL:

| Zmienna | Co wpisać |
|---|---|
| `DB_NAME` | Nazwa bazy, np. `kinomania` |
| `DB_USER` | Nazwa roli PostgreSQL, np. `kinomania_user` |
| `DB_PASSWORD` | Hasło tej roli |
| `DB_HOST` | Adres serwera, np. `localhost` |
| `DB_PORT` | Port PostgreSQL, domyślnie `5432` |

Przy połączeniu przez lokalne gniazdo Unix pozostaw `DB_HOST` pusty. Sposób uwierzytelniania zależy od konfiguracji serwera PostgreSQL.

Plik `.env` jest ignorowany przez Git. W repozytorium znajduje się `.env.example` z wartościami przykładowymi.

### 4. Zastosuj migracje i utwórz administratora

~~~bash
python manage.py migrate
python manage.py check
python manage.py createsuperuser
~~~

`migrate` tworzy m.in. tabele użytkowników, uprawnień i sesji. Migracje katalogu wstawiają stały słownik 13 gatunków, dostępny przed uruchomieniem generatora danych testowych. Plakat filmu może pozostać pusty. `createsuperuser` wykonaj raz dla danej bazy, jeśli chcesz logować się do panelu administracyjnego.

### 5. Wypełnij bazę danymi testowymi (opcjonalnie)

~~~bash
python manage.py seed_db
~~~

Komenda korzysta z Fakera (`pl_PL`, stałe ziarno) i tworzy albo aktualizuje stały zestaw: 19 filmów (w tym 3 archiwalne z zakończonymi pokazami), aktorów, reżyserów, część lokalnych plakatów i zdjęć JPEG/PNG oraz seanse na najbliższe 5 dni we wszystkich trzech salach, z pokazami równoległymi, pełnymi i z wolnymi miejscami. Komendę można uruchamiać wielokrotnie: nie tworzy duplikatów i nie zmienia rekordów spoza zestawu, np. dodanych w panelu. Uruchomienie w kolejnym dniu dodaje pokazy na nowe dni okna. Rezerwacje demonstracyjne należą do konta `widz_demo`, na które nie da się zalogować.

#### Reset danych (tylko lokalnie)

~~~bash
python manage.py seed_db --reset --yes
~~~

Reset kasuje dane domenowe KinoManii, także rekordy dodane ręcznie w panelu, i od razu odtwarza zestaw testowy. Jest przeznaczony wyłącznie do lokalnego środowiska. Przed uruchomieniem sprawdź nazwę bazy w `.env` (`DB_NAME`). Komenda wypisuje nazwę bazy, na której wykonała reset. Zostają konta Django, słownik 13 gatunków i pliki w katalogu `media/`. Identyfikatory rekordów nie wracają do 1. Samo `--reset`, bez `--yes`, odmawia i nic nie usuwa.

### 6. Uruchom serwer

~~~bash
python manage.py runserver
~~~

Otwórz [stronę główną kina](http://127.0.0.1:8000/). Pod adresem `/filmy/<id>/` znajdziesz szczegóły filmu spoza archiwum, obsadę i przyszłe seanse z godziną, salą i ceną. Użyj ID filmu z panelu administracyjnego. Odnośnik „Repertuar” w nawigacji i na stronie głównej prowadzi pod `/repertuar/`. Sprawdź filtry, przejście na kolejną stronę oraz datę spoza lat 1900–2999, na przykład `?date=9999-12-31`: strona zostaje przy błędzie pola i nie pokazuje listy.

Na stronie filmu przyszły seans z wolnymi miejscami ma odnośnik „Zarezerwuj” prowadzący na `/rezerwacje/seans/<id>/`. Gość jest kierowany do logowania i po zalogowaniu wraca do tego formularza. Po wysłaniu poprawnej liczby miejsc potwierdzenie jest pod `/rezerwacje/<pk>/potwierdzenie/` i pokazuje salę, godzinę w czasie warszawskim, liczbę miejsc i kwotę (`Free` przy cenie zero). Pełny seans nie ma odnośnika.

Zalogowany użytkownik otwiera „Moje rezerwacje” z nawigacji albo z potwierdzenia. Adres to `/konto/rezerwacje/`. Gość trafia na logowanie i po zalogowaniu wraca na tę listę. Widać tylko własne rezerwacje, także filmu zarchiwizowanego później. Strona nie anuluje rezerwacji.

Otwórz [panel administracyjny Django](http://127.0.0.1:8000/admin/) i zaloguj się utworzonym kontem. Strony konta: [rejestracja](http://127.0.0.1:8000/konto/rejestracja/), [logowanie](http://127.0.0.1:8000/konto/logowanie/) i wylogowanie formularzem POST pod adresem `http://127.0.0.1:8000/konto/wylogowanie/`. Administrator z uprawnieniami katalogu oraz superuser dodają i zmieniają filmy, aktorów, reżyserów, plakaty filmowe i zdjęcia. Gatunki pochodzą ze stałego słownika i są tylko przypisywane filmowi; panel nie dodaje, nie edytuje ani nie usuwa pozycji słownika. Administrator z uprawnieniami seansu dodaje i zmienia seanse. Rezerwację można przeglądać i anulować; anulowany rekord zostaje w bazie. Przy kolejnych uruchomieniach aktywuj środowisko `.venv`, upewnij się, że PostgreSQL działa, i wykonaj `python manage.py runserver`.

### API seansów

Publiczny odczyt nie wymaga logowania i przyjmuje tylko GET. Lista jest pod `GET /api/v1/screenings/`. Parametry: `date` (dzień `YYYY-MM-DD` w czasie warszawskim, lata 1900–2999), `search` (fragment tytułu), `genre` (jedno ID gatunku), `available_only` (`true` albo `false`), `min_duration_minutes`, `max_duration_minutes` i `page`. Nieznane parametry są ignorowane. Powtórzony znany parametr, zła wartość, znak NUL w `search` i więcej niż 1000 parametrów dają `400` w JSON z kodem `invalid_query`. Szczegóły jednego seansu są pod `GET /api/v1/screenings/{id}/`. Identyfikator to dodatnia liczba bez zer wiodących. Inna postać, brak seansu i film archiwalny dają `404` w JSON. Parametry zapytania w szczegółach są ignorowane. Na liście i w szczegółach nagłówek `Accept` jest ignorowany, a odpowiedź zostaje JSON. Metoda inna niż GET daje `405`.

Pole `details` występuje wyłącznie w błędzie `invalid_query`, zawsze jako słownik. W `404`, `405` i `500` tego pola nie ma.

Schemat OpenAPI jest pod `/api/schema/` (domyślnie YAML; JSON przy `Accept: application/vnd.oai.openapi+json`). Swagger UI jest pod `/api/docs/` i ładuje CSS oraz JS z CDN, więc przeglądarka potrzebuje internetu.

## Testy

Testy uruchamiaj w aktywnym środowisku, w katalogu z `manage.py`, przy działającym PostgreSQL i uzupełnionym pliku `.env`. Rola z `DB_USER` potrzebuje uprawnienia do tworzenia bazy. Django tworzy bazę o nazwie `test_` z dopisaną wartością `DB_NAME` — przy `kinomania` jest to `test_kinomania` — i usuwa ją po zakończeniu.

~~~bash
python manage.py test
~~~

Testy generatora danych w `catalog/test_seed.py` sprawdzają m.in. idempotencję, progi paginacji, sale, archiwum, plakaty i tryb resetu `--reset --yes`. Testy stron katalogu w `catalog/test_views.py` sprawdzają m.in. media, archiwum, przyszłe seanse i liczbę zapytań ORM. Testy widoków rezerwacji są w `reservations/test_views.py`. Lista własnych rezerwacji jest w `accounts/test_rezerwacje.py`. Lista API jest w `repertoire/test_api.py`, szczegóły seansu w `repertoire/test_api_szczegoly.py`, a schemat i Swagger w `repertoire/test_openapi.py`. Pozostałe testy obejmują m.in. modele katalogu, seansu i rezerwacji, walidację obrazów oraz panele katalogu, seansów i rezerwacji w Django Admin.

## Pliki multimedialne

`MEDIA_ROOT` wskazuje katalog `media/` w głównym katalogu projektu. Przy `DEBUG=True` serwer deweloperski Django udostępnia jego zawartość pod adresem `/media/`. Przykładowo plik `media/posters/film.jpg` będzie dostępny pod `/media/posters/film.jpg`.

Git ignoruje zawartość katalogu `media/`.