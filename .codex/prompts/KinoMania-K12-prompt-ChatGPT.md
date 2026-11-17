# K12 — Transakcyjna logika rezerwacji

ChatGPT (Codex w chmurze), wykonaj wyłącznie K12. Ten dokument jest kompletnym promptem. Pracujesz na repozytorium GitHub `ksiadzds/KinoMania`, na branchu `feat/K12-reservation-service`, na którym leży ten plik. Twoim wynikiem jest pull request do `main` z kodem, testami i raportem do mojego przeglądu. Nie ma ze mną kontaktu w trakcie pracy: przy niejasności wybierz wariant najbliższy PRD, zapisz decyzję w raporcie i kontynuuj.

**Status: gotowy do realizacji. Decyzje zatwierdzone przez użytkownika 17.11.2026.**

## 0. Zatwierdzone decyzje (nadrzędne wobec dalszej treści)

1. **Jedna funkcja domenowa, bez widoku.** K12 dostarcza `reservations/uslugi.py` z funkcją `zarezerwuj(uzytkownik, seans_id, ilosc_miejsc) -> Rezerwacja`. K13 wywoła ją z widoku formularza. K12 nie dodaje URL-i, widoków, formularzy ani szablonów.
2. **Błędy jako `django.core.exceptions.ValidationError` z kodem.** Kody i polskie komunikaty:
   - `seans_nie_istnieje` — „Ten seans nie istnieje.”
   - `nieprawidlowa_liczba` — „Podaj liczbę miejsc większą od zera.” (0, liczba ujemna, wartość niebędąca liczbą całkowitą, `bool`)
   - `seans_rozpoczety` — „Ten seans już się rozpoczął. Rezerwacja nie jest możliwa.”
   - `brak_miejsc` — „Brak wystarczającej liczby wolnych miejsc. Dostępne: {n}.” z aktualną liczbą po blokadzie (`params={"dostepne": n}`).
   - `uzytkownik_niezalogowany` — „Zaloguj się, aby zarezerwować miejsca.” (gdy `uzytkownik` jest `None` albo `is_authenticated` jest fałszywe).
   K13 przeniesie te błędy do formularza przez `form.add_error`. Nie twórz własnej hierarchii wyjątków.
3. **Ponowne użycie K06.** Blokada i liczenie zajętości idą przez istniejące `repertoire/zajetosc.py` (`zajete_miejsca_po_blokadzie`). Nie kopiuj sumowania. Jeżeli potrzebujesz obiektu seansu po blokadzie, możesz dodać w tym module funkcję zwracającą zablokowany `Seans` razem z zajętością, ale Admin K06 (`SeansAdminForm.clean`) musi dalej działać bez zmian zachowania i jego testy muszą przejść.
4. **Archiwum poza K12.** Flaga `Film.czy_archiwum` powstaje w K06B na osobnym branchu. K12 jej nie sprawdza ani nie dodaje. Archiwizacja wymaga braku przyszłych seansów, więc rezerwowalny seans nie należy do filmu archiwalnego. Integrację potwierdzi K17.

## 0a. Wymagania PDF L28 i PRD, których nie wolno naruszyć

PRD §6 pkt 1–5, 8–10: rezerwację tworzy tylko zalogowany użytkownik, dotyczy jednego seansu i dodatniej liczby miejsc, ta sama osoba może mieć kilka odrębnych rezerwacji na ten sam seans, rezerwacja tylko przed rozpoczęciem, nie ponad dostępność, nowa ma status `potwierdzona`, sprawdzenie i zapis w jednej transakcji z `select_for_update()` na rekordzie seansu przed odczytem zajętości, kwota nie jest zapisywana. L28: logika dostępności miejsc, praca z datą i czasem, testy. Nie upraszczaj żadnej z tych pozycji. Jeśli coś to wymusza, opisz to wyraźnie na początku raportu.

**Równoległość.** Równolegle inne agenty pracują na branchach `feat/K06B-schedule-archive-prices` (sala, kolizje, archiwum, kwoty), `feat/K09-accounts-auth` (konta) i `feat/K07-K08-seed-db` (seed). Zmieniaj tylko pliki z §5, żeby uniknąć konfliktów przy scalaniu. Kolejność scalania: K09 w dowolnym momencie, K12 przed K06B. Nie edytuj `docs/implementation-changelog.md`, `.ai/implementation-roadmap.md` ani `docs/implementation-dependencies.md` (§7).

