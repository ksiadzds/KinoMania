# KinoMania — przypadki testów manualnych

Scenariusz ręcznego sprawdzenia aplikacji przed prezentacją. Stan kodu: branch `refactor/drobne-uproszczenia` (K00–K16 + P1). Automatyczny zestaw: 319/319 na PostgreSQL. Czas przejścia całości: ok. 40 minut; same ścieżki główne (P): ok. 10 minut.

Oznaczenia: **P** ścieżki główne (scenariusz prezentacji), **B** odporność na błędy, **A** panel administracyjny, **API** publiczne API, **S** generator danych. Przy każdym przypadku zaznacz wynik: ☐ OK ☐ Błąd (+ uwaga).

## 0. Przygotowanie

| Krok | Działanie | Oczekiwany wynik |
|---|---|---|
| 0.1 | `python manage.py check` | `System check identified no issues (0 silenced).` |
| 0.2 | `python manage.py migrate` | Brak migracji do zastosowania albo wszystkie zastosowane bez błędu. |
| 0.3 | `python manage.py seed_db` | Komenda kończy się sukcesem i wypisuje statystyki. Ponowne uruchomienie niczego nie duplikuje. |
| 0.4 | `python manage.py runserver`, otwórz `http://127.0.0.1:8000/` | Strona główna KinoManii. |

Konta:

| Konto | Rola | Uwagi |
|---|---|---|
| `testowyuser` | widz | Zwykłe konto, bez dostępu do Admina. |
| `testowyadmin` | administrator | Konto personelu z uprawnieniami do katalogu, seansów i rezerwacji (albo superuser). To samo konto działa na stronach kina i w `/admin/`. |
| `widz_demo` | dane seedera | Właściciel rezerwacji demonstracyjnych; nie da się na nie zalogować. |

Przypadki nie usuwają ani nie zmieniają kont `testowyuser` i `testowyadmin`. Dane utworzone w testach Admina nazywaj z przedrostkiem `TEST`, żeby łatwo je znaleźć (sprzątanie: sekcja 7).

Do testów B4 i P2 potrzebne jest drugie konto widza. Załóż je w P2 (np. `testowyuser2`) albo pomiń te kroki.

## 1. Ścieżki główne (scenariusz prezentacji)

### P1. Gość ogląda stronę główną i repertuar
- **Warunki:** wylogowany.
- **Kroki:** 1. Otwórz `/`. 2. Kliknij „Repertuar” w nawigacji. 3. Wróć na `/` i kliknij odnośnik „Repertuar” na stronie.
- **Oczekiwane:** Nawigacja gościa: „Strona główna”, „Repertuar”, „Rejestracja”, „Logowanie”. Oba odnośniki prowadzą na `/repertuar/`. Bez wybranej daty widać przyszłe seanse; jeden film = jedna karta, z godziną (czas warszawski) i numerem sali. Filmy archiwalne nie występują.
- ☐ OK ☐ Błąd

### P2. Rejestracja nowego konta
- **Warunki:** wylogowany.
- **Kroki:** 1. Kliknij „Rejestracja” (`/konto/rejestracja/`). 2. Podaj nową nazwę, np. `testowyuser2`, i dwa zgodne, silne hasła. 3. Wyślij.
- **Oczekiwane:** Formularz ma nazwę użytkownika i dwa hasła (bez e-maila). Po zapisie przekierowanie na `/konto/logowanie/` z komunikatem „Konto zostało utworzone. Zaloguj się, aby korzystać z serwisu.” Użytkownik nie jest jeszcze zalogowany.
- ☐ OK ☐ Błąd

### P3. Logowanie
- **Kroki:** 1. Na `/konto/logowanie/` zaloguj się jako `testowyuser`.
- **Oczekiwane:** Przekierowanie na `/`. Nawigacja: „Strona główna”, „Repertuar”, „Moje rezerwacje”, przycisk „Wyloguj”.
- ☐ OK ☐ Błąd

