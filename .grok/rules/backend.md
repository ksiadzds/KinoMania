# Reguły backendu Django i DRF

> **Propozycja projektowa** na podstawie organizacji i ogólnych zasad z przykładów `.cursor.zip`, PRD i decyzji użytkownika. Nie jest wierną kopią reguł kursowych. Astro/Supabase/Zod pominięto.

## Django i dane

- Zachowuj podział odpowiedzialności aplikacji: `catalog`, `repertoire`, `reservations`, `accounts`.
- Używaj Django Auth; nie twórz własnego modelu użytkownika ani własnego systemu haseł/tokenów.
- Wspólna logika rezerwacji musi działać w transakcji. Blokuj rekord seansu przez `select_for_update()` przed ponownym wyliczeniem dostępności.
- Zajętość to suma miejsc rezerwacji ze statusem `potwierdzona`; anulowane rezerwacje nie zajmują miejsc.
- Odrzucaj rezerwację seansu rozpoczętego, liczbę miejsc nie-dodatnią i przekroczenie dostępności. Admin nie może obniżyć pojemności poniżej zajętości.
- Kwotę licz z aktualnej ceny seansu w groszach; nie dodawaj historycznej kopii ceny.
- Plakaty są wymagane, zdjęcia aktora i reżysera opcjonalne. Serwer sprawdza JPEG/PNG i limit 5 MB.
- Używaj ORM i walidacji Django. Surowe SQL wprowadzaj wyłącznie z konkretnym uzasadnieniem i bez składania zapytań z niezaufanych danych.

## DRF i kontrakt API

- Udostępniaj tylko dwa endpointy odczytu zatwierdzone w PRD; nie dodawaj auth ani rezerwacji API.
- Zachowuj nazwy JSON w angielskim `snake_case`, pola, filtry, paginację, semantykę błędów i listę `movie.genres` opisane w `.ai/api-plan.md`.
- Waliduj query parameters i zwracaj uzgodniony format błędów. Nie ujawniaj stack trace ani danych wewnętrznych w odpowiedzi.
- Dokumentuj schemat przez drf-spectacular pod `/api/schema/` i Swagger UI `/api/docs/`.
- Zapobiegaj N+1 przez odpowiedni `select_related` / `prefetch_related`; licz dostępność spójnie z regułami biznesowymi.

## Admin i komenda danych

- Admin pozostaje panelem personelu. Stosuj wymagane `list_display`, własne metody, wyszukiwanie, filtry i inline’y.
- Walidację pojemności wymuszaj także po stronie serwera, nie wyłącznie w formularzu Admina.
- `seed_db` ma być idempotentny bez resetu. `--reset --yes` jest jawnie destrukcyjny, czyści wyłącznie dane domenowe KinoManii i zachowuje konta Django.
- Nie edytuj ręcznie `manage.py`; dodawaj komendę w standardowej lokalizacji Django.
