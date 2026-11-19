# KinoMania — przewodnik po projekcie

Dokument dla osoby, która szybko poznaje projekt: co działa i jak to sprawdzić ręcznie oraz gdzie w kodzie to leży. Aktualizowany przy każdym zaakceptowanym przyroście. Wymagania produktu są w `.ai/KinoMania_PRD_MVP.md`, a historia przyrostów w [implementation-changelog.md](implementation-changelog.md).

**Stan:** po akceptacji K08 i pierwszego etapu refaktoru P1 (branch `refactor/drobne-uproszczenia`, 19 listopada 2026). Gotowe: konfiguracja, modele (katalog, seans, rezerwacja), Django Admin dla katalogu, seansów i rezerwacji, słownik gatunków, opcjonalne plakaty, usługa rezerwacji, formularz i potwierdzenie rezerwacji, strona „Moje rezerwacje”, publiczne API seansów (lista, szczegóły, OpenAPI i Swagger UI) oraz rejestracja, logowanie i wylogowanie. Gotowe są też numery sal 1–3 z kontrolą kolizji, archiwizacja filmów i kwoty w złotych w Adminie. K10 dostarcza stronę główną i szczegóły filmu. K07 dostarcza komendę `seed_db` z Fakerem. K08 dostarcza `python manage.py seed_db --reset --yes`. K11 dostarcza stronę repertuaru. K13 dostarcza formularz rezerwacji i potwierdzenie. K14 dostarcza listę własnych rezerwacji. K15 dostarcza `GET /api/v1/screenings/`. K16 dostarcza `GET /api/v1/screenings/{id}/`, `/api/schema/` i `/api/docs/`. Refaktor P1 nie zmienia zachowania: `.env` wczytuje `python-dotenv`, strefę czasu daje wyłącznie `TIME_ZONE`, a koniec seansu liczy jedna funkcja. Zobacz [graf zależności](implementation-dependencies.md).

## 1. Uruchomienie

Szczegółowa instrukcja jest w [README.md](../README.md): środowisko Pythona, PostgreSQL, plik `.env`, `migrate`, `createsuperuser`, `runserver`. Testy: `python manage.py test` (potrzebują PostgreSQL).

## 2. Co można sprawdzić ręcznie (po stronie użytkownika)

Strony kina są publiczne. Do przygotowania danych filmu lub seansu służy Django Admin pod `/admin/` (konto z odpowiednimi uprawnieniami).

