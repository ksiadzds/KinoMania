# KinoMania — przewodnik po projekcie

Dokument dla osoby, która szybko poznaje projekt: co działa i jak to sprawdzić ręcznie oraz gdzie w kodzie to leży. Aktualizowany przy każdym zaakceptowanym przyroście. Wymagania produktu są w `.ai/KinoMania_PRD_MVP.md`, a historia przyrostów w [implementation-changelog.md](implementation-changelog.md).

**Stan:** po akceptacji K10 (18 listopada 2026). Gotowe: konfiguracja, modele (katalog, seans, rezerwacja), Django Admin dla katalogu, seansów i rezerwacji, słownik gatunków, opcjonalne plakaty, usługa rezerwacji oraz rejestracja, logowanie i wylogowanie. Gotowe są też numery sal 1–3 z kontrolą kolizji, archiwizacja filmów i kwoty w złotych w Adminie. K10 dostarcza stronę główną i szczegóły filmu. Na branchu K07 do przeglądu jest komenda `seed_db` z Fakerem (18 listopada 2026). Jeszcze brak: repertuar, formularz rezerwacji i „Moje rezerwacje”, API oraz reset seedera (K08). Zobacz [graf zależności](implementation-dependencies.md).

## 1. Uruchomienie

Szczegółowa instrukcja jest w [README.md](../README.md): środowisko Pythona, PostgreSQL, plik `.env`, `migrate`, `createsuperuser`, `runserver`. Testy: `python manage.py test` (potrzebują PostgreSQL).

## 2. Co można sprawdzić ręcznie (po stronie użytkownika)

Strony kina są publiczne. Do przygotowania danych filmu lub seansu służy Django Admin pod `/admin/` (konto z odpowiednimi uprawnieniami).

| Co sprawdzić | Gdzie i jak |
|---|---|
| Strona główna (K10) | Otwórz `/` jako gość, a następnie po zalogowaniu. W obu stanach nawigacja zawiera „Strona główna” i „Repertuar”. |
| Szczegóły filmu (K10) | Wejdź na `/filmy/<id>/` dla filmu z Admina. Sprawdź plakat, obsadę, reżyserów i przyszłe pokazy. Przy pełnym seansie zobaczysz „Brak wolnych miejsc”. Archiwalny film zwraca 404 również po zalogowaniu do Admina. |
| Słownik gatunków | Po `migrate` baza ma 13 gatunków. W Adminie nie ma osobnej pozycji „Gatunki”; gatunki przypisuje się filmowi w inline na stronie filmu. |
| Film bez plakatu | Dodaj film, plakat zostaw pusty. Zapis przechodzi. Plik JPEG/PNG do 5 000 000 bajtów jest przyjęty, inny odrzucony błędem przy polu. |
| Seans | Dodaj seans: film, czas rozpoczęcia, pojemność (min. 1), cena w groszach. Lista pokazuje koniec, zajęte miejsca i cenę. |
| Ochrona pojemności | Gdy seans ma potwierdzone rezerwacje, próba ustawienia pojemności poniżej zajętości jest odrzucona komunikatem. |
| Sale i kolizje (K06B) | W Adminie wybierz salę 1–3. Dodanie seansu nachodzącego na inny w tej samej sali jest odrzucone komunikatem ze wskazaniem kolidujących pokazów; ta sama godzina w innej sali albo start dokładnie w chwili końca poprzedniego jest dozwolony. Zmiana czasu trwania filmu, która spowodowałaby kolizję, też jest odrzucana. |
| Archiwum (K06B) | W formularzu filmu zaznacz „czy archiwum”. Film z trwającym lub przyszłym seansem odrzuca archiwizację. |
| Kwoty (K06B) | Cenę seansu wpisujesz w złotych (np. `24,99`, także `0,00`); listy Admina pokazują `24,99 zł` albo `Free`, także kwotę rezerwacji. |
| Rezerwacje | Lista rezerwacji z filtrami. Rezerwację można obejrzeć i anulować w całości przyciskiem „Anuluj”. Nie da się jej dodać, edytować ani usunąć. |
| Rejestracja i logowanie (K09) | `/konto/rejestracja/` tworzy konto (nazwa użytkownika i dwa hasła, bez e-maila) i przekierowuje do `/konto/logowanie/` z komunikatem. Po zalogowaniu nawigacja pokazuje przycisk „Wyloguj” (POST z CSRF). Adres `/konto/wylogowanie/` otwarty z przeglądarki (GET) zwraca 405. Po zalogowaniu trafiasz na stronę główną albo pod bezpieczny adres z parametru `next`. |
| Usługa rezerwacji (K12) | Nie ma jeszcze strony. W `python manage.py shell`: `from reservations.uslugi import zarezerwuj`, potem `zarezerwuj(uzytkownik, seans.pk, 2)`. Wynik to nowa rezerwacja ze statusem `potwierdzona` albo `ValidationError` z kodem (np. `brak_miejsc`, `seans_rozpoczety`). |

## 3. Mapa kodu

Aplikacje Django (nazwy domenowe po polsku, kod ogólny po angielsku):

