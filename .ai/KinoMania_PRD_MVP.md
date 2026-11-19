# KinoMania — PRD MVP

**Wersja:** 1.1  
**Data:** 17 listopada 2026  
**Status:** zakres i główne decyzje zatwierdzone; kontrakt API dla listy, szczegółów i błędów opisano w sekcji 9. Dokładny układ wizualny szablonów zostanie ustalony podczas implementacji. Uzupełnienia z 17 listopada 2026: domyślna data i karty repertuaru HTML (sekcja 7), walidacja parametrów API (sekcja 9) i liczności zestawu testowego (sekcja 11).

## 1. Cel produktu

KinoMania to serwis internetowy kina. Użytkownik może przeglądać filmy i repertuar, sprawdzać dostępność seansów, a po zalogowaniu rezerwować określoną liczbę miejsc. Serwis udostępnia też publiczne, tylko do odczytu API repertuaru.

## 2. Źródło wymagań i decyzje projektowe

PDF lekcji 28 jest źródłem wymagań funkcjonalnych i wspólnych wymagań projektu. Użytkownik wskazał, że tekstowe i graficzne przedstawienie bazy w PDF jest niespójne. Dlatego pola i kardynalności poniżej są oparte na wspólnie potwierdzonych ustaleniach.

Wymagania wskazane w PDF obejmują katalog filmów, strony szczegółów, harmonogram seansów, rezerwacje dla zalogowanych użytkowników, panel własnych rezerwacji, pracę z datą i czasem, logikę dostępności miejsc oraz filtrowanie repertuaru. Wymagania wspólne obejmują Django Auth, rozbudowany Admin, Faker/Seeder i własną komendę, testy, obsługę mediów oraz przyjazny interfejs.

## 3. Zakres MVP

### W zakresie

- Katalog filmów i strona szczegółów filmu.
- Repertuar z wyszukiwaniem, filtrami i paginacją.
- Seanse w salach 1, 2 i 3, z ceną w groszach, pojemnością, wyliczaną godziną zakończenia i kontrolą kolizji czasowych.
- Archiwizacja filmów przez administratora z zachowaniem historii seansów i rezerwacji.
- Rezerwowanie wielu miejsc na seans przez zalogowanego użytkownika.
- Konto użytkownika oraz lista jego rezerwacji.
- Django Admin do zarządzania katalogiem i seansami oraz przeglądania i anulowania całych rezerwacji, zgodnie z uprawnieniami z sekcji 4.
- Faker w autorskiej komendzie `python manage.py seed_db` do tworzenia danych testowych.
- Publiczne, tylko do odczytu API repertuaru z dokumentacją OpenAPI i Swagger UI.

### Poza MVP

- Import danych i plików graficznych z TMDB — do ponownego rozważenia po ukończeniu MVP.
- Osobny model i panel zarządzania salami, modelowanie foteli i rezerwowanie konkretnych foteli. Numer sali jest polem seansu ze stałą listą wartości 1, 2 i 3.
- Zapisywanie niekompletnych rekordów jako szkiców (`draft`) oraz dodawanie slugów do modeli.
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

- Ma wszystkie uprawnienia zalogowanego użytkownika. To samo konto służy do korzystania ze stron KinoManii oraz Django Admin.
- Na stronach serwisu może rezerwować miejsca dla siebie. W „Moich rezerwacjach” widzi wyłącznie własne rezerwacje i nie może ich tam anulować.
- Zarządza filmami, aktorami, reżyserami, plakatami filmowymi, zdjęciami i seansami przez Django Admin. Gatunki filmu wybiera ze stałego słownika.
- Może przeglądać i anulować całe rezerwacje wszystkich użytkowników, również własne, w Django Admin.
- Nie może tworzyć rezerwacji w imieniu innego użytkownika. Panel nie udostępnia ręcznego tworzenia rezerwacji, edycji ich danych, przywracania potwierdzenia ani bezpośredniego usuwania.
- Nie może zmniejszyć pojemności seansu poniżej liczby miejsc zajętych przez potwierdzone rezerwacje.