| Co sprawdzić | Gdzie i jak |
|---|---|
| Strona główna (K10) | Otwórz `/` jako gość, a następnie po zalogowaniu. W obu stanach nawigacja zawiera „Strona główna” i „Repertuar”. |
| Repertuar (K11) | Otwórz `/repertuar/` z obu odnośników „Repertuar” (nawigacja i strona główna), jako gość i po zalogowaniu. Sprawdź filtry daty, tytułu, gatunku, dostępności i czasu trwania oraz paginację z zachowaniem filtrów. Data spoza lat 1900–2999, na przykład `?date=9999-12-31`, pokazuje błąd przy polu i nie pokazuje listy. |
| Szczegóły filmu (K10) | Wejdź na `/filmy/<id>/` dla filmu z Admina. Sprawdź plakat, obsadę, reżyserów i przyszłe pokazy. Przy przyszłym seansie z wolnymi miejscami jest odnośnik „Zarezerwuj”. Przy pełnym seansie zostaje etykieta „Brak wolnych miejsc”, bez odnośnika. Archiwalny film zwraca 404 również po zalogowaniu do Admina. |
| Słownik gatunków | Po `migrate` baza ma 13 gatunków. W Adminie nie ma osobnej pozycji „Gatunki”; gatunki przypisuje się filmowi w inline na stronie filmu. |
| Film bez plakatu | Dodaj film, plakat zostaw pusty. Zapis przechodzi. Plik JPEG/PNG do 5 000 000 bajtów jest przyjęty, inny odrzucony błędem przy polu. |
| Seans | Dodaj seans: film, czas rozpoczęcia, pojemność (min. 1), cena w groszach. Lista pokazuje koniec, zajęte miejsca i cenę. |
| Ochrona pojemności | Gdy seans ma potwierdzone rezerwacje, próba ustawienia pojemności poniżej zajętości jest odrzucona komunikatem. |
| Sale i kolizje (K06B) | W Adminie wybierz salę 1–3. Dodanie seansu nachodzącego na inny w tej samej sali jest odrzucone komunikatem ze wskazaniem kolidujących pokazów; ta sama godzina w innej sali albo start dokładnie w chwili końca poprzedniego jest dozwolony. Zmiana czasu trwania filmu, która spowodowałaby kolizję, też jest odrzucana. |
| Archiwum (K06B) | W formularzu filmu zaznacz „czy archiwum”. Film z trwającym lub przyszłym seansem odrzuca archiwizację. |
| Kwoty (K06B) | Cenę seansu wpisujesz w złotych (np. `24,99`, także `0,00`); listy Admina pokazują `24,99 zł` albo `Free`, także kwotę rezerwacji. |
| Dane testowe (K07) | Po `migrate` uruchom `python manage.py seed_db`. Komenda tworzy 19 filmów (w tym 3 archiwalne z zakończonymi pokazami), 36 aktorów, 10 reżyserów, seanse na 5 dni w salach 1–3 i rezerwacje demonstracyjne konta `widz_demo`. Drugie uruchomienie niczego nie duplikuje, a rekordy dodane ręcznie w Adminie zostają. |
| Reset danych (K08) | Na osobnej, pustej bazie, nie na bazie roboczej. Ustaw na przykład `DB_NAME=kinomania_reset`, uruchom `migrate`, a potem `python manage.py seed_db`. W Adminie dodaj film ręcznie. Uruchom `python manage.py seed_db --reset --yes`. Ręczny film znika. Konta i 13 gatunków zostają, a wynik podaje nazwę bazy. Samo `python manage.py seed_db --reset` odmawia i nic nie usuwa. |
| Rezerwacje | Lista rezerwacji z filtrami. Rezerwację można obejrzeć i anulować w całości przyciskiem „Anuluj”. Nie da się jej dodać, edytować ani usunąć. Listy Film, Aktor, Reżyser, Seans i Rezerwacja pokazują po 10 pozycji na stronie. |
| Rejestracja i logowanie (K09) | `/konto/rejestracja/` tworzy konto (nazwa użytkownika i dwa hasła, bez e-maila) i przekierowuje do `/konto/logowanie/` z komunikatem. Po zalogowaniu nawigacja pokazuje przycisk „Wyloguj” (POST z CSRF). Adres `/konto/wylogowanie/` otwarty z przeglądarki (GET) zwraca 405. Po zalogowaniu trafiasz na stronę główną albo pod bezpieczny adres z parametru `next`. |
| Usługa rezerwacji (K12) | Zapis miejsc robi `zarezerwuj` w `reservations/uslugi.py`. Stronę formularza dostarcza K13. W `python manage.py shell`: `from reservations.uslugi import zarezerwuj`, potem `zarezerwuj(uzytkownik, seans.pk, 2)`. Wynik to nowa rezerwacja ze statusem `potwierdzona` albo `ValidationError` z kodem (np. `brak_miejsc`, `seans_rozpoczety`). |
| Rezerwacja (K13) | Na stronie filmu, przy przyszłym seansie z wolnymi miejscami, otwórz „Zarezerwuj” (`/rezerwacje/seans/<id>/`). Gość trafia na logowanie i po zalogowaniu wraca do tego formularza. Wpisz liczbę miejsc i wyślij. Po sukcesie jest potwierdzenie `/rezerwacje/<pk>/potwierdzenie/` z salą, godziną warszawską, liczbą miejsc i kwotą (`Free` przy cenie zero). Seans pełny nie ma odnośnika. Seans rozpoczęty pokazuje komunikat bez formularza; adres `/rezerwacje/seans/<id>/` trzeba wpisać ręcznie, bo strona filmu pokazuje tylko przyszłe seanse. Cudze potwierdzenie zwraca 404. |
| Moje rezerwacje (K14) | Zaloguj się i otwórz „Moje rezerwacje” w nawigacji albo odnośnik o tej samej nazwie na potwierdzeniu. Adres to `/konto/rezerwacje/`. Brak cudzych: załóż drugie konto przez `/konto/rejestracja/` (wiersz „Rejestracja i logowanie (K09)”) i zarezerwuj nim seans. Na liście pierwszego konta nie ma tej rezerwacji. Po zalogowaniu drugim kontem widać tylko jego rezerwację, bez rezerwacji pierwszego. Lista pokazuje tylko własne wiersze: tytuł, godzinę warszawską, salę, liczbę miejsc, status, kwotę oraz „Zarezerwowano: d.m.Y, H:i” (data utworzenia rezerwacji w czasie warszawskim; starsze rezerwacje mają datę z migracji `0003`, więc przybliżoną). Najnowsza rezerwacja jest na górze. Widać rezerwacje potwierdzone i anulowane. Anulowaną bierzesz z wiersza „Rezerwacje”: w Adminie anulujesz całą rezerwację przyciskiem „Anuluj”, potem otwierasz `/konto/rezerwacje/`. Nie ma przycisku anulowania. Archiwum: w Adminie nie dodasz rezerwacji. Dodaj film, który ma tylko jeden seans, przyszły i z wolnymi miejscami, i zarezerwuj go na stronie filmu (wiersz „Rezerwacja (K13)”). W Adminie ustaw czas rozpoczęcia tego seansu tak, aby pokaz już się skończył. Zapis czasu przechodzi, gdy film nie jest w archiwum i sala nie koliduje z innym pokazem. Potem w formularzu filmu zaznacz „czy archiwum” i zapisz. To przechodzi, gdy film nie ma trwającego ani przyszłego pokazu. Otwórz `/konto/rezerwacje/`. Tytuł filmu archiwalnego nie jest odnośnikiem. Gość jest kierowany do logowania z parametrem `next` i po zalogowaniu wraca na listę. |
| API: lista seansów (K15) | Otwórz `/api/v1/screenings/` w przeglądarce. Sprawdź kilka filtrów, na przykład `?search=` z fragmentem tytułu, `?available_only=true` oraz `?genre=` z ID gatunku wziętym z listy rozwijanej na `/repertuar/` (wartość wybranej opcji albo parametr `genre` w adresie po zastosowaniu filtra). Błędny parametr, na przykład `?date=abc`, daje `400` w formacie JSON z kodem `invalid_query`. Metoda inna niż GET daje `405`, na przykład `curl -X POST http://127.0.0.1:8000/api/v1/screenings/`. Logowanie nie jest potrzebne. |
| API: szczegóły i dokumentacja (K16) | Jeśli baza nie ma seansów, uruchom `python manage.py seed_db` (wiersz „Dane testowe (K07)”). Otwórz `/api/docs/` i wykonaj oba endpointy w Swagger UI. Strona ładuje CSS i JS z CDN, więc przeglądarka potrzebuje internetu. Schemat: `curl http://127.0.0.1:8000/api/schema/` zwraca YAML. Lista z filtrem: `curl "http://127.0.0.1:8000/api/v1/screenings/?available_only=true"`. Z pola `id` w odpowiedzi wywołaj `GET /api/v1/screenings/{id}/`. Adresy `/api/v1/screenings/abc/` i `/api/v1/screenings/0/` oraz nieistniejące ID dają `404` w JSON. `?date=abc` na liście daje `400`. `curl -X POST http://127.0.0.1:8000/api/v1/screenings/` oraz to samo na adresie szczegółów dają `405`. Logowanie nie jest potrzebne. |

