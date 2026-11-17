# KinoMania — przewodnik po projekcie

Dokument dla osoby, która szybko poznaje projekt: co działa i jak to sprawdzić ręcznie oraz gdzie w kodzie to leży. Aktualizowany przy każdym zaakceptowanym przyroście. Wymagania produktu są w `.ai/KinoMania_PRD_MVP.md`, a historia przyrostów w [implementation-changelog.md](implementation-changelog.md).

**Stan:** po K12 (17 listopada 2026). Gotowe: konfiguracja, modele (katalog, seans, rezerwacja), Django Admin dla katalogu, seansów i rezerwacji, słownik gatunków, opcjonalne plakaty i usługa rezerwacji. Jeszcze brak: strony dla użytkownika (logowanie, repertuar, rezerwacja, „Moje rezerwacje”), API, `seed_db`, numer sali, archiwum i format kwot w Adminie. Zobacz [graf zależności](implementation-dependencies.md).

## 1. Uruchomienie

Szczegółowa instrukcja jest w [README.md](../README.md): środowisko Pythona, PostgreSQL, plik `.env`, `migrate`, `createsuperuser`, `runserver`. Testy: `python manage.py test` (potrzebują PostgreSQL).

## 2. Co można sprawdzić ręcznie (po stronie użytkownika)

Na razie całość działa w Django Admin pod `http://127.0.0.1:8000/admin/` (konto superusera).

| Co sprawdzić | Gdzie i jak |
|---|---|
| Słownik gatunków | Po `migrate` baza ma 13 gatunków. W Adminie nie ma osobnej pozycji „Gatunki”; gatunki przypisuje się filmowi w inline na stronie filmu. |
| Film bez plakatu | Dodaj film, plakat zostaw pusty. Zapis przechodzi. Plik JPEG/PNG do 5 000 000 bajtów jest przyjęty, inny odrzucony błędem przy polu. |
| Seans | Dodaj seans: film, czas rozpoczęcia, pojemność (min. 1), cena w groszach. Lista pokazuje koniec, zajęte miejsca i cenę. |
| Ochrona pojemności | Gdy seans ma potwierdzone rezerwacje, próba ustawienia pojemności poniżej zajętości jest odrzucona komunikatem. |
| Rezerwacje | Lista rezerwacji z filtrami. Rezerwację można obejrzeć i anulować w całości przyciskiem „Anuluj”. Nie da się jej dodać, edytować ani usunąć. |
| Usługa rezerwacji (K12) | Nie ma jeszcze strony. W `python manage.py shell`: `from reservations.uslugi import zarezerwuj`, potem `zarezerwuj(uzytkownik, seans.pk, 2)`. Wynik to nowa rezerwacja ze statusem `potwierdzona` albo `ValidationError` z kodem (np. `brak_miejsc`, `seans_rozpoczety`). |

## 3. Mapa kodu

Aplikacje Django (nazwy domenowe po polsku, kod ogólny po angielsku):

| Katalog | Odpowiada za | Kluczowe pliki |
|---|---|---|
| `config/` | Ustawienia projektu, adresy URL, baza z `.env`, media | `settings.py`, `urls.py` |
| `catalog/` | Katalog: `Film`, `Aktor`, `Rezyser`, `Gatunek`; walidacja obrazów; grafika zastępcza | `models.py`, `admin.py` (inline'y obsady, reżyserów i gatunków), `validators.py`, `static/catalog/grafika-zastepcza.png` |
| `repertoire/` | `Seans` i wyliczanie zajętości miejsc | `models.py` (`Seans.czas_zakonczenia` wylicza koniec z czasu trwania filmu), `admin.py` (`SeansAdminForm.clean` pilnuje pojemności), `zajetosc.py` |
| `reservations/` | `Rezerwacja`, panel anulowania, usługa rezerwacji | `models.py` (`kwota_grosze` liczy z aktualnej ceny seansu), `admin.py` (tylko podgląd i anulowanie), `uslugi.py` (`zarezerwuj`) |

Brak jeszcze: `accounts/` (strony logowania, K09) i widoków publicznych (K10, K11, K13, K14), API (K15, K16).

## 4. Model danych w skrócie

- `Film` ma relacje wiele-do-wielu z `Aktor`, `Rezyser` i `Gatunek`. Tabele łącznikowe tworzy Django.
- `Seans` należy do jednego filmu. Koniec seansu jest wyliczany, a nie zapisywany. Cena jest w groszach.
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
| `catalog/tests.py` | Modele katalogu, słownik gatunków, walidacja obrazów, Admin katalogu |
| `repertoire/tests.py` | Seans i obliczanie końca |
| `reservations/tests.py` | Model rezerwacji, Admin rezerwacji, usługa `zarezerwuj` (`UslugaRezerwacjiTests`) oraz współbieżność na PostgreSQL (`WspolbiezneRezerwacjeTests`, `TransactionTestCase`) |

Stan po K12: 121 testów, wszystkie zaliczone.

## 7. Co dalej

Kolejność i gotowość przyrostów: [implementation-dependencies.md](implementation-dependencies.md). Najbliższe: K09 (konta), K06B (sale, archiwum, kwoty), potem K07–K08 (dane testowe), K10–K11 (strony), K13–K14 (formularz i „Moje rezerwacje”), K15–K16 (API), K17 (odbiór).