### P4. Filtry i paginacja repertuaru
- **Warunki:** dane z `seed_db`.
- **Kroki:** 1. Na `/repertuar/` wybierz datę z najbliższych 5 dni i kliknij filtruj. 2. Dodaj fragment tytułu. 3. Wybierz gatunek z listy. 4. Zaznacz „Tylko z wolnymi miejscami”. 5. Ustaw minimalny i maksymalny czas trwania. 6. Wyczyść filtry; jeśli jest więcej niż 12 kart, przejdź na stronę 2.
- **Oczekiwane:** Każdy filtr zawęża listę; karta pokazuje tylko pasujące seanse. Lista gatunków pokazuje nazwy, a adres zawiera `genre=<ID>`. Strona 2 zachowuje filtry w adresie. Na stronie jest najwyżej 12 kart, ułożonych według najwcześniejszego pasującego seansu. Bez wyników: „Brak filmów spełniających wybrane kryteria.”
- ☐ OK ☐ Błąd

### P5. Szczegóły filmu
- **Kroki:** 1. Z karty repertuaru kliknij tytuł filmu (`/filmy/<id>/`). 2. Powtórz dla filmu bez plakatu.
- **Oczekiwane:** Tytuł, opis, data premiery, czas trwania, gatunki, obsada i reżyserzy ze zdjęciami (lub grafiką zastępczą), opcjonalnie „Obejrzyj zwiastun”. Sekcja „Najbliższe seanse”: data i godzina, sala, cena (`24,99 zł` lub `Free`). Przy seansie z wolnymi miejscami odnośnik „Zarezerwuj”, przy pełnym napis „Brak wolnych miejsc” bez odnośnika. Film bez plakatu pokazuje wspólną grafikę zastępczą.
- **Jak odróżnić:** plakaty seedera to jednobarwne prostokąty z ramką, w innym kolorze dla każdego filmu (adres `/media/plakaty/seed-film-NN.*`). Grafika zastępcza jest jedna dla wszystkich (adres `/static/catalog/grafika-zastepcza.png`). Plakatu nie ma co trzeci film seedera: `seed-film-02`, `05`, `08`, `11`, `14`, `17`. Adres sprawdzisz przez „Otwórz obraz w nowej karcie”.
- ☐ OK ☐ Błąd

### P6. Rezerwacja miejsc
- **Warunki:** zalogowany `testowyuser`; przyszły seans z wolnymi miejscami.
- **Kroki:** 1. Na stronie filmu kliknij „Zarezerwuj” (`/rezerwacje/seans/<id>/`). 2. Zanotuj „Dostępne miejsca”. 3. Wpisz 2 i kliknij „Zarezerwuj”.
- **Oczekiwane:** Strona formularza: film, termin, sala, cena za miejsce, liczba dostępnych miejsc. Po wysłaniu przekierowanie na `/rezerwacje/<pk>/potwierdzenie/` z komunikatem „Rezerwacja potwierdzona.” Potwierdzenie: film, termin, sala, liczba miejsc 2, status „potwierdzona”, kwota = 2 × cena (np. `49,98 zł`; przy cenie zero `Free`). Ponowne wejście w „Zarezerwuj” pokazuje o 2 mniej dostępnych miejsc.
- ☐ OK ☐ Błąd

### P7. Moje rezerwacje
- **Kroki:** 1. Kliknij „Moje rezerwacje” w nawigacji albo na potwierdzeniu (`/konto/rezerwacje/`).
- **Oczekiwane:** Rezerwacja z P6 jest na górze listy: tytuł (odnośnik), termin, sala, liczba miejsc, status, kwota i „Zarezerwowano: d.m.R, GG:MM”. Nie ma przycisku anulowania. Nie ma rezerwacji `widz_demo` ani innych kont.
- ☐ OK ☐ Błąd

### P8. Wylogowanie
- **Kroki:** 1. Kliknij „Wyloguj”.
- **Oczekiwane:** Strona „Wylogowano — Sesja została zakończona.” z odnośnikiem „Zaloguj się ponownie”. Nawigacja wraca do wersji gościa.
- ☐ OK ☐ Błąd