## 3. Mapa kodu

Aplikacje Django (nazwy domenowe po polsku, kod ogólny po angielsku):

| Katalog | Odpowiada za | Kluczowe pliki |
|---|---|---|
| `config/` | Ustawienia projektu, adresy URL, baza z `.env`, media | `settings.py` (`.env` przez `load_dotenv` z `python-dotenv`, `TIME_ZONE = "Europe/Warsaw"`, DRF i `drf-spectacular`), `urls.py` (trasy `/api/schema/` i `/api/docs/`) |
| `catalog/` | Katalog: `Film`, `Aktor`, `Rezyser`, `Gatunek`; walidacja obrazów, grafika zastępcza, strona główna i szczegóły filmu | `views.py`, `urls.py`, `templates/catalog/`, `models.py`, `admin.py` (inline'y obsady, reżyserów i gatunków), `validators.py`, `static/catalog/grafika-zastepcza.png`, `seed.py` (zestaw danych testowych z Fakera; reset: `usun_dane_domenowe`, `zresetuj_baze`) i `management/commands/seed_db.py` (komenda, flagi `--reset` i `--yes`) |
| `repertoire/` | `Seans`, wyliczanie zajętości miejsc, publiczny repertuar HTML oraz lista i szczegóły seansów API | `models.py` (`Seans.czas_zakonczenia` wylicza koniec z czasu trwania filmu przez `koniec_pokazu`), `admin.py` (`SeansAdminForm.clean` pilnuje pojemności i wywołuje kontrolę harmonogramu), `harmonogram.py` (`koniec_pokazu` liczy koniec w UTC, odporny na zmianę czasu; blokada `pg_advisory_xact_lock`, kolizje w salach, reguły archiwum, `zapisz_seans_w_harmonogramie` dla zapisów spoza Admina), `kwoty.py` (złote ↔ grosze, format `24,99 zł` / `Free`), `zajetosc.py`, `views.py`, `forms.py`, `repertuar.py` (zapytanie kart, granice dnia przez `timezone.make_aware`, `seans_publiczny`), `urls.py`, `templates/repertoire/`, `api_urls.py` (trasy `/api/v1/screenings/` i `/api/v1/screenings/<id>/`), `api_views.py` (lista, szczegóły i paginacja), `api_schema.py` (opisy OpenAPI), `api_negocjacja.py`, `api_filtry.py`, `api_bledy.py`, `serializers.py` |
| `accounts/` | Strony kont: rejestracja (`views.register`), logowanie i wylogowanie (wbudowane `LoginView` i `LogoutView`), lista własnych rezerwacji (`views.moje_rezerwacje` pod `/konto/rezerwacje/`) | `views.py`, `urls.py` (prefiks `/konto/`), `templates/accounts/` (w tym `moje_rezerwacje.html`), testy w `tests.py`, `test_urls.py` i `test_rezerwacje.py` |
| `templates/` | Wspólny `base.html`: nawigacja zależna od `user.is_authenticated`, komunikaty Django Messages, krótki CSS | `base.html` |
| `reservations/` | `Rezerwacja`, panel anulowania, usługa rezerwacji, formularz i potwierdzenie. Strona „Moje rezerwacje” jest w `accounts` | `models.py` (`kwota_grosze` liczy z aktualnej ceny seansu; `czas_utworzenia` jest ustawiane przy pierwszym zapisie), `admin.py` (tylko podgląd i anulowanie), `uslugi.py` (`zarezerwuj`), `views.py`, `forms.py`, `urls.py`, `templates/reservations/` |

`LOGIN_REDIRECT_URL` wskazuje `catalog:strona_glowna` (`/`). Oba odnośniki „Repertuar”, w nawigacji i na stronie głównej, używają `{% url 'repertoire:repertuar' %}` i prowadzą pod `/repertuar/`. Przyszły seans z wolnymi miejscami na stronie filmu ma odnośnik „Zarezerwuj” do `reservations:rezerwuj` (`/rezerwacje/seans/<id>/`). Zalogowany użytkownik ma w nawigacji odnośnik „Moje rezerwacje” do `accounts:moje_rezerwacje` (`/konto/rezerwacje/`).

## 4. Model danych w skrócie

- `Film` ma relacje wiele-do-wielu z `Aktor`, `Rezyser` i `Gatunek`. Tabele łącznikowe tworzy Django.
- `Seans` należy do jednego filmu i ma numer sali 1, 2 lub 3 (`numer_sali`). Koniec seansu jest wyliczany, a nie zapisywany. Cena jest w groszach. W jednej sali pokazy nie mogą się nakładać (koniec jednego może być początkiem następnego), a różne sale grają równolegle.
- `Film.czy_archiwum` (domyślnie `False`): archiwizować można tylko film bez trwających i przyszłych seansów. Nowy seans archiwalnego filmu wymaga najpierw przywrócenia filmu.
- `Rezerwacja` należy do seansu i do użytkownika Django (`settings.AUTH_USER_MODEL`). Status: `potwierdzona` albo `anulowana`. Nie ma zapisanej kopii ceny. `czas_utworzenia` jest ustawiane raz, przy pierwszym zapisie. Starsze wiersze z migracji `reservations.0003` mają czas wykonania tej migracji, więc data jest przybliżona. Usunięcie seansu lub konta usuwa jej rezerwacje (`CASCADE`).
- Zajęte miejsca seansu to suma miejsc z rezerwacji `potwierdzona`.

## 5. Jak działa rezerwacja miejsc (K12)

Funkcja `zarezerwuj(uzytkownik, seans_id, ilosc_miejsc)` w `reservations/uslugi.py`:

1. Odrzuca gościa, konto nieaktywne i liczbę miejsc, która nie jest dodatnią liczbą całkowitą.
2. Odczytuje seans bez blokady i odrzuca już rozpoczęty (szybka ścieżka).
3. Otwiera transakcję i woła `seans_i_zajetosc_po_blokadzie` z `repertoire/zajetosc.py`. Ta funkcja blokuje wiersz seansu przez `select_for_update()` i dopiero potem liczy zajęte miejsca. Dzięki temu dwie równoczesne próby nie przekroczą pojemności.
4. Ponownie sprawdza, czy seans się nie rozpoczął, bo mógł zacząć się podczas oczekiwania na blokadę.
5. Odrzuca żądanie, gdy miejsc jest za mało, i zapisuje rezerwację `potwierdzona`.

Tej samej blokady używa walidacja pojemności w Adminie, więc zmiana pojemności i rezerwacja nigdy nie liczą zajętości równocześnie.

Widok formularza w `reservations/views.py` po poprawnej liczbie miejsc woła wyłącznie `zarezerwuj` i nie powtarza kontroli dostępności, czasu ani transakcji.

## 6. Testy

| Plik | Co sprawdza |
|---|---|
| `catalog/test_views.py` | Strona główna, film, media i puste sekcje, role, seanse z salą i ceną oraz stała liczba zapytań |
| `catalog/test_seed.py` | Generator danych `seed_db`: idempotencja, progi paginacji, sale, archiwum, plakaty i tryb resetu `--reset --yes` |
| `catalog/tests.py` | Modele katalogu, słownik gatunków, walidacja obrazów, Admin katalogu |
| `accounts/tests.py`, `accounts/test_urls.py` | Rejestracja i błędy formularza, logowanie trzech ról, ogólny błąd logowania, bezpieczne `next`, CSRF, wylogowanie POST, nawigacja |
| `accounts/test_rezerwacje.py` | Lista własnych rezerwacji: gość i `next`, izolacja cudzych rekordów, oba statusy, film archiwalny, kolejność, kwota, 405 i brak anulowania |
| `repertoire/tests.py`, `repertoire/test_harmonogram.py` | Seans i obliczanie końca; sale, kolizje, archiwum, kwoty i współbieżność zapisów harmonogramu na PostgreSQL |
| `repertoire/test_views.py` | Strona repertuaru: filtry, paginacja, archiwum, sortowanie kart i błąd daty spoza lat 1900–2999 |
| `repertoire/test_api.py` | Lista `GET /api/v1/screenings/`: filtry, paginacja, archiwum, błędy JSON, metody inne niż GET i negocjacja treści |
| `repertoire/test_api_szczegoly.py` | Szczegóły `GET /api/v1/screenings/{id}/`: pola, archiwum, identyfikator, dostępność, metody i brak danych rezerwujących |
| `repertoire/test_openapi.py` | Schemat `/api/schema/`, Swagger `/api/docs/` oraz zgodność opisów z odpowiedziami |
| `reservations/tests.py` | Model rezerwacji, w tym pole `czas_utworzenia` i migracja `0003`, Admin rezerwacji, usługa `zarezerwuj` (`UslugaRezerwacjiTests`) oraz współbieżność na PostgreSQL (`WspolbiezneRezerwacjeTests`, `TransactionTestCase`) |
| `reservations/test_admin_stronicowanie.py` | Listy Admina filmu, aktora, reżysera, seansu i rezerwacji po 10 pozycji |
| `reservations/test_views.py` | Formularz i potwierdzenie: gość i `next`, CSRF, role, seans pełny i rozpoczęty oraz odnośnik „Zarezerwuj” na stronie filmu |

Po K08 zestaw liczy 319 testów na PostgreSQL 17.11 (307 na `main` po K16 oraz 12 nowych w `catalog/test_seed.py`). P1 nie dodaje testów; w `catalog/test_seed.py` pomocnicze wywołania `seed_db` przekazują `no_color=True`, żeby kolorowy terminal nie psuł porównań tekstu. Przypadki do ręcznego sprawdzenia przed prezentacją są w [testy-manualne.md](testy-manualne.md).

## 7. Co dalej

Kolejność i gotowość przyrostów: [implementation-dependencies.md](implementation-dependencies.md). Gotowe do startu jest K17 (odbiór MVP). K08 jest ukończone i zaakceptowane. Refaktor poza roadmapą: P1 jest na branchu `refactor/drobne-uproszczenia` i czeka na scalenie do `main`; etapy P2–P8 nie wchodzą do tego stanu.
