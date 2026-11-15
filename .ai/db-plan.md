# KinoMania — plan bazy danych KinoManii

## 1. Cel i źródła

Dokument opisuje modele, relacje, ograniczenia, indeksy oraz zasady transakcyjne dla zatwierdzonego MVP.

Źródłem wymagań jest finalny PRD i zatwierdzone decyzje użytkownika. Rekomendacje techniczne oznaczam jako niezatwierdzone propozycje do rozważenia podczas implementacji. Plan nie zmienia ERD ani zakresu MVP.

## 2. Aplikacje i modele

### `catalog`

- **`Film`** — tytuł, opis, data premiery, czas trwania w minutach, wymagany plakat i opcjonalny URL zwiastuna.
- **`Aktor`** — imię i nazwisko oraz opcjonalne zdjęcie.
- **`Rezyser`** — imię i nazwisko oraz opcjonalne zdjęcie.
- **`Gatunek`** — nazwa gatunku.

Relacje `Film–Aktor`, `Film–Rezyser` i `Film–Gatunek` są typu ManyToMany. Django tworzy dla nich automatyczne tabele łącznikowe. Nie dodajemy osobnych modeli łącznikowych ani dodatkowych pól relacji.

### `repertoire`

- **`Seans`** — film, czas rozpoczęcia, pojemność w miejscach i cena w całkowitej liczbie groszy.
- Seans należy do jednego filmu; film może mieć wiele seansów.
- Godzina zakończenia jest wyliczana z czasu rozpoczęcia i czasu trwania filmu. Nie jest przechowywana jako osobne pole.

### `reservations`

- **`Rezerwacja`** — seans, użytkownik, liczba miejsc i status.
- Rezerwacja należy do jednego seansu i jednego użytkownika; seans i użytkownik mogą mieć wiele rezerwacji.
- Model nie przechowuje kopii ceny. Kwota jest obliczana z aktualnej ceny seansu i liczby miejsc.

### `accounts` i Django Auth

Nie tworzymy własnego modelu użytkownika. Rezerwacja odnosi się do domyślnego modelu Django Auth przez `settings.AUTH_USER_MODEL`.

## 3. Pola i walidacja danych

PRD określa poniższe wymagania:

| Model i pole | Wymaganie |
|---|---|
| `Film.czas_trwania_minut` | Dodatnia liczba całkowita. |
| `Film.plakat` | Wymagany obraz; JPEG lub PNG; maksymalnie 5 MB. |
| `Film.zwiastun_url` | Opcjonalny. |
| `Aktor.zdjecie`, `Rezyser.zdjecie` | Opcjonalne obrazy; jeśli podano obraz, obowiązuje limit JPEG/PNG i 5 MB. |
| `Seans.cena_grosze` | Liczba całkowita wyrażająca cenę w groszach. |
| `Rezerwacja.ilosc_miejsc` | Dodatnia liczba całkowita. |
| `Rezerwacja.status` | Jedna z wartości: `potwierdzona`, `anulowana`. |

Pozostałe typy pól, długości tekstów, dopuszczalność pustego opisu i ograniczenia unikalności nie są szczegółowo określone w PRD. Należy dobrać je podczas implementacji i nie przedstawiać jako zatwierdzonych decyzji.

## 4. Ograniczenia i spójność danych

### Wymagania zatwierdzone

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
- Rozstrzygnąć zachowanie przy usuwaniu filmu, seansu lub użytkownika powiązanego z rezerwacjami. **Rekomendacja:** chronić przed przypadkowym usunięciem filmu z seansami i seansu z rezerwacjami; konkretne `on_delete` dobrać do zaakceptowanej obsługi Admina.
- Ustalić, czy nazwy gatunków mają być unikalne. PRD nie narzuca unikalności nazw filmów, aktorów ani reżyserów.
- Nie dodawać pól audytowych ani kopii danych, których PRD nie wymaga.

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

Zmiana statusu rezerwacji na `anulowana` przez administratora zwalnia miejsca. Aktualizacja pojemności w Adminie musi ponownie sprawdzić liczbę zajętych miejsc przed zapisem. **Rekomendacja techniczna:** wykonać sprawdzenie i zmianę pojemności w transakcji oraz blokować ten sam rekord seansu, aby aktualizacja nie ścigała się z nową rezerwacją.

### Wymagania PRD dla `seed_db`

- Zwykłe `python manage.py seed_db` tworzy lub aktualizuje stały zestaw danych testowych. Ponowne uruchomienie nie tworzy duplikatów.
- `python manage.py seed_db --reset --yes` usuwa dane domenowe KinoManii, w tym rekordy dodane ręcznie w Adminie, a następnie tworzy zestaw od nowa.
- Tryb resetowania zachowuje konta Django Auth, w tym konto administratora. Jest przeznaczony wyłącznie do lokalnego środowiska developerskiego.
- Zestaw danych pozwala sprawdzić relacje, filtry, paginację — w tym przejście na drugą stronę — oraz seanse pełne i z dostępnymi miejscami.
- Wymagane plakaty seeder dostarcza jako lokalne pliki JPEG lub PNG.

## 7. Testy bazy danych

Plan testów powinien obejmować:

- relacje FK i ManyToMany oraz tabele łącznikowe;
- walidację dodatniego czasu trwania i liczby miejsc w rezerwacji;
- wymagany plakat, formaty JPEG/PNG i limit 5 MB;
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
