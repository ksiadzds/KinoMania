# KinoMania — plan API

## 1. Cel i źródła

Dokument opisuje kontrakt publicznego, tylko do odczytu API repertuaru oraz zakres jego implementacji i testów. Źródłem wymagań jest finalny PRD (sekcja 9) oraz zatwierdzone uzupełnienia użytkownika.

Kontrakt obejmuje dokładnie dwa endpointy repertuaru. Nie dodaje API rezerwacji, logowania ani rejestracji. `/api/schema/` i `/api/docs/` są endpointami dokumentacji.

## 2. Endpointy

| Metoda i ścieżka | Zachowanie |
|---|---|
| `GET /api/v1/screenings/` | Zwraca filtrowaną, stronicowaną listę seansów. |
| `GET /api/v1/screenings/{id}/` | Zwraca szczegóły jednego seansu. |

API jest publiczne i nie wymaga logowania. Obsługiwana jest wyłącznie metoda `GET`; każda inna metoda, w tym `HEAD` i `OPTIONS`, zwraca `405`. Implementacja musi jawnie zapewnić to zachowanie.

Nazwy parametrów zapytań i pól JSON są angielskie, zapisane w `snake_case`.

## 3. Lista seansów i parametry

Lista zawsze wyklucza seanse zarchiwizowanych filmów przed filtrami, count i paginacją, również dla daty przeszłej. Użytkownik nie może włączyć archiwum.

| Parametr | Zatwierdzone zachowanie |
|---|---|
| `date` | Filtruje seanse według dnia kalendarzowego w strefie `Europe/Warsaw`, na podstawie lokalnej daty rozpoczęcia seansu. Format: `YYYY-MM-DD`. Pusta lub niepoprawna podana wartość zwraca `400`. Brak parametru oznacza domyślne wyszukiwanie przyszłych seansów. Wyniki dla podanej daty mogą zawierać seanse, które już się rozpoczęły; nie są one możliwe do rezerwacji. |
| `search` | Wyszukuje tytuły filmów bez rozróżniania wielkości liter. Białe znaki na początku i końcu są pomijane. Pusta wartość po ich usunięciu nie stosuje filtra. |
| `genre` | Przyjmuje jedno dodatnie ID gatunku. Wartość w nieprawidłowym formacie, pusta, niedodatnia lub wielokrotne podanie parametru zwraca `400`. Poprawne dodatnie ID bez wyników (także gdy gatunek nie istnieje) zwraca pustą listę z `200`. |
| `available_only` | Przyjmuje wyłącznie `true` albo `false`. `true` zwraca wyłącznie seanse możliwe do rezerwacji (`bookable=true`). `false` i brak parametru nie ograniczają wyników. Inne lub puste wartości zwracają `400`. |
| `min_duration_minutes` | Przyjmuje nieujemną liczbę całkowitą. Niepoprawny format lub wartość ujemna zwraca `400`. |
| `max_duration_minutes` | Przyjmuje nieujemną liczbę całkowitą. Niepoprawny format lub wartość ujemna zwraca `400`. |
| `page` | Domyślnie ma wartość `1`; przyjmuje wyłącznie dodatnią liczbę całkowitą. Wartość pusta, niepoprawna, niedodatnia lub numer strony poza zakresem zwraca `400`. Implementacja musi jawnie wymusić `400`, niezależnie od domyślnego zachowania DRF. |

Gdy `min_duration_minutes` jest większe od `max_duration_minutes`, API zwraca `400` z błędem dotyczącym obu parametrów. Wszystkie aktywne filtry łączą się przez `AND`.

Przyjęte przy odbiorze K15: powtórzony znany parametr daje `400`, nieznane parametry są ignorowane, `date` przyjmuje lata 1900–2999, znak NUL w `search` daje `400`, nagłówek `Accept` jest ignorowany, a więcej niż 1000 parametrów zapytania daje `400` `invalid_query` (`TooManyFieldsSent`).

Wyniki są domyślnie sortowane od najwcześniejszego seansu. Jeśli `date` nie podano, API zwraca przyszłe seanse. Paginacja DRF zwraca 20 seansów na stronę i pola `count`, `next`, `previous`, `results`. Linki kolejnych stron zachowują aktywne filtry.

## 4. Odpowiedź listy

Pole room_number jest liczbą całkowitą 1, 2 lub 3 na poziomie seansu, mapowaną z Seans.numer_sali, na liście i w szczegółach. Przy braku plakatu movie.poster_url wskazuje wspólną statyczną grafikę zastępczą. price_in_grosze pozostaje liczbą całkowitą, także 0 dla bezpłatnego pokazu. Gatunki pochodzą ze stałego słownika PRD §5.

Każdy element `results` zawiera dane seansu oraz obiekt `movie`. Pole `movie.genres` jest listą obiektów `{id, name}`, aby klient mógł odczytać identyfikatory i nazwy gatunków bez osobnego endpointu.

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

`ends_at` jest wyliczane z czasu rozpoczęcia i czasu trwania filmu. `available_seats` uwzględnia wyłącznie rezerwacje potwierdzone. `bookable` jest prawdziwe tylko wtedy, gdy seans jeszcze się nie rozpoczął i ma wolne miejsca. Czasy są zwracane z informacją o strefie czasowej; interfejs wyświetla je w `Europe/Warsaw`.