## 2. Odporność na błędy (strony)

### B1. Gość na stronie chronionej wraca po zalogowaniu
- **Warunki:** wylogowany.
- **Kroki:** 1. Otwórz `/konto/rezerwacje/`. 2. Zaloguj się jako `testowyuser`. 3. Wyloguj się, otwórz stronę filmu i kliknij „Zarezerwuj” przy wolnym seansie. 4. Zaloguj się.
- **Oczekiwane:** Za każdym razem przekierowanie na `/konto/logowanie/?next=…`; po zalogowaniu powrót na listę rezerwacji, a w drugim przypadku na formularz tego seansu.
- ☐ OK ☐ Błąd

### B2. Zła liczba miejsc
- **Warunki:** zalogowany, formularz rezerwacji wolnego seansu.
- **Kroki:** Wyślij kolejno: puste pole, `0`, `-1`, liczbę większą od „Dostępne miejsca”.
- **Oczekiwane:** Rezerwacja nie powstaje. Pole ma `required` i `min=1`, więc przy pustym polu, `0` i `-1` przeglądarka zatrzymuje wysyłkę własnym dymkiem (np. „Wartość nie może być mniejsza niż 1.”) — to wynik poprawny. Liczbę większą od dostępnej przeglądarka przepuszcza, a serwer odpowiada: „Brak wystarczającej liczby wolnych miejsc. Dostępne: N.”
- **Komunikaty serwera dla pustego pola, 0 i −1:** w konsoli przeglądarki (Chrome: Cmd+Opt+J) wpisz `document.querySelector('form').noValidate = true` i wyślij ponownie: „Podaj liczbę miejsc.” / „Podaj liczbę miejsc większą od zera.”
- ☐ OK ☐ Błąd

### B3. Seans pełny i rozpoczęty
- **Kroki:** 1. W repertuarze znajdź seans z napisem „Brak wolnych miejsc” i otwórz film. 2. Otwórz ręcznie `http://127.0.0.1:8000/rezerwacje/seans/<id pełnego seansu>/`. 3. Dla seansu rozpoczętego (z A3, krok 5) otwórz `http://127.0.0.1:8000/rezerwacje/seans/<id>/`.
- **ID pełnego seansu:** w drugim terminalu (tylko odczyt):
  ```bash
  python manage.py shell -c "from django.db.models import F; from repertoire.models import Seans; from repertoire.zajetosc import wyrazenie_zajetych_miejsc as z; [print(s.pk, s.czas_rozpoczecia, s.film.tytul) for s in Seans.objects.annotate(zaj=z()).filter(zaj__gte=F('ilosc_miejsc'), film__czy_archiwum=False).select_related('film').order_by('czas_rozpoczecia')]"
  ```
  Albo przez API: `http://127.0.0.1:8000/api/v1/screenings/?date=<RRRR-MM-DD>` i seans z `"available_seats": 0`; ID jest w polu `id`.
- **Oczekiwane:** Strona filmu nie ma odnośnika „Zarezerwuj” przy pełnym seansie. Formularz pełnego seansu: „Brak wolnych miejsc.” bez pola liczby. Rozpoczęty: „Ten seans już się rozpoczął. Rezerwacja nie jest możliwa.” bez formularza.
- ☐ OK ☐ Błąd

### B4. Cudze potwierdzenie
- **Warunki:** rezerwacja `testowyuser` z P6 (zanotuj `<pk>`), konto `testowyuser2` z P2.
- **Kroki:** 1. Zaloguj się jako `testowyuser2`. 2. Otwórz `/rezerwacje/<pk>/potwierdzenie/`. 3. Otwórz „Moje rezerwacje”.
- **Oczekiwane:** Potwierdzenie cudzej rezerwacji: 404. Lista `testowyuser2` nie zawiera rezerwacji `testowyuser`. Uwaga: lista własnych rezerwacji jest pod `http://127.0.0.1:8000/konto/rezerwacje/`; sam adres `/rezerwacje` nie ma strony i daje 404.
- ☐ OK ☐ Błąd

