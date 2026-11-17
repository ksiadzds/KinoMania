# Szablon zadania dla Grok Build — [ID i nazwa]

## Kontekst i źródła decyzji

- Roadmapa: `.ai/implementation-roadmap.md`, przyrost [ID].
- PRD: `KinoMania_PRD_MVP.md`, sekcja [numer/nazwa]. PRD jest głównym źródłem wymagań produktu.
- Zatwierdzone uzupełnienia użytkownika: [wskazać właściwe ustalenia z planów API, bazy, UI lub auth].
- Pokrycie materiałami kursu: `.ai/course-coverage-map.md` — sprawdź tylko zagadnienia związane z tym przyrostem. Mapa służy do raportowania pokrycia wiedzą z kursu; nie jest źródłem wymagań produktu. Nie wymagaj PDF-ów i nie analizuj ich.
- Powiązane plany: [ścieżki istniejących dokumentów].
- Pliki reguł projektu są rekomendacjami projektowymi, nie potwierdzonymi oryginalnymi regułami kursowymi. Nie mogą zmieniać wymagań PRD ani zatwierdzonych decyzji.

## Zanim zmienisz pliki

1. Sprawdź stan repozytorium, aktualne zmiany, strukturę projektu i istniejące konwencje; nie nadpisuj cudzych, niezwiązanych zmian.
2. Uruchom `grok inspect` i krótko podaj, które instrukcje zostały załadowane.
3. Porównaj zadanie z wymienionymi źródłami w kolejności ich ważności. Wskaż ewentualną sprzeczność, brak źródła lub niejasność, która rzeczywiście wpływa na ten przyrost.
4. Przed edycją przedstaw krótki plan, zależności i dokładną listę plików do zmiany. Jeśli blokująca sprzeczność wymaga decyzji, nie wykonuj zależnej zmiany; opisz problem i rekomendację.

## Zakres jednego przyrostu

- **Cel:** [jeden mały, sprawdzalny rezultat].
- **Dozwolone zachowanie i pliki:** [konkretna lista].
- **Poza zakresem:** [sąsiednie funkcje, endpointy, modele, zależności lub refaktoryzacje].
- Zachowaj istniejący kontrakt i pozostały zakres MVP. Nie dodawaj wymagań, architektury ani założeń, których nie potwierdzają właściwe źródła.

## Kryteria akceptacji

- [wymagane zachowanie pozytywne z PRD lub zatwierdzonego uzupełnienia]
- [walidacja, przypadki negatywne i brzegowe]
- [zgodność z bezpieczeństwem i uprawnieniami]
- [oczekiwana odpowiedź, status HTTP lub stan danych]

## Weryfikacja

- Uruchom testy właściwe dla przyrostu: [konkretne komendy, ustalone po sprawdzeniu projektu].
- Podaj komendę, wynik i każde pominięcie. Nie oznaczaj nieuruchomionych testów jako zaliczonych.
- Obejrzyj `git diff`; potwierdź, że zmiany są ograniczone do uzgodnionego zakresu.
- Nie dodawaj nowych testów ani narzędzi poza zakresem zadania bez uzasadnienia w wymaganiach.

## Pokrycie materiałami kursu i changelog

Po implementacji obejrzyj rzeczywisty `git diff` i wskaż:
- jakie technologie i mechanizmy faktycznie dodano lub zmieniono;
- w których plikach kodu znajdują się te zmiany;
- odpowiadającą im lekcję i stronę z `.ai/course-coverage-map.md`;
- kategorię A/B/C/D i krótkie uzasadnienie.

Nie raportuj jako użytych mechanizmów, które występują tylko w planie, ale nie w diffie. Nie zgaduj źródeł. Jeśli nie da się potwierdzić pokrycia, oznacz je jako D; jeśli zagadnienie nie występuje w mapie, nie przypisuj mu lekcji ani strony.

Po sprawdzeniu diffu zaktualizuj istniejący placeholder tego przyrostu w `docs/course-coverage-changelog.md`: zmień status i datę, a następnie uzupełnij sekcje faktycznych zmian, weryfikacji i pokrycia. Jeśli wpisu o tym ID nie ma, dodaj go zgodnie z szablonem. Nie twórz duplikatów. Wpis ma opisywać faktyczne zmiany i wyniki weryfikacji, nie plan zadania.

Dla faktycznie użytych zagadnień A/B, jeśli mapa zawiera pasujący wpis, dodaj sekcję „Baza wiedzy”: tytuł lekcji, stronę, nazwę sekcji/rozdziału, jeśli da się ją ustalić, krótki powiązany fragment tekstu lub kodu z mapy oraz jedno zdanie łączące go ze zmianą. Użyj wstępu ze strony 1 bezpośrednio pod tytułem, jeśli jest trafny; w przeciwnym razie wybierz techniczną kotwicę z mapy. Nie dodawaj dodatkowej etykiety dydaktycznej.

Zrzut ekranu stosuj tylko wtedy, gdy znaczenie materiału zależy od grafiki lub układu i nie da się go sensownie oddać tekstem. Nie analizuj PDF-ów, nie zgaduj cytatów ani stron, nie kopiuj dłuższych fragmentów. Dla C/D nie dodawaj pozornego cytatu kursowego.
## Raport końcowy

Podaj krótko: co działa, które pliki zmieniono, wykonane komendy i ich wyniki, istotne elementy diff oraz pozostałe kwestie. Nie commituj, nie publikuj i nie wykonuj operacji destrukcyjnych, chyba że zadanie wyraźnie je obejmuje.

Ten raport kończy etap implementacji i jest materiałem do przeglądu. Nie zapisuj na tym etapie wpisu w `docs/implementation-changelog.md`.

## Po akceptacji użytkownika

Po wyraźnej akceptacji przyrostu utrwál jego końcowy stan w `docs/implementation-changelog.md`. Uwzględnij poprawki wprowadzone podczas przeglądu.

Każdy przyrost ma jeden wpis. Jeśli wpis o tym ID już istnieje, uaktualnij go zamiast tworzyć duplikat. Zachowaj wcześniejsze wpisy. Pokrycie kursu zostaw w `docs/course-coverage-changelog.md` i w nowym wpisie daj do niego odsyłacz.
