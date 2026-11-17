# K09 — Rejestracja, logowanie i wylogowanie na stronach KinoManii

Grok Build 4.7 High, wykonaj na moim Macu wyłącznie K09. Ten dokument jest kompletnym promptem. Pracujesz w repozytorium ksiadzds/KinoMania. Twoim wynikiem jest działający przyrost na osobnym branchu, testy i raport do mojego przeglądu.

**Status: gotowy do realizacji. Decyzje zatwierdzone przez użytkownika 17.11.2026.**

## 0. Zatwierdzone decyzje (nadrzędne wobec dalszej treści)

1. **Po rejestracji:** komunikat Django Messages i przekierowanie do logowania, bez automatycznego logowania.
2. **E-mail:** formularz ma nazwę użytkownika i dwukrotne hasło, bez pola e-mail. PRD i `auth-spec.md` nie wymagają e-maila ani jego unikalności.
3. **Cel po logowaniu bez `next` do czasu K10:** `LOGIN_REDIRECT_URL` wskazuje stronę logowania K09, która dla zalogowanego pokazuje stan sesji i przycisk wylogowania (bez automatycznego przekierowania zalogowanego). K10 zmienia tylko ten cel.

Rekomendacje w §4 pkt 2 i 4 są tym samym zatwierdzone. Nie dodawaj profilu użytkownika ani innych widoków.

## 0a. Wymagania PDF L28, których nie wolno naruszyć

Rejestracja i uwierzytelnianie przez `django.contrib.auth` (L28 wspólne), interfejs odporny na podstawowe błędy: gość na stronie chronionej jest kierowany do logowania z `next` (L28 wspólne), testy podstawowych funkcji. Przy każdym uproszczeniu, które którąś z tych pozycji zawęża, zatrzymaj się i zapytaj.

**Równoległość (obowiązuje, gdy działa więcej agentów).** Jeden agent = jeden branch + osobny worktree (`git worktree add`). W każdym worktree własny `.env` z innym `DB_NAME` (np. `kinomania_k06b`); baza testowa to `test_<DB_NAME>`. Nie uruchamiaj dwóch runnerów na tej samej bazie testowej. Kolejność scalania wave 1: K12 → K06B; K09 w dowolnym momencie. Nie edytuj `docs/implementation-changelog.md`, `.ai/implementation-roadmap.md` ani `docs/implementation-dependencies.md` przed akceptacją (zasada z §7).


## 1. Cel i stan bazowy

Gość rejestruje zwykłe konto, otrzymuje potwierdzenie i może się zalogować na stronie kina. Zwykły użytkownik i administrator używają tego samego formularza i swoich istniejących kont Django. Bezpieczny wewnętrzny cel zapisany w `next` przechodzi przez logowanie. Użytkownik może zakończyć sesję przyciskiem wylogowania. Strony konta współdzielą minimalny polski szablon z nawigacją i komunikatami.

Weryfikacja planu: `main` z 17.11.2026, commit `8b86cc296440e855a597e31138f88a896cf16b8c`. Jedyny konieczny poprzednik to ukończone K00. K09 nie potrzebuje decyzji o salach, migracji starych seansów ani synchronizacji harmonogramu z K06B.

- W `config/settings.py` działają Django Auth, sesje, Messages, CSRF, procesory kontekstu żądania, użytkownika i komunikatów oraz walidatory haseł. `TEMPLATES[0]["DIRS"]` jest puste, `APP_DIRS=True`. Język to polski. Backend bazy to PostgreSQL. Brak ustawień kierujących użytkownika do publicznych stron konta.
- W `config/urls.py` są tylko `admin/` i lokalna obsługa mediów przy DEBUG. Nie ma strony głównej ani publicznego widoku rezerwacji. Nie ma aplikacji `accounts` ani wspólnego szablonu serwisu. Istniejący szablon administracyjny rezerwacji służy osobnemu interfejsowi.
- Manifest wskazuje `Django==6.1.3`. Wykorzystaj zainstalowane mechanizmy. K09 nie potrzebuje nowej biblioteki, własnego modelu ani migracji domenowej.

