# KinoMania — plan stacku technicznego

## 1. Cel i źródła

Dokument określa technologie potrzebne do realizacji zatwierdzonego MVP oraz kwestie, których wersje lub szczegóły należy potwierdzić na początku implementacji.

Źródłem wymagań jest finalny PRD i zatwierdzone decyzje użytkownika. Rekomendacje techniczne są oznaczone jako rekomendacje i nie rozszerzają zakresu produktu.

## 2. Zatwierdzony stack

| Obszar | Technologia | Uzasadnienie i zakres |
|---|---|---|
| Aplikacja | Django, monolit | Główny framework aplikacji i stron serwisu. |
| Baza danych | PostgreSQL | Wymagana baza projektu; obsługuje również transakcyjne blokowanie seansu przy rezerwacji. |
| Interfejs | Django Templates, HTML, CSS i JavaScript w zakresie potrzeb MVP | Strony są renderowane po stronie serwera. Dokładny układ wizualny pozostaje do ustalenia podczas implementacji. |
| API | Django REST Framework | Realizuje dwa publiczne, tylko do odczytu endpointy repertuaru. |
| Dokumentacja API | `drf-spectacular` | Generuje OpenAPI i Swagger UI pod ścieżkami określonymi w PRD. |
| Plakaty filmowe i zdjęcia | Django `ImageField`, Pillow i lokalne pliki | Plakaty i zdjęcia są opcjonalne i przechowywane lokalnie. Wspólna grafika zastępcza jest plikiem statycznym. Walidacja formatów i limitu rozmiaru wynika z PRD. |
| Dane testowe | Faker i własna komenda `seed_db` | Tworzy powtarzalne dane wymagane przez MVP. |
| Testy | Testy Django, `TransactionTestCase` i `APIClient` DRF | Obejmują testy jednostkowe i integracyjne, w tym współbieżność rezerwacji na PostgreSQL. |

## 3. Wersje do potwierdzenia

Na początku implementacji należy potwierdzić kompatybilne wersje:

- Python;
- Django;
- Django REST Framework;
- PostgreSQL i adaptera Python–PostgreSQL;
- `drf-spectacular`;
- Faker;
- Pillow;
- `python-dotenv` (wczytywanie lokalnego `.env`).

PRD nie ustala numerów wersji. Nie należy ich wpisywać jako zatwierdzonych, dopóki nie zostaną sprawdzone w środowisku użytkownika i zgodnie z dokumentacją tych technologii. Po wyborze wersji należy je zapisać w manifeście zależności projektu. Wersje Django REST Framework i `drf-spectacular` są zapisane w `requirements.txt`: `djangorestframework==3.18.3` i `drf-spectacular==0.30.0`. `python-dotenv==1.2.4` doszło w refaktorze P1 jako zatwierdzona decyzja użytkownika (wzorzec `load_dotenv` z prac domowych).

## 4. Konfiguracja lokalna

Środowisko projektu jest lokalne. Na etapie początkowej konfiguracji należy:

- utworzyć i aktywować wirtualne środowisko Pythona;
- skonfigurować lokalną bazę PostgreSQL i połączenie Django;
- skonfigurować lokalne przechowywanie plików multimedialnych;
- przechowywać hasła i sekrety poza repozytorium;
- sprawdzić, że testy współbieżności uruchamiają się na PostgreSQL, a nie na bazie zastępczej.

Nazwy zmiennych środowiskowych, ścieżki mediów i format manifestu zostaną ustalone przy konfiguracji repozytorium. Nie są wymaganiami produktu.

## 5. Zasady zależności

Zależności powinny ograniczać się do elementów wymaganych przez zatwierdzony zakres:

- Django;
- adapter PostgreSQL dla Pythona;
- Django REST Framework;
- `drf-spectacular`;
- Faker;
- Pillow;
- `python-dotenv` (wczytywanie lokalnego `.env`).

To lista planowana, nie zamknięty manifest. Wybór konkretnego adaptera i wersji należy potwierdzić podczas konfiguracji. Dodatkowe biblioteki można dodać tylko wtedy, gdy są uzasadnione wymaganiem PRD lub zatwierdzoną decyzją techniczną.

## 6. Elementy poza stackiem MVP

Do stacku MVP nie wchodzą:

- TMDB ani inne zewnętrzne źródło danych;
- OpenRouter ani funkcje AI;
- Redis i Celery;
- SPA ani osobna aplikacja frontendowa;
- mikroserwisy;
- wdrożenie online;
- zewnętrzne przechowywanie mediów.

Bootstrap lub Tailwind nie są obecnie zatwierdzone jako wymagane technologie. Ewentualny wybór narzędzi CSS pozostaje decyzją implementacyjną i nie może zmienić serwerowego charakteru interfejsu.

## 7. Kryteria akceptacji planu stacku

- Stack odpowiada zatwierdzonemu monolitowi Django z PostgreSQL, szablonami serwerowymi i DRF.
- Uwzględnia OpenAPI/Swagger, lokalne media, Faker i testy wymagane przez PRD.
- Nie przypisuje niezatwierdzonych wersji ani dodatkowych zależności.
- Uwzględnia PostgreSQL jako warunek testów współbieżności rezerwacji i zapisów harmonogramu.
- Nie włącza elementów wyłączonych z MVP.
