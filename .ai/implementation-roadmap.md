# KinoMania — roadmapa implementacji MVP

## 1. Cel i zasady realizacji

Roadmapa dzieli MVP z finalnego PRD na małe, niezależnie przeglądane przyrosty. Kontrakt API określają `.ai/api-plan.md`, a reguły danych `.ai/db-plan.md`, interfejsu `.ai/ui-plan.md` i uwierzytelniania `.ai/auth-spec.md`.

Każde zadanie realizuje się osobno. Grok Build przed zmianą sprawdza aktualny stan repozytorium, krótko planuje zadanie, trzyma się jego zakresu, uruchamia odpowiednie testy i przedstawia zmienione pliki oraz `git diff`. Po przeglądzie zadania można przejść do następnego.

Kolejność zależności jest wiążąca. Jeśli zadanie ujawni sprzeczność z PRD lub zatwierdzonymi dokumentami, implementację należy zatrzymać i opisać rozbieżność do rozstrzygnięcia.

## 2. Przyrosty

| ID | Zadanie i zakres | Zależności | Kryteria ukończenia i weryfikacja |
|---|---|---|---|
| K00 | **Konfiguracja projektu.** Sprawdzić zastany stan repozytorium przed zmianami; potwierdzić wersje stacku, skonfigurować Django, PostgreSQL, środowisko lokalne, ustawienia mediów i ignorowanie sekretów. Po umieszczeniu zatwierdzonych `AGENTS.md` i reguł `.grok/rules/*.md` wykonać `grok inspect`. | Repozytorium i zatwierdzone instrukcje Grok Build. | `python manage.py check` przechodzi, aplikacja łączy się z PostgreSQL, sekrety nie trafiają do repozytorium. `grok inspect` pokazuje oczekiwane instrukcje i nie wskazuje nieobsługiwanych plików `.mdc`. |
| K01 | **Modele katalogu.** Dodać `Film`, `Aktor`, `Rezyser`, `Gatunek` i zatwierdzone relacje ManyToMany. Nie dodawać modeli `Sala`, `Miejsce` ani własnych tabel użytkownika. | K00. | Pola i relacje odpowiadają PRD/ERD; migracje tworzą automatyczne tabele łącznikowe. Testy modeli i relacji przechodzą. |
| K02 | **Model seansu.** Dodać `Seans` z FK do filmu, czasem rozpoczęcia, pojemnością i ceną w groszach. Godzinę zakończenia wyliczać, nie przechowywać. | K01. | Zapis i odczyt pól zgodne z PRD; test obliczania godziny zakończenia przechodzi. |
| K03 | **Model rezerwacji.** Dodać `Rezerwacja` powiązaną z seansem i domyślnym użytkownikiem Django Auth, z dodatnią liczbą miejsc i statusami `potwierdzona`/`anulowana`. Nie utrwalać kopii ceny. | K02. | Testy relacji, statusów i liczby miejsc przechodzą; nie powstaje model `Uzytkownik` ani pole historycznej ceny. |
| K04 | **Lokalne media i walidacja obrazów.** Skonfigurować lokalne media oraz walidację wymaganych plakatów i opcjonalnych zdjęć. | K01, K00. | Serwer akceptuje JPEG/PNG do 5 MB i odrzuca nieobsługiwane lub za duże pliki; plakat filmu jest wymagany. |
| K05 | **Admin katalogu.** Skonfigurować zarządzanie filmami, aktorami, reżyserami, gatunkami i obrazami. Dodać wymagane wyszukiwanie, filtry, inline’y i czytelne `list_display`, w tym własne metody. | K01, K04. | Uprawniony personel może ręcznie edytować katalog i obrazy; wymagane ustawienia Admina są obecne i sprawdzone. |
| K06 | **Admin seansów i rezerwacji.** Dodać zarządzanie seansami/rezerwacjami, anulowanie przez administratora oraz ochronę pojemności. | K02, K03, K05. | Administrator może anulować rezerwację. Admin odrzuca obniżenie pojemności poniżej liczby miejsc zajętych przez potwierdzone rezerwacje. Testy walidacji przechodzą. |
| K07 | **Zwykły `seed_db`.** Utworzyć stały, powtarzalny zestaw danych z lokalnymi plikami plakatów. Ponowne uruchomienie ma aktualizować lub uzupełniać zestaw bez duplikatów. | K01–K04. | Dwa uruchomienia zwykłej komendy nie tworzą duplikatów; zestaw pokrywa wymagane relacje, filtry, drugą stronę paginacji oraz seanse pełne i dostępne. |
| K08 | **Tryb resetu seedera.** Dodać `--reset --yes`, usuwający dane domenowe KinoManii, również ręcznie dodane w Adminie, a następnie odtwarzający zestaw. | K07. | Test potwierdza usunięcie danych domenowych i zachowanie kont Django Auth, w tym administratora. Udokumentować przeznaczenie wyłącznie do lokalnego środowiska developerskiego. |
| K09 | **Rejestracja, logowanie i wylogowanie.** Zrealizować strony serwisu przez Django Auth, `UserCreationForm`, `LoginView` i `LogoutView`, zgodnie z `.ai/auth-spec.md`. | K00. | Testy formularzy, poprawnego logowania, błędnych danych, wylogowania POST i CSRF przechodzą. |
| K10 | **Strona filmu i nawigacja.** Dodać wspólny szablon, nawigację zależną od uwierzytelnienia oraz szczegóły filmu z relacjami i seansami. | K01, K02, K04, K09. | Gość może otworzyć szczegóły filmu i zobaczyć jego dane; brak opcjonalnego zdjęcia lub zwiastuna nie psuje strony. |
| K11 | **HTML-owy repertuar.** Dodać filtry PRD, sortowanie i paginację po 12 kart, zachowując filtry przy zmianie strony. | K01, K02, K07, K10. | Testy filtrów, pustych wyników, zachowania filtrów i drugiej strony paginacji przechodzą. Seanse pełne/rozpoczęte są widoczne, ale niedostępne do rezerwacji. |
| K12 | **Transakcyjna logika rezerwacji.** Zaimplementować wspólną operację tworzenia rezerwacji: blokada `select_for_update()` rekordu seansu, ponowne sprawdzenie czasu i zajętości, zapis w transakcji. | K02, K03, K00. | Testy poprawnej rezerwacji, rozpoczętego seansu, braku miejsc i przekroczenia dostępności przechodzą. Test współbieżności działa na PostgreSQL z `TransactionTestCase`. |
| K13 | **Formularz i potwierdzenie rezerwacji.** Dodać chroniony formularz wyboru miejsc i stronę potwierdzenia, korzystające z logiki K12. Gość wraca po logowaniu do wybranego seansu przez `next`. | K09, K10, K12. | Testy gościa, `next`, błędnej liczby miejsc, zmienionej dostępności i poprawnego potwierdzenia przechodzą. Kwota korzysta z aktualnej ceny. |
| K14 | **„Moje rezerwacje”.** Dodać stronę z rezerwacjami bieżącego użytkownika. | K03, K09, K13. | Test potwierdza, że użytkownik widzi własne rekordy, a nie widzi cudzych; interfejs nie umożliwia anulowania. |
| K15 | **API — konfiguracja i lista.** Skonfigurować DRF, paginację, wspólny format błędów, walidację parametrów i `GET /api/v1/screenings/` zgodnie z `.ai/api-plan.md`. | K01–K03, K00. | API ma 20 wyników na stronę; filtry i wszystkie zatwierdzone przypadki walidacji działają; `movie.genres` zawiera `[{id, name}]`; metody inne niż GET, w tym HEAD/OPTIONS, zwracają 405. |
| K16 | **API — szczegóły seansu i dokumentacja.** Dodać `GET /api/v1/screenings/{id}/`, schemat OpenAPI i Swagger UI. | K15. | Odpowiedź szczegółu zgodna z kontraktem; brak seansu daje 404; `/api/schema/` i `/api/docs/` działają i opisują oba endpointy. |
| K17 | **Przegląd końcowy MVP.** Uruchomić pełny zestaw testów, sprawdzić migracje, kryteria PRD, bezpieczeństwo i brak nieuzgodnionych funkcji. | K00–K16. | `python manage.py check`, kontrola migracji i pełne testy przechodzą na PostgreSQL. Zebrane wyniki, pozostałe ograniczenia i `git diff` są przedstawione do przeglądu człowieka. |

## 3. Bramki przeglądu

- Po każdym przyroście użytkownik sprawdza zakres zmian, wyniki testów i `git diff`.
- Migracje, operacje resetujące dane oraz decyzje o `on_delete` wymagają szczególnej kontroli przed zatwierdzeniem.
- Nie łączyć kilku niezależnych zadań w jedno zlecenie „zbuduj całą aplikację”.
- Nie rozpoczynać kolejnego przyrostu, jeśli poprzedni ma niezaliczone kryterium albo nieuzgodnioną zmianę zakresu.
- Pierwsze `grok inspect` wykonać dopiero po utworzeniu repozytorium i umieszczeniu w nim instrukcji. Wynik dołączyć do przeglądu konfiguracji K00.

## 4. Poza roadmapą MVP

Nie planować modeli Sala/Miejsce, wyboru foteli, TMDB, OpenRouter/AI, Redis/Celery, endpointów rezerwacji/auth, SPA, mikroserwisów ani wdrożenia online.
