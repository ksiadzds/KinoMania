# Reguły testowania Django, DRF i PostgreSQL

> **Propozycja projektowa** na podstawie organizacji i ogólnych zasad z przykładów `.cursor.zip`, PRD i decyzji użytkownika. Nie jest wierną kopią reguł kursowych. Vitest/React Testing Library/Playwright pominięto; nie dodano nowego narzędzia E2E.

## Zasady

- Testuj zachowanie i kryteria z PRD, nie prywatne szczegóły implementacji.
- Układaj przypadki według Arrange–Act–Assert; nazwy opisują oczekiwanie.
- Każdy nowy przyrost backendu ma testy pozytywne i istotne negatywne/brzegowe.
- Używaj narzędzi Django (`TestCase`, klient Django), DRF (`APIClient`) i standardowych testów formularzy/Admina.
- Większość testów bazodanowych używa `TestCase`. Współbieżność i blokady testuj przez `TransactionTestCase` na PostgreSQL; SQLite nie potwierdza zachowania `select_for_update()` wymaganego przez projekt.
- Nie mockuj bazy tam, gdzie test dotyczy ograniczeń, transakcji, relacji lub zapytań ORM.
- Izoluj dane testowe i sprawdzaj także status HTTP, format JSON/HTML oraz brak wycieku cudzych danych.
- Nie dodawaj progów pokrycia bez decyzji. Priorytetem jest istotne pokrycie krytycznych reguł.

## Obowiązkowe obszary

- Modele, relacje M2M, ograniczenia i walidacja obrazów.
- Admin: wyszukiwanie, filtry, własne kolumny, inline’y, anulowanie i ochrona pojemności.
- Repertuar HTML i API: filtry, sortowanie, paginacja, dostępność, seanse rozpoczęte, brak N+1.
- Kontrakt obu endpointów, walidacja parametrów, błędy 400/404/405 i dokumentacja.
- Rejestracja/logowanie, wymagane logowanie, bezpieczny powrót `next`, izolacja „Moich rezerwacji”.
- Rezerwacja, anulowanie, zmiana dostępności, pojemność, blokady i współbieżność na PostgreSQL.
- `seed_db`: czyste uruchomienie, idempotentne powtórzenie i reset zachowujący konta.

Testy automatyczne powstają dopiero w etapie implementacji, zgodnie z roadmapą.