## 5. Szczegóły seansu

`GET /api/v1/screenings/{id}/` zwraca te same pola seansu co element listy. Obiekt `movie` jest rozszerzony o `description`, `release_date`, `actors`, `directors` i `trailer_url`.

`genres`, `actors` i `directors` są listami obiektów `{id, name}`. Jeśli zwiastun nie jest ustawiony, `trailer_url` ma wartość `null`. Nieistniejący seans i seans zarchiwizowanego filmu zwracają standardowy `404`. Szczegół rozpoczętego seansu filmu spoza archiwum daje `200` i `bookable=false`, niezależnie od domyślnego filtra przyszłych seansów na liście.

Identyfikator seansu w adresie musi mieć postać dodatniej liczby bez zer wiodących. Inna postać daje JSON-owe `404`. Parametry zapytania w szczegółach są ignorowane.

## 6. Format błędów

Błędy używają wspólnej struktury JSON:

```json
{
  "error": {
    "code": "invalid_query",
    "message": "Parametry zapytania są nieprawidłowe.",
    "details": {
      "min_duration_minutes": ["Wartość musi być nieujemną liczbą całkowitą."]
    }
  }
}
```

| Status | Kod | Zastosowanie |
|---|---|---|
| `400` | `invalid_query` | Nieprawidłowe parametry zapytania, w tym numer strony poza zakresem. |
| `404` | `not_found` | Nieistniejący seans lub seans archiwalnego filmu. |
| `405` | `method_not_allowed` | Niedozwolona metoda HTTP. |
| `500` | `internal_error` | Błąd serwera; odpowiedź nie ujawnia szczegółów technicznych. |

Dla błędu `min_duration_minutes > max_duration_minutes` szczegóły błędu wskazują oba parametry. Pole `details` występuje wyłącznie w błędzie `invalid_query`.

## 7. OpenAPI i wydajność

- Schemat OpenAPI: `/api/schema/`. Domyślnie zwraca YAML. JSON jest dostępny przez `Accept: application/vnd.oai.openapi+json`.
- Swagger UI: `/api/docs/`. Zasoby interfejsu ładują się z CDN.
- Swagger dokumentuje oba endpointy, parametry, odpowiedzi i kody błędów.
- Zapytania listy powinny pobierać potrzebne relacje seansu, filmu i gatunków bez problemu N+1.

## 8. Plan testów kontraktu

Sprawdzić room_number i jego typ w obu odpowiedziach, poster_url bez plakatu, liczbową cenę 0, brak archiwum w count i wynikach także dla daty przeszłej oraz standardowy 404 szczegółu archiwalnego pokazu. Te przypadki opisać również w OpenAPI.

Testy API z użyciem `APIClient` DRF powinny obejmować:

- listę, paginację i zachowanie aktywnych filtrów w linkach kolejnych stron;
- obecność `movie.genres` w każdym elemencie listy oraz poprawne identyfikatory i nazwy;
- każdy filtr osobno oraz ich łączenie przez `AND`;
- `date`: brak parametru, poprawny format, pusta i niepoprawna wartość, granice lokalnego dnia w `Europe/Warsaw` oraz seanse rozpoczęte;
- `search`: dopasowanie bez rozróżniania wielkości liter, obcinanie białych znaków i pominięcie filtra po uzyskaniu pustego tekstu;
- `genre`: brak parametru, poprawne ID, błędny format, wartość niedodatnia, wielokrotne podanie i poprawne ID bez wyników;
- `available_only`: brak parametru, `true`, `false`, wartość pusta i inne wartości;
- minimalny i maksymalny czas trwania, formaty niepoprawne, wartości ujemne oraz minimum większe od maksimum;
- `page`: domyślne `1`, dodatnią wartość, wartość pustą, niepoprawną, niedodatnią i numer strony poza zakresem zwracający `400`;
- szczegóły istniejącego seansu, `404` dla nieistniejącego ID oraz `405` dla metod innych niż `GET`, w tym `HEAD` i `OPTIONS`;
- strukturę błędów `400`, `404`, `405` i `500`, w tym brak szczegółów technicznych w odpowiedzi `500`;
- dostępność schematu OpenAPI i Swagger UI.

## 9. Kryteria akceptacji

- Publiczne API repertuaru ma dokładnie dwa endpointy: listę i szczegóły seansu.
- Lista ma zatwierdzone filtry, sortowanie i paginację po 20 elementów.
- Każdy element listy zawiera `movie.genres` jako listę `{id, name}`.
- Walidacja i zachowanie parametrów odpowiadają sekcji 3.
- Data filtra jest interpretowana jako lokalny dzień kalendarzowy w `Europe/Warsaw`.
- Numer strony poza zakresem zwraca `400`.
- Metody inne niż `GET`, w tym `HEAD` i `OPTIONS`, zwracają `405`.
- Błędy używają kodów `invalid_query`, `not_found`, `method_not_allowed` lub `internal_error`.
- OpenAPI i Swagger dokumentują aktualny kontrakt, a zapytania nie powodują problemu N+1.

## 10. Źródło wymagań

Finalny PRD oraz zatwierdzone uzupełnienia kontraktu API. Przykłady z innych projektów nie stanowią wymagań produktu ani architektury KinoManii.
