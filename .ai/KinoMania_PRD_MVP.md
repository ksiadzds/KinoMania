# KinoMania — PRD MVP

**Wersja:** 1.0  
**Data:** 15 listopada 2026  
**Status:** zakres i główne decyzje zatwierdzone; kontrakt API dla listy, szczegółów i błędów opisano w sekcji 9. Dokładny układ wizualny szablonów zostanie ustalony podczas implementacji.

## 1. Cel produktu

KinoMania to serwis internetowy kina. Użytkownik może przeglądać filmy i repertuar, sprawdzać dostępność seansów, a po zalogowaniu rezerwować określoną liczbę miejsc. Serwis udostępnia też publiczne, tylko do odczytu API repertuaru.

## 2. Źródło wymagań i decyzje projektowe

PDF lekcji 28 jest źródłem wymagań funkcjonalnych i wspólnych wymagań projektu. Użytkownik wskazał, że tekstowe i graficzne przedstawienie bazy w PDF jest niespójne. Dlatego pola i kardynalności poniżej są oparte na wspólnie potwierdzonych ustaleniach.

Wymagania wskazane w PDF obejmują katalog filmów, strony szczegółów, harmonogram seansów, rezerwacje dla zalogowanych użytkowników, panel własnych rezerwacji, pracę z datą i czasem, logikę dostępności miejsc oraz filtrowanie repertuaru. Wymagania wspólne obejmują Django Auth, rozbudowany Admin, Faker/Seeder i własną komendę, testy, obsługę mediów oraz przyjazny interfejs.

## 3. Zakres MVP

### W zakresie

- Katalog filmów i strona szczegółów filmu.
- Repertuar z wyszukiwaniem, filtrami i paginacją.
- Seanse z ceną w groszach, pojemnością i wyliczaną godziną zakończenia.
- Rezerwowanie wielu miejsc na seans przez zalogowanego użytkownika.
- Konto użytkownika oraz lista jego rezerwacji.
- Django Admin do ręcznego dodawania i zarządzania danymi.
- Faker w autorskiej komendzie `python manage.py seed_db` do tworzenia danych testowych.
- Publiczne, tylko do odczytu API repertuaru z dokumentacją OpenAPI i Swagger UI.

### Poza MVP

- Import danych i obrazów z TMDB — do ponownego rozważenia po ukończeniu MVP.
- Modelowanie sal, foteli i rezerwowanie konkretnych foteli.
- Endpointy API do logowania, rejestracji lub tworzenia rezerwacji.
- Udostępnianie Django Admin zwykłym klientom. Rejestracja, logowanie, rezerwacje i „Moje rezerwacje” są dostępne na dedykowanych stronach serwisu KinoMania i należą do MVP.

## 4. Użytkownicy i uprawnienia

### Gość

- Może przeglądać katalog, szczegóły filmów i repertuar.
- Nie może składać rezerwacji.

### Zalogowany użytkownik

- Może zarezerwować miejsca na przyszły seans, jeśli jest wystarczająca dostępność.
- Może przeglądać wyłącznie własne rezerwacje.
- Nie może anulować rezerwacji.

### Administrator

- Zarządza katalogiem, seansami, obrazami i rezerwacjami przez Django Admin.
- Może anulować rezerwację.
- Nie może zmniejszyć pojemności seansu poniżej liczby miejsc zajętych przez potwierdzone rezerwacje.

Uwierzytelnianie korzysta z domyślnego modelu użytkownika Django Auth; nie powstaje osobny model `Uzytkownik`. Zwykli użytkownicy korzystają ze stron serwisu, a Django Admin pozostaje panelem administracyjnym dla uprawnionego personelu.

## 5. Model danych

