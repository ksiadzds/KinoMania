# Reguły Django Templates, CSS i JavaScript

> **Propozycja projektowa** na podstawie organizacji i ogólnych zasad z przykładów `.cursor.zip`, PRD i decyzji użytkownika. Nie jest wierną kopią reguł kursowych. Astro/React/Tailwind/Shadcn pominięto.

## Renderowanie i formularze

- Dodatnie ceny i kwoty w widokach kina oraz Admina mają format 24,99 zł z dwiema cyframi po przecinku. Zero jest prezentowane jako Free. Formularz ceny przyjmuje złote, również 0,00, i przelicza je na całkowite grosze przy zapisie. Baza i API używają groszy.
- Plakat filmowy i zdjęcia aktora/reżysera są opcjonalne. Brak pliku oznacza jedną wspólną grafikę zastępczą dołączoną jako plik statyczny. Każdy przesłany plik musi być poprawnym JPEG lub PNG do 5 000 000 bajtów włącznie. Błąd jest wyświetlany przy polu.
- Numer sali pokaż przy godzinie seansu, na potwierdzeniu i we własnych rezerwacjach. Filtr gatunku pokazuje stały słownik i wysyła jedno ID.


- Interfejs MVP renderuj po stronie serwera przez Django Templates; nie dodawaj SPA ani frameworka JS.
- Wspólne elementy umieszczaj w bazowym szablonie i używaj dziedziczenia `{% extends %}` / bloków.
- Formularze POST zawierają `{% csrf_token %}`. Pokaż etykiety, błędy walidacji przy polach i czytelny komunikat wyniku.
- Repertuar bez daty pokazuje przyszłe seanse jak API. Karta filmu listuje tylko seanse pasujące do aktywnych filtrów i jest sortowana według najwcześniejszego z nich.
- Zachowaj parametry filtrów podczas paginacji. Po zalogowaniu `next` może wrócić do seansu; adres docelowy musi być bezpiecznie walidowany przez Django.
- Nie ujawniaj przycisku rezerwacji dla seansu pełnego lub rozpoczętego; backend i tak ponownie waliduje operację.

## Dostępność i responsywność

- Używaj semantycznych elementów HTML, logicznej kolejności nagłówków, widocznego focusu i opisowych etykiet.
- Obrazom nadaj tekst alternatywny zależny od kontekstu; dekoracyjne obrazy mogą mieć pusty alt.
- Użyj natywnych elementów formularza, gdy wystarczają. Nie dodawaj zbędnego ARIA.
- Układ ma działać na telefonie i komputerze. Dokładny design system nie jest ustalony; nie przedstawiaj własnych wyborów wizualnych jako zatwierdzonych.
- CSS i niewielki JavaScript służą interfejsowi MVP. Nie przenoś reguł Tailwind ani bibliotek komponentów z przykładowego projektu.

## Stany ekranów

- Film.czy_archiwum ma domyślnie False. Archiwizacja jest możliwa tylko bez trwających i przyszłych seansów, zachowuje historię i może być cofnięta. Nowy pokaz wymaga przywrócenia filmu. Publiczne listy i wyszukiwanie HTML/API zawsze wykluczają archiwum, także dla administratora i daty przeszłej. Szczegóły filmu oraz API seansu archiwalnego filmu zwracają 404. Właściciel nadal widzi swoją rezerwację z tytułem i terminem.


- Uwzględnij puste wyniki, błędne filtry, seans pełny/rozpoczęty, gościa wymagającego logowania i błędy formularza.
- Treści, etykiety i komunikaty interfejsu KinoManii są po polsku. Zatwierdzony tekst ceny zerowej to Free.