| Katalog | Odpowiada za | Kluczowe pliki |
|---|---|---|
| `config/` | Ustawienia projektu, adresy URL, baza z `.env`, media | `settings.py`, `urls.py` |
| `catalog/` | Katalog: `Film`, `Aktor`, `Rezyser`, `Gatunek`; walidacja obrazów, grafika zastępcza, strona główna i szczegóły filmu | `views.py`, `urls.py`, `templates/catalog/`, `models.py`, `admin.py` (inline'y obsady, reżyserów i gatunków), `validators.py`, `static/catalog/grafika-zastepcza.png` |
| `repertoire/` | `Seans` i wyliczanie zajętości miejsc | `models.py` (`Seans.czas_zakonczenia` wylicza koniec z czasu trwania filmu), `admin.py` (`SeansAdminForm.clean` pilnuje pojemności i wywołuje kontrolę harmonogramu), `harmonogram.py` (blokada `pg_advisory_xact_lock`, kolizje w salach, reguły archiwum, `zapisz_seans_w_harmonogramie` dla zapisów spoza Admina), `kwoty.py` (złote ↔ grosze, format `24,99 zł` / `Free`), `zajetosc.py` |
| `accounts/` | Strony kont: rejestracja (`views.register`), logowanie i wylogowanie (wbudowane `LoginView` i `LogoutView`), szablony kont | `views.py`, `urls.py` (prefiks `/konto/`), `templates/accounts/`, testy w `tests.py` i `test_urls.py` |
| `templates/` | Wspólny `base.html`: nawigacja zależna od `user.is_authenticated`, komunikaty Django Messages, krótki CSS | `base.html` |
| `reservations/` | `Rezerwacja`, panel anulowania, usługa rezerwacji | `models.py` (`kwota_grosze` liczy z aktualnej ceny seansu), `admin.py` (tylko podgląd i anulowanie), `uslugi.py` (`zarezerwuj`) |

`LOGIN_REDIRECT_URL` wskazuje `catalog:strona_glowna` (`/`). K11 dostarczy widok repertuaru i podmieni oba stałe odnośniki `/repertuar/` na nazwę trasy. K13 doda akcję rezerwacji przy dostępnym seansie na stronie filmu.

## 4. Model danych w skrócie

- `Film` ma relacje wiele-do-wielu z `Aktor`, `Rezyser` i `Gatunek`. Tabele łącznikowe tworzy Django.
- `Seans` należy do jednego filmu i ma numer sali 1, 2 lub 3 (`numer_sali`). Koniec seansu jest wyliczany, a nie zapisywany. Cena jest w groszach. W jednej sali pokazy nie mogą się nakładać (koniec jednego może być początkiem następnego), a różne sale grają równolegle.
- `Film.czy_archiwum` (domyślnie `False`): archiwizować można tylko film bez trwających i przyszłych seansów. Nowy seans archiwalnego filmu wymaga najpierw przywrócenia filmu.
- `Rezerwacja` należy do seansu i do użytkownika Django (`settings.AUTH_USER_MODEL`). Status: `potwierdzona` albo `anulowana`. Nie ma zapisanej kopii ceny. Usunięcie seansu lub konta usuwa jej rezerwacje (`CASCADE`).
- Zajęte miejsca seansu to suma miejsc z rezerwacji `potwierdzona`.

## 5. Jak działa rezerwacja miejsc (K12)

Funkcja `zarezerwuj(uzytkownik, seans_id, ilosc_miejsc)` w `reservations/uslugi.py`:

1. Odrzuca gościa, konto nieaktywne i liczbę miejsc, która nie jest dodatnią liczbą całkowitą.
2. Odczytuje seans bez blokady i odrzuca już rozpoczęty (szybka ścieżka).
3. Otwiera transakcję i woła `seans_i_zajetosc_po_blokadzie` z `repertoire/zajetosc.py`. Ta funkcja blokuje wiersz seansu przez `select_for_update()` i dopiero potem liczy zajęte miejsca. Dzięki temu dwie równoczesne próby nie przekroczą pojemności.
4. Ponownie sprawdza, czy seans się nie rozpoczął, bo mógł zacząć się podczas oczekiwania na blokadę.
5. Odrzuca żądanie, gdy miejsc jest za mało, i zapisuje rezerwację `potwierdzona`.

Tej samej blokady używa walidacja pojemności w Adminie, więc zmiana pojemności i rezerwacja nigdy nie liczą zajętości równocześnie.

## 6. Testy

| Plik | Co sprawdza |
|---|---|
| `catalog/test_views.py` | Strona główna, film, media i puste sekcje, role, seanse z salą i ceną oraz stała liczba zapytań |
| `catalog/tests.py` | Modele katalogu, słownik gatunków, walidacja obrazów, Admin katalogu |
| `accounts/tests.py`, `accounts/test_urls.py` | Rejestracja i błędy formularza, logowanie trzech ról, ogólny błąd logowania, bezpieczne `next`, CSRF, wylogowanie POST, nawigacja |
| `repertoire/tests.py`, `repertoire/test_harmonogram.py` | Seans i obliczanie końca; sale, kolizje, archiwum, kwoty i współbieżność zapisów harmonogramu na PostgreSQL |
| `reservations/tests.py` | Model rezerwacji, Admin rezerwacji, usługa `zarezerwuj` (`UslugaRezerwacjiTests`) oraz współbieżność na PostgreSQL (`WspolbiezneRezerwacjeTests`, `TransactionTestCase`) |

Na branchu K10 przeszły wszystkie 184 testy na PostgreSQL 17.11, w tym siedem nowych testów stron katalogu.

## 7. Co dalej

Kolejność i gotowość przyrostów: [implementation-dependencies.md](implementation-dependencies.md). Gotowe do startu są K07 (dane testowe), K11 (repertuar), K13 (formularz i potwierdzenie), K14 („Moje rezerwacje”) i K15 (lista API).