```mermaid
erDiagram
    AKTOR {
        int id PK
        string imie_nazwisko
        ImageField zdjecie
    }

    REZYSER {
        int id PK
        string imie_nazwisko
        ImageField zdjecie
    }

    GATUNEK {
        int id PK
        string nazwa
    }

    FILM {
        int id PK
        string tytul
        text opis
        date data_premiery
        int czas_trwania_minut
        ImageField plakat
        URLField zwiastun_url
    }

    FILM_AKTOR {
        int id PK
        int film_id FK
        int aktor_id FK
    }

    FILM_REZYSER {
        int id PK
        int film_id FK
        int rezyser_id FK
    }

    FILM_GATUNEK {
        int id PK
        int film_id FK
        int gatunek_id FK
    }

    AUTH_USER {
        int id PK
        string username
        string email
    }

    SEANS {
        int id PK
        int film_id FK
        datetime czas_rozpoczecia
        int cena_grosze
        int ilosc_miejsc
    }

    REZERWACJA {
        int id PK
        int seans_id FK
        int uzytkownik_id FK
        int ilosc_miejsc
        string status
    }

    FILM ||--o{ FILM_AKTOR : obsada
    AKTOR ||--o{ FILM_AKTOR : gra_w
    FILM ||--o{ FILM_REZYSER : ma_rezyserow
    REZYSER ||--o{ FILM_REZYSER : rezyseruje
    FILM ||--o{ FILM_GATUNEK : ma_gatunki
    GATUNEK ||--o{ FILM_GATUNEK : opisuje
    FILM ||--o{ SEANS : ma_seanse
    SEANS ||--o{ REZERWACJA : ma_rezerwacje
    AUTH_USER ||--o{ REZERWACJA : tworzy
```

### Uwagi do modelu

- `Film–Aktor` i `Film–Gatunek` są ManyToMany zgodnie z sekcją „Co przećwiczysz” PDF-u.
- `Film–Rezyser` jest ManyToMany jako zatwierdzona decyzja projektowa.
- Tabele łącznikowe ManyToMany są tworzone przez Django.
- `czas_trwania_minut` jest dodatnią liczbą całkowitą.
- `zwiastun_url` jest opcjonalny.
- `Film.plakat` jest wymagany. `Aktor.zdjecie` i `Rezyser.zdjecie` są opcjonalne.
- Obrazy są przechowywane lokalnie w MVP i dodawane przez Admina. Dozwolone formaty to JPEG i PNG, a maksymalny rozmiar jednego pliku wynosi 5 MB.
- `cena_grosze` jest liczbą całkowitą, np. `2499` oznacza `24,99 zł`.
- W diagramie `AUTH_USER` pokazuje pola istotne dla projektu. Django Auth zarządza też własnymi polami i tabelami.
- Godzina zakończenia seansu jest wyliczana jako `czas_rozpoczecia + czas_trwania_minut`; nie jest osobnym polem bazy.

## 6. Reguły biznesowe rezerwacji

1. Rezerwację może utworzyć tylko zalogowany użytkownik.
2. Rezerwacja dotyczy jednego seansu i zawiera dodatnią liczbę miejsc.
3. Rezerwacja jest dozwolona wyłącznie przed rozpoczęciem seansu.
4. Rezerwację można zapisać tylko wtedy, gdy liczba żądanych miejsc nie przekracza dostępności.
5. Nowa rezerwacja otrzymuje status `potwierdzona`.
6. Statusy MVP: `potwierdzona`, `anulowana`. Użytkownik nie anuluje rezerwacji; może to zrobić administrator.
7. Do zajętości seansu wliczają się wyłącznie rezerwacje `potwierdzona`. Anulowanie zwalnia miejsca.
8. Dostępność jest sprawdzana i zapisywana w transakcji. Proces blokuje rekord seansu przez `select_for_update()` w PostgreSQL, aby równoczesne żądania nie spowodowały nadrezerwacji.
9. Administrator nie może zmniejszyć pojemności seansu poniżej sumy miejsc z potwierdzonych rezerwacji.
10. Kwota rezerwacji jest obliczana z aktualnej ceny seansu: `ilosc_miejsc × cena_grosze`. Rezerwacja nie przechowuje historycznej kopii ceny; zmiana ceny seansu wpływa na kwotę wyświetlaną przy istniejących rezerwacjach.

## 7. Repertuar, filtry i paginacja

### Filtry

- Data seansu.
- Wyszukiwanie po tytule filmu.
- Gatunek.
- Tylko seanse z dostępnością.
- Zakres czasu trwania filmu: minimum i maksimum minut.