## 2. Źródła wymagań

Zastosuj hierarchię z `AGENTS.md`: finalny PRD, zatwierdzone decyzje użytkownika, właściwe plany w `.ai/`, konwencje projektu w `.grok/rules/`. Przy sprzeczności wpływającej na zakres przedstaw oba zapisy przed zależną zmianą.

| Dokument i sekcja | Co reguluje |
|---|---|
| `.ai/KinoMania_PRD_MVP.md` §§3–5, 8, 10 „Strony użytkownika i uwierzytelnianie”, §§12–13 | Role, domyślny użytkownik, własne strony kina, sesje, formularze, bezpieczny powrót, CSRF, nawigacja i Messages. |
| `.ai/implementation-roadmap.md` §§1–3, wiersze K09, K10, K13, K14; `docs/implementation-dependencies.md` §§3–5 | K09 dostarcza konta i minimalny szablon. Kolejne przyrosty dostarczają główną stronę, formularz rezerwacji i listę właściciela. |
| `.ai/auth-spec.md` §§2–8 | Rejestracja, zachowanie po rejestracji, konfiguracja login/logout, błędy, sesje, bezpieczny next, testy i granice MVP. |
| `.ai/ui-plan.md` §§2–3, 5–7; `.ai/test-security-plan.md` §§2–4 | Użycie szablonu, widoczne błędy i komunikaty, dostępność, ochrona docelowych stron i testy przepływu. |
| `.ai/tech-stack.md` §§2, 4–6; `.ai/db-plan.md` §2 „accounts i Django Auth” | Stack i wykorzystanie istniejącego konta Django. |
| `.grok/rules/shared.md` „Praca i raportowanie”, `backend.md` „Django i dane”, `frontend.md` „Renderowanie i formularze” oraz „Dostępność i responsywność”, `testing.md` „Zasady” i „Obowiązkowe obszary” | Konwencje implementacji i testowania. Ścieżki plików reguł są względem `.grok/rules/`. |
| `AGENTS.md`, `.ai/grok-task.md`, `README.md` „Testy”, wpis K00 w `docs/implementation-changelog.md` | Sposób pracy, etap przeglądu, zasady Git i baza testowa. `.ai/course-coverage-map.md` oraz sekcja K09 w `docs/course-coverage-changelog.md` służą raportowaniu faktycznej realizacji. |

## 3. Przed edycją

1. Sprawdź `git status --short --branch`, `git worktree list`, `git fetch origin` i `git rev-parse main origin/main`. Jeśli main przesunął się od powyższej weryfikacji, sprawdź wpływ zmian. Zachowaj cudze zmiany.
2. Uruchom `grok inspect` i podaj, co załadował. Otwórz samodzielnie wskazane sekcje w `.ai/`. Pokaż krótki plan i dokładne pliki przed edycją.
3. Zaproponuj `feat/K09-accounts-auth` z aktualnego main i podaj SHA. Przed utworzeniem brancha poczekaj na moją zgodę. Po utworzeniu osobno zapytaj o przełączenie i poczekaj. Dla istniejącego brancha też zapytaj przed przełączeniem. Nie łącz tych dwóch czynności w jedno polecenie.
4. Korzystaj z venv projektu i PostgreSQL skonfigurowanego dla tej kopii roboczej. W czasie równoległych prac testy potrzebują osobnej nazwy bazy testowej albo osobnych okien czasowych: runner Django tworzy i usuwa swoją bazę. Nie wypisuj sekretów z konfiguracji.

## 4. Implementacja i granice techniczne

