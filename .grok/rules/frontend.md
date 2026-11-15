# Reguły Django Templates, CSS i JavaScript

> **Propozycja projektowa** na podstawie organizacji i ogólnych zasad z przykładów `.cursor.zip`, PRD i decyzji użytkownika. Nie jest wierną kopią reguł kursowych. Astro/React/Tailwind/Shadcn pominięto.

## Renderowanie i formularze

- Interfejs MVP renderuj po stronie serwera przez Django Templates; nie dodawaj SPA ani frameworka JS.
- Wspólne elementy umieszczaj w bazowym szablonie i używaj dziedziczenia `{% extends %}` / bloków.
- Formularze POST zawierają `{% csrf_token %}`. Pokaż etykiety, błędy walidacji przy polach i czytelny komunikat wyniku.
- Zachowaj parametry filtrów podczas paginacji. Po zalogowaniu `next` może wrócić do seansu; adres docelowy musi być bezpiecznie walidowany przez Django.
- Nie ujawniaj przycisku rezerwacji dla seansu pełnego lub rozpoczętego; backend i tak ponownie waliduje operację.

## Dostępność i responsywność

- Używaj semantycznych elementów HTML, logicznej kolejności nagłówków, widocznego focusu i opisowych etykiet.
- Obrazom nadaj tekst alternatywny zależny od kontekstu; dekoracyjne obrazy mogą mieć pusty alt.
- Użyj natywnych elementów formularza, gdy wystarczają. Nie dodawaj zbędnego ARIA.
- Układ ma działać na telefonie i komputerze. Dokładny design system nie jest ustalony; nie przedstawiaj własnych wyborów wizualnych jako zatwierdzonych.
- CSS i niewielki JavaScript służą interfejsowi MVP. Nie przenoś reguł Tailwind ani bibliotek komponentów z przykładowego projektu.

## Stany ekranów

- Uwzględnij puste wyniki, błędne filtry, seans pełny/rozpoczęty, gościa wymagającego logowania i błędy formularza.
- Treści, etykiety i komunikaty interfejsu KinoManii są po polsku.
