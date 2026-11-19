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
| Moje rezerwacje | Wymaga zalogowania; pokazuje wyłącznie rezerwacje bieżącego użytkownika pod `/konto/rezerwacje/`. Nie umożliwia ich anulowania. |
| Rejestracja | Publiczna; tworzy konto przez Django Auth. |
| Logowanie | Publiczne; loguje użytkownika i obsługuje bezpieczny powrót przez `next`. |
| Wylogowanie | Dostępne dla zalogowanego użytkownika; korzysta z Django Auth. |
| Django Admin | Dostępny wyłącznie dla administratora; umożliwia zarządzanie katalogiem i seansami oraz przeglądanie i anulowanie całych rezerwacji. |

PRD nie wymaga osobnej strony katalogu filmów. Karty filmów i repertuar stanowią sposób przeglądania katalogu; szczegóły filmu są dostępne z odpowiednich kart.

Administrator korzysta z tego samego konta na stronach kina i w Django Admin. Na stronie rezerwuje dla siebie i widzi tylko własne rezerwacje. W Adminie przegląda i anuluje całe rezerwacje wszystkich użytkowników, zachowując rekord i liczbę miejsc. Panel blokuje tworzenie rezerwacji, edycję danych i liczby miejsc, przywracanie potwierdzenia oraz bezpośrednie usuwanie. Techniczny superuser podlega tym samym ograniczeniom domenowym.

## 3. Główne przepływy

- Gość przechodzi ze strony głównej do repertuaru, używa filtrów, a następnie otwiera szczegóły filmu lub seansu.
- Pełny albo rozpoczęty seans może być widoczny, ale nie oferuje aktywnej możliwości rezerwacji.
- Gość rozpoczynający rezerwację trafia do logowania z parametrem `next`. Po zalogowaniu wraca do kontekstu wybranego seansu i samodzielnie składa rezerwację.
- Zalogowany użytkownik wybiera liczbę miejsc. Serwer ponownie sprawdza czas seansu i dostępność podczas zapisu.
- Po udanej rezerwacji użytkownik widzi potwierdzenie, a później może znaleźć rezerwację na stronie „Moje rezerwacje”.
- Użytkownik nie anuluje rezerwacji. Anulowanie wykonuje uprawniony administrator w Django Admin.

Przyjęte w K13: potwierdzenie jest osobną stroną pod `/rezerwacje/<pk>/potwierdzenie/`, otwieraną przekierowaniem po udanym zapisie. Seans rozpoczęty i seans pełny są stronami ze statusem 200, bez formularza. Na stronie filmu pełny seans nie pokazuje odnośnika „Zarezerwuj”.

Przyjęte w K14: lista „Moje rezerwacje” jest pod `/konto/rezerwacje/`, bez paginacji, z najnowszą rezerwacją na górze. Widać rezerwacje obu statusów. Tytuł filmu archiwalnego nie prowadzi do strony filmu. Metody inne niż GET i HEAD zwracają 405.

## 4. Repertuar i stany interfejsu

Film.czy_archiwum ma domyślnie False. Archiwizacja jest możliwa tylko bez trwających i przyszłych seansów, zachowuje historię i może być cofnięta. Nowy pokaz wymaga przywrócenia filmu. Publiczne listy i wyszukiwanie HTML/API zawsze wykluczają archiwum, także dla administratora i daty przeszłej. Szczegóły filmu oraz API seansu archiwalnego filmu zwracają 404. Właściciel nadal widzi swoją rezerwację z tytułem i terminem.

Przyjęte w K13: cudze potwierdzenie oraz formularz seansu filmu archiwalnego zwracają 404. Właściciel nadal widzi swoje potwierdzenie po archiwizacji filmu.

Numer sali jest widoczny przy godzinie seansu, na potwierdzeniu i we własnych rezerwacjach. Filtr gatunku wybiera jedną pozycję ze stałego słownika, pokazuje nazwę i wysyła ID. Kilka pokazów filmu tworzy jedną kartę filmu w paginacji.

Bez wybranej daty repertuar pokazuje przyszłe seanse, tak samo jak API; po wybraniu daty pokazuje dzień kalendarzowy w `Europe/Warsaw`, także z rozpoczętymi seansami. Karta filmu pokazuje godziny i sale wyłącznie seansów spełniających aktywne filtry; karty są sortowane według najwcześniejszego takiego seansu, a film bez pasującego seansu nie jest wyświetlany (PRD §7).