1. **Aplikacja i routing.** Dodaj `accounts` do `INSTALLED_APPS` i dołącz jej URLconf w `config/urls.py`. Wystaw tylko rejestrację, logowanie i wylogowanie. Proponowane publiczne nazwy to `accounts:register`, `accounts:login`, `accounts:logout` pod ścieżkami `/konto/rejestracja/`, `/konto/logowanie/`, `/konto/wylogowanie/`. Używaj nazw tras w ustawieniach, testach i szablonach. Zachowaj `/admin/` oraz obsługę mediów. Nie dołączaj całego zestawu URL-i auth wraz z niewymaganymi stronami zmiany i resetu hasła.
2. **Rejestracja.** Własny widok GET/POST oraz szablon z `UserCreationForm`. Poprawna rejestracja tworzy zwykłe konto z hasłem obsłużonym przez Django. Pokaż błędy przy polach oraz błędy całego formularza. Rekomendacja z dopuszczonych przez specyfikację wariantów: po sukcesie użyj Django Messages i przekieruj do logowania, na którym użytkownik zobaczy potwierdzenie. PRD pokazuje e-mail w ERD domyślnego użytkownika, a potrzebę rozszerzenia formularza opisuje warunkowo. Brakuje wymagania obowiązkowego lub unikalnego e-maila. Rekomendacja dla K09: podstawowy formularz z nazwą użytkownika i dwukrotnym hasłem. Bez dodatkowych danych, aktywacji e-mailowej lub własnego backendu logowania.
3. **Logowanie i powrót.** Skonfiguruj `LoginView` z własnym szablonem i `LOGIN_URL`. Zachowaj bezpieczny `next` przez GET formularza i jego POST, również po błędnym haśle. Zachowaj ścieżkę z jej parametrami. Deleguj wybór bezpiecznego celu do Django. Przy braku albo odrzuceniu celu użyj działającego `LOGIN_REDIRECT_URL`. Nie przekazuj surowej wartości z żądania bezpośrednio do przekierowania. Komunikat błędu logowania ma być ogólny.
4. **Cel domyślny przed K10 — rekomendacja implementacyjna.** Ustaw chwilowo `LOGIN_REDIRECT_URL` na nazwaną stronę logowania K09. Dla użytkownika z aktywną sesją ta sama strona pokazuje krótki stan zalogowania i nawigację z wylogowaniem. Dla gościa renderuje formularz. Pozostaw wyłączone automatyczne przekierowanie zalogowanego użytkownika z tej strony, aby cel zwracał 200 po jednym przekierowaniu. To pozwala zamknąć przepływ bez tymczasowego profilu i bez odsyłania pod dzisiejsze 404 na `/`. Nazwę ustawienia i tymczasowy cel wskaż w raporcie dla K10. Gdy powstanie strona główna, K10 może zmienić sam cel.
5. **Wylogowanie.** Użyj `LogoutView` i widocznego po zalogowaniu formularza POST z CSRF. Wybierz spójne zakończenie na własnym szablonie KinoManii, np. szablonie potwierdzenia wylogowania dziedziczącym z bazy, z linkiem do logowania. Sprawdź stan sesji w następnym żądaniu anonimowym. GET na adres wylogowania nie może zakończyć sesji.
6. **Szablon bazowy.** Udostępnij jeden `base.html` do rozszerzenia przez K10, K13 i K14. Proponuję `templates/base.html` i dodanie `BASE_DIR / "templates"` do `TEMPLATES[0]["DIRS"]`. Zachowaj obecne procesory kontekstu i `APP_DIRS`. Nazwane bloki, np. `title` i `content`, nawigacja zależna od `user.is_authenticated` oraz pętla Messages wystarczą. Dla gościa daj odnośniki do rejestracji i logowania, dla zalogowanego przycisk wylogowania. Użyj działających tras z tej dostawy. Zachowaj język polski, zrozumiałe etykiety, błędy, widoczny fokus i układ czytelny na telefonie oraz komputerze. W każdym formularzu POST umieść token CSRF.
7. **Role i kontrakty.** Zwykły użytkownik, pracownik z uprawnieniami i techniczny superuser korzystają z publicznego formularza. Po logowaniu ich tożsamość i uprawnienia pozostają takie jak w Django. Administrator może używać tego samego konta w Adminie. Publiczne logowanie zwykłego użytkownika nie przyznaje dostępu do panelu. K13 wykorzysta `LOGIN_URL`, bezpieczny powrót i sesję dla formularza, K14 wykorzysta sesję dla własnej listy. K12 dostarcza późniejszą operację domenową. W K09 żaden z tych przepływów nie zapisuje rezerwacji.

