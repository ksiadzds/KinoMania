# Wspólne reguły KinoManii

> **Propozycja projektowa** na podstawie organizacji i ogólnych zasad z przykładów `.cursor.zip`, PRD i decyzji użytkownika; nie jest wierną kopią reguł kursowych. Adaptowano do Django. Bez frontmatter Cursor, `globs`, `alwaysApply` i `.mdc`.

## Źródła i granice

- PRD jest źródłem kontraktu produktu; `.ai/` rozpisuje sposób realizacji i nie może go zmieniać.
- Mały przyrost powinien mieć jeden cel, testowalne kryteria akceptacji i jawne wyłączenia.
- Sprawdzaj błędy i przypadki brzegowe wcześnie; preferuj krótkie ścieżki obsługi błędu i prosty przepływ poprawny.
- Nie twórz abstrakcji, zależności ani funkcji „na zapas”. Utrzymuj spójność z istniejącą strukturą repozytorium.
- Jeśli zmiana struktury jest zatwierdzona, zaktualizuj właściwe dokumenty projektu.

## Praca i raportowanie

- Najpierw przeczytaj zadanie, stan repozytorium oraz wskazane plany z `.ai/` (PRD, roadmapa i plan przyrostu).
- Zaplanuj krótko przed edycją; zachowaj istniejące, niezwiązane zmiany.
- Po zmianie podaj pliki, uruchomione kontrole, wynik i ograniczenia. Nie deklaruj wykonania nieuruchomionych testów.
- Nie commituj, nie publikuj i nie wykonuj operacji destrukcyjnych, jeśli zadanie ich nie wymaga.

## Czytelność i obsługa błędów

- Używaj nazw domenowych z projektu oraz komunikatów przyjaznych użytkownikowi.
- Waliduj wejście na granicy systemu; nie polegaj wyłącznie na walidacji HTML.
- Loguj tylko potrzebny kontekst, bez haseł, tokenów i sekretów.
- Stosuj semantyczny HTML i etykiety formularzy; ARIA dodawaj wtedy, gdy natywny HTML nie zapewnia potrzebnej semantyki.
