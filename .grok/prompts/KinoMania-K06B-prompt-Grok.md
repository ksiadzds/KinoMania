# K06B — Harmonogram, archiwum i kwoty w Django Admin

Grok Build 4.7 High, zrealizuj na moim Macu jeden przyrost KinoManii. Cały ten dokument jest promptem. Wymagania produktu są zatwierdzone w PRD 1.1. Proponowane rozwiązania techniczne i decyzję o danych historycznych oznaczono osobno.

**Status: gotowy do realizacji. Decyzje zatwierdzone przez użytkownika 17.11.2026.**

## 0. Zatwierdzone decyzje (nadrzędne wobec dalszej treści)

1. **Synchronizacja harmonogramu:** jedna transakcyjna blokada doradcza PostgreSQL `pg_advisory_xact_lock` z jednym stałym, opisanym kluczem, wspólna dla zapisu seansu, zmiany długości filmu i zmiany archiwum. Uzasadnienie: pusta sala nie ma wiersza do zablokowania, a ograniczenie wykluczające w bazie odpada, bo koniec seansu jest wyliczany i nie jest kolumną (PRD §5).
2. **Migracja istniejących seansów:** nie przypisuj sal automatycznie. Migracja przechodzi na pustej tabeli seansów. Przy niepustej tabeli przerywa się przed jakąkolwiek zmianą danych, z czytelnym komunikatem o potrzebie uzgodnienia sal. Właściciel czyści lokalną bazę (db-plan §6) lub dostarczy mapowanie osobną decyzją. `[REKOMENDACJA techniczna]` dwie migracje: najpierw strażnik (`RunPython` kończący się błędem przy istniejących seansach), potem dodanie pola z CHECK, tak aby nie mieszać kroku danych i schematu w jednej transakcji. Przy niepustej tabeli nie ustawiaj trwałego defaultu. Dopuszczalne `default` z `preserve_default=False` tylko na tabeli gwarantowanie pustej po strażniku. Zgoda na regułę nie jest zgodą na uruchomienie migracji na bazie roboczej.
3. **Etapy z przeglądem:** pracuj w czterech etapach na jednym branchu i po każdym zatrzymaj się na krótki raport (zmiany, testy, wynik): **A** sala + migracje; **B** harmonogram, kolizje i blokada; **C** archiwum; **D** kwoty. Nie przechodź do następnego etapu bez akceptacji.

## 0a. Wymagania PDF L28, których nie wolno naruszyć

Admin musi nadal mieć `search_fields`, `list_filter`, inline'y (aktorzy, reżyserzy, gatunki) i `list_display` z własnymi metodami (m.in. `koniec`, `zajete_miejsca`, `cena`). Nie usuwaj żadnego z nich. Sala i archiwum mają być dodane do `list_display`/`list_filter` `[REKOMENDACJA]`. Zachowaj `ImageField`, kolizje/czas (`Europe/Warsaw`) i logikę dostępności. Przy każdej zmianie, która coś z tego zawęża, zatrzymaj się i zapytaj.

**Równoległość (obowiązuje, gdy działa więcej agentów).** Jeden agent = jeden branch + osobny worktree (`git worktree add`). W każdym worktree własny `.env` z innym `DB_NAME` (np. `kinomania_k06b`); baza testowa to `test_<DB_NAME>`. Nie uruchamiaj dwóch runnerów na tej samej bazie testowej. Kolejność scalania wave 1: K12 → K06B; K09 w dowolnym momencie. Nie edytuj `docs/implementation-changelog.md`, `.ai/implementation-roadmap.md` ani `docs/implementation-dependencies.md` przed akceptacją (zasada z §7).


## 1. Cel, baza i zależności

Administrator ma móc ułożyć poprawny harmonogram w trzech salach, ręcznie przenieść film do archiwum i go przywrócić oraz wprowadzić cenę w złotych. Baza przechowuje grosze. Te same ograniczenia domenowe obowiązują personel z odpowiednimi uprawnieniami i technicznego superusera.