### B5. Błędna data w repertuarze
- **Kroki:** Otwórz `/repertuar/?date=9999-12-31`, potem `/repertuar/?date=abc`.
- **Oczekiwane:** Błąd przy polu daty („Podaj datę z lat 1900–2999.” / „Podaj datę w formacie RRRR-MM-DD.”), lista seansów nie jest pokazana, strona się nie wywraca.
- ☐ OK ☐ Błąd

### B6. Film archiwalny i nieistniejący
- **Warunki:** film archiwalny z seedera (ID z Admina, filtr „czy archiwum”).
- **Kroki:** 1. Otwórz `http://127.0.0.1:8000/filmy/<id archiwalnego>/` jako gość i jako `testowyadmin`. 2. Otwórz `http://127.0.0.1:8000/filmy/999999/`.
- **ID filmu archiwalnego:** w drugim terminalu (tylko odczyt):
  ```bash
  python manage.py shell -c "from catalog.models import Film; [print(f.pk, f.tytul) for f in Film.objects.filter(czy_archiwum=True)]"
  ```
- **Oczekiwane:** 404 w obu przypadkach, także dla administratora.
- ☐ OK ☐ Błąd

### B7. Wylogowanie tylko przez POST
- **Kroki:** Wpisz w przeglądarce `/konto/wylogowanie/` (GET).
- **Oczekiwane:** 405; użytkownik pozostaje zalogowany.
- ☐ OK ☐ Błąd

## 3. Panel administracyjny (`testowyadmin`)

### A1. Katalog: wyszukiwanie, filtry, kolumny, inline'y
- **Kroki:** 1. Zaloguj się na `/admin/`. 2. Otwórz „Filmy”: użyj wyszukiwarki i filtrów. 3. Otwórz dowolny film. 4. Dodaj film `TEST Film`: opis, data premiery, czas trwania 100, bez plakatu; w inline'ach przypisz aktora, reżysera i dwa gatunki.
- **Oczekiwane:** Lista ma wyszukiwarkę, filtry i własne kolumny; po 10 pozycji na stronę. Edycja filmu ma inline'y obsady, reżyserów i gatunków. W menu nie ma osobnej pozycji „Gatunki”. Film bez plakatu zapisuje się.
- ☐ OK ☐ Błąd

### A2. Walidacja plakatu
- **Kroki:** W `TEST Film` wgraj kolejno: plik tekstowy przemianowany na `.jpg`, obraz większy niż 5 MB, poprawny JPEG lub PNG.
- **Oczekiwane:** Plik tekstowy z rozszerzeniem `.jpg` zatrzymuje już wbudowany `ImageField` Django: „Prześlij poprawny plik graficzny. Przesłany plik albo nie jest grafiką lub jest uszkodzony.” Za duży obraz: „Plik jest za duży. Maksymalny rozmiar to 5 MB.” (walidator KinoManii). Poprawny plik zapisuje się, plakat pojawia się na `/filmy/<id>/`.
- ☐ OK ☐ Błąd

### A3. Seans, cena i kolizja sali
- **Kroki:** Używaj daty za 10 dni (dzień D), poza 5-dniowym oknem seedera, żeby nie trafić na jego pokazy. Godzinę wpisuj ręcznie w polu (np. `12:00`); widżet zegara w Adminie ma tylko skróty („Teraz”, „Północ”, „Południe”…). 1. „Seanse” → dodaj seans `TEST Film`, sala 1, D 12:00, pojemność 5, cena `24,99`. 2. Dodaj drugi seans `TEST Film`, sala 1, D 13:00. 3. Zmień salę drugiego na 2 i zapisz. 4. Dodaj trzeci seans w sali 1 dokładnie o końcu pierwszego (D 13:40, bo film trwa 100 min). 5. Dodaj seans rozpoczęty: sala 3, dziś, godzina sprzed ok. 30 minut (do B3).
- **Oczekiwane:** Lista pokazuje koniec, zajęte miejsca i cenę `24,99 zł`. Krok 2 odrzucony: „Pokaz w sali 1 koliduje z: …”. Krok 3 (inna sala) i krok 4 (start w chwili końca) przechodzą. Seans z ceną `0,00` wyświetla się jako `Free`.
- ☐ OK ☐ Błąd