## 1. Cel i stan bazowy

Zalogowany użytkownik może przez jedną operację domenową zarezerwować miejsca na seans, który jeszcze się nie rozpoczął i ma dość wolnych miejsc. Równoczesne próby nie przekraczają pojemności, a rezerwacja i zmniejszenie pojemności w Adminie wykluczają się przez blokadę tego samego wiersza.

Weryfikacja planu: `main` z 17.11.2026, commit `8b86cc296440e855a597e31138f88a896cf16b8c`.

- `reservations/models.py`: `Rezerwacja` (FK `seans` → `repertoire.Seans`, related_name `rezerwacje`; FK `uzytkownik` → `AUTH_USER_MODEL`; `ilosc_miejsc` ≥ 1 z CHECK; `status` `potwierdzona`/`anulowana` z CHECK; właściwość `kwota_grosze`).
- `repertoire/models.py`: `Seans` (`film`, `czas_rozpoczecia` aware, `ilosc_miejsc` = pojemność ≥ 1, `cena_grosze` ≥ 0, właściwość `czas_zakonczenia`).
- `repertoire/zajetosc.py`: `wyrazenie_zajetych_miejsc()`, `policz_zajete_miejsca(seans_id)`, `zajete_miejsca_po_blokadzie(seans_id)` — ta ostatnia robi `select_for_update()` i dopiero potem liczy potwierdzone rezerwacje; blokada trwa do końca otaczającej transakcji.
- `repertoire/admin.py`: `SeansAdminForm.clean` używa `zajete_miejsca_po_blokadzie` przy zmianie pojemności. `reservations/admin.py`: anulowanie przez warunkowy `update` statusu.
- `repertoire/tests.py`: `BlokadaSeansuTests(TransactionTestCase)` — wzorzec dwóch połączeń PostgreSQL w wątkach (`threading.Event`, `close_old_connections`, `connection.close()` w `finally`, `select_for_update(nowait=True)`, `LockNotAvailable`). Wzoruj się na nim.
- Django 6.1.3, PostgreSQL, `USE_TZ`. Brak nowych bibliotek i migracji.

## 2. Źródła wymagań

Hierarchia z `AGENTS.md`: finalny PRD, zatwierdzone decyzje użytkownika, plany w `.ai/`, konwencje w `.grok/rules/` (dotyczą też Ciebie, mimo nazwy katalogu). Przy sprzeczności wpływającej na zakres przedstaw oba zapisy przed zależną zmianą.

| Dokument i sekcja | Co reguluje |
|---|---|
| `.ai/KinoMania_PRD_MVP.md` §4 „Zalogowany użytkownik”, §6 pkt 1–10, §13 „Automatyczne testy” | Reguły rezerwacji, blokada, kwota, wymagane testy. |
| `.ai/implementation-roadmap.md` wiersze K12, K13; `docs/implementation-dependencies.md` wiersz K12 | Zakres K12 i kontrakt dla K13. |
| `.ai/test-security-plan.md` §§2–4, wiersze „Współbieżność” i „K12 — blokady”, punkty o `select_for_update()` | Wymagane testy i zasady bezpieczeństwa. |
| `.ai/db-plan.md`, `.ai/tech-stack.md` | Model danych i stack. |
| `.grok/rules/shared.md`, `backend.md` „Django i dane”, `testing.md` „Zasady” i „Obowiązkowe obszary” | Konwencje implementacji i testów. |
| `AGENTS.md`, `README.md` „Testy” | Sposób pracy i Git. `.ai/course-coverage-map.md` oraz sekcja K12 w `docs/course-coverage-changelog.md` służą raportowaniu. |

## 3. Przed edycją

1. Pracuj na branchu `feat/K12-reservation-service` (od `main` `8b86cc2` + commit z tym promptem). Jeśli `main` przesunął się dalej, sprawdź wpływ zmian i opisz go w raporcie.
2. Otwórz wskazane sekcje źródeł. Zapisz w raporcie krótki plan i listę plików.
3. **Środowisko z PostgreSQL.** Projekt wymaga PostgreSQL (`DB_NAME`, `DB_USER`, opcjonalnie `DB_PASSWORD`, `DB_HOST`, `DB_PORT` w zmiennych środowiska lub `.env`; wzór w `.env.example`, jeśli istnieje, i w `README.md`). Zainstaluj zależności z `requirements.txt`. Jeśli w Twoim środowisku da się uruchomić PostgreSQL (np. `apt-get install postgresql` i `service postgresql start`), zrób to, utwórz użytkownika i bazę i uruchom testy. **Nie zastępuj PostgreSQL SQLite** — testy blokad wymagają PostgreSQL. Jeśli PostgreSQL jest niedostępny, napisz pełne testy, uruchom co się da (`python -m py_compile`, `manage.py check` z ustawionymi zmiennymi) i wyraźnie zaznacz w raporcie, że testów nie uruchomiono. Uruchomię je lokalnie przy przeglądzie.