Plan sprawdzono 17.11.2026 na `main` w commicie `8b86cc296440e855a597e31138f88a896cf16b8c`. To scalenie PR #5 z aktualnymi instrukcjami raportowania pokrycia kursu. Poprzedni stan dokumentacji to `db9584369e22469eda60ef8793ca123769e6d5a1`. K06A scalono przez PR #10 w `f7388bc40c3814a5ed15318d382a9fc3695225b9`. Bazą brancha jest aktualny main w chwili rozpoczęcia pracy. Tag wydania K06A wskazuje wcześniejszy stan.

K06B wymaga K02 (model seansu), K05 (Admin katalogu) i K06 (Admin seansów i rezerwacji, ochrona pojemności). Wszystkie są zaakceptowane. Zachowaj dostarczone przez K06A zachowanie słownika, inline’ów i mediów. K06A jest już na main, ale nie jest osobną konieczną zależnością K06B według roadmapy.

## 2. Źródła i pierwsze czynności

Stosuj hierarchię z `AGENTS.md` w kolejności: finalny PRD, zatwierdzone decyzje użytkownika, zatwierdzone plany w `.ai/`, konwencje `.grok/rules/`. Rozbieżność wpływającą na zakres zgłoś ze ścieżką, sekcją i propozycją rozstrzygnięcia przed zależną zmianą.

| Źródło | Co sprawdzić |
|---|---|
| `.ai/KinoMania_PRD_MVP.md` §§3–6, 11–13 | Granice MVP i role, pola oraz ochrona historii, przedziały seansów, aktualna cena, pojemność, zachowanie Admina i testy. §§7–9 opisują późniejszych konsumentów. |
| `.ai/implementation-roadmap.md` §§1–3, wiersze K02, K05, K06, K06A, K06B i następców | Zakres dostawy i bramki przeglądu. `docs/implementation-dependencies.md` §§2–5 oraz `docs/implementation-changelog.md`, wpisy K02, K03, K05, K06, K06A, potwierdzają zależności i stan. |
| `.ai/db-plan.md` §§2–4, 6–8 | Domena aplikacji, stałe sale, archiwum, test pustej sali i kontrakt blokady miejsc. §5 przedstawia kandydatów na indeksy. |
| `.ai/ui-plan.md` §§4–6, `.ai/test-security-plan.md` §§2–4, `.ai/tech-stack.md` §§2, 4–5 | Komunikaty i prezentacja, wymagane przypadki testowe, środowisko PostgreSQL. |
| `.grok/rules/backend.md` „Django i dane” i „Admin i komenda danych”, `frontend.md` „Renderowanie i formularze”, `testing.md` „Zasady” i „Obowiązkowe obszary”, `shared.md` „Praca i raportowanie” | Reguły projektu. Odczytaj te pliki w `.grok/rules/`. |
| `.ai/api-plan.md` §§3–5, `.ai/auth-spec.md` §5, plany listy i szczegółu seansu w `.ai/` | Przyszłe kontrakty widoczności archiwum, typu sali, ceny i własnej historii. |
| `AGENTS.md`, `.ai/grok-task.md`, `README.md` „Testy”, `.ai/course-coverage-map.md` i wpis K06B w `docs/course-coverage-changelog.md` | Zasady Git, dokumentacja, rzeczywista weryfikacja i pokrycie. Mapę i changelog kursowy czytaj w zakresie K06B. |