### A4. Ochrona pojemności
- **Warunki:** jako `testowyuser` zarezerwuj 3 miejsca na seans z A3 krok 1 (pojemność 5).
- **Kroki:** W Adminie zmień pojemność tego seansu na 2, potem na 3.
- **Oczekiwane:** 2 odrzucone: „Nie można ustawić pojemności na 2. Na ten seans zarezerwowano już 3 miejsca.” 3 (równa zajętości) zapisuje się.
- ☐ OK ☐ Błąd

### A5. Archiwizacja filmu
- **Kroki:** 1. W `TEST Film` zaznacz „czy archiwum” i zapisz. 2. Odznacz i zapisz.
- **Oczekiwane:** Krok 1 odrzucony: „Film ma trwające lub przyszłe pokazy: …”. Dla filmu bez trwających i przyszłych pokazów archiwizacja przechodzi, a film znika z repertuaru, strony filmu (404) i API.
- ☐ OK ☐ Błąd

### A6. Anulowanie rezerwacji
- **Kroki:** 1. „Rezerwacje”: wyszukaj `testowyuser`, użyj filtra statusu. 2. Otwórz rezerwację z A4 i kliknij „Anuluj”. 3. Otwórz ją ponownie. 4. Jako `testowyuser` otwórz „Moje rezerwacje” i formularz tego seansu.
- **Oczekiwane:** Komunikat „Rezerwacja została anulowana.”; status „anulowana”, rekord zostaje. Przy anulowanej rezerwacji nie ma przycisku „Anuluj”. Na liście widza rezerwacja ma status „anulowana”, a miejsca wracają do puli (dostępnych jest o 3 więcej).
- ☐ OK ☐ Błąd

### A7. Brak dodawania, edycji i usuwania rezerwacji
- **Kroki:** Na liście i w szczegółach rezerwacji poszukaj przycisków „Dodaj”, „Zapisz”, „Usuń” i akcji zbiorczych. Otwórz ręcznie `/admin/reservations/rezerwacja/add/` i `/admin/reservations/rezerwacja/<pk>/delete/`.
- **Oczekiwane:** Brak tych przycisków i akcji; pola rezerwacji tylko do odczytu. Adresy dodawania i usuwania odmawiają (403).
- ☐ OK ☐ Błąd

## 4. API (bez logowania)

Adresy otwieraj w przeglądarce albo przez `curl`. ID seansu i gatunku w przykładach to wartości przykładowe — weź je z odpowiedzi API1 albo z listy gatunków na `http://127.0.0.1:8000/repertuar/`.

