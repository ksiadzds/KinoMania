# Plan implementacji — `GET /api/v1/screenings/{id}/`

> Źródła decyzji: finalny PRD, zatwierdzone uzupełnienia kontraktu API i plan API. To plan techniczny dla pojedynczego endpointu; nie rozszerza zakresu MVP.

## Cel i zakres

Zaimplementować publiczny, tylko do odczytu endpoint szczegółów jednego seansu. Zależności: modele katalogu i seansu, wspólne zasady obliczania dostępności oraz kontrakt odpowiedzi listy.

Zakres obejmuje wyłącznie `GET /api/v1/screenings/{id}/`. Nie dodawać innych tras, metod zapisu, uwierzytelniania API ani danych rezerwacji.

## Odpowiedź

Odpowiedź zawiera dane seansu zgodne z elementem listy oraz dane filmu: `id`, `title`, `poster_url`, `description`, `release_date`, `genres`, `actors`, `directors`, `trailer_url`. Relacje gatunków, aktorów i reżyserów są tablicami obiektów `{id, name}`; brak zwiastuna jest reprezentowany przez `null`. `movie.genres` pozostaje jawnie częścią odpowiedzi.

Pola `ends_at`, `available_seats`, `bookable` i cena zachowują te same znaczenia co w endpointcie listy. Dostępność liczy wyłącznie potwierdzone rezerwacje; anulowane ich nie zajmują. Seans rozpoczęty lub pełny ma `bookable=false`.

## Kolejność implementacji

1. Pobierać seans wraz z filmem przez `select_related`, a kolekcje gatunków, aktorów, reżyserów i rezerwacji efektywnie przez `prefetch_related` lub odpowiednie agregacje.
2. Współdzielić serializer i logikę pól pochodnych z endpointem listy, aby odpowiedzi nie rozjechały się semantycznie.
3. Zwracać `200` dla istniejącego ID i `404` dla braku seansu, używając uzgodnionego formatu błędu.
4. Dopuścić wyłącznie `GET`; pozostałe metody, w tym `HEAD` i `OPTIONS`, zwracają `405`.
5. Udokumentować odpowiedź i błędy w OpenAPI.

## Kryteria akceptacji i weryfikacja

- Istniejący seans zwraca komplet pól zgodnych z planem API, w tym relacje filmu i `movie.genres` jako `{id, name}`.
- Brak zwiastuna zwraca `null`; poster URL, cena, `ends_at`, `available_seats` i `bookable` są zgodne z kontraktem.
- Dostępność liczy potwierdzone rezerwacje, pomija anulowane; pełny lub rozpoczęty seans nie jest możliwy do rezerwacji.
- Nieistniejący identyfikator zwraca `404` w uzgodnionej strukturze; niedozwolone metody zwracają `405`.
- Pobranie szczegółów nie ujawnia danych użytkowników ani rezerwacji i nie powoduje N+1 dla relacji.

Weryfikację przygotować przez `APIClient`: seans z kompletem relacji, brak opcjonalnego zwiastuna, dostępność, ID nieistniejące oraz metody niedozwolone. Dodać kontrolę liczby zapytań bez uzależniania jej od nieistotnych szczegółów ORM.

## Zależności i ograniczenia

Endpoint używa wspólnego serializera/logiki pól z listą, ale ma własne pobranie pojedynczego seansu i odpowiedź błędu `404`. Nie wymaga uwierzytelnienia i nie ujawnia powiązanych danych osobowych. Nie dodawać listy rezerwacji ani operacji zapisu. Endpoint odpowiada przyrostowi K16 roadmapy.