1. W katalogu z `manage.py` sprawdź `git status --short --branch`, `git worktree list`, `git fetch origin` i `git rev-parse main origin/main`. Przejrzyj ewentualną różnicę względem powyższej bazy. Chroń istniejącą, niezwiązaną pracę.
2. Uruchom `grok inspect` i krótko podaj załadowane instrukcje. Pliki `.ai/` otwórz jawnie. Przed edycją przedstaw plan, zależności i konkretne pliki.
3. Zaproponuj branch `feat/K06B-schedule-archive-prices` z aktualnego main i podaj SHA. Poczekaj na zgodę na **utworzenie**. Po utworzeniu poproś osobno o zgodę na **przełączenie** i poczekaj. Jeżeli branch już istnieje, sprawdź jego bazę i zapytaj przed przełączeniem. Nie łącz obu operacji w jednym poleceniu. Akceptacja treści prompta nie zastępuje tych zgód.
4. Zweryfikuj nazwę bazy roboczej i testowej bez ujawniania sekretów. Poniższa weryfikacja używa bazy testowej PostgreSQL. Osobna zgoda dotyczy zastosowania migracji na bazie roboczej. Nie uruchamiaj na niej resetu, czyszczenia, seeda ani migracji w ramach tego polecenia.

## 3. Zmiany oparte na istniejącym kodzie

### A. Pola i migracje

- W `catalog/models.py` dodaj `Film.czy_archiwum` z wartością domyślną `False`. Zachowaj widoczność rekordów archiwalnych w ORM potrzebną Adminowi i historii rezerwacji. Publiczne filtrowanie ma własnych późniejszych konsumentów.
- W `repertoire/models.py` dodaj wymagany liczbowy `Seans.numer_sali` ze stałymi wartościami 1, 2 i 3. Formularz pozwala wybrać salę. Pojemność pozostaje właściwością konkretnego seansu. Zalecana realizacja to pole z choices oraz bazodanowy CHECK dozwolonych wartości, analogicznie do istniejących ograniczeń. Zachowaj dotychczasowe CHECK-i pojemności i ceny.
- Utwórz nowe migracje po `catalog/0004_optional_poster_and_genre_dictionary.py` i `repertoire/0002_admin_labels.py`. Przejrzyj zależności i SQL. Cena, kwota rezerwacji i koniec pokazu zachowują dotychczasową reprezentację. Nie zmieniaj istniejących migracji.

**Starsze seansy:** zgodnie z §0 pkt 2 (zatwierdzone). Nie przypisuj wszystkim sali 1, nie usuwaj seansów, nie ustawiaj trwałej wartości domyślnej.

### B. Harmonogram i ochrona przed równoczesnym zapisem

- Rozszerz ścieżki dodawania i edycji w `SeansAdminForm` / `SeansAdmin` oraz edycji czasu trwania w `FilmAdmin`. Wydziel wspólną logikę harmonogramu, dostępną później generatorowi K07 bez zależności od formularza HTTP. W Adminie błąd ma trafić do formularza, a odrzucony POST ma zachować poprzedni stan.
- Porównuj przedziały półotwarte. Konflikt w tej samej sali występuje, gdy początek A jest wcześniejszy niż koniec B **i** początek B jest wcześniejszy niż koniec A. Użyj rzeczywistych chwil i minut filmu. Zachowaj obliczenie `Seans.czas_zakonczenia` uwzględniające UTC przy świadomych datach. Nie ograniczaj kandydatów do tego samego dnia kalendarzowego. Przy porównaniu godzin powtarzających się jesienią porównuj jednoznaczne chwile, np. w UTC.
- Przy dodaniu lub zmianie filmu, początku albo sali sprawdź stan po proponowanym zapisie. Pomiń własny dotychczasowy rekord przy edycji. Przy zmianie długości filmu sprawdź **wszystkie** jego pokazy w ich salach, także historyczne. Jeżeli oba porównywane pokazy dotyczą edytowanego filmu, dla obu użyj proponowanej długości. Błąd ma wskazać konkretne pokazy, np. tytuły, terminy i salę. Zachowaj polskie etykiety i zrozumiały komunikat.
- **Zatwierdzony mechanizm:** jedna transakcyjna blokada doradcza PostgreSQL `pg_advisory_xact_lock` z jednym stałym, opisanym kluczem dla zapisu harmonogramu, zmian długości i zmian stanu archiwum. Pozwala ochronić także salę, w której nie ma jeszcze żadnego wiersza. Kosztem jest krótkie uszeregowanie operacji edycyjnych także dla różnych sal. Wynikowy harmonogram nadal może zawierać równoległe pokazy w różnych salach. PRD określa wynik, a wybór synchronizacji pozostawia planowi K06B.
- Na tych ścieżkach otocz jedną transakcją pobranie blokady, odczyt aktualnych filmów i seansów, walidację oraz faktyczny zapis. W Adminie wykorzystaj transakcję POST. Pobierz blokadę przed odczytami decyzyjnymi, w tym przed pobraniem edytowanego obiektu albo ponownie odczytaj go pod blokadą. Waliduj stan, który rzeczywiście zostanie zapisany, także przy równoległym zwykłym POST formularza filmu. Samo `clean()` przed transakcją, zwolnienie blokady przed `save()` lub blokowanie wyłącznie znalezionych seansów nie chroni pustej sali. Operacje piszące harmonogram muszą stosować ten sam protokół.
- Utrzymaj jedną kolejność blokad: najpierw harmonogram, następnie, przy edycji istniejącego seansu, dotychczasowa blokada wiersza seansu z K06. Zachowaj `zajete_miejsca_po_blokadzie(seans_id)` i sumowanie wyłącznie potwierdzonych miejsc po uzyskaniu blokady, do końca transakcji. K12 ma korzystać z blokady tego samego wiersza i liczenia zajętości. Tworzenie rezerwacji nie potrzebuje globalnej blokady harmonogramu. Nie przepisuj K06 ani nie implementuj K12.