| ID | Żądanie | Oczekiwany wynik | Wynik |
|---|---|---|---|
| API1 | `http://127.0.0.1:8000/api/v1/screenings/` oraz `http://127.0.0.1:8000/api/v1/screenings/?page=2` | `200`, JSON `count`, `next`, `previous`, `results` (max 20); element ma `room_number`, `movie.genres` jako `{id, name}`, `price_in_grosze`, `currency: "PLN"`, `available_seats`, `bookable`. | ☐ OK ☐ Błąd |
| API2 | `http://127.0.0.1:8000/api/v1/screenings/?available_only=true`, `http://127.0.0.1:8000/api/v1/screenings/?search=a`, `http://127.0.0.1:8000/api/v1/screenings/?genre=1&date=<RRRR-MM-DD>`, `http://127.0.0.1:8000/api/v1/screenings/?genre=999999` | Wyniki zawężone; filtry łączą się przez AND. `genre=999999` → `200` i `{"count":0,"next":null,"previous":null,"results":[]}`. | ☐ OK ☐ Błąd |
| API3 | `http://127.0.0.1:8000/api/v1/screenings/?date=abc`, `http://127.0.0.1:8000/api/v1/screenings/?genre=0`, `http://127.0.0.1:8000/api/v1/screenings/?genre=1&genre=2`, `http://127.0.0.1:8000/api/v1/screenings/?page=999` | `400`, `{"error": {"code": "invalid_query", "message": …, "details": {…}}}` | ☐ OK ☐ Błąd |
| API4 | `http://127.0.0.1:8000/api/v1/screenings/<id>/` (ID z API1) | `200`; `movie` ma `description`, `release_date`, `actors`, `directors`, `trailer_url` (`null`, gdy brak). | ☐ OK ☐ Błąd |
| API5 | `http://127.0.0.1:8000/api/v1/screenings/0/`, `http://127.0.0.1:8000/api/v1/screenings/abc/`, `http://127.0.0.1:8000/api/v1/screenings/999999/`, seans filmu archiwalnego (ID z Admina → Seanse) | `404`, `{"error": {"code": "not_found", "message": "Nie znaleziono zasobu."}}` bez `details`. | ☐ OK ☐ Błąd |
| API6 | `curl -i -X POST http://127.0.0.1:8000/api/v1/screenings/` i `curl -i -X POST http://127.0.0.1:8000/api/v1/screenings/<id>/` | `405`, kod `method_not_allowed`. | ☐ OK ☐ Błąd |
| API7 | `http://127.0.0.1:8000/api/docs/` (Swagger UI, wymaga internetu) i `curl http://127.0.0.1:8000/api/schema/` | Swagger pokazuje oba endpointy z parametrami i błędami; „Try it out” działa. Schemat zwraca YAML (opis części poniżej tabeli). | ☐ OK ☐ Błąd |

**Jak czytać `/api/schema/`.** Plik ma trzy części: `info` (nazwa, wersja, jedno zdanie o API), `paths` (dwa endpointy GET z parametrami i odpowiedziami 200/400/404/405/500 z przykładami) oraz `components/schemas` (definicje obiektów, do których prowadzą `$ref`). W `components` są dane — `KopertaListy` (paginacja) → `SeansListy` → `FilmListy`, `Gatunek`, `Osoba`; szczegóły: `SeansSzczegoly`, `FilmSzczegoly` — oraz koperty błędów `Blad*`/`Tresc*` z typami `*CodeEnum`, które wiążą kod HTTP ze stałą wartością `code`. Host `testserver` w przykładach `poster_url` to tylko przykład; prawdziwe odpowiedzi mają adres serwera.

## 5. Generator danych

### S1. Idempotencja `seed_db`
- **Kroki:** 1. Zanotuj w Adminie liczbę filmów. 2. Uruchom `python manage.py seed_db` drugi raz. 3. Sprawdź liczbę filmów i obecność `TEST Film`.
- **Oczekiwane:** Liczba filmów seedera się nie zmienia (19, w tym 3 archiwalne); `TEST Film` i rezerwacje `testowyuser` zostają.
- ☐ OK ☐ Błąd

### S2. Reset wymaga potwierdzenia
- **Kroki:** `python manage.py seed_db --reset` (bez `--yes`).
- **Oczekiwane:** Komenda odmawia i nic nie usuwa.
- ☐ OK ☐ Błąd

## 6. Kontrola końcowa

- `python manage.py test` → 319/319, bez śladów błędów w wyjściu.
- Konta `testowyuser` i `testowyadmin` logują się na stronach i (admin) w `/admin/`.

## 7. Sprzątanie przed prezentacją (opcjonalne)

Wariant ręczny: w Adminie usuń seanse `TEST Film` (rezerwacje usuną się kaskadowo), potem sam film.

Wariant pełny: `python manage.py seed_db --reset --yes` przywraca czysty zestaw seedera. **Zostają konta Django** (`testowyuser`, `testowyadmin`, `testowyuser2`) i słownik gatunków. Znikają wszystkie dane domenowe, także `TEST Film` i rezerwacje kont testowych. Komenda wypisuje nazwę bazy — sprawdź, że to Twoja lokalna baza.
