# KinoMania — plan testów i bezpieczeństwa

## 1. Cel i źródła

Dokument mapuje wymagania finalnego PRD na testy do wykonania podczas implementacji oraz opisuje zabezpieczenia MVP. Testów ani zmian aplikacji nie tworzy się w etapie planowania.

Podstawowe źródła: PRD, `.ai/api-plan.md`, `.ai/db-plan.md`, `.ai/ui-plan.md`, `.ai/auth-spec.md` i `.ai/implementation-roadmap.md`.

## 2. Podejście do testów

- Większość testów bazodanowych: Django `TestCase`.
- Testy API: DRF `APIClient`.
- Współbieżność rezerwacji: `TransactionTestCase` na PostgreSQL. SQLite nie zastępuje testu blokady wymaganego przez PRD.
- Testy tworzyć razem z przyrostem, którego dotyczą; nie odkładać całego testowania na koniec.
- Testować zachowanie i kontrakt, nie wiązać testów z nieistotnymi szczegółami implementacji.

### Mapa wymagań na testy

| Obszar | Zakres testów |
|---|---|
| Modele i relacje | Pola wymagane, dodatni czas trwania i liczba rezerwowanych miejsc, relacje FK/M2M, statusy oraz poprawne wyliczanie zakończenia seansu. |
| Obrazy | Wymagany plakat; opcjonalne zdjęcia aktora/reżysera; JPEG/PNG do 5 MB; odrzucenie błędnego formatu i pliku ponad limit. |
| Django Admin | `search_fields`, `list_filter`, inline’y, własne metody `list_display`, ręczne zarządzanie katalogiem/obrazami/seansami/rezerwacjami, anulowanie przez personel i blokada obniżenia pojemności poniżej zajętości. |
| Uwierzytelnianie | Rejestracja i walidacja formularza, login/logout, CSRF, `LOGIN_URL`, `LOGIN_REDIRECT_URL`, bezpieczne `next`, ochrona stron. |
| Własne rezerwacje | Zalogowany użytkownik widzi tylko swoje rekordy; gość nie ma dostępu; użytkownik nie może anulować rezerwacji. |
| Rezerwacja | Poprawna liczba miejsc, zero, wartość większa od dostępności, seans rozpoczęty, dostępność po potwierdzeniu/anulowaniu, aktualna cena. |
| Współbieżność | Równoległe próby rezerwacji nie przekraczają pojemności; test na PostgreSQL z `TransactionTestCase`. |
| HTML-owy repertuar | Filtry, sortowanie, 12 kart na stronę, utrzymanie filtrów przy paginacji, puste wyniki, widoczność rozpoczętych i pełnych seansów bez możliwości rezerwacji. |
| API | Lista i szczegóły, filtry, `AND`, paginacja po 20, pola i typy JSON, `movie.genres`, błędy, brak zapisu, data w `Europe/Warsaw`, `HEAD`/`OPTIONS` i inne metody jako 405. |
| Seeder | Pierwsze i powtórne uruchomienie bez duplikatów, relacje i pokrycie danych; `--reset --yes` usuwa domenowe dane KinoManii, zachowując użytkowników Django Auth. |
| OpenAPI i wydajność | Dostępność `/api/schema/` i `/api/docs/`, zgodność opisu z kontraktem oraz brak N+1 dla listy seansów i powiązanych danych. |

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
- Django Admin udostępniać tylko uprawnionemu personelowi. Nowe konta nie otrzymują automatycznie uprawnień administratora.

### Formularze, dane i transakcje

- Formularze zmieniające stan, w tym rezerwację i wylogowanie, wysyłają POST z `{% csrf_token %}`.
- Walidować dane po stronie serwera, również gdy są już sprawdzane przez formularz lub interfejs.
- Media przyjmować wyłącznie w zatwierdzonych formatach JPEG/PNG i do 5 MB; nie opierać walidacji wyłącznie na nazwie pliku.
- Sprawdzać dostępność i czas seansu ponownie w transakcji PostgreSQL; blokować rekord seansu przez `select_for_update()`.
- Blokować Adminowi zmniejszenie pojemności poniżej zajętości potwierdzonych rezerwacji.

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