**Poza zakresem:** domenowe modele i migracje, formularz i potwierdzenie rezerwacji, „Moje rezerwacje”, filtrowanie właściciela, strona główna i repertuar, publiczne API, JWT, funkcje administracyjne, profil użytkownika, zmiana i reset hasła, konfiguracja poczty oraz framework frontendu. Ochronę konkretnych stron i izolację właściciela sprawdza się w przyrostach dostarczających te strony. Ochronę samego mechanizmu przekierowania można sprawdzić już w K09.

## 5. Przewidywane pliki

| Istniejący lub nowy plik | Zakres |
|---|---|
| `config/settings.py`, `config/urls.py` | Rejestracja aplikacji, lokalizacja wspólnego szablonu, ustawienia logowania i trzy trasy konta. |
| `accounts/__init__.py`, `accounts/apps.py`, `accounts/urls.py`, `accounts/views.py` | Konfiguracja aplikacji, nazwane trasy i widok rejestracji. Wbudowane widoki logowania i wylogowania wystarczą. |
| `templates/base.html` | Wspólne bloki i nawigacja, Messages. |
| `accounts/templates/accounts/register.html`, `login.html`, `logged_out.html` w tym samym katalogu | Formularze oraz potwierdzenie wylogowania przy proponowanym wariancie. |
| `accounts/tests.py` | Testy formularzy, sesji, tras, CSRF, nawigacji, ról i przekierowań. Ewentualny chroniony cel testowy umieść wyłącznie w testowym URLconf. |
| `README.md`, `docs/course-coverage-changelog.md` | Punktowo podaj działające adresy, jeśli uzupełniasz instrukcję uruchomienia. Obowiązkowy jest wpis pokrycia K09. Dokumenty akceptacji i zależności według §7. |

## 6. Kryteria akceptacji i weryfikacja

| Test | Obserwowalny wynik |
|---|---|
| Poprawna rejestracja przez rzeczywisty GET i POST | Przybywa dokładnie jedno konto, bez flag personelu i superusera. `check_password` potwierdza właściwe hasło. Po przekierowaniu widać potwierdzenie i dalszy krok. Odświeżenie strony docelowej nie powtarza rejestracji. |
| Błędna rejestracja | Oddzielnie sprawdź zajętą nazwę użytkownika, różne hasła i hasło odrzucone przez skonfigurowany walidator. Formularz pokazuje odpowiedni błąd, liczba kont pozostaje bez zmian. |
| Logowanie zwykłego konta, pracownika i superusera | Użyj tego samego rzeczywistego POST do `LoginView`. Każde konto dostaje własną aktywną sesję. Potwierdź na następnym GET, która osoba jest zalogowana. Dla personelu z prawem do panelu sprawdź działanie istniejącego `/admin/` po publicznym logowaniu; zwykły użytkownik nie uzyskuje dostępu do jego treści. |
| Błędne dane logowania | Nie powstaje sesja uwierzytelniona. Nieistniejący login i błędne hasło istniejącego konta dają ten sam ogólny błąd. |
| Powrót przez next | Skorzystaj z chronionego celu wyłącznie w testowym URLconf. Gość trafia do publicznego logowania. Poprawny POST wraca pod właściwy adres wraz z parametrami, także po jednej nieudanej próbie. W docelowym żądaniu użytkownik jest zalogowany. Nie rejestruj atrapy rezerwacji w produkcyjnym routingu. |
| Brak next i cel zewnętrzny | Osobno sprawdź brak parametru oraz zewnętrzny adres w danych formularza. W obu przypadkach cel domyślny działa i wyświetla stan zalogowania. Sprawdź również adres z obcym hostem zaczynający się od dwóch ukośników. |
| CSRF i wylogowanie | Użyj klienta Django z `enforce_csrf_checks=True`. Dla rejestracji, logowania i wylogowania POST bez ważnego tokena ma zwrócić 403 bez odpowiedniej zmiany stanu. Poprawny token pobierz z rzeczywistego formularza; po zalogowaniu pobierz aktualny token przed wylogowaniem. GET nie wylogowuje, poprawny POST wylogowuje. Następny GET chronionej trasy znów kieruje do logowania. |
| Szablony i nawigacja | Widoki korzystają z własnych szablonów rozszerzających bazę. Sprawdź na odpowiedziach HTML oba stany nawigacji, dostępność potwierdzenia rejestracji po przekierowaniu, formularz wylogowania jako POST i działające cele odnośników. |