## 4. Implementacja i granice techniczne

1. **`zarezerwuj(uzytkownik, seans_id, ilosc_miejsc)`** w `reservations/uslugi.py`, kolejność kroków:
   1. Walidacja wejścia bez bazy: zalogowany użytkownik, `ilosc_miejsc` typu `int` (nie `bool`) i ≥ 1.
   2. `with transaction.atomic():` — blokada wiersza seansu przez `select_for_update()` **przed** odczytem zajętości (przez `zajetosc.py`). Brak seansu → `seans_nie_istnieje`.
   3. Po uzyskaniu blokady: `timezone.now()`; jeśli `czas_rozpoczecia <= teraz` → `seans_rozpoczety`. Czas czytaj po blokadzie, bo oczekiwanie na blokadę mogło trwać.
   4. `dostepne = seans.ilosc_miejsc - zajete` z wartości odczytanych po blokadzie (pojemność też z zablokowanego wiersza, nie z obiektu sprzed transakcji). `ilosc_miejsc > dostepne` → `brak_miejsc`.
   5. Utwórz `Rezerwacja` ze statusem `potwierdzona` i `uzytkownik` z argumentu, wywołaj `full_clean()` przed zapisem, zwróć obiekt.
   Funkcja nie przyjmuje identyfikatora użytkownika z danych żądania; K13 przekaże `request.user`. Funkcja działa poprawnie także wewnątrz zewnętrznej transakcji (np. `ATOMIC_REQUESTS`).
2. **Docstring i komentarze** krótkie, po polsku, wyjaśniające dlaczego (blokada przed odczytem, czas po blokadzie). Zachowaj styl istniejących komentarzy w `zajetosc.py`.
3. **Admin K06 bez zmian zachowania.** Jeśli refaktoryzujesz `zajetosc.py`, wszystkie istniejące testy `repertoire` i `reservations` muszą przejść bez zmiany asercji.

**Poza zakresem:** widoki, URL-e, formularze, szablony, `login_required`, „Moje rezerwacje”, API, seed, archiwum, sale, zmiany modeli i migracje, anulowanie przez użytkownika.

## 5. Przewidywane pliki

| Plik | Zakres |
|---|---|
| `reservations/uslugi.py` (nowy) | Funkcja `zarezerwuj`. |
| `repertoire/zajetosc.py` | Tylko jeśli potrzebna funkcja zwracająca zablokowany seans; bez zmiany zachowania istniejących funkcji. |
| `reservations/tests.py` | Testy z §6. |
| `docs/course-coverage-changelog.md` | Sekcja K12 (§7). |

## 6. Kryteria akceptacji i weryfikacja

`TestCase` (logika):

| Test | Wynik |
|---|---|
| Poprawna rezerwacja przyszłego seansu | Jedna nowa `Rezerwacja`, status `potwierdzona`, właściwy użytkownik i seans, `kwota_grosze` = miejsca × aktualna cena (sprawdź też cenę 0). |
| Ostatnie wolne miejsca dokładnie | Rezerwacja równa dostępności przechodzi; następna na 1 miejsce → `brak_miejsc` z poprawnym `dostepne` = 0. |
| Przekroczenie dostępności | `brak_miejsc`, liczba rezerwacji bez zmian, komunikat z aktualną liczbą. |
| Anulowane rezerwacje nie zajmują miejsc | Po anulowaniu (tak jak Admin: `update` statusu) miejsca wracają do dostępności. |
| Zero, liczba ujemna, `bool`, nie-int | `nieprawidlowa_liczba`, brak zapisu, brak zapytania blokującego nie jest wymagany. |
| Seans rozpoczęty (start w przeszłości) i start równy „teraz” | `seans_rozpoczety`. Ustal „teraz” deterministycznie (`unittest.mock.patch` na `django.utils.timezone.now` w module usługi albo seans daleko w przeszłości/przyszłości) — bez zależności od zegara. |
| Nieistniejący seans | `seans_nie_istnieje`. |
| Gość (`AnonymousUser`) i `None` | `uzytkownik_niezalogowany`, brak zapisu. |
| Kilka rezerwacji jednej osoby na ten sam seans | Dwie odrębne rezerwacje, obie liczone do zajętości. |
| Administrator / superuser | Rezerwacja należy do przekazanego konta, te same reguły czasu i dostępności. |

