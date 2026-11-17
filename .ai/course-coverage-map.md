# KinoMania — mapa pokrycia materiałami kursu Python

## Cel i zasady

Ta mapa służy wyłącznie do wskazywania zagadnień kursowych użytych w implementacji.
Nie jest źródłem wymagań produktu ani architektury. Wymagania określają PRD,
zatwierdzone decyzje użytkownika i plany projektu zgodnie z kolejnością w `AGENTS.md`.

PDF-y z lekcji 1–34 nie są częścią repozytorium i nie należy ich analizować przy
realizacji przyrostów. Korzystaj tylko z odniesień zapisanych poniżej, gdy dotyczą
bieżącego zadania.

Nie przypisuj lekcji ani stron na podstawie domysłów. Jeśli konkretnego mechanizmu
lub strony nie ma na mapie, oznacz pokrycie jako niepotwierdzone i zgłoś to w raporcie.

## Kategorie

- **A — bezpośrednio omawiane:** zagadnienie występuje w materiałach kursu.
- **B — praktyczne rozszerzenie:** używa poznanego mechanizmu w nowym zastosowaniu
  lub innej bibliotece/frameworku.
- **C — poza potwierdzonym zakresem:** materiały nie potwierdzają tego zagadnienia.
- **D — nie można potwierdzić:** dostępne odniesienia nie wystarczają do oceny.

## Mapa zagadnień

| Zagadnienie | Lekcja i strona | Kategoria i granice pokrycia |
|---|---|---|
| Django, modele, relacje ORM i migracje | L19, s. 6 i 10; L20, s. 7 i 15; L22, s. 2–3; projekt L28, s. 10 | **A.** Kurs omawia modele, relacje, ORM i migracje. |
| PostgreSQL z Django | L18; L19, s. 4–5; L32 | **A.** PostgreSQL i konfiguracja Django są pokazane w kursie. |
| QuerySet, filtrowanie i paginacja stron | L20, s. 12–13; L21, s. 3; projekt L28, s. 10 | **A.** Konkretne filtry KinoManii są zastosowaniem tych mechanizmów. |
| Szablony Django, formularze, CSRF i pliki statyczne | L20, s. 10–13; L21, s. 8 | **A.** Kurs obejmuje serwerowe strony HTML, formularze i podstawy plików CSS. |
| Django Auth, rejestracja, logowanie i ochrona widoków | L24, s. 2–7 | **A.** Obejmuje m.in. `UserCreationForm`, `LoginView`, `login_required`, sesje i CSRF. |
| Django Admin: wyszukiwanie, filtry, `list_display` i inline’y | L23, s. 3–8 i 12–14; wymaganie wspólne L28, s. 8 | **A.** Kurs pokazuje własne metody w `list_display` oraz inline’y. |
| Faker i własna komenda Django | L22, s. 6–7; wymaganie wspólne L28, s. 8 | **A.** Kurs pokazuje seeder oparty na Fakerze i komendę `manage.py`. |
| `ImageField` i lokalna obsługa mediów | L23, s. 7 i 12; wymaganie wspólne L28, s. 9 | **A** dla pola i podstawowej obsługi mediów. Limit rozmiaru i dozwolone formaty plików nie są potwierdzone. |
| Pillow | L29, s. 13 | **A** dla użycia Pillow do pracy z obrazem. Użycie go jako zależności wymaganej przez `ImageField`, bez takiego samego przetwarzania obrazu, jest praktycznym rozszerzeniem (**B**). |
| DRF, serializery i parametry zapytań | L25, s. 1–10 | **A.** Szczegóły konkretnego kontraktu KinoManii są określone w planie API, nie przez ten wpis. |
| OpenAPI, Swagger UI i `drf-spectacular` | L28, s. 1–7 | **A.** Kurs pokazuje konfigurację i dokumentowanie endpointów. |
| Daty i czas seansów | Projekt KinoMania L28, s. 10 | **A** dla pracy z datą i czasem. Konkretna reguła strefy `Europe/Warsaw` jest rozszerzeniem (**B**). |
| Transakcje i blokowanie rekordów | L18, s. 21–24; `transaction.atomic` w L29, s. 13 | **A** dla pojęcia transakcji i blokowania. Użycie Django `select_for_update()` jest adaptacją mechanizmu z przykładu SQLAlchemy (**B**). |
| Unikanie problemu N+1 | L18, s. 14–15; przykłady ORM w L33, s. 27 i 30 | **B.** Problem i jego rozwiązywanie są omawiane, ale przykłady korzystają z innych mechanizmów ORM niż Django. |
| Testy podstawowych funkcji | Wymaganie wspólne L28, s. 8; przypomnienie L28, s. 15 | **A** dla wymogu pisania testów. |
| `TestCase`, `TransactionTestCase`, `APIClient` i test współbieżności | Brak potwierdzonego przykładu w lekcjach 1–34 | **C.** Nie przypisuj tych konkretnych technik do kursu. |
| Walidacja JPEG/PNG i limit 5 MB | Brak potwierdzonego przykładu w lekcjach 1–34 | **C.** Kurs omawia `ImageField`, ale nie te ograniczenia walidacyjne. |
| Responsywność i dostępność interfejsu | Brak potwierdzonego pokrycia w lekcjach 1–34 | **C.** Nie przedstawiaj tego jako zagadnienia przećwiczonego w kursie. |
## Kotwice kursowe do changeloga

