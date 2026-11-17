# KinoMania — plan testów i bezpieczeństwa

## 1. Cel i źródła

Dokument mapuje wymagania finalnego PRD na testy do wykonania podczas implementacji oraz opisuje zabezpieczenia MVP. Testów ani zmian aplikacji nie tworzy się w etapie planowania.

Podstawowe źródła: PRD, `.ai/api-plan.md`, `.ai/db-plan.md`, `.ai/ui-plan.md`, `.ai/auth-spec.md` i `.ai/implementation-roadmap.md`.

## 2. Podejście do testów

- Większość testów bazodanowych: Django `TestCase`.
- Testy API: DRF `APIClient`.
- Współbieżność rezerwacji i zapisów harmonogramu: `TransactionTestCase` na PostgreSQL. SQLite nie zastępuje testu blokady wymaganego przez PRD.
- Testy tworzyć razem z przyrostem, którego dotyczą; nie odkładać całego testowania na koniec.
- Testować zachowanie i kontrakt, nie wiązać testów z nieistotnymi szczegółami implementacji.

### Mapa wymagań na testy

| Obszar | Zakres testów |
|---|---|
| Modele i relacje | Pola wymagane, dodatni czas trwania i liczba rezerwowanych miejsc, relacje FK/M2M, statusy oraz poprawne wyliczanie zakończenia seansu. |
| Plakaty i zdjęcia | Opcjonalne plakaty i zdjęcia, wspólna grafika zastępcza, JPEG/PNG, akceptacja 5 000 000 i odrzucenie 5 000 001 bajtów oraz błędnego formatu. |
| Django Admin | `search_fields`, `list_filter`, inline’y, własne metody `list_display`, zarządzanie katalogiem i seansami, podgląd i anulowanie całych rezerwacji przez administratora i blokada obniżenia pojemności poniżej zajętości. |
| Uwierzytelnianie | Rejestracja i walidacja formularza, login/logout, CSRF, `LOGIN_URL`, `LOGIN_REDIRECT_URL`, bezpieczne `next`, ochrona stron. |
| Własne rezerwacje | Zalogowany użytkownik widzi tylko swoje rekordy; gość nie ma dostępu; użytkownik nie może anulować rezerwacji. |
| Rezerwacja | Poprawna liczba miejsc, zero, wartość większa od dostępności, seans rozpoczęty, dostępność po potwierdzeniu/anulowaniu, aktualna cena. |
| Współbieżność | Równoległe próby rezerwacji nie przekraczają pojemności; test na PostgreSQL z `TransactionTestCase`. |
| HTML-owy repertuar | Filtry, sortowanie, 12 kart na stronę, utrzymanie filtrów przy paginacji, puste wyniki, widoczność rozpoczętych i pełnych seansów bez możliwości rezerwacji. |
| API | Lista i szczegóły, filtry, `AND`, paginacja po 20, pola i typy JSON, `movie.genres`, błędy, brak zapisu, data w `Europe/Warsaw`, `HEAD`/`OPTIONS` i inne metody jako 405. |
| Seeder | Pierwsze i powtórne uruchomienie bez duplikatów, relacje i pokrycie danych; `--reset --yes` usuwa domenowe dane KinoManii, zachowując użytkowników Django Auth. |
| OpenAPI i wydajność | Dostępność `/api/schema/` i `/api/docs/`, zgodność opisu z kontraktem oraz brak N+1 dla listy seansów i powiązanych danych. |

Dodatkowe scenariusze PRD 1.1 przypisać do przyrostów dostarczających funkcje.

| Obszar | Zakres testów |
|---|---|
| K06A — słownik | Dokładnie 13 gatunków po migracjach na pustej bazie przed seedem, brak operacji zmiany słownika także dla superusera, wiele przypisań przez inline, wymagany opis. |
| K06B — harmonogram | Sale 1/2/3, kolizja w tej samej sali, równoległość w innych, wspólna granica końca/początku, zmiana filmu/godziny/sali i czasu trwania filmu. PostgreSQL sprawdza równoczesne zapisy, także do początkowo pustej sali. Koniec poprawny przez północ i obie zmiany czasu. |
| Archiwum | Blokada archiwizacji przy trwającym/przyszłym pokazie, przywrócenie przed nowym pokazem, publiczne listy bez archiwum także dla daty przeszłej, szczegóły 404, własna historia z tytułem i terminem. |
| Usuwanie | PROTECT filmu z dowolnym seansem, CASCADE rezerwacji po usunięciu seansu/konta dla obu statusów i przyszłych pokazów. |
| Role i rezerwacje | Administrator rezerwuje dla siebie, na stronie widzi tylko własne rekordy. Superuser podlega regułom Admina. Dwie rezerwacje jednej osoby, anulowanie całej jednej tylko raz, zachowanie liczby miejsc i drugiej rezerwacji, blokada tworzenia, edycji, przywracania i bezpośredniego usuwania w Adminie. |
| Kwoty | Format 24,99 zł i Free w widokach i Adminie, wejście ceny w złotych i zapis groszy, liczbowy price_in_grosze równy 0 w API. |
| K12 — blokady | Dwie próby ostatniego miejsca oraz rezerwacja równoległa ze zmniejszeniem pojemności. Ten sam Seans blokowany przed odczytem zajętości do końca transakcji. |
| K11 — repertuar HTML | Brak daty daje przyszłe seanse jak API. Film z kilkoma seansami to jedna karta z godzinami i salami tylko pasujących seansów, sortowana według najwcześniejszego; film bez pasującego seansu nie pojawia się. |
| HTML i API | Sala przy godzinie, potwierdzeniu i własnej liście, room_number integer na liście i w szczegółach API, poster_url grafiki zastępczej, archiwum nie zwiększa count. Rozpoczęty pokaz spoza archiwum dostępny przez API ID z bookable=false. |
| Seeder i reset | Faker, 13 widocznych filmów i 21 seansów w jednym zestawie filtrów, poprawny harmonogram trzech sal, plakaty obecne i brakujące, archiwum tylko po zakończeniu. Reset usuwa ręczne dane, zachowuje konta i pełny słownik. |