### C. Archiwum w Django Admin

- W `catalog/admin.py` dodaj ręczną zmianę flagi, możliwość przywrócenia i przeglądania filmów archiwalnych. Prosty wariant to pole w formularzu, kolumna i filtr listy. Zachowaj wyszukiwanie, inline’y aktorów, reżyserów i gatunków oraz zasady dostępu.
- Archiwizacja przechodzi przy braku seansów albo gdy wszystkie się zakończyły. Rozpoczęcie równe chwili sprawdzenia oznacza pokaz trwający. Koniec równy tej chwili oznacza pokaz zakończony. Jeżeli POST zmienia też długość filmu, oceń stan po obu proponowanych zmianach. Film archiwalny nie może przez edycję terminu, przypisania filmu lub wydłużenie czasu uzyskać trwającego albo przyszłego seansu.
- Odrzuć dodanie pokazu zarchiwizowanego filmu i przypisanie do niego innego seansu. Uwzględnij POST z ręcznie podanym ID. Po ręcznym przywróceniu można zaplanować pokaz. Zachowaj film, historyczne seanse, rezerwacje obu statusów i ich właścicieli. Nie nakładaj ogólnej blokady edycji danych historycznych wykraczającej poza reguły PRD.

### D. Kwoty w Django Admin

- `SeansAdmin.cena` drukuje dziś np. `2499 gr`. `RezerwacjaAdmin.kwota` robi to samo z wynikiem właściwości `Rezerwacja.kwota_grosze`. Podłącz oba do wspólnego formatowania liczby groszy: `2499 → 24,99 zł`, `100 → 1,00 zł`, `1 → 0,01 zł`, `0 → Free`. Utrzymaj sortowanie ceny po polu liczbowym. Formatter powinien nadawać się do użycia przez późniejsze widoki.
- W `SeansAdminForm` zastąp widoczne wejście groszowe jednym polem liczbowym w złotych z polską etykietą. Przy edycji pokaż dotychczasową cenę w złotych. Obsłuż lokalny przecinek, w tym `0,00`, oraz wartość wysyłaną przez użyty widget. Użyj arytmetyki dziesiętnej lub całkowitej. Waliduj nieujemność, dokładność do grosza i zakres istniejącej kolumny. Błędne wejście powinno wrócić do formularza. Nie zaokrąglaj po cichu ułamka grosza. Ponowny zapis nie może przemnożyć ceny drugi raz.
- W `reservations/admin.py` zakres zmiany dotyczy prezentacji kwoty. `Rezerwacja.kwota_grosze` nadal wynosi liczba miejsc × **aktualna** cena. Zachowaj dotychczasowe uprawnienia, tryb odczytu i osobną operację anulowania całej rezerwacji.