Uwierzytelnianie korzysta z domyślnego modelu użytkownika Django Auth. Zwykli użytkownicy korzystają ze stron serwisu, a Django Admin jest dostępny dla administratora.

Do lokalnych testów można używać technicznego konta superusera Django. Przy zarządzaniu danymi KinoManii obowiązują je te same reguły co administratora.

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
        bool czy_archiwum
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
        int numer_sali
        int cena_grosze
        int ilosc_miejsc
    }

    REZERWACJA {
        int id PK
        int seans_id FK
        int uzytkownik_id FK
        int ilosc_miejsc
        string status
        datetime czas_utworzenia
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
- `Film.opis` jest wymagany.
- `czas_trwania_minut` jest dodatnią liczbą całkowitą.
- `zwiastun_url` jest opcjonalny.
- `Film.plakat`, `Aktor.zdjecie` i `Rezyser.zdjecie` są opcjonalne. Gdy pliku nie dodano, w miejscu plakatu lub zdjęcia wyświetla się jedna wspólna domyślna grafika zastępcza dołączona do aplikacji.
- Plakaty filmowe i zdjęcia są przechowywane lokalnie i dodawane przez Django Admin. Każdy przesłany plik musi być poprawnym plikiem JPEG lub PNG o rozmiarze do 5 000 000 bajtów włącznie. Niepoprawny plik jest odrzucany z błędem przy polu formularza.
- Zamknięty słownik gatunków MVP obejmuje: Akcja, Animacja, Dokumentalny, Dramat, Familijny, Fantasy, Horror, Komedia, Kryminał, Przygodowy, Romans, Science fiction i Thriller. Nazwy mają dokładnie tę pisownię i są unikalne. Administrator może przypisać filmowi wiele gatunków z listy. Skład słownika jest stały i nie podlega dodawaniu, edycji ani usuwaniu przez Django Admin, również przez superusera. Słownik jest dostępny po migracjach także na pustej bazie, przed uruchomieniem generatora danych testowych.
- `Seans.numer_sali` przyjmuje jedną z wartości 1, 2 lub 3. Pojemność jest ustalana osobno dla każdego seansu i wynosi co najmniej 1 miejsce.
- `Film.czy_archiwum` ma domyślnie wartość `False`. Administrator może ręcznie zarchiwizować film, gdy film nie ma trwających ani przyszłych seansów, a następnie przywrócić go z archiwum. Archiwizacja zachowuje film, seanse i rezerwacje. Zaplanowanie kolejnego seansu wymaga wcześniejszego przywrócenia filmu.
- Film można usunąć tylko wtedy, gdy nie ma przypisanych seansów. Ochrona obejmuje również seanse zakończone.
- Usunięcie seansu usuwa wszystkie przypisane do niego rezerwacje. Usunięcie konta usuwa wszystkie rezerwacje tej osoby. Obie reguły obejmują rezerwacje potwierdzone i anulowane, również na przyszłe seanse.
- `cena_grosze` jest nieujemną liczbą całkowitą, np. `2499` oznacza `24,99 zł`. Wartość `0` oznacza pokaz bezpłatny.
- W diagramie `AUTH_USER` pokazuje pola istotne dla projektu. Django Auth zarządza też własnymi polami i tabelami.
- Godzina zakończenia seansu jest wyliczana z początku i rzeczywistego czasu trwania filmu, również przy przejściu przez północ lub zmianie czasu. Nie jest osobnym polem bazy.
- `Rezerwacja.czas_utworzenia` jest czasem utworzenia rezerwacji i jest ustawiane automatycznie przy pierwszym zapisie (decyzja z 19 listopada 2026). Starsze rekordy mają datę z migracji `reservations.0003`, więc jest ona przybliżona.
- Seanse w różnych salach mogą odbywać się równocześnie. W tej samej sali kolejny pokaz może rozpocząć się dokładnie w chwili zakończenia poprzedniego. Kontrola kolizji obejmuje dodanie seansu, zmianę jego filmu, godziny lub sali oraz zmianę czasu trwania filmu, z uwzględnieniem wszystkich jego seansów. System odrzuca zapis powodujący kolizję i wskazuje kolidujące pokazy. Reguła obowiązuje także przy równoczesnych zapisach.
## 6. Reguły biznesowe rezerwacji

1. Rezerwację może utworzyć tylko zalogowany użytkownik.
2. Rezerwacja dotyczy jednego seansu i zawiera dodatnią liczbę miejsc. Ten sam użytkownik może mieć kilka odrębnych rezerwacji na ten sam seans, również gdy dobiera miejsca dla znajomych. Każda należy do konta składającego ją użytkownika i podlega tym samym regułom czasu i dostępności.
3. Rezerwacja jest dozwolona wyłącznie przed rozpoczęciem seansu.
4. Rezerwację można zapisać tylko wtedy, gdy liczba żądanych miejsc nie przekracza dostępności.
5. Nowa rezerwacja otrzymuje status `potwierdzona`.
6. Statusy MVP to `potwierdzona` i `anulowana`. Anulowanie jest dostępne administratorowi w Django Admin. Strony użytkownika nie umożliwiają anulowania.
7. Do zajętości seansu wliczają się wyłącznie rezerwacje `potwierdzona`. Administrator może anulować wyłącznie całą wybraną rezerwację, zachowując jej rekord i pierwotną liczbę miejsc. Nie może zmienić liczby miejsc ani anulować części rezerwacji. Wszystkie miejsca objęte rezerwacją zwalniają się jednocześnie i tylko raz. Powtórzenie anulowania nie zmienia zajętości ani pozostałych rezerwacji użytkownika.
8. Dostępność jest sprawdzana i zapisywana w transakcji. Proces blokuje rekord seansu przez `select_for_update()` w PostgreSQL, aby równoczesne żądania nie spowodowały nadrezerwacji.
9. Zmiana pojemności odbywa się w jednej transakcji PostgreSQL. System najpierw blokuje rekord seansu przez `SELECT FOR UPDATE`, a po uzyskaniu blokady liczy miejsca z potwierdzonych rezerwacji. Nowa pojemność musi wynosić co najmniej 1 i być co najmniej równa tej sumie. Blokada trwa do końca transakcji. Tworzenie rezerwacji blokuje ten sam rekord przed sprawdzeniem dostępności.
10. Kwota rezerwacji jest obliczana z aktualnej ceny seansu: `ilosc_miejsc × cena_grosze`. Rezerwacja nie przechowuje historycznej kopii ceny; zmiana ceny seansu wpływa na kwotę wyświetlaną przy istniejących rezerwacjach.

## 7. Repertuar, filtry i paginacja

Filmy z `czy_archiwum=True` oraz ich seanse są zawsze pomijane w publicznym wyszukiwaniu i repertuarze HTML oraz API. Użytkownik nie może włączyć archiwum filtrem. Reguła obejmuje także administratora korzystającego ze stron KinoManii.

### Filtry

- Data seansu.
- Wyszukiwanie po tytule filmu.
- Gatunek.
- Tylko seanse z dostępnością.
- Zakres czasu trwania filmu: minimum i maksimum minut.

Filtr gatunku na stronie repertuaru jest listą rozwijaną z gatunkami pobranymi z bazy. Użytkownik widzi nazwę gatunku, a formularz przesyła jego ID (np. `genre=4`). Brak wybranego gatunku oznacza brak filtrowania po gatunku. Wybór obejmuje jeden gatunek naraz.

Wyniki są domyślnie sortowane od najwcześniejszego seansu. Jeśli data nie jest podana, strona repertuaru i API zwracają przyszłe seanse (te same reguły dla HTML i API). Po wybraniu konkretnej daty mogą zwrócić również seanse, które już się rozpoczęły; będą oznaczone jako niedostępne do rezerwacji.

Na stronie repertuaru jeden film tworzy jedną kartę, niezależnie od liczby jego seansów. Karta pokazuje godziny i sale wyłącznie tych seansów, które spełniają aktywne filtry. Karty są sortowane według najwcześniejszego takiego seansu, a filmy bez pasującego seansu nie są wyświetlane.

### Paginacja

- Strona repertuaru: 12 kart filmów na stronę.
- API: 20 seansów na stronę.
- Przejście na kolejną stronę zachowuje wybrane filtry.

## 8. Strony i przepływ użytkownika

- Strona główna: prezentacja kina i odnośnik do repertuaru.
- Repertuar: wybór daty, filtry, karty filmów/seansów oraz paginacja.
- Szczegóły filmu: plakat, tytuł, opis, data premiery, czas trwania, gatunki, obsada, reżyserzy, opcjonalny zwiastun oraz seanse.
- Rezerwacja: wybór liczby miejsc. Gość jest przekierowywany do logowania i po nim wraca do wybranego seansu.
- Potwierdzenie rezerwacji z numerem sali.
- „Moje rezerwacje”: lista własnych rezerwacji bez możliwości ich anulowania.
- Rejestracja, logowanie i wylogowanie przez własne strony serwisu oparte na Django Auth.

Seans rozpoczęty lub pełny może być widoczny, ale bez aktywnej możliwości rezerwacji. Numer sali jest wyświetlany przy godzinie seansu, na potwierdzeniu rezerwacji i w „Moich rezerwacjach”.

Bezpośredni adres strony zarchiwizowanego filmu zwraca `404`. W „Moich rezerwacjach” właściciel nadal widzi wcześniejszą rezerwację z tytułem filmu i terminem pokazu, również po archiwizacji filmu.

## 9. REST API i dokumentacja

API jest publiczne, tylko do odczytu i nie obsługuje rezerwacji. Rezerwacje są obsługiwane przez strony Django. Lista pomija seanse zarchiwizowanych filmów. Szczegóły takiego seansu zwracają `404` w standardowym formacie błędu.

Gdy film nie ma plakatu, `movie.poster_url` wskazuje wspólną grafikę zastępczą. Pole `room_number` jest liczbą całkowitą 1, 2 lub 3, odwzorowaną z `Seans.numer_sali`, zarówno na liście, jak i w szczegółach. Pole `price_in_grosze` przekazuje całkowitą liczbę groszy, także dla bezpłatnego seansu (`0`).

| Metoda i endpoint | Funkcja |
|---|---|
| `GET /api/v1/screenings/` | Lista repertuaru z filtrami i paginacją |
| `GET /api/v1/screenings/{id}/` | Szczegóły seansu |

Parametry listy: `date`, `search`, `genre`, `available_only`, `min_duration_minutes`, `max_duration_minutes`, `page`. Nazwy parametrów i pól JSON są angielskie, zapisane w `snake_case`.

Parametr `genre` jest opcjonalny i przyjmuje jedno dodatnie ID gatunku (`Gatunek.id`), np. `?genre=4`. Pominięcie parametru nie ogranicza wyników po gatunku. Wartość niebędąca dodatnią liczbą całkowitą (w tym pusty tekst, tekst nienumeryczny, `0` lub liczba ujemna) oraz wielokrotne podanie `genre` zwracają `400` w standardowym formacie błędu API. Jeśli wartość jest poprawnym dodatnim ID, ale taki gatunek nie istnieje, API zwraca `200` ze standardową pustą odpowiedzią paginowaną (`count: 0`, `results: []`), a nie `404`. Dla istniejącego gatunku API zwraca seanse, których film jest z nim powiązany. Parametr gatunku łączy się z pozostałymi filtrami przez AND, np. `?genre=4&date=2026-11-20`.

Pozostałe parametry listy są walidowane według zatwierdzonego uzupełnienia kontraktu (szczegóły w `.ai/api-plan.md`): `date` w formacie `YYYY-MM-DD` oznacza dzień kalendarzowy w `Europe/Warsaw`; `available_only` przyjmuje wyłącznie `true` lub `false`; `min_duration_minutes` i `max_duration_minutes` są nieujemnymi liczbami całkowitymi, a minimum większe od maksimum daje `400`; `page` jest dodatnią liczbą całkowitą, a numer strony poza zakresem daje `400` (nie `404`). Błędne wartości zwracają `400` w standardowym formacie błędu.

Odpowiedź listy używa paginacji DRF: `count`, `next`, `previous`, `results`. Każdy element `results` zawiera `movie.genres` jako listę obiektów `{id, name}`. Gatunki są dołączone do obiektu filmu także na liście, dzięki czemu klient API może odczytać ich ID i nazwy bez dodatkowego endpointu:

```json
{
  "id": 13,
  "room_number": 2,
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

Django Admin umożliwia zarządzanie filmami, aktorami, reżyserami, plakatami filmowymi, zdjęciami i seansami, wybór gatunków ze stałego słownika oraz podgląd i anulowanie całych rezerwacji. `drf-spectacular` generuje OpenAPI i Swagger UI. Faker działa we własnej komendzie Django `python manage.py seed_db`; nie modyfikujemy ręcznie pliku `manage.py`.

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
- inline’y do edycji powiązań filmu z aktorami, reżyserami i gatunkami;
- ręczne dodawanie i zarządzanie filmami, aktorami, reżyserami, plakatami filmowymi i zdjęciami oraz przypisywanie gatunków ze stałego słownika;
- ręczna archiwizacja, przywracanie i przeglądanie zarchiwizowanych filmów;
- wybór sali 1, 2 lub 3 oraz odrzucanie kolizji zgodnie z sekcją 5;
- podgląd i anulowanie całych rezerwacji z ograniczeniami opisanymi w sekcjach 4 i 6;
- walidacja pojemności, która blokuje zmniejszenie jej poniżej liczby już zarezerwowanych miejsc.

`seed_db` korzysta z Faker i tworzy spójne rekordy obejmujące wszystkie istotne relacje. Zbiór testowy ma być wystarczający do sprawdzenia drugiej strony repertuaru w interfejsie i API, filtrowania, pełnych seansów oraz dostępności. Co najmniej jeden zestaw filtrów daje 13 widocznych filmów w HTML (12 kart na stronę plus druga strona) i 21 widocznych seansów w API (20 na stronę plus druga strona). TMDB nie jest używane.

- `python manage.py seed_db` tworzy lub aktualizuje stały zestaw danych testowych; ponowne uruchomienie nie tworzy duplikatów.
- `python manage.py seed_db --reset --yes` usuwa dane domenowe KinoManii (w tym rekordy dodane ręcznie przez Admina) i tworzy zestaw od nowa. Zachowuje konta Django, w tym konto administratora. Ten tryb jest przeznaczony wyłącznie do lokalnego środowiska developerskiego.
- Seeder korzysta z ustalonego słownika gatunków i sal 1, 2 i 3. Tworzy harmonogram bez kolizji, w tym pokazy równoległe w różnych salach, filmy z plakatem i bez niego oraz filmy archiwalne wyłącznie z zakończonymi seansami. Dodawane plakaty są lokalnymi plikami JPEG/PNG. Po resecie pełny słownik gatunków pozostaje dostępny.

## 12. Wymagania niefunkcjonalne i bezpieczeństwo

- Interfejs po polsku, responsywny na telefonie i komputerze.
- Godziny są wyświetlane w strefie `Europe/Warsaw`.
- We wszystkich widokach KinoManii i Django Admin dodatnie ceny oraz kwoty rezerwacji mają format `24,99 zł`, zawsze z dwiema cyframi po przecinku. Wartość zerowa jest prezentowana jako `Free`. W formularzu administrator wprowadza cenę liczbowo w złotych, również `0,00`. Aplikacja przelicza ją na całkowite grosze przy zapisie. Baza i API wyrażają ceny w groszach.
- Czytelne błędy formularzy, etykiety pól i tekst alternatywny plakatów filmowych i zdjęć; podstawowa dostępność bez deklarowania pełnej zgodności WCAG.
- Walidacja danych po stronie serwera.
- Rezerwacja i jej kontrola pojemności są atomowe.
- Na stronach serwisu własne rezerwacje widzi tylko ich właściciel, również gdy ma konto administratora. W Django Admin administrator może przeglądać rezerwacje wszystkich użytkowników.
- Formularze HTML korzystają z ochrony CSRF.
- Publiczne API nie udostępnia operacji zapisu.
- Zapytania repertuaru unikają problemu N+1; listy są stronicowane.

## 13. Testy i kryteria akceptacji

Scenariusze użytkownika i administratora sprawdza się na kontach odpowiadających tym rolom. Techniczne konto superusera podlega tym samym ograniczeniom operacji na danych KinoManii.

### Automatyczne testy

- Wymagany opis filmu i stały słownik 13 gatunków, dostępny po migracjach na pustej bazie. Administrator może zmieniać przypisania gatunków filmu, a skład słownika pozostaje stały także przy próbach zmian przez superusera.
- Opcjonalny plakat i zdjęcia, wspólna grafika zastępcza w widokach i `poster_url`, odrzucanie niepoprawnego pliku oraz granice 5 000 000 i 5 000 001 bajtów.
- Pojemność od 1, cena od 0 groszy oraz poprawny koniec seansu przy przejściu przez północ i obu zmianach czasu.
- Dozwolone sale 1, 2 i 3, kolizje w jednej sali, dozwolona wspólna granica końca i początku, równoległe pokazy w różnych salach oraz odrzucenie kolizji przy zmianie filmu, godziny, sali i czasu trwania filmu. Test na PostgreSQL sprawdza także równoczesne zapisy harmonogramu.
- Numer sali w widokach seansu, potwierdzeniu, „Moich rezerwacjach” oraz `room_number` na liście i w szczegółach API.
- Archiwizacja wyłącznie bez trwających i przyszłych seansów, przywracanie filmu, wykluczenie archiwum z publicznych list i wyszukiwania, `404` szczegółów oraz zachowanie dostępu właściciela do własnych rezerwacji.
- Ochrona filmu z dowolnym seansem przed usunięciem oraz kaskadowe usuwanie rezerwacji obu statusów po usunięciu seansu lub konta, także dla przyszłych seansów.
- Kilka rezerwacji jednej osoby na ten sam seans, anulowanie całej wybranej rezerwacji tylko raz i blokada częściowego anulowania oraz edycji liczby miejsc, również dla superusera.
- Konto administratora rezerwuje dla siebie na stronach serwisu i widzi tam wyłącznie własne rezerwacje. Admin blokuje ręczne tworzenie rezerwacji, ich edycję, przywracanie i bezpośrednie usuwanie.
- Format kwot dodatnich i `Free` w widokach, przeliczenie złotych z formularza na grosze oraz liczbowa cena `0` w API.

- Rezerwacja poprawnej liczby miejsc na przyszły seans.
- Odrzucenie rezerwacji na seans rozpoczęty, z liczbą miejsc równą zero lub większą od dostępności.
- Zmiana dostępności po potwierdzeniu i anulowaniu rezerwacji.
- Odrzucenie przez Admina zmniejszenia pojemności poniżej zajętości w chwili zapisu i dopuszczenie równości z zajętością przy minimum jednego miejsca. Zmiana pojemności i tworzenie rezerwacji blokują ten sam rekord seansu przed obliczeniem zajętości i zapisem.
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
- Na stronach KinoManii użytkownik, również administrator, widzi wyłącznie własne rezerwacje.
- Archiwum jest dostępne w Django Admin. Publiczne strony i API pomijają archiwalne filmy i ich seanse, a właściciel zachowuje dostęp do swoich rezerwacji.
- Seanse mają numery sal 1, 2 lub 3, harmonogram jest wolny od kolizji w każdej sali, a numer sali jest prezentowany zgodnie z sekcjami 8 i 9.
- Opcjonalne plakaty filmowe i zdjęcia mają wspólną grafikę zastępczą, a kwoty są prezentowane zgodnie z sekcją 12.
- API repertuaru zwraca filtrowane, stronicowane wyniki, a Swagger dokumentuje aktualny kontrakt.
- Admin pozwala zarządzać danymi i wyświetla własne metody jako kolumny `list_display`; Faker/Seeder tworzy dane testowe spełniające wymagania paginacji i relacji.

## 14. Pozostałe szczegóły do ustalenia podczas implementacji

- Dokładny układ wizualny szablonów HTML.