Filtr gatunku na stronie repertuaru jest listą rozwijaną z gatunkami pobranymi z bazy. Użytkownik widzi nazwę gatunku, a formularz przesyła jego ID (np. `genre=4`). Brak wybranego gatunku oznacza brak filtrowania po gatunku. Wybór obejmuje jeden gatunek naraz.

Wyniki są domyślnie sortowane od najwcześniejszego seansu. Jeśli data nie jest podana, API zwraca przyszłe seanse. Po wybraniu konkretnej daty może zwrócić również seanse, które już się rozpoczęły; będą oznaczone jako niedostępne do rezerwacji.

### Paginacja

- Strona repertuaru: 12 kart filmów na stronę.
- API: 20 seansów na stronę.
- Przejście na kolejną stronę zachowuje wybrane filtry.

## 8. Strony i przepływ użytkownika

- Strona główna: prezentacja kina i odnośnik do repertuaru.
- Repertuar: wybór daty, filtry, karty filmów/seansów oraz paginacja.
- Szczegóły filmu: plakat, tytuł, opis, data premiery, czas trwania, gatunki, obsada, reżyserzy, opcjonalny zwiastun oraz seanse.
- Rezerwacja: wybór liczby miejsc. Gość jest przekierowywany do logowania i po nim wraca do wybranego seansu.
- Potwierdzenie rezerwacji.
- „Moje rezerwacje”: lista własnych rezerwacji bez możliwości ich anulowania.
- Rejestracja, logowanie i wylogowanie przez własne strony serwisu oparte na Django Auth.

Seans rozpoczęty lub pełny może być widoczny, ale bez aktywnej możliwości rezerwacji.

## 9. REST API i dokumentacja

API jest publiczne, tylko do odczytu i nie obsługuje rezerwacji. Rezerwacje są obsługiwane przez strony Django.

| Metoda i endpoint | Funkcja |
|---|---|
| `GET /api/v1/screenings/` | Lista repertuaru z filtrami i paginacją |
| `GET /api/v1/screenings/{id}/` | Szczegóły seansu |

Parametry listy: `date`, `search`, `genre`, `available_only`, `min_duration_minutes`, `max_duration_minutes`, `page`. Nazwy parametrów i pól JSON są angielskie, zapisane w `snake_case`.

Parametr `genre` jest opcjonalny i przyjmuje jedno dodatnie ID gatunku (`Gatunek.id`), np. `?genre=4`. Pominięcie parametru nie ogranicza wyników po gatunku. Wartość niebędąca dodatnią liczbą całkowitą (w tym pusty tekst, tekst nienumeryczny, `0` lub liczba ujemna) oraz wielokrotne podanie `genre` zwracają `400` w standardowym formacie błędu API. Jeśli wartość jest poprawnym dodatnim ID, ale taki gatunek nie istnieje, API zwraca `200` ze standardową pustą odpowiedzią paginowaną (`count: 0`, `results: []`), a nie `404`. Dla istniejącego gatunku API zwraca seanse, których film jest z nim powiązany. Parametr gatunku łączy się z pozostałymi filtrami przez AND, np. `?genre=4&date=2026-11-20`.

Odpowiedź listy używa paginacji DRF: `count`, `next`, `previous`, `results`. Każdy element `results` zawiera `movie.genres` jako listę obiektów `{id, name}`. Gatunki są dołączone do obiektu filmu także na liście, dzięki czemu klient API może odczytać ich ID i nazwy bez dodatkowego endpointu:

```json
{
  "id": 13,
  "movie": {
    "id": 7,
    "title": "Przykładowy film",
    "poster_url": "https://example.com/media/posters/film.jpg",
    "genres": [
      { "id": 4, "name": "Komedia" },
      { "id": 6, "name": "Romans" }
    ]
  },
  "starts_at": "2026-11-16T18:30:00+01:00",
  "ends_at": "2026-11-16T20:35:00+01:00",
  "duration_minutes": 125,
  "price_in_grosze": 3200,
  "currency": "PLN",
  "capacity": 120,
  "available_seats": 34,
  "bookable": true
}
```

