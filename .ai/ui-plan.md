# KinoMania — mapa interfejsu KinoManii

## 1. Cel i źródła

Dokument opisuje strony, przepływy użytkowników i odpowiedzialności widoków, formularzy oraz szablonów. Źródłem wymagań jest finalny PRD. Dokładny projekt wizualny i design system nie są zatwierdzone.

## 2. Strony i dostęp

| Strona | Dostęp i odpowiedzialność |
|---|---|
| Strona główna | Publiczna; przedstawia kino i prowadzi do repertuaru. |
| Repertuar | Publiczny; wyszukiwanie i filtry, karty filmów/seansów oraz paginacja. |
| Szczegóły filmu | Publiczna; informacje o filmie, plakat, gatunki, obsada, reżyserzy, opcjonalny zwiastun i powiązane seanse. |
| Formularz rezerwacji | Wymaga zalogowania; pozwala wybrać dodatnią liczbę miejsc na przyszły seans. |
| Potwierdzenie rezerwacji | Pokazuje wynik rezerwacji, w tym liczbę miejsc i kwotę wyliczoną z aktualnej ceny seansu. |
| Moje rezerwacje | Wymaga zalogowania; pokazuje wyłącznie rezerwacje bieżącego użytkownika. Nie umożliwia ich anulowania. |
| Rejestracja | Publiczna; tworzy konto przez Django Auth. |
| Logowanie | Publiczne; loguje użytkownika i obsługuje bezpieczny powrót przez `next`. |
| Wylogowanie | Dostępne dla zalogowanego użytkownika; korzysta z Django Auth. |
| Django Admin | Dostępny wyłącznie dla uprawnionego personelu; umożliwia ręczne zarządzanie katalogiem, seansami, obrazami i rezerwacjami. |

PRD nie wymaga osobnej strony katalogu filmów. Karty filmów i repertuar stanowią sposób przeglądania katalogu; szczegóły filmu są dostępne z odpowiednich kart.

## 3. Główne przepływy

- Gość przechodzi ze strony głównej do repertuaru, używa filtrów, a następnie otwiera szczegóły filmu lub seansu.
- Pełny albo rozpoczęty seans może być widoczny, ale nie oferuje aktywnej możliwości rezerwacji.
- Gość rozpoczynający rezerwację trafia do logowania z parametrem `next`. Po zalogowaniu wraca do kontekstu wybranego seansu i samodzielnie składa rezerwację.
- Zalogowany użytkownik wybiera liczbę miejsc. Serwer ponownie sprawdza czas seansu i dostępność podczas zapisu.
- Po udanej rezerwacji użytkownik widzi potwierdzenie, a później może znaleźć rezerwację na stronie „Moje rezerwacje”.
- Użytkownik nie anuluje rezerwacji. Anulowanie wykonuje uprawniony administrator w Django Admin.

## 4. Repertuar i stany interfejsu

Repertuar udostępnia filtry określone w PRD: datę, wyszukiwanie tytułu, gatunek, dostępność oraz minimalny i maksymalny czas trwania. HTML-owa strona repertuaru pokazuje 12 kart na stronę. Zmiana strony zachowuje wybrane filtry.

Interfejs powinien pokazać:

- stan pustych wyników;
- aktywne filtry i ich wartości;
- błędy walidacji formularzy;
- komunikaty po udanej rezerwacji lub innym działaniu;
- seans rozpoczęty lub pełny jako widoczny, ale niemożliwy do zarezerwowania;
- błąd zapisu rezerwacji, jeśli dostępność zmieniła się przed zatwierdzeniem.

Komunikaty systemowe korzystają z Django Messages zgodnie z PRD.

## 5. Odpowiedzialności warstw

- **Widoki** odpowiadają za dostęp do stron, pobieranie danych i przekazanie formularzy do właściwej logiki.
- **Formularze** walidują dane wejściowe i przekazują błędy do szablonów.
- **Wspólna logika rezerwacji** sprawdza reguły biznesowe i zapisuje rezerwację transakcyjnie; widok nie powiela kontroli dostępności.
- **Szablony Django** prezentują dane, błędy, komunikaty, nawigację oraz formularze z ochroną CSRF.
- **Django Admin** pozostaje panelem administracyjnym dla uprawnionego personelu. Umożliwia ręczne zarządzanie katalogiem, seansami, obrazami i rezerwacjami; zapewnia `search_fields`, `list_filter`, inline’y do powiązanych rekordów oraz czytelne `list_display` z własnymi metodami wyświetlającymi dane, zdefiniowanymi w `ModelAdmin` lub modelu. Administrator może anulować rezerwację, a walidacja blokuje zmniejszenie pojemności seansu poniżej liczby miejsc zajętych przez potwierdzone rezerwacje.

## 6. Wymagania wizualne i dostępność

Interfejs jest po polsku i responsywny na telefonie oraz komputerze. Ceny są prezentowane w PLN, a godziny w strefie `Europe/Warsaw`. Formularze mają czytelne etykiety i błędy, a obrazy tekst alternatywny. PRD wymaga podstawowej dostępności, ale nie deklaruje pełnej zgodności z WCAG.

Wybór kolorów, typografii, frameworka CSS i szczegółowego układu pozostaje do decyzji podczas implementacji. Nie należy przedstawiać żadnego design systemu jako zatwierdzonego.

## 7. Kryteria akceptacji planu UI

- Gość może przeglądać repertuar, filmy i szczegóły bez logowania.
- Rezerwacja i „Moje rezerwacje” wymagają logowania.
- Po logowaniu użytkownik może wrócić do wybranego seansu.
- Zalogowany użytkownik widzi wyłącznie własne rezerwacje i nie może ich anulować.
- Seanse pełne lub rozpoczęte nie oferują aktywnej rezerwacji.
- Filtry zachowują wartości podczas paginacji; formularze pokazują błędy i komunikaty.
- Django Admin jest dostępny wyłącznie dla uprawnionego personelu i umożliwia ręczne zarządzanie katalogiem, seansami, obrazami oraz rezerwacjami.
- Admin udostępnia `search_fields`, `list_filter`, inline’y i czytelne `list_display` zawierające własne metody wyświetlające dane.
- Uprawniony administrator może anulować rezerwację.
- Admin blokuje zmniejszenie pojemności seansu poniżej liczby miejsc zajętych przez potwierdzone rezerwacje.
- Plan nie narzuca niezatwierdzonego projektu wizualnego ani osobnej aplikacji frontendowej.