### Podstawowe komendy kontrolne

Po skonfigurowaniu projektu:

- `python manage.py check` — kontrola konfiguracji Django;
- `python manage.py makemigrations --check --dry-run` — kontrola, czy modele nie wymagają niezapisanych migracji;
- `python manage.py test` — pełny zestaw testów.

W czasie pracy uruchamiać także testy odpowiednie dla konkretnego przyrostu. Dokładne etykiety selektywnych testów ustalić po przyjęciu struktury katalogów i modułów testowych.

## 3. Zabezpieczenia

### Uwierzytelnianie i autoryzacja

- Korzystać z Django Auth i jego obsługi haseł oraz sesji; nie implementować własnego haszowania ani tokenów.
- Chronić formularz rezerwacji i „Moje rezerwacje” przez uwierzytelnienie po stronie serwera.
- Przypisywać rezerwację do bieżącego `request.user`; nie przyjmować wiarygodności identyfikatora użytkownika z formularza lub URL.
- Filtrować „Moje rezerwacje” po bieżącym użytkowniku w zapytaniu do bazy, nie tylko w interfejsie.
- Bezpiecznie walidować `next`; nie przekierowywać użytkownika na niezaufane adresy zewnętrzne.
- Django Admin udostępniać tylko administratorowi. Nowe konta nie otrzymują automatycznie uprawnień administratora.

### Formularze, dane i transakcje

- Formularze zmieniające stan, w tym rezerwację i wylogowanie, wysyłają POST z `{% csrf_token %}`.
- Walidować dane po stronie serwera, również gdy są już sprawdzane przez formularz lub interfejs.
- Media przyjmować wyłącznie w zatwierdzonych formatach JPEG/PNG i do 5 000 000 bajtów włącznie; nie opierać walidacji wyłącznie na nazwie pliku.
- Sprawdzać dostępność i czas seansu ponownie w transakcji PostgreSQL; blokować rekord seansu przez `select_for_update()`.
- Zmiana pojemności blokuje ten sam rekord Seans przez SELECT FOR UPDATE przed policzeniem potwierdzonych miejsc, w jednej transakcji do końca zapisu. Minimum wynosi 1 i sumę zajętych miejsc.
- Administrator korzysta z tego samego konta na stronach kina i w Django Admin. Na stronie rezerwuje dla siebie i widzi tylko własne rezerwacje. W Adminie przegląda i anuluje całe rezerwacje wszystkich użytkowników, zachowując rekord i liczbę miejsc. Panel blokuje tworzenie rezerwacji, edycję danych i liczby miejsc, przywracanie potwierdzenia oraz bezpośrednie usuwanie. Techniczny superuser podlega tym samym ograniczeniom domenowym.
- Film.czy_archiwum ma domyślnie False. Archiwizacja jest możliwa tylko bez trwających i przyszłych seansów, zachowuje historię i może być cofnięta. Nowy pokaz wymaga przywrócenia filmu. Publiczne listy i wyszukiwanie HTML/API zawsze wykluczają archiwum, także dla administratora i daty przeszłej. Szczegóły filmu oraz API seansu archiwalnego filmu zwracają 404. Właściciel nadal widzi swoją rezerwację z tytułem i terminem.

### API i konfiguracja

- API repertuaru pozostaje publiczne, tylko do odczytu i ograniczone do dwóch endpointów określonych w `.ai/api-plan.md`.
- Walidować parametry zapytania według zatwierdzonego kontraktu; odpowiedzi błędów nie mogą ujawniać tracebacków ani szczegółów infrastruktury.
- Odpowiedzi błędów używają kodów `invalid_query`, `not_found`, `method_not_allowed` i `internal_error`.
- Sekretów, haseł do bazy i rzeczywistych wartości konfiguracyjnych nie umieszczać w repozytorium. Przykładowy plik środowiskowy może zawierać wyłącznie nazwy i fikcyjne wartości.
- Ustawienia debugowania i hostów dostosować do lokalnego środowiska; nie dodawać w tym planie konfiguracji wdrożenia online.

## 4. Kryteria akceptacji planu

- Każdy obszar wymagań PRD ma przypisany poziom lub kategorię testów.
- Test współbieżności używa PostgreSQL i `TransactionTestCase`.
- Testy obejmują granice dostępu, walidację po stronie serwera, błędy API, seedera oraz wymagania Django Admin.
- Wskazane zabezpieczenia są weryfikowane testami lub przeglądem implementacji.
- Pełny zestaw testów i kontrola konfiguracji przechodzą przed końcowym przeglądem MVP.