`ends_at` jest wyliczane z początku seansu i czasu trwania filmu. `bookable` jest prawdziwe wyłącznie dla seansu, który jeszcze się nie rozpoczął i ma wolne miejsca. `GET /api/v1/screenings/{id}/` zwraca te same pola seansu co element listy, a obiekt `movie` rozszerza o `description`, `release_date`, `genres`, `actors`, `directors` i `trailer_url`. `genres`, `actors` i `directors` są listami obiektów `{id, name}`. Gdy zwiastun nie jest ustawiony, `trailer_url` ma wartość `null`.

Błędy API mają jednolity format:

```json
{
  "error": {
    "code": "invalid_query",
    "message": "Parametry zapytania są nieprawidłowe.",
    "details": {
      "min_duration_minutes": ["Wartość musi być liczbą całkowitą."]
    }
  }
}
```

Format obowiązuje dla błędnych parametrów (`400`), nieistniejącego seansu (`404`) i niedozwolonej metody (`405`). Błędy serwera (`500`) nie ujawniają szczegółów technicznych.

- Schemat OpenAPI: `/api/schema/`.
- Swagger UI: `/api/docs/`.
- Swagger opisuje parametry, odpowiedzi i błędy każdego endpointu.

## 10. Architektura techniczna

Monolit Django z PostgreSQL, serwerowymi szablonami HTML i DRF:

- `catalog`: `Film`, `Aktor`, `Rezyser`, `Gatunek`.
- `repertoire`: `Seans`, widoki repertuaru, filtry i endpointy API.
- `reservations`: `Rezerwacja`, formularze i wspólna transakcyjna logika rezerwacji.
- `accounts`: strony konta, rejestracji, logowania i własnych rezerwacji; bez własnego modelu użytkownika.

Django Admin zarządza katalogiem, seansami, obrazami i rezerwacjami. `drf-spectacular` generuje OpenAPI i Swagger UI. Faker działa we własnej komendzie Django `python manage.py seed_db`; nie modyfikujemy ręcznie pliku `manage.py`.

### Strony użytkownika i uwierzytelnianie

Strony dla zwykłych użytkowników realizują wzorzec z Lekcji 24: Django Auth obsługuje konta i sesje, a użytkownik korzysta z serwerowych widoków i własnych szablonów HTML, nie z Django Admin ani osobnego frontendowego SPA.

- Rejestracja korzysta z `UserCreationForm` (z rozszerzeniem formularza, jeśli jest potrzebne do zebrania adresu e-mail) i własnego widoku oraz szablonu.
- Logowanie i wylogowanie korzystają z wbudowanych widoków Django `LoginView` i `LogoutView`, skonfigurowanych z szablonami KinoManii.
- Szablony dziedziczą po wspólnym `base.html`; nawigacja zależy od `user.is_authenticated`, a komunikaty Django Messages są wyświetlane w interfejsie.
- `LOGIN_URL` i `LOGIN_REDIRECT_URL` kierują użytkownika do logowania i po nim; parametr `next` pozwala wrócić do seansu, którego rezerwację rozpoczął.
- Tworzenie rezerwacji i strona „Moje rezerwacje” wymagają zalogowania (`login_required` lub odpowiednika klasowego). Lista zawsze jest ograniczona do rezerwacji bieżącego użytkownika.
- Formularze POST zawierają `{% csrf_token %}`; hasła są obsługiwane i haszowane przez Django Auth.

Zmiana hasła może korzystać z wbudowanych widoków Django, ale nie jest wymagana w zakresie MVP.

## 11. Django Admin i dane testowe

Admin spełnia wymagania projektu:

- `search_fields` i `list_filter` oraz czytelne `list_display` zawierające własne metody wyświetlające dane (zdefiniowane w `ModelAdmin` lub modelu);
- inline’y do edycji powiązanych rekordów;
- ręczne dodawanie i zarządzanie całym katalogiem oraz obrazami;
- anulowanie rezerwacji przez administratora;
- walidacja pojemności, która blokuje zmniejszenie jej poniżej liczby już zarezerwowanych miejsc.