Repertuar udostępnia filtry określone w PRD: datę, wyszukiwanie tytułu, gatunek, dostępność oraz minimalny i maksymalny czas trwania. HTML-owa strona repertuaru pokazuje 12 kart na stronę. Zmiana strony zachowuje wybrane filtry. Parametry GET mają nazwy jak w API, pusta wartość oznacza brak filtra, błędne filtry są błędami przy polach (200, bez listy), zły numer strony zwraca 404, a data pochodzi tylko z lat 1900–2999.

Interfejs powinien pokazać:

- stan pustych wyników;
- aktywne filtry i ich wartości;
- błędy walidacji formularzy;
- komunikaty po udanej rezerwacji lub innym działaniu;
- seans rozpoczęty lub pełny jako widoczny, ale niemożliwy do zarezerwowania;
- błąd zapisu rezerwacji, jeśli dostępność zmieniła się przed zatwierdzeniem.

Komunikaty systemowe korzystają z Django Messages zgodnie z PRD.

## 5. Odpowiedzialności warstw

K09 dostarcza minimalny base.html z komunikatami i nawigacją. K10 rozszerza go i dostarcza stronę główną oraz szczegóły filmu. Admin umożliwia wybór sali i archiwizację oraz pokazuje błędy kolizji wskazujące pokazy zgodnie z PRD §5.

- **Widoki** odpowiadają za dostęp do stron, pobieranie danych i przekazanie formularzy do właściwej logiki.
- **Formularze** walidują dane wejściowe i przekazują błędy do szablonów.
- **Wspólna logika rezerwacji** sprawdza reguły biznesowe i zapisuje rezerwację transakcyjnie; widok nie powiela kontroli dostępności.
- **Szablony Django** prezentują dane, błędy, komunikaty, nawigację oraz formularze z ochroną CSRF.
- **Django Admin** pozostaje panelem administracyjnym dla administratora. Umożliwia zarządzanie katalogiem i seansami oraz przeglądanie i anulowanie całych rezerwacji; zapewnia `search_fields`, `list_filter`, inline’y do powiązanych rekordów oraz czytelne `list_display` z własnymi metodami wyświetlającymi dane, zdefiniowanymi w `ModelAdmin` lub modelu. Administrator może anulować rezerwację, a walidacja blokuje zmniejszenie pojemności seansu poniżej liczby miejsc zajętych przez potwierdzone rezerwacje.

## 6. Wymagania wizualne i dostępność

Plakat filmowy i zdjęcia aktora/reżysera są opcjonalne. Brak pliku oznacza jedną wspólną grafikę zastępczą dołączoną jako plik statyczny. Każdy przesłany plik musi być poprawnym JPEG lub PNG do 5 000 000 bajtów włącznie. Błąd jest wyświetlany przy polu.

Interfejs jest po polsku i responsywny na telefonie oraz komputerze. Dodatnie ceny i kwoty w widokach kina oraz Admina mają format 24,99 zł z dwiema cyframi po przecinku. Zero jest prezentowane jako Free. Formularz ceny przyjmuje złote, również 0,00, i przelicza je na całkowite grosze przy zapisie. Baza i API używają groszy. Godziny są prezentowane lokalnie, a godziny w strefie `Europe/Warsaw`. Formularze mają czytelne etykiety i błędy, a obrazy tekst alternatywny. PRD wymaga podstawowej dostępności, ale nie deklaruje pełnej zgodności z WCAG.

Wybór kolorów, typografii, frameworka CSS i szczegółowego układu pozostaje do decyzji podczas implementacji. Nie należy przedstawiać żadnego design systemu jako zatwierdzonego.

## 7. Kryteria akceptacji planu UI

- Gość może przeglądać repertuar, filmy i szczegóły bez logowania.
- Rezerwacja i „Moje rezerwacje” wymagają logowania.
- Po logowaniu użytkownik może wrócić do wybranego seansu.
- Zalogowany użytkownik widzi wyłącznie własne rezerwacje i nie może ich anulować.
- Seanse pełne lub rozpoczęte nie oferują aktywnej rezerwacji.
- Filtry zachowują wartości podczas paginacji; formularze pokazują błędy i komunikaty.
- Django Admin jest dostępny wyłącznie dla administratora i umożliwia zarządzanie katalogiem i seansami oraz przeglądanie i anulowanie całych rezerwacji.
- Admin udostępnia `search_fields`, `list_filter`, inline’y i czytelne `list_display` zawierające własne metody wyświetlające dane.
- Uprawniony administrator może anulować rezerwację.
- Admin blokuje zmniejszenie pojemności seansu poniżej liczby miejsc zajętych przez potwierdzone rezerwacje.
- Plan nie narzuca niezatwierdzonego projektu wizualnego ani osobnej aplikacji frontendowej.