Uruchom z aktywnego venv, w katalogu z `manage.py`, ze skonfigurowanym PostgreSQL:

~~~bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test accounts -v 2
python manage.py test -v 1
git status --short --branch
git diff --check
git diff --stat
git diff
~~~

Przejrzyj też pełną treść nowych, jeszcze nieśledzonych plików, których zwykły diff nie pokaże. W raporcie podaj wykonane komendy, rzeczywiste wyniki i pominięcia. Do odbioru tego zadania wystarczają zapisy w izolowanej bazie testowej. Nie wykonuj `migrate`, resetu, seeda ani tworzenia kont testowych na bazie roboczej w ramach tego zlecenia.

## 7. Dokumentacja, review i Git

- Dopiero po implementacji i przeglądzie diffu uzupełnij istniejący placeholder K09 w `docs/course-coverage-changelog.md`. Podaj status odpowiadający etapowi, datę, konkretne pliki, faktyczne zmiany, weryfikację oraz pokrycie A/B/C/D. Otwieraj tylko odpowiednie wpisy mapy. Dla auth sprawdź L24, s. 2–7 i powiązaną kotwicę L24, s. 2–8. Dla formularzy, szablonów i CSRF sprawdź L20, s. 10–13 i L21, s. 8. Mapa rozróżnia wymaganie napisania testów i pokrycie techniki `TestCase`.
- Dla faktycznych A/B dodaj „Bazę wiedzy” z tytułem lekcji, stroną, sekcją, gdy znana, krótkim trafnym fragmentem z mapy i zdaniem łączącym go ze zmianą. Preferuj pasujący wstęp ze strony 1. C tylko dla potwierdzonego w mapie braku, D kiedy źródło nie wystarcza. Dla C/D nie dopisuj cytatów. Nie otwieraj PDF-ów ani nie zgaduj stron. Zrzut tylko jeśli istotna treść wynika z grafiki.
- Przedstaw raport do review z listą plików, wynikami testów, kontraktem przekierowań i bloków szablonu dla kolejnych przyrostów. Na tym etapie nie oznaczaj K09 jako zaakceptowanego.
- Po wyraźnej akceptacji dodaj lub zaktualizuj jeden wpis K09 w `docs/implementation-changelog.md`, uwzględniając poprawki i link do pokrycia. Zmiany statusu, zakresu lub zależności synchronizuj w tym samym PR w `.ai/implementation-roadmap.md` i `docs/implementation-dependencies.md` (graf, macierz, uzasadnienia i gotowość). Po akceptacji i scaleniu odnotuj faktyczny wynik i przelicz gotowość na aktualnym main. Samo K09 przy stanie bazowym nie odblokowuje K10, który wymaga jeszcze K06B. Zachowaj wpisy innych tasków.
- Ten prompt zleca lokalną implementację i raport. Commit i push wykonaj dopiero na wyraźne polecenie, z Conventional Commits. Merge wymaga akceptacji całego przyrostu. Tag SemVer 0.x.y dla zaakceptowanego kamienia milowego tworzy się i wypycha po scaleniu. Numer wersji oraz utworzenie wydania nie należą do tego polecenia.