`TransactionTestCase` na PostgreSQL (asercja `connection.vendor == "postgresql"`, wątki z osobnymi połączeniami jak w `BlokadaSeansuTests`, timeouty, `connection.close()` w wątkach, żadnych zawieszonych wątków):

| Test | Wynik |
|---|---|
| Dwie równoczesne próby o ostatnie miejsce | Wątek A trzyma blokadę seansu w otwartej transakcji (np. przez `zajete_miejsca_po_blokadzie`), wątek B wywołuje `zarezerwuj` i czeka. Po zapisie rezerwacji w A i commicie B dostaje `brak_miejsc`. Suma potwierdzonych miejsc ≤ pojemność. Dowód oczekiwania B: zdarzenie/znacznik czasu lub `pg_locks`, nie samo `sleep`. |
| Rezerwacja vs zmniejszenie pojemności | A blokuje seans tak jak `SeansAdminForm.clean`, zmniejsza `ilosc_miejsc` i commituje; B (`zarezerwuj`) czekał i liczy dostępność z nowej pojemności → `brak_miejsc` albo poprawny zapis zgodnie z nowymi danymi. Drugi wariant: B rezerwuje pierwszy, a A po blokadzie widzi nową zajętość i formularz Admina odrzuca pojemność poniżej sumy. |
| Blokada przed odczytem | Podczas trwania `zarezerwuj` (zatrzymanej np. przez patch kroku po blokadzie z `Event`) drugie połączenie dostaje `LockNotAvailable` przy `select_for_update(nowait=True)`. |

Uruchom (z PostgreSQL, patrz §3 pkt 3):

~~~bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test reservations repertoire -v 2
python manage.py test -v 1
git status --short --branch
git diff --check
git diff --stat
git diff
~~~

Przejrzyj pełną treść nowych plików. W raporcie podaj komendy, rzeczywiste wyniki i pominięcia. Testy współbieżności uruchom co najmniej 3 razy z rzędu (`python manage.py test reservations -v 1`), żeby wykluczyć niestabilność; podaj wyniki. Nie wykonuj resetu ani seeda na bazie roboczej.

## 7. Dokumentacja, review i Git

- Po implementacji i przeglądzie diffu uzupełnij istniejącą sekcję `## K12 — Transakcyjna logika rezerwacji` w `docs/course-coverage-changelog.md` (zastąp placeholder statusem i datą, dodaj weryfikację i pokrycie A/B/C/D). Otwieraj tylko wpisy mapy dla K12: `.ai/course-coverage-map.md` wiersz „L18, s. 21–24; L29, s. 13 — Transakcje, blokowanie rekordu i `transaction.atomic`” oraz wpisy dla testów (`TestCase`/`TransactionTestCase` mapa oznacza jako C) i `ValidationError`, jeśli istnieją. Dla A/B dodaj „Bazę wiedzy” wg `AGENTS.md`. Nie otwieraj PDF-ów i nie zgaduj stron; D gdy mapa nie wystarcza.
- Raport do review umieść w opisie PR: lista plików, wyniki testów (albo wyraźna informacja, że ich nie uruchomiono i dlaczego), sygnatura `zarezerwuj`, kody błędów, decyzje podjęte bez kontaktu ze mną i sposób użycia w K13 (przykład 3–5 linii z `form.add_error`). Nie oznaczaj K12 jako zaakceptowanego.
- Wpis do `docs/implementation-changelog.md` i synchronizację `.ai/implementation-roadmap.md` oraz `docs/implementation-dependencies.md` zrobimy dopiero po mojej akceptacji, osobnym poleceniem.
- Commituj na `feat/K12-reservation-service` w Conventional Commits (np. `feat: add transactional reservation service`, `test: cover reservation locking`) i otwórz PR do `main` z tytułem `feat: K12 transactional reservation service`. **Nie scalaj PR.** Merge nastąpi po mojej akceptacji.