`seed_db` korzysta z Faker i tworzy spójne rekordy obejmujące wszystkie istotne relacje. Zbiór testowy ma być wystarczający do sprawdzenia drugiej strony repertuaru w interfejsie i API, filtrowania, pełnych seansów oraz dostępności. TMDB nie jest używane.

- `python manage.py seed_db` tworzy lub aktualizuje stały zestaw danych testowych; ponowne uruchomienie nie tworzy duplikatów.
- `python manage.py seed_db --reset --yes` usuwa dane domenowe KinoManii (w tym rekordy dodane ręcznie przez Admina) i tworzy zestaw od nowa. Zachowuje konta Django, w tym konto administratora. Ten tryb jest przeznaczony wyłącznie do lokalnego środowiska developerskiego.
- Seeder korzysta z lokalnych plików JPEG/PNG dla wymaganych plakatów.

## 12. Wymagania niefunkcjonalne i bezpieczeństwo

- Interfejs po polsku, responsywny na telefonie i komputerze.
- Godziny wyświetlane w strefie `Europe/Warsaw`; ceny w złotych i groszach.
- Czytelne błędy formularzy, etykiety pól i tekst alternatywny obrazów; podstawowa dostępność bez deklarowania pełnej zgodności WCAG.
- Walidacja danych po stronie serwera.
- Rezerwacja i jej kontrola pojemności są atomowe.
- Własne rezerwacje widzi tylko ich właściciel; Admin jest dostępny wyłącznie dla uprawnionych osób.
- Formularze HTML korzystają z ochrony CSRF.
- Publiczne API nie udostępnia operacji zapisu.
- Zapytania repertuaru unikają problemu N+1; listy są stronicowane.

## 13. Testy i kryteria akceptacji

### Automatyczne testy

- Rezerwacja poprawnej liczby miejsc na przyszły seans.
- Odrzucenie rezerwacji na seans rozpoczęty, z liczbą miejsc równą zero lub większą od dostępności.
- Zmiana dostępności po potwierdzeniu i anulowaniu rezerwacji.
- Odrzucenie przez Admina zmniejszenia pojemności poniżej aktualnie zajętych miejsc.
- Test współbieżności na PostgreSQL potwierdzający brak nadrezerwacji.
- Ochrona logowania i widoczność wyłącznie własnych rezerwacji.
- Filtry, sortowanie i paginacja na stronach i w API.
- Filtr gatunku na stronie repertuaru pokazuje nazwy, przesyła ID i pozwala wybrać jeden gatunek.
- API filtruje po jednym dodatnim ID gatunku, łączy filtry przez AND, zwraca `400` dla błędnej lub wielokrotnej wartości `genre` oraz `200` z pustą listą dla poprawnego, nieistniejącego ID.
- Odczyt szczegółów seansu oraz odpowiedzi dla nieprawidłowych parametrów i nieistniejącego ID.
- Działanie komendy `seed_db` na czystej bazie.
- Dostępność schematu OpenAPI i Swagger UI.

Większość testów bazodanowych korzysta z `TestCase`; przypadek transakcyjny używa `TransactionTestCase` na PostgreSQL. Testy API korzystają z `APIClient` DRF.

### Kryteria akceptacji MVP

- Gość może znaleźć seans przez filtry i paginację, ale nie może go zarezerwować.
- Zalogowany użytkownik może zarezerwować wolne miejsca przed rozpoczęciem seansu.
- System odrzuca rezerwację przeszłego seansu i każdą próbę przekroczenia dostępności.
- Równoczesne żądania nie przekraczają pojemności seansu.
- Administrator może anulować rezerwację i nie może obniżyć pojemności poniżej zajętości.
- Użytkownik widzi wyłącznie własne rezerwacje.
- API repertuaru zwraca filtrowane, stronicowane wyniki, a Swagger dokumentuje aktualny kontrakt.
- Admin pozwala zarządzać danymi i wyświetla własne metody jako kolumny `list_display`; Faker/Seeder tworzy dane testowe spełniające wymagania paginacji i relacji.

## 14. Pozostałe szczegóły do ustalenia podczas implementacji

- Dokładny układ wizualny szablonów HTML.