## 4. Przewidywany diff i granice

| Pliki | Oczekiwana odpowiedzialność |
|---|---|
| `catalog/models.py`, `catalog/admin.py`, nowa migracja `catalog/0005…` w katalogu `migrations/` | Archiwum, formularz filmu, czas trwania i współdziałanie z harmonogramem. |
| `repertoire/models.py`, `repertoire/admin.py`, nowa migracja `repertoire/0003…` w katalogu `migrations/` | Sala, formularz seansu, wejście cenowe i wyświetlenie ceny. |
| Proponowane `repertoire/harmonogram.py`, `repertoire/kwoty.py` | Wspólne sprawdzenia i synchronizacja oraz mały formatter. Nazwy są propozycją implementacyjną. |
| `reservations/admin.py` | Format aktualnej kwoty. Model rezerwacji, jego migracje i adres anulowania zachowują obecny kontrakt. |
| `catalog/tests.py`, `repertoire/tests.py`, `reservations/tests.py` | Uzupełnienie danych testowych o salę, zmiana jednostki w POST-ach Admina i asercjach wyświetlania oraz testy funkcjonalne. Dla osobnych testów współbieżności dopuszczalny np. `repertoire/test_harmonogram.py`. |
| `docs/course-coverage-changelog.md`, następnie dokumenty domknięcia z §7 | Aktualizuj właściwy wpis i aktualny stan na odpowiednim etapie. `README.md` można punktowo uzupełnić, jeśli zmienia się instrukcja użytkowania lub migracji. |

Poza K06B pozostają generator i reset K07/K08, konta, URL-e i bazowy szablon K09, publiczne HTML, formularze i API, implementacja transakcyjnej rezerwacji K12, OpenAPI, model sali lub fotela, zmiany bibliotek i ogólna przebudowa Admina. Testy tych przyszłych interfejsów należą do dostarczających je przyrostów.

Kontrakty integracyjne: K07 dostanie wymaganą salę i regułę poprawnego zapisu harmonogramu. K09 dostarcza niezależną warstwę kont i szablonu. K12 zachowuje ID seansu, pojemność i blokadę K06, a jego dane testowe po integracji muszą spełniać nowy model. K10/K11/K13/K14 wykorzystają salę i format kwot. Publiczne listy później pominą archiwum, szczegóły filmu archiwalnego zwrócą 404, a właściciel zachowa historię z tytułem i terminem. K15/K16 odwzorują salę na całkowity `room_number` i cenę na całkowite `price_in_grosze`, również 0, oraz obsłużą publiczną widoczność archiwum. W K06B nie dodawaj globalnego filtrowania utrudniającego dostęp do historii.

## 5. Kryteria odbioru i testy

| Obszar | Jak wykazać zachowanie |
|---|---|
| Schemat i migracje | Pusta baza testowa migruje się do aktualnego stanu. Flaga istniejącego filmu ma wartość False. Dodanie seansu wymaga prawidłowej sali. Sprawdź 1, 2, 3, brak wartości oraz wartości spoza zbioru (np. 0, 4). Na bazie testowej sprawdź uzgodniony wariant migracji istniejących seansów i zachowanie danych przy przerwaniu. |
| Dodawanie seansu | Ten sam termin w dwóch salach przechodzi. W jednej sali wspólna granica przechodzi w obu kolejnościach dodawania. Pokrycie częściowe, pełne zawieranie i identyczny przedział są odrzucane. Błąd wskazuje właściwe pokazy, liczba rekordów nie rośnie. |
| Edycja | Oddzielnie zmień godzinę, salę i film na powodujące kolizję. Po odmowie odczytaj stary stan z bazy. Prawidłowa edycja własnego seansu przechodzi. Przy zmianie długości filmu wykaż konflikt także dla dalszego z jego pokazów, w tym z innym pokazem tego samego filmu. Sprawdź bezkolizyjną zmianę długości. |
| Czas | Użyj świadomych dat. Sprawdź nakładanie przez północ oraz poprawność na obu zmianach czasu w Europe/Warsaw. Zachowaj obecne testy rzeczywistych minut, dodaj przypadek wykrywający błąd porównania przedziałów. |
| Współbieżność | `TransactionTestCase` na PostgreSQL. Na dwóch niezależnych połączeniach skoordynuj dwie rzeczywiste próby zapisu kolidujących seansów w początkowo pustej sali. Dokładnie jedna się zapisuje, druga otrzymuje błąd domenowy; po zakończeniu zweryfikuj stan bazy. Użyj kontrolowanej synchronizacji z limitem oczekiwania, zbierz błędy obu wykonawców. Sam test blokady wiersza z K06 ani dwie sekwencyjne walidacje nie dowodzą tego przypadku. Dodatkowy celowany test wyścigu zmiany długości lub archiwizacji z dodaniem pokazu sprawdzi, czy obie ścieżki faktycznie współdzielą blokadę. |
| Archiwum | Brak seansów i wyłącznie zakończone pozwalają archiwizować. Przyszły lub trwający blokuje. Sprawdź dokładny moment końca i startu. Zarchiwizowany film jest osiągalny w Adminie. Dodanie pokazu i ręczne podstawienie ID w POST są odrzucane do przywrócenia. Zweryfikuj także edycję, która zamieniłaby historyczny pokaz archiwalnego filmu w trwający lub przyszły. Identyfikatory i statusy istniejących rezerwacji pozostają zachowane. |
| Cena i kwota | Przez faktyczny formularz Admina wpisz `24,99` i `0,00`. Odczytaj z bazy odpowiednio 2499 i 0. Sprawdź ponowną edycję ceny, jeden grosz, ujemną cenę i ułamek grosza. Lista seansów pokazuje dokładny format. Dwa miejsca po 2499 dają `49,98 zł`, po zmianie ceny na 1000 dają `20,00 zł`, a przy zerze `Free`. |
| Regresje i uprawnienia | Przetestuj przez rzeczywiste formularze i URL-e personelu oraz technicznego superusera. Pojemność równa zajętości przechodzi, niższa jest odrzucana, anulowane rezerwacje nie zajmują miejsc. Zachowaj obsługę seansu usuniętego przed blokadą. Panel rezerwacji nadal nie umożliwia dodania, edycji danych, częściowego anulowania, przywrócenia ani bezpośredniego usunięcia. Powtórzenie dozwolonego anulowania nie zwalnia miejsc drugi raz. Zachowaj PROTECT/CASCADE, ochronę słownika, uprawnienia oraz test braku osobnego zapytania o zajętość dla każdego wiersza. |

Istniejące helpery `zapisz_seans` i dane formularzy są m.in. w `repertoire/tests.py` i `reservations/tests.py`. Wyszukaj także bezpośrednie konstrukcje `Seans(...)`, wywołania ORM oraz oczekiwania `2499 gr`, `4998 gr`, `2000 gr`. Dostosuj dane reprezentujące realne seanse i zachowaj pierwotny cel testów. Nie zamieniaj testów wartości groszowych **w modelu** na testy tekstu w złotych.

## 6. Polecenia weryfikacyjne

W katalogu z `manage.py`, po aktywowaniu właściwego venv i skonfigurowaniu PostgreSQL, wykonaj kolejno potrzebne kontrole. Nowe pliki migracji twórz lokalnie przez `python manage.py makemigrations catalog repertoire`, po uzgodnieniu postępowania ze starymi seansami i z przeglądem ewentualnych sugestii Django.

~~~bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py showmigrations catalog repertoire reservations
python manage.py migrate --plan
python manage.py sqlmigrate catalog 0005
python manage.py sqlmigrate repertoire 0003
python manage.py test catalog repertoire reservations -v 2
python manage.py test -v 1
git status --short --branch
git diff --check
git diff --stat
git diff
~~~

Jeśli numery lub liczba migracji zmieniły się na nowej bazie brancha, podstaw rzeczywiste identyfikatory i obejrzyj każdą nową migrację. `sqlmigrate` nie weryfikuje zachowania kodu migracji danych. Równoczesny zapis sprawdź w izolowanej bazie testowej bez innych procesów tworzących/usuwających bazę o tej samej nazwie. Jeśli występują nowe pliki nieuwzględnione w zwykłym `git diff`, przejrzyj też ich pełną treść. Podaj komendy, rzeczywiste wyniki, liczbę testów, pominięcia i przyczyny. Historyczne 109 testów K06A to informacja o bazie przyrostu.

## 7. Dokumentacja, Git i zakończenie

1. Po implementacji i przeglądzie faktycznego diffu uzupełnij **istniejący** wpis K06B w `docs/course-coverage-changelog.md` (obecnie „czeka na realizację”). Wpisz status adekwatny do etapu, datę, zmienione pliki i mechanizmy, rzeczywistą weryfikację oraz kategorię A/B/C/D z uzasadnieniem i lekcją/stroną tam, gdzie mapa ją potwierdza.
2. Przydatne pozycje mapy do zweryfikowania z diffem obejmują modele i migracje, formularze, Django Admin (L23, s. 3–8 i 12–14), pracę z datami (projekt L28, s. 10) i transakcje (L18, s. 21–24 oraz L29, s. 13). W mapie konkretne techniki `TestCase`/`TransactionTestCase` mają C. Dla szczegółowej techniki bez potwierdzenia, np. konkretnej blokady doradczej, zastosuj D, jeżeli mapa nie zawiera odpowiedniej pozycji. Nie przypisuj jej automatycznie kategorii mechanizmu ogólniejszego.
3. Dla rzeczywiście użytych A/B dodaj „Bazę wiedzy” z tytułem lekcji, stroną, sekcją, jeśli znana, krótką trafną kotwicą z mapy i zdaniem wiążącym ją z kodem. Preferuj pasujący wstęp ze strony 1. Dla C/D nie dodawaj fragmentu kursu. Nie otwieraj PDF-ów; zrzut ma sens tylko tam, gdzie znaczenie zależy od grafiki.
4. Zakończ implementację raportem do review: zachowanie, pliki, kluczowe zmiany, migracje, wyniki, ograniczenia i decyzje. Na tym etapie nie wpisuj przyrostu jako zaakceptowanego do `docs/implementation-changelog.md`. Prompt nie zleca commitu, pushowania, PR, merge, tagu ani wydania. Przy osobnym poleceniu stosuj Conventional Commits i publikuj jedynie uzgodniony zakres. Scalenie wymaga akceptacji całego przyrostu przez użytkownika.
5. Po wyraźnej akceptacji użytkownika dodaj lub uaktualnij **jeden** wpis K06B w `docs/implementation-changelog.md`, obejmujący poprawki z review i odsyłacz do pokrycia kursu. Zmiany statusu, zakresu lub zależności synchronizuj w tym samym PR w `.ai/implementation-roadmap.md` i `docs/implementation-dependencies.md` (graf, macierz, uzasadnienia, lista gotowych). Ukończenie odnotuj po akceptacji i scaleniu; uwzględnij rzeczywisty stan main i dopiero wtedy przelicz następców. Na analizowanej bazie spełnienie K06B odblokowuje K07 i K15; K10 potrzebuje jeszcze K09. Zachowaj cudze wpisy, zwłaszcza gdy inne przyrosty są w toku. Przy osobno zleconym wersjonowaniu zaakceptowanego kamienia milowego tag SemVer 0.x.y twórz i wypychaj po scaleniu. Numer wersji i release K06B nie są częścią tego zadania.