Te krótkie kotwice zostały zweryfikowane w PDF-ach podczas przygotowania mapy.
Służą do raportowania pokrycia i tworzenia sekcji „Baza wiedzy”; nie są wymaganiami produktu.
Wpisuj tylko mechanizmy faktycznie obecne w diffie. Zachowuj krótkie fragmenty.

| Lekcja i strona | Sekcja / kluczowy fragment | Zastosowanie w KinoManii |
|---|---|---|
| L18, s. 14–15 | Problem N+1 i ładowanie powiązanych danych. | Tylko jeśli mechanizm pojawi się w rzeczywistym diffie. |
| L18, s. 21–24; L29, s. 13 | Transakcje, blokowanie rekordu i `transaction.atomic`. | K12: logika rezerwacji; dopasuj kategorię do faktycznego użycia. |
| L19, s. 4–5 | Podłączenie PostgreSQL; `'ENGINE': 'django.db.backends.postgresql'`; konfiguracja parametrów połączenia i sekretów poza kodem. | K00: konfiguracja Django/PostgreSQL i środowisko. |
| L19, s. 6; L20, s. 7; L22, s. 2–3 | Modele, migracje i `models.ForeignKey(...)`; relacje ORM. | K01–K03: modele katalogu, seansu i rezerwacji. |
| L20, s. 10–13; L21, s. 3 i 8 | Szablony i formularze Django, `{% csrf_token %}`, filtrowanie QuerySet i paginacja. | K10–K14: widoki HTML, repertuar i formularze. |
| L22, s. 6–7 | Faker i własna komenda Django dziedzicząca po `BaseCommand`. | K07–K08: seed bazy i komenda zarządzająca. |
| L23, s. 3–8 i 12–14 | Admin: `list_display`, `list_filter`, `search_fields`, inlines i własne metody; `ImageField`, `MEDIA_ROOT`, `MEDIA_URL`. | K04–K06: media oraz administracja katalogiem i rezerwacjami. |
| L24, s. 2–8 | `UserCreationForm`, `LoginView`, `LogoutView`, sesja i `login_required`. | K09–K14: konto użytkownika, dostęp do widoków i rezerwacji. |
| L25, s. 1–10 | DRF i serializery; parametry zapytania służą do filtrowania, ścieżka wskazuje konkretny obiekt. | K15–K16: API repertuaru i szczegóły seansu. |
| L28, s. 1–9 | OpenAPI i Swagger UI; wspólne wymagania dotyczące testów oraz mediów. | K04, K15–K17: media, dokumentacja API i odbiór projektu. |
| L29, s. 13 | Pillow w pracy z obrazem. | K01 zależność obrazu; K04 tylko jeśli kod faktycznie przetwarza pliki. |


## Wstępy lekcji do sekcji „Baza wiedzy”

Poniższe fragmenty pochodzą ze strony 1, z akapitu bezpośrednio pod tytułem lekcji.
Używaj ich tylko wtedy, gdy wstęp rzeczywiście wiąże się ze zmianą opisaną w przyroście.
Jeśli lepiej pasuje techniczny fragment z tabeli wyżej, użyj go zamiast wstępu.

| Lekcja i strona | Tytuł / miejsce | Krótki fragment | Powiązane przyrosty |
|---|---|---|---|
| L19, s. 1 | Wprowadzenie do Django — akapit pod tytułem | „Skupimy się na strukturze projektu, konfiguracji, zarządzaniu bazą danych i wbudowanym panelu administratora.” | K00 |
| L20, s. 1 | Django - Widoki, Modele i Szablony — akapit pod tytułem | „jak Django obsługuje zapytania od użytkowników, jak komunikuje się z bazą danych” | K02, K04 |
| L22, s. 1 | Zaawansowana Praca z Bazą Danych w Django — akapit pod tytułem | „jak projektować strukturę danych w sposób profesjonalny (normalizacja)” | K01, K06A |
| L23, s. 1 | Konfiguracja panelu administracyjnego Django — akapity pod tytułem | „w możliwościach dostosowania go do własnych potrzeb”; „modyfikować wygląd i działanie panelu admina” | K05, K06 |
| L24, s. 1 | Uwierzytelnianie i Autoryzacja Użytkowników w Django — akapit pod tytułem | „systemem logowania, rejestracji i zarządzania sesją użytkownika” | K03 |