# KinoMania — plan bazy danych KinoManii

## 1. Cel i źródła

Dokument opisuje modele, relacje, ograniczenia, indeksy oraz zasady transakcyjne dla zatwierdzonego MVP.

Źródłem wymagań jest finalny PRD i zatwierdzone decyzje użytkownika. Rekomendacje techniczne oznaczam jako niezatwierdzone propozycje do rozważenia podczas implementacji. Plan nie zmienia ERD ani zakresu MVP.

## 2. Aplikacje i modele

### `catalog`

- **`Film`** — tytuł, opis, data premiery, czas trwania w minutach, opcjonalny plakat, opcjonalny URL zwiastuna i czy_archiwum (domyślnie False).
- **`Aktor`** — imię i nazwisko oraz opcjonalne zdjęcie.
- **`Rezyser`** — imię i nazwisko oraz opcjonalne zdjęcie.
- **`Gatunek`** — nazwa gatunku.

Relacje `Film–Aktor`, `Film–Rezyser` i `Film–Gatunek` są typu ManyToMany. Django tworzy dla nich automatyczne tabele łącznikowe. Nie dodajemy osobnych modeli łącznikowych ani dodatkowych pól relacji.

### `repertoire`

- **`Seans`** — film, czas rozpoczęcia, numer sali 1/2/3, pojemność w miejscach i cena w całkowitej liczbie groszy.
- Seans należy do jednego filmu; film może mieć wiele seansów.
- Godzina zakończenia jest wyliczana z czasu rozpoczęcia i czasu trwania filmu. Nie jest przechowywana jako osobne pole.

### `reservations`

- **`Rezerwacja`** — seans, użytkownik, liczba miejsc, status i `czas_utworzenia`.
- Rezerwacja należy do jednego seansu i jednego użytkownika; seans i użytkownik mogą mieć wiele rezerwacji.
- Model nie przechowuje kopii ceny. Kwota jest obliczana z aktualnej ceny seansu i liczby miejsc.
- `czas_utworzenia` jest czasem utworzenia rezerwacji i jest ustawiane automatycznie przy pierwszym zapisie (decyzja z 19 listopada 2026). Starsze rekordy dostają datę z migracji `reservations.0003`. Indeksu na tym polu nie ma.

### `accounts` i Django Auth

Nie tworzymy własnego modelu użytkownika. Rezerwacja odnosi się do domyślnego modelu Django Auth przez `settings.AUTH_USER_MODEL`.

## 3. Pola i walidacja danych

PRD określa poniższe wymagania:

| Model i pole | Wymaganie |
|---|---|
| `Film.czas_trwania_minut` | Dodatnia liczba całkowita. |
| `Film.plakat` | Opcjonalny plik JPEG/PNG do 5 000 000 bajtów włącznie. |
| `Film.zwiastun_url` | Opcjonalny. |
| `Aktor.zdjecie`, `Rezyser.zdjecie` | Opcjonalne zdjęcia JPEG/PNG do 5 000 000 bajtów włącznie. |
| `Seans.cena_grosze` | Liczba całkowita wyrażająca cenę w groszach. |
| `Rezerwacja.ilosc_miejsc` | Dodatnia liczba całkowita. |
| `Rezerwacja.status` | Jedna z wartości: `potwierdzona`, `anulowana`. |
| `Rezerwacja.czas_utworzenia` | Czas utworzenia rezerwacji, ustawiany automatycznie. Starsze rekordy mają datę z migracji `reservations.0003`. |

Film.opis jest wymagany. Seans.ilosc_miejsc wynosi co najmniej 1, cena_grosze co najmniej 0. Pozostałe długości tekstów dobrać podczas implementacji.

## 4. Ograniczenia i spójność danych

### Wymagania zatwierdzone

- Plakat filmowy i zdjęcia aktora/reżysera są opcjonalne. Brak pliku oznacza jedną wspólną grafikę zastępczą dołączoną jako plik statyczny. Każdy przesłany plik musi być poprawnym JPEG lub PNG do 5 000 000 bajtów włącznie. Błąd jest wyświetlany przy polu.
- Zamknięty słownik 13 gatunków o dokładnej, unikalnej pisowni obejmuje Akcja, Animacja, Dokumentalny, Dramat, Familijny, Fantasy, Horror, Komedia, Kryminał, Przygodowy, Romans, Science fiction i Thriller. Jest dostępny po migracjach na pustej bazie przed seedem. Admin i superuser zmieniają tylko przypisania filmu przez inline.
- Film z dowolnym seansem, także zakończonym, jest chroniony przez PROTECT. Usunięcie seansu lub konta usuwa powiązane rezerwacje przez CASCADE, dla obu statusów i także przyszłych pokazów.
- Seans.numer_sali przyjmuje 1, 2 lub 3. W jednej sali pokazy nie mogą się nakładać, wspólny moment końca i początku jest dozwolony. Różne sale mogą grać równolegle. Kontrola obejmuje dodanie seansu, zmianę jego filmu, godziny lub sali oraz zmianę czasu trwania filmu dla wszystkich jego pokazów. Zapis powodujący kolizję jest odrzucany ze wskazaniem pokazów. Reguła obowiązuje także przy równoczesnych zapisach. Zatwierdzony mechanizm synchronizacji to transakcyjna blokada doradcza PostgreSQL (`pg_advisory_xact_lock`) brana na początku transakcji zapisu harmonogramu, przed sprawdzeniem nakładania. Godzina końca jest wyliczana, więc ograniczenie wykluczające w bazie odpada, a pusta sala nie ma wiersza do `select_for_update()`. Zmiana czasu trwania filmu może dotyczyć seansów w wielu salach, dlatego plan K06B może użyć jednego stałego, opisanego klucza dla całego harmonogramu zamiast klucza na salę. Poprawność sprawdza TransactionTestCase na PostgreSQL, także dla dwóch nowych seansów w początkowo pustej sali.
- Film.czy_archiwum ma domyślnie False. Archiwizacja jest możliwa tylko bez trwających i przyszłych seansów, zachowuje historię i może być cofnięta. Nowy pokaz wymaga przywrócenia filmu. Publiczne listy i wyszukiwanie HTML/API zawsze wykluczają archiwum, także dla administratora i daty przeszłej. Szczegóły filmu oraz API seansu archiwalnego filmu zwracają 404. Właściciel nadal widzi swoją rezerwację z tytułem i terminem.
- Administrator korzysta z tego samego konta na stronach kina i w Django Admin. Na stronie rezerwuje dla siebie i widzi tylko własne rezerwacje. W Adminie przegląda i anuluje całe rezerwacje wszystkich użytkowników, zachowując rekord i liczbę miejsc. Panel blokuje tworzenie rezerwacji, edycję danych i liczby miejsc, przywracanie potwierdzenia oraz bezpośrednie usuwanie. Techniczny superuser podlega tym samym ograniczeniom domenowym.
- Jedna osoba może mieć kilka odrębnych rezerwacji na seans. Anulowanie całej wybranej rezerwacji zwalnia jej miejsca tylko raz i nie zmienia pozostałych.

- Rezerwacja może obejmować wyłącznie dodatnią liczbę miejsc.
- Zajętość seansu stanowi suma miejsc z rezerwacji o statusie `potwierdzona`.
- Rezerwacje `anulowana` nie zajmują miejsc.
- Liczba dostępnych miejsc nie może być ujemna.
- Administrator nie może zmniejszyć pojemności seansu poniżej liczby miejsc zajętych przez potwierdzone rezerwacje.
- Status nowej rezerwacji to `potwierdzona`.
- Anulowanie przez administratora zwalnia miejsca.
- Cena rezerwacji jest wyliczana z bieżącej ceny seansu; nie zapisujemy historycznej kopii ceny.

### Rekomendacje do rozważenia podczas implementacji

- Zastosować walidację serwerową i ograniczenia bazy tam, gdzie można bezpośrednio wyrazić niezmiennik, np. dodatniość liczby miejsc w rezerwacji.
- Nie dodawać pól audytowych ani kopii danych, których PRD nie wymaga. Wyjątkiem jest `Rezerwacja.czas_utworzenia`, dopisane do PRD §5 decyzją z 19 listopada 2026.

## 5. Indeksy

PRD wymaga filtrowania, sortowania i unikania N+1, ale nie narzuca konkretnych indeksów.

**Rekomendowane kandydatury do weryfikacji podczas implementacji:**

- indeks na czasie rozpoczęcia seansu, używany przy filtrowaniu po dacie i sortowaniu;
- indeks dla rezerwacji po seansie i statusie, używany przy obliczaniu zajętości;
- indeks dla rezerwacji po użytkowniku, używany na stronie „Moje rezerwacje”.

Nie dodawać indeksów bez związku z zapytaniami MVP. W szczególności indeks dla wyszukiwania po tytule należy dobrać dopiero do faktycznej metody wyszukiwania; zwykły indeks może nie przyspieszyć wyszukiwania fragmentu tekstu.

## 6. Zasady transakcyjne rezerwacji

Proces utworzenia rezerwacji musi działać na PostgreSQL w transakcji:

1. Rozpocząć transakcję.
2. Pobrać rekord seansu i zablokować go przez `select_for_update()`.
3. Ponownie sprawdzić, czy seans jeszcze się nie rozpoczął.
4. Obliczyć zajętość jako sumę miejsc z rezerwacji potwierdzonych.
5. Sprawdzić, czy liczba żądanych miejsc nie przekracza dostępności.
6. Utworzyć rezerwację ze statusem `potwierdzona`.
7. Zatwierdzić transakcję.

Blokada rekordu seansu serializuje równoczesne próby rezerwacji tego samego seansu i zapobiega przekroczeniu pojemności.

Zmiana pojemności musi działać w jednej transakcji PostgreSQL. Najpierw blokuje ten sam rekord Seans przez SELECT FOR UPDATE, następnie liczy miejsca potwierdzonych rezerwacji. Pojemność wynosi co najmniej 1 i co najmniej tę sumę. Blokada trwa do końca transakcji. Tworzenie rezerwacji korzysta z istniejącej logiki blokady i zajętości z K06.

### Wymagania PRD dla `seed_db`

- Zwykłe `python manage.py seed_db` tworzy lub aktualizuje stały zestaw danych testowych. Ponowne uruchomienie nie tworzy duplikatów.
- `python manage.py seed_db --reset --yes` usuwa dane domenowe KinoManii, w tym rekordy dodane ręcznie w Adminie, a następnie tworzy zestaw od nowa.
- Tryb resetowania zachowuje konta Django Auth, w tym konto administratora. Jest przeznaczony wyłącznie do lokalnego środowiska developerskiego.
- Zestaw danych pozwala sprawdzić relacje, filtry, paginację — w tym przejście na drugą stronę — oraz seanse pełne i z dostępnymi miejscami.
- Seeder używa Fakera i stałego słownika, wszystkich trzech sal, poprawnego harmonogramu z pokazami równoległymi w różnych salach, filmów z plakatem i bez oraz archiwum wyłącznie z zakończonymi seansami. Plakaty są lokalnymi JPEG/PNG. Po resecie pełny słownik pozostaje dostępny.
- Jeden sprawdzany zestaw filtrów obejmuje co najmniej 13 widocznych filmów dla HTML i 21 seansów dla API. Lokalną bazę można wyczyścić przy wdrażaniu poprawek, bez scalania dawnych wariantów gatunków.

## 7. Testy bazy danych

Plan testów powinien obejmować:

- relacje FK i ManyToMany oraz tabele łącznikowe;
- walidację dodatniego czasu trwania i liczby miejsc w rezerwacji;
- opcjonalne pliki, grafikę zastępczą oraz granice 5 000 000 i 5 000 001 bajtów;
- słownik po migracjach i resecie, archiwizację, reguły usuwania, harmonogram i równoczesne zapisy;
- wyścig rezerwacji ze zmniejszeniem pojemności oraz dwie rezerwacje tej samej osoby;
- wartości statusów rezerwacji;
- obliczanie zajętości wyłącznie z rezerwacji potwierdzonych;
- zwalnianie miejsc po anulowaniu przez administratora;
- blokowanie zmniejszenia pojemności poniżej aktualnej zajętości;
- brak zapisu kopii ceny i obliczanie kwoty z bieżącej ceny seansu;
- test współbieżności na PostgreSQL z `TransactionTestCase`.

## 8. Kryteria akceptacji

- Modele i relacje odpowiadają ERD oraz PRD; nie dodano modeli `Sala` ani `Miejsce`.
- Użytkownik pochodzi z domyślnego Django Auth.
- Django tworzy automatyczne tabele łącznikowe dla relacji ManyToMany.
- Godzina zakończenia seansu i kwota rezerwacji są wyliczane, a nie utrwalane jako dodatkowe pola.
- Reguły dostępności i blokowania pojemności są uwzględnione.
- Indeksy i szczegóły niewskazane przez PRD są jawnie oznaczone jako rekomendacje lub decyzje do podjęcia w implementacji.
