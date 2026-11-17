# Plan implementacji — `GET /api/v1/screenings/`

> Źródła decyzji: finalny PRD, zatwierdzone uzupełnienia kontraktu API i plan API. To plan techniczny dla pojedynczego endpointu; nie rozszerza zakresu MVP.

## Cel i zakres

Zaimplementować publiczny, tylko do odczytu endpoint listy seansów z filtrami, sortowaniem i paginacją. Zależności: modele `Film`, `Gatunek`, `Seans` i `Rezerwacja`, plan bazy danych oraz Django REST Framework.

Zakres obejmuje wyłącznie `GET /api/v1/screenings/`. Nie dodawać innych endpointów, metod zapisu, uwierzytelniania API ani funkcji rezerwacji.

## Odpowiedź

Pole room_number jest liczbą całkowitą 1, 2 lub 3 na poziomie seansu, mapowaną z Seans.numer_sali, na liście i w szczegółach. Przy braku plakatu movie.poster_url wskazuje wspólną statyczną grafikę zastępczą. price_in_grosze pozostaje liczbą całkowitą, także 0 dla bezpłatnego pokazu.

Każdy element `results` zawiera dane seansu zgodne z planem API, w tym dane filmu. Pole `movie.genres` jest jawnie obecne jako tablica obiektów `{id, name}`. Pola `ends_at`, `available_seats` i `bookable` są wyliczane zgodnie z zatwierdzonym kontraktem.

`available_seats` oznacza pojemność pomniejszoną o miejsca zajęte przez potwierdzone rezerwacje, z minimum `0`. Anulowane rezerwacje nie zajmują miejsc. `bookable` jest prawdziwe wyłącznie dla seansu, który jeszcze się nie rozpoczął i ma co najmniej jedno wolne miejsce.

Wyniki są sortowane chronologicznie od najwcześniejszego seansu. Paginacja zwraca standardowe `count`, `next`, `previous`, `results`, po 20 seansów na stronę.

## Parametry zapytania

Wszystkie podane filtry łączą się przez `AND`.

| Parametr | Zasada |
| --- | --- |
| `date` | Format `YYYY-MM-DD`. Pusta lub niepoprawna podana wartość zwraca `400`. Data oznacza dzień kalendarzowy w `Europe/Warsaw`. Brak parametru domyślnie ogranicza listę do przyszłych seansów. Po podaniu daty wynik może zawierać seanse, które już się rozpoczęły; takie seanse mają `bookable=false`. |
| `search` | Wyszukuje tytuł filmu bez rozróżniania wielkości liter. Białe znaki z początku i końca są usuwane. Pusta wartość po przycięciu nie stosuje filtra. |
| `genre` | Przyjmuje jedno dodatnie ID gatunku. Pusta, powtórzona, niecałkowita lub niedodatnia wartość zwraca `400`. Poprawne ID, które nie istnieje lub nie ma dopasowań, daje pustą listę z `200`. |
| `available_only` | Przyjmuje wyłącznie `true` lub `false`. `true` ogranicza wynik do `bookable=true`; `false` i brak parametru nie ograniczają wyników. Pusta lub inna wartość zwraca `400`. |
| `min_duration_minutes`, `max_duration_minutes` | Każdy przyjmuje nieujemną liczbę całkowitą. Niepoprawny format lub wartość ujemna zwraca `400`. Minimum większe od maksimum zwraca `400` z błędem wskazującym oba parametry. |
| `page` | Domyślnie `1`; przyjmuje wyłącznie dodatnią liczbę całkowitą. Wartość pusta, niepoprawna, niedodatnia lub numer strony poza zakresem zwraca `400`. Należy jawnie nadpisać domyślne zachowanie DRF, które może zwrócić `404` poza zakresem. |

Niedozwolone metody, w tym `HEAD` i `OPTIONS`, zwracają `405`. Błędy używają wspólnej struktury JSON: `invalid_query` dla `400`, `method_not_allowed` dla `405` i `internal_error` dla `500`; odpowiedź `500` nie ujawnia szczegółów technicznych.

## Kolejność implementacji

1. Najpierw wykluczyć seanse zarchiwizowanych filmów, także przy podanej przeszłej dacie. Zbudować queryset przyszłych seansów jako domyślny zbiór wejściowy; dla podanej daty zastosować granice dnia w `Europe/Warsaw`, uwzględniając rozpoczęte seanse tego dnia.
2. Dodać walidację parametrów i zastosować filtry w sposób kompozycyjny (`AND`). Zachować puste zachowanie dla poprawnego, nieistniejącego `genre`.
3. Dodać obliczenia `available_seats`, `bookable` i `ends_at`, ograniczając zapytania przez odpowiednie agregacje i pobieranie relacji.
4. Zaimplementować serializer, jawnie uwzględniając `movie.genres` jako `{id, name}`.
5. Dodać stabilne sortowanie i paginację po 20 elementów; wymusić `400` dla strony poza zakresem.
6. Wymusić obsługę wyłącznie `GET`, wspólny format błędów i opis endpointu w OpenAPI.

## Kryteria akceptacji i weryfikacja

- room_number na poziomie seansu ma typ integer i wartość 1/2/3, brak plakatu daje URL grafiki zastępczej, bezpłatny pokaz ma liczbową cenę 0.
- Archiwum jest pomijane przed count, filtrami i paginacją, także dla daty przeszłej. Gatunki pochodzą ze stałego słownika.


- Brak daty pokazuje przyszłe seanse; podana data w strefie `Europe/Warsaw` obejmuje seanse tego dnia, również już rozpoczęte.
- Każdy parametr zachowuje opisane reguły wartości domyślnych, walidacji i odpowiedzi; sprawdzone są też ich kombinacje przez `AND`.
- Seans pełny lub rozpoczęty ma `bookable=false`; dostępność uwzględnia tylko potwierdzone rezerwacje.
- Odpowiedź zawiera wymagane pola, a `movie.genres` ma postać `[{"id": ..., "name": ...}]`.
- Paginacja ma 20 elementów, zachowuje filtry w linkach `next` i `previous`, a strona poza zakresem zwraca `400` w uzgodnionym formacie.
- Metody inne niż `GET`, w tym `HEAD` i `OPTIONS`, zwracają `405`; nieobsługiwane błędy mają uzgodnione kody i strukturę.
- Zapytania nie powodują problemu N+1 dla gatunków, filmu i rezerwacji.

Weryfikację przygotować przez `APIClient`, obejmującą przypadki poprawne, błędne, graniczne, kombinacje filtrów i kontrolę liczby zapytań bez wiązania testów z nieistotnymi szczegółami ORM.

## Zależności i ryzyka

Plan zakłada zgodność implementacji ze schematem w planie API i modelami zatwierdzonymi w planie bazy danych. Przed implementacją sprawdzić nazwy pól i relacji względem tych dokumentów. Nie zmieniać nazw pól JSON, semantyki filtrów, liczby endpointów ani paginacji. Endpoint odpowiada przyrostowi K15 roadmapy i korzysta z rezultatów K06A oraz K06B.
