# KinoMania — specyfikacja uwierzytelniania

## 1. Cel i źródła

Dokument opisuje rejestrację, logowanie, wylogowanie, obsługę `next` i ochronę stron konta zgodnie z finalnym PRD, Django Auth i wzorcem z Lekcji 24.

## 2. Zakres uwierzytelniania

- Używamy domyślnego modelu użytkownika Django Auth; nie tworzymy własnego modelu użytkownika.
- Uwierzytelnianie stron serwisu korzysta z sesji Django.
- Rejestracja korzysta z `UserCreationForm`, rozszerzonego o pole e-mail, jeśli będzie potrzebne do zebrania danych wymaganych przez PRD.
- Logowanie i wylogowanie korzystają z wbudowanych widoków `LoginView` i `LogoutView` skonfigurowanych z szablonami KinoManii.
- Nie tworzymy własnego systemu haseł ani tokenów. API nie otrzymuje endpointów logowania, rejestracji ani rezerwacji.
- Zmiana hasła może korzystać z wbudowanych widoków Django, ale nie należy do wymaganego zakresu MVP.

## 3. Przepływ rejestracji

1. Gość otwiera stronę rejestracji.
2. Formularz zbiera dane wymagane do utworzenia konta i korzysta z `UserCreationForm`.
3. Django waliduje dane i obsługuje hasło zgodnie z Django Auth, w tym jego haszowanie.
4. Po nieudanej walidacji formularz wyświetla błędy przy odpowiednich polach.
5. Po udanej rejestracji interfejs pokazuje potwierdzenie i prowadzi użytkownika do dalszego korzystania z serwisu.

Dokładne zachowanie bezpośrednio po rejestracji, np. automatyczne zalogowanie lub przejście na stronę logowania, pozostaje szczegółem implementacyjnym.

## 4. Logowanie, `next` i wylogowanie

- Strona logowania korzysta z `LoginView` i szablonu KinoManii.
- Po udanym logowaniu użytkownik wraca do celu przekazanego przez `next`, jeśli został podany i jest bezpiecznym adresem wewnętrznym.
- Bez `next` przekierowanie korzysta z konfiguracji `LOGIN_REDIRECT_URL`.
- Próba otwarcia chronionej strony przez gościa kieruje do `LOGIN_URL` z zachowaniem właściwego `next`.
- Błędne dane logowania nie ujawniają, czy wskazana nazwa użytkownika istnieje.
- Wylogowanie korzysta z Django Auth. Formularz wylogowania powinien być wysyłany metodą `POST` z tokenem CSRF.

## 5. Ochrona stron i danych użytkownika

Administrator korzysta z tego samego konta na stronach kina i w Django Admin. Na stronie rezerwuje dla siebie i widzi tylko własne rezerwacje. W Adminie przegląda i anuluje całe rezerwacje wszystkich użytkowników, zachowując rekord i liczbę miejsc. Panel blokuje tworzenie rezerwacji, edycję danych i liczby miejsc, przywracanie potwierdzenia oraz bezpośrednie usuwanie. Techniczny superuser podlega tym samym ograniczeniom domenowym.

Własna lista zachowuje rezerwacje po archiwizacji filmu. Testy obejmują konto zwykłego użytkownika, administratora i technicznego superusera, samodzielną rezerwację administratora oraz próbę podania cudzego identyfikatora właściciela.

- Formularz rezerwacji i strona „Moje rezerwacje” wymagają uwierzytelnienia (`login_required` lub równoważnej ochrony widoku klasowego).
- Rezerwacja jest przypisywana do zalogowanego użytkownika po stronie serwera. Formularz nie może decydować, do którego użytkownika należy zapis.
- Zapytanie strony „Moje rezerwacje” jest zawsze ograniczone do `request.user`. Nie wolno ufać identyfikatorowi użytkownika przekazanemu w URL, formularzu ani query string.
- Użytkownik może przeglądać wyłącznie swoje rezerwacje.
- Użytkownik nie może anulować rezerwacji. Uprawniony administrator może zrobić to w Django Admin.
- Django Admin pozostaje dostępny wyłącznie dla administratora zgodnie z mechanizmami uprawnień Django.

### Uprawnienia personelu w Django Admin

„Administrator” z PRD to konto z `is_staff`. Dostęp do poszczególnych sekcji Django Admin (katalog, seanse, rezerwacje) wynika z uprawnień Django do modeli przyznanych temu kontu; personel bez uprawnień do danej sekcji nie widzi jej na indeksie, a bezpośrednie adresy zwracają `403`. Superuser ma pełny dostęp, ale na danych KinoManii podlega tym samym ograniczeniom domenowym (m.in. brak tworzenia i edycji rezerwacji, stały słownik gatunków). Tak działają zaakceptowane K05 i K06. Zwykły użytkownik bez `is_staff` nie wchodzi do Admina.

## 6. CSRF, sesje i komunikaty

- Każdy formularz HTML wysyłający `POST` zawiera `{% csrf_token %}`.
- Obsługę haseł, sesji i uwierzytelnienia delegujemy Django Auth.
- Szablony pokazują nawigację zależną od `user.is_authenticated`.
- Komunikaty o rejestracji, logowaniu, wylogowaniu i błędach formularzy mogą korzystać z Django Messages zgodnie z PRD.

## 7. Testy i kryteria akceptacji

Testy powinny potwierdzić:

- rejestrację poprawnych danych i obsługę błędów formularza;
- logowanie i wylogowanie przez Django Auth;
- poprawny powrót przez `next` oraz bezpieczne odrzucanie zewnętrznych adresów przekierowania;
- przekierowanie gościa z chronionych stron do logowania;
- wymaganie CSRF dla formularzy modyfikujących stan;
- przypisanie nowej rezerwacji do zalogowanego użytkownika po stronie serwera;
- izolację „Moich rezerwacji” — użytkownik nie odczytuje cudzych danych;
- brak możliwości anulowania przez zwykłego użytkownika;
- ograniczenie dostępu do Django Admin zgodnie z uprawnieniami.

## 8. Wyłączenia

Nie dodawać własnych tabel użytkowników, własnego mechanizmu przechowywania haseł, JWT dla stron HTML, endpointów auth w API ani możliwości anulowania rezerwacji przez użytkownika. Zmiana hasła pozostaje opcjonalna i nie jest warunkiem ukończenia MVP.
