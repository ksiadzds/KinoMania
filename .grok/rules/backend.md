# Reguły backendu Django i DRF

> **Propozycja projektowa** na podstawie organizacji i ogólnych zasad z przykładów `.cursor.zip`, PRD i decyzji użytkownika. Nie jest wierną kopią reguł kursowych. Astro/Supabase/Zod pominięto.

## Django i dane

- Stały słownik 13 gatunków o pisowni z PRD §5 ma być dostępny po migracjach i po resecie. Admin i superuser zmieniają wyłącznie przypisania filmu. Opis filmu jest wymagany.
- Seans.numer_sali przyjmuje 1, 2 lub 3. W jednej sali pokazy nie mogą się nakładać, wspólny moment końca i początku jest dozwolony. Różne sale mogą grać równolegle. Kontrola obejmuje dodanie seansu, zmianę jego filmu, godziny lub sali oraz zmianę czasu trwania filmu dla wszystkich jego pokazów. Zapis powodujący kolizję jest odrzucany ze wskazaniem pokazów. Reguła obowiązuje także przy równoczesnych zapisach. Mechanizm synchronizacji to transakcyjna blokada doradcza PostgreSQL (`pg_advisory_xact_lock`) brana przed sprawdzeniem nakładania; szczegóły klucza w db-plan. Sprawdź to przez TransactionTestCase na PostgreSQL, także dla dwóch nowych seansów w początkowo pustej sali.
- Film.czy_archiwum ma domyślnie False. Archiwizacja jest możliwa tylko bez trwających i przyszłych seansów, zachowuje historię i może być cofnięta. Nowy pokaz wymaga przywrócenia filmu. Publiczne listy i wyszukiwanie HTML/API zawsze wykluczają archiwum, także dla administratora i daty przeszłej. Szczegóły filmu oraz API seansu archiwalnego filmu zwracają 404. Właściciel nadal widzi swoją rezerwację z tytułem i terminem.
- Film z seansem chroni PROTECT. Usunięcie seansu lub konta usuwa przez CASCADE powiązane rezerwacje obu statusów, także przyszłe.
- Zmiana pojemności blokuje ten sam rekord Seans co tworzenie rezerwacji, przed liczeniem zajętości, w jednej transakcji do końca zapisu. Minimum to 1 i suma miejsc potwierdzonych.


- Zachowuj podział odpowiedzialności aplikacji: `catalog`, `repertoire`, `reservations`, `accounts`.
- Używaj Django Auth; nie twórz własnego modelu użytkownika ani własnego systemu haseł/tokenów.
- Wspólna logika rezerwacji musi działać w transakcji. Blokuj rekord seansu przez `select_for_update()` przed ponownym wyliczeniem dostępności.
- Zajętość to suma miejsc rezerwacji ze statusem `potwierdzona`; anulowane rezerwacje nie zajmują miejsc.
- Odrzucaj rezerwację seansu rozpoczętego, liczbę miejsc nie-dodatnią i przekroczenie dostępności. Admin nie może obniżyć pojemności poniżej zajętości.
- Kwotę licz z aktualnej ceny seansu w groszach; nie dodawaj historycznej kopii ceny.
- Plakat filmowy i zdjęcia aktora/reżysera są opcjonalne. Brak pliku oznacza jedną wspólną grafikę zastępczą dołączoną jako plik statyczny. Każdy przesłany plik musi być poprawnym JPEG lub PNG do 5 000 000 bajtów włącznie. Błąd jest wyświetlany przy polu.
- Używaj ORM i walidacji Django. Surowe SQL wprowadzaj wyłącznie z konkretnym uzasadnieniem i bez składania zapytań z niezaufanych danych.

## DRF i kontrakt API

- Pole room_number jest liczbą całkowitą 1, 2 lub 3 na poziomie seansu, mapowaną z Seans.numer_sali, na liście i w szczegółach. Przy braku plakatu movie.poster_url wskazuje wspólną statyczną grafikę zastępczą. price_in_grosze pozostaje liczbą całkowitą, także 0 dla bezpłatnego pokazu.


- Udostępniaj tylko dwa endpointy odczytu zatwierdzone w PRD; nie dodawaj auth ani rezerwacji API.
- Zachowuj nazwy JSON w angielskim `snake_case`, pola, filtry, paginację, semantykę błędów i listę `movie.genres` opisane w `.ai/api-plan.md`.
- Waliduj query parameters i zwracaj uzgodniony format błędów. Nie ujawniaj stack trace ani danych wewnętrznych w odpowiedzi.
- Dokumentuj schemat przez drf-spectacular pod `/api/schema/` i Swagger UI `/api/docs/`.
- Zapobiegaj N+1 przez odpowiedni `select_related` / `prefetch_related`; licz dostępność spójnie z regułami biznesowymi.

## Admin i komenda danych

- Administrator korzysta z tego samego konta na stronach kina i w Django Admin. Na stronie rezerwuje dla siebie i widzi tylko własne rezerwacje. W Adminie przegląda i anuluje całe rezerwacje wszystkich użytkowników, zachowując rekord i liczbę miejsc. Panel blokuje tworzenie rezerwacji, edycję danych i liczby miejsc, przywracanie potwierdzenia oraz bezpośrednie usuwanie. Techniczny superuser podlega tym samym ograniczeniom domenowym.
- Kilka rezerwacji jednej osoby na pokaz jest dozwolone. Anulowanie całej jednej zachowuje rekord i liczbę miejsc, zwalnia miejsca tylko raz i nie zmienia pozostałych.
- Seeder używa Fakera, stałego słownika i trzech sal, tworzy harmonogram bez kolizji, filmy z plakatem i bez, archiwum tylko z zakończonymi pokazami.


- Admin jest panelem administratora. Stosuj wymagane `list_display`, własne metody, wyszukiwanie, filtry i inline’y.
- Walidację pojemności wymuszaj także po stronie serwera, nie wyłącznie w formularzu Admina.
- `seed_db` ma być idempotentny bez resetu. `--reset --yes` jest jawnie destrukcyjny, czyści wyłącznie dane domenowe KinoManii i zachowuje konta Django.
- Nie edytuj ręcznie `manage.py`; dodawaj komendę w standardowej lokalizacji Django.
