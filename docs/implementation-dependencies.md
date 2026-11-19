# KinoMania — graf i macierz zależności

## 1. Źródła i aktualizacja

Źródłem zakresu i zależności jest [roadmapa](../.ai/implementation-roadmap.md). Status ukończenia potwierdza [changelog zaakceptowanych przyrostów](implementation-changelog.md). Dokument odzwierciedla PRD 1.1 i stan po akceptacji oraz scaleniu K06A (PR #10), K12 (PR #13), K09 (PR #12) i K06B (PR #11). Uwzględnia akceptację K10 w PR #15 i K07 w PR #16 z 18 listopada 2026, akceptację K11 w PR #18 z 19 listopada 2026, akceptację K13 z 19 listopada 2026 na branchu `feat/K13-reservation-form`, akceptację K14 z 19 listopada 2026 na branchu `feat/K14-my-reservations`, akceptację K15 z 19 listopada 2026 na branchu `feat/K15-screenings-list-api`, akceptację K16 z 19 listopada 2026 na branchu `feat/K16-screening-detail-openapi` oraz akceptację K08 z 19 listopada 2026 na branchu `feat/K08-seed-reset`. Refaktor P1 (`refactor/drobne-uproszczenia`) jest poza roadmapą i nie zmienia grafu, macierzy ani statusów.

Przy zmianie zakresu, zależności, identyfikatorów lub statusu przyrostu aktualizować graf, macierz, uzasadnienia oraz listę gotowych zadań w tym samym PR. Po akceptacji i scaleniu przyrostu oznaczyć go jako ukończony i ponownie sprawdzić gotowość jego następców. Zasada obowiązuje w pracy nad kolejnymi przyrostami, a aktualizacja jest częścią ich przeglądu.

## 2. Graf Mermaid

Zielony oznacza ukończony przyrost. Niebieski oznacza zadanie nierozpoczęte ze spełnionymi zależnościami. Szary oznacza oczekiwanie na poprzedników. Ciągła strzałka prowadzi od wymaganego poprzednika do następcy. Przerywana oznacza kolejność pomocną do demonstracji.

Graf pomija strzałki, które wynikają z istniejącego ciągu koniecznych zależności. Macierz zachowuje wszystkie zależności zapisane w roadmapie.

```mermaid
flowchart TD
    K00["K00 · Konfiguracja"]
    K01["K01 · Modele katalogu"]
    K02["K02 · Model seansu"]
    K03["K03 · Model rezerwacji"]
    K04["K04 · Pliki graficzne"]
    K05["K05 · Admin katalogu"]
    K06["K06 · Admin seansów i rezerwacji"]
    K06A["K06A · Słownik i opcjonalne pliki"]
    K06B["K06B · Sale, archiwum i kwoty"]
    K07["K07 · Generator danych"]
    K08["K08 · Reset danych"]
    K09["K09 · Konta i szablon bazowy"]
    K10["K10 · Strona główna i film"]
    K11["K11 · Repertuar HTML"]
    K12["K12 · Transakcyjna rezerwacja"]
    K13["K13 · Formularz i potwierdzenie"]
    K14["K14 · Moje rezerwacje"]
    K15["K15 · Lista API"]
    K16["K16 · Szczegóły API i OpenAPI"]
    K17["K17 · Odbiór MVP"]
    K00 --> K01
    K01 --> K02
    K02 --> K03
    K01 --> K04
    K04 --> K05
    K03 --> K06
    K05 --> K06
    K05 --> K06A
    K06 --> K06B
    K06A --> K07
    K06B --> K07
    K07 --> K08
    K00 --> K09
    K09 --> K10
    K06A --> K10
    K06B --> K10
    K10 --> K11
    K06 --> K12
    K10 --> K13
    K12 --> K13
    K10 --> K14
    K06A --> K15
    K06B --> K15
    K15 --> K16
    K08 --> K17
    K11 --> K17
    K13 --> K17
    K14 --> K17
    K16 --> K17
    K07 -.-> K11
    K13 -.-> K14

    classDef done fill:#dcfce7,stroke:#15803d,color:#14532d
    classDef ready fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef pending fill:#f3f4f6,stroke:#9ca3af,color:#374151
    class K00,K01,K02,K03,K04,K05,K06,K06A,K06B,K07,K08,K09,K10,K11,K12,K13,K14,K15,K16 done
    class K17 ready
```

## 3. Macierz zależności

Wiersz wskazuje zadanie, a kolumna jego poprzednika. D oznacza zależność wymienioną w roadmapie, P zależność pośrednią wynikającą z łańcucha poprzedników, W kolejność pomocną do demonstracji, — brak wymaganej relacji, a · przecięcie zadania z samym sobą. Jeśli roadmapa wymienia także zależność wynikającą z łańcucha, komórka zachowuje D. W nie wpływa na gotowość rozpoczęcia.

Macierz jest podzielona na dwa bloki kolumn dla czytelności. Oba bloki mają te same 20 wierszy. Symbol ✓ przy K06A, K06B, K07, K08, K09, K10, K11, K12, K13, K14, K15 i K16 oznacza ukończenie i akceptację przyrostu.

### Poprzednicy K00–K06B

| Zadanie potrzebuje → | K00 | K01 | K02 | K03 | K04 | K05 | K06 | K06A ✓ | K06B ✓ |
|---|---|---|---|---|---|---|---|---|---|
| K00 | · | — | — | — | — | — | — | — | — |
| K01 | D | · | — | — | — | — | — | — | — |
| K02 | P | D | · | — | — | — | — | — | — |
| K03 | P | P | D | · | — | — | — | — | — |
| K04 | D | D | — | — | · | — | — | — | — |
| K05 | P | D | — | — | D | · | — | — | — |
| K06 | P | P | D | D | P | D | · | — | — |
| K06A ✓ | P | D | — | — | D | D | — | · | — |
| K06B ✓ | P | P | D | P | P | D | D | — | · |
| K07 ✓ | P | P | P | D | P | P | P | D | D |
| K08 ✓ | P | P | P | P | P | P | P | P | P |
| K09 ✓ | D | — | — | — | — | — | — | — | — |
| K10 ✓ | P | P | P | P | P | P | P | D | D |
| K11 ✓ | P | P | P | P | P | P | P | P | P |
| K12 ✓ | P | P | D | D | P | P | D | — | — |
| K13 ✓ | P | P | P | P | P | P | P | P | P |
| K14 ✓ | P | P | P | D | P | P | P | P | P |
| K15 ✓ | P | P | P | D | P | P | P | D | D |
| K16 ✓ | P | P | P | P | P | P | P | P | P |
| K17 | D | D | D | D | D | D | D | D | D |

### Poprzednicy K07–K17

| Zadanie potrzebuje → | K07 ✓ | K08 ✓ | K09 ✓ | K10 ✓ | K11 ✓ | K12 ✓ | K13 ✓ | K14 ✓ | K15 ✓ | K16 ✓ | K17 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| K00 | — | — | — | — | — | — | — | — | — | — | — |
| K01 | — | — | — | — | — | — | — | — | — | — | — |
| K02 | — | — | — | — | — | — | — | — | — | — | — |
| K03 | — | — | — | — | — | — | — | — | — | — | — |
| K04 | — | — | — | — | — | — | — | — | — | — | — |
| K05 | — | — | — | — | — | — | — | — | — | — | — |
| K06 | — | — | — | — | — | — | — | — | — | — | — |
| K06A ✓ | — | — | — | — | — | — | — | — | — | — | — |
| K06B ✓ | — | — | — | — | — | — | — | — | — | — | — |
| K07 ✓ | · | — | — | — | — | — | — | — | — | — | — |
| K08 ✓ | D | · | — | — | — | — | — | — | — | — | — |
| K09 ✓ | — | — | · | — | — | — | — | — | — | — | — |
| K10 ✓ | — | — | D | · | — | — | — | — | — | — | — |
| K11 ✓ | W | — | P | D | · | — | — | — | — | — | — |
| K12 ✓ | — | — | — | — | — | · | — | — | — | — | — |
| K13 ✓ | — | — | D | D | — | D | · | — | — | — | — |
| K14 ✓ | — | — | D | D | — | — | W | · | — | — | — |
| K15 ✓ | — | — | — | — | — | — | — | — | · | — | — |
| K16 ✓ | — | — | — | — | — | — | — | — | D | · | — |
| K17 | D | D | D | D | D | D | D | D | D | D | · |

## 4. Uzasadnienie wymaganych rezultatów

| Zadanie | Wymagani poprzednicy według roadmapy | Potrzebny rezultat |
|---|---|---|
| K01 | K00 | Środowisko Django, PostgreSQL i konfiguracja projektu. |
| K02 | K01 | Seans wskazuje film z katalogu. |
| K03 | K02 | Rezerwacja wskazuje seans. |
| K04 | K01, K00 | Pliki są przypisane do modeli katalogu i wymagają konfiguracji mediów. |
| K05 | K01, K04 | Formularze katalogu korzystają z modeli i walidacji plików. |
| K06 | K02, K03, K05 | Admin potrzebuje modeli seansu/rezerwacji i istniejącego panelu katalogu. |
| K06A ✓ | K01, K04, K05 | Zmiana słownika, formularzy i opcjonalności plakatu wykorzystuje katalog oraz obsługę plików. |
| K06B ✓ | K02, K05, K06 | Sale, archiwum i kwoty rozszerzają istniejące modele oraz formularze Admina, zachowując ochronę pojemności. |
| K07 ✓ | K03, K06A, K06B | Generator potrzebuje rezerwacji, docelowego słownika, sal i reguł harmonogramu oraz archiwum. |
| K08 ✓ | K07 | Reset wykorzystuje generator do odtworzenia zestawu. |
| K09 ✓ | K00 | Django Auth i strony konta wymagają działającego projektu. |
| K10 ✓ | K09, K06A, K06B | Strony korzystają z szablonu i stanu logowania, grafiki zastępczej, sal, archiwum oraz formatowania kwot. |
| K11 ✓ | K10 | Repertuar używa szablonu, danych i odnośników do filmu. K07 dostarcza dane do demonstracji, testy mogą tworzyć własne. |
| K12 ✓ | K02, K03, K06 | Operacja tworzenia wykorzystuje modele i tę samą blokadę seansu oraz sumowanie zajętości co Admin K06. |
| K13 ✓ | K09, K10, K12 | Formularz wymaga logowania, interfejsu i transakcyjnej operacji zapisu. |
| K14 ✓ | K03, K09, K10 | Lista wykorzystuje model rezerwacji, ochronę logowania i szablon z prezentacją sal/kwot. K13 umożliwia demonstrację pełnego przepływu. |
| K15 ✓ | K03, K06A, K06B | API używa rezerwacji do dostępności oraz docelowego katalogu, sal, archiwum i grafiki zastępczej. |
| K16 ✓ | K15 | Szczegóły współdzielą pola, obliczenia i błędy z listą. OpenAPI obejmuje oba endpointy. |
| K17 | K00, K01, K02, K03, K04, K05, K06, K06A, K06B, K07, K08, K09, K10, K11, K12, K13, K14, K15, K16 | Odbiór wymaga wszystkich przyrostów i sprawdza ich integrację. |

K00 wymaga repozytorium i zatwierdzonych instrukcji projektu. Numeracja przyrostów sama w sobie nie tworzy zależności.

## 5. Status i gotowość

| Status | Przyrosty |
|---|---|
| Ukończone i zaakceptowane | K00, K01, K02, K03, K04, K05, K06, K06A, K06B, K07, K08, K09, K10, K11, K12, K13, K14, K15, K16 |
| Nierozpoczęte ze spełnionymi zależnościami | K17 |
| Nierozpoczęte oczekujące na poprzedników | brak |

Gotowość wynika z ukończenia wymaganych poprzedników. Praca równoległa wymaga osobnego sprawdzenia wspólnych plików, migracji, kontraktów i baz testowych. Akceptacja K08 z 19 listopada 2026 na branchu `feat/K08-seed-reset` zamyka reset danych. Gotowe do startu jest K17. Refaktor P1 nie zmienia gotowości K17. Akceptacja K16 z 19 listopada 2026 na branchu `feat/K16-screening-detail-openapi` zamyka szczegóły seansu i dokumentację OpenAPI. Akceptacja K15 z 19 listopada 2026 na branchu `feat/K15-screenings-list-api` zamyka listę API. Akceptacja K14 z 19 listopada 2026 na branchu `feat/K14-my-reservations` zamyka „Moje rezerwacje”. Kolejność pomocnicza K13 przed K14 jest spełniona. Akceptacja K13 z 19 listopada 2026 na branchu `feat/K13-reservation-form` zamyka formularz i potwierdzenie rezerwacji. Akceptacja K11 z 19 listopada 2026 zamyka repertuar HTML. Akceptacja K10 spełnia wymaganą zależność K14. Akceptacja K07 (PR #16) dostarczyła generator, z którego korzysta reset K08, oraz zestaw danych do demonstracji repertuaru.
