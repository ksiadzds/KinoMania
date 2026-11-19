# KinoMania — diagram bazy danych

Diagram modeli aplikacji (PostgreSQL). Źródło prawdy to `catalog/models.py`, `repertoire/models.py` i `reservations/models.py`. Wymagania i uzasadnienia są w `.ai/KinoMania_PRD_MVP.md` (sekcja 5) oraz `.ai/db-plan.md`.

Klucze główne wszystkich tabel domenowych to `BigAutoField` (`default_auto_field` w `apps.py` każdej aplikacji). Tabele łączące wiele do wielu tworzy Django automatycznie, więc nie ma dla nich własnych modeli.

## Diagram

```mermaid
erDiagram
    AUTH_USER {
        bigint id PK
        string username UK
    }

    AKTOR {
        bigint id PK
        string imie_nazwisko
        image zdjecie "opcjonalne, JPEG/PNG do 5 MB"
    }

    REZYSER {
        bigint id PK
        string imie_nazwisko
        image zdjecie "opcjonalne, JPEG/PNG do 5 MB"
    }

    GATUNEK {
        bigint id PK
        string nazwa UK "slownik 13 gatunkow z migracji"
    }

    FILM {
        bigint id PK
        string tytul
        text opis "wymagany"
        date data_premiery
        int czas_trwania_minut "dodatnia, sprawdza full_clean()"
        image plakat "opcjonalny, JPEG/PNG do 5 MB"
        url zwiastun_url "opcjonalny"
        bool czy_archiwum "domyslnie false"
    }

    FILM_AKTORZY {
        bigint id PK
        bigint film_id FK
        bigint aktor_id FK
    }

    FILM_REZYSERZY {
        bigint id PK
        bigint film_id FK
        bigint rezyser_id FK
    }

    FILM_GATUNKI {
        bigint id PK
        bigint film_id FK
        bigint gatunek_id FK
    }

    SEANS {
        bigint id PK
        bigint film_id FK "PROTECT"
        datetime czas_rozpoczecia
        int numer_sali "1, 2 lub 3"
        int ilosc_miejsc "pojemnosc, CHECK >= 1"
        int cena_grosze "CHECK >= 0, 0 = bezplatny"
    }

    REZERWACJA {
        bigint id PK
        bigint seans_id FK "CASCADE"
        bigint uzytkownik_id FK "CASCADE"
        int ilosc_miejsc "CHECK >= 1"
        string status "potwierdzona lub anulowana"
        datetime czas_utworzenia "auto_now_add"
    }

    FILM ||--o{ FILM_AKTORZY : obsada
    AKTOR ||--o{ FILM_AKTORZY : gra_w
    FILM ||--o{ FILM_REZYSERZY : rezyseria
    REZYSER ||--o{ FILM_REZYSERZY : rezyseruje
    FILM ||--o{ FILM_GATUNKI : ma_gatunki
    GATUNEK ||--o{ FILM_GATUNKI : opisuje
    FILM ||--o{ SEANS : ma_seanse
    SEANS ||--o{ REZERWACJA : ma_rezerwacje
    AUTH_USER ||--o{ REZERWACJA : tworzy
```

`AUTH_USER` pokazuje tylko pola istotne dla projektu. Django Auth zarządza też własnymi polami i tabelami (uprawnienia, grupy, sesje).

## Tabele

| Model | Aplikacja | Co przechowuje |
|---|---|---|
| `Film` | `catalog` | film: tytuł, opis, premiera, czas trwania, plakat, zwiastun, flaga archiwum |
| `Aktor` | `catalog` | aktor ze zdjęciem (opcjonalnym) |
| `Rezyser` | `catalog` | reżyser ze zdjęciem (opcjonalnym) |
| `Gatunek` | `catalog` | gatunek filmowy, unikalna nazwa, słownik wypełniany migracją `catalog/0004` |
| `Seans` | `repertoire` | pokaz filmu w sali 1–3, o danej godzinie, z pojemnością i ceną w groszach |
| `Rezerwacja` | `reservations` | rezerwacja miejsc użytkownika na seans, ze statusem |

## Relacje

| Relacja | Rodzaj | Zachowanie przy usuwaniu |
|---|---|---|
| `Film` – `Aktor` (`Film.aktorzy`) | wiele do wielu | tabela łącząca tworzona przez Django |
| `Film` – `Rezyser` (`Film.rezyserzy`) | wiele do wielu | j.w. |
| `Film` – `Gatunek` (`Film.gatunki`) | wiele do wielu | j.w. |
| `Seans` → `Film` | wiele do jednego | `PROTECT`: filmu z seansami (także zakończonymi) nie da się usunąć |
| `Rezerwacja` → `Seans` | wiele do jednego | `CASCADE`: usunięcie seansu usuwa jego rezerwacje |
| `Rezerwacja` → użytkownik | wiele do jednego | `CASCADE`: usunięcie konta usuwa jego rezerwacje |

Wszystkie trzy relacje wiele do wielu mają `blank=True`, więc film może nie mieć żadnego aktora, reżysera ani gatunku.

## Ograniczenia w bazie (`CheckConstraint`)

| Tabela | Ograniczenie |
|---|---|
| `Seans` | `ilosc_miejsc >= 1` |
| `Seans` | `cena_grosze >= 0` |
| `Seans` | `numer_sali` w {1, 2, 3} |
| `Rezerwacja` | `ilosc_miejsc >= 1` |
| `Rezerwacja` | `status` w {`potwierdzona`, `anulowana`} |

`Film.czas_trwania_minut` celowo nie ma ograniczenia w bazie: dodatniość sprawdza `full_clean()`. Wartości sal i statusów są zapisane dwa razy (w `IntegerChoices`/`TextChoices` i w ograniczeniu), żeby baza chroniła też przy zapisie bez `full_clean()`.

## Wartości wyliczane (nie są kolumnami)

| Wartość | Gdzie liczona | Jak |
|---|---|---|
| koniec seansu | `Seans.czas_zakonczenia` (`repertoire/harmonogram.py`, `koniec_pokazu`) | początek + czas trwania filmu, liczone w UTC, więc zmiana czasu nie przesuwa końca |
| kwota rezerwacji | `Rezerwacja.kwota_grosze` | `ilosc_miejsc` × `Seans.cena_grosze`; zmiana ceny seansu zmienia kwotę |
| zajęte miejsca seansu | `repertoire/zajetosc.py` | suma `ilosc_miejsc` z rezerwacji o statusie `potwierdzona` |
| wolne miejsca | widoki i API | `Seans.ilosc_miejsc` − zajęte miejsca |

## Reguły spoza schematu

- **Kolizje sal:** w jednej sali pokazy nie mogą się nakładać (koniec jednego może być początkiem następnego). Pilnuje tego `repertoire/harmonogram.py` pod blokadą doradczą PostgreSQL, bo pusta sala nie ma wiersza do zablokowania, a koniec pokazu jest wyliczany.
- **Rezerwacja:** `reservations/uslugi.py` w jednej transakcji blokuje wiersz seansu (`select_for_update`), liczy zajęte miejsca i zapisuje rezerwację.
- **Archiwum:** film można zarchiwizować tylko bez trwających i przyszłych seansów. Film z archiwum nie dostaje nowego seansu, dopóki nie zostanie przywrócony.
- **Pliki:** zdjęcia i plakaty trafiają do `media/` (`aktorzy/`, `rezyserzy/`, `plakaty/`), a w bazie jest tylko ścieżka. Walidator `catalog/validators.py` przyjmuje JPEG i PNG do 5 000 000 bajtów.
