# KinoMania — instrukcje projektu

## Źródła decyzji — kolejność ważności

1. Finalny `.ai/KinoMania_PRD_MVP.md` — nadrzędne wymagania produktu.
2. Zatwierdzone decyzje użytkownika, w tym uzupełnienia kontraktu API.
3. Zatwierdzone plany w `.ai/` — uszczegóławiają realizację i nie mogą przeczyć PRD.
4. `.grok/rules/*.md` — przyjęte konwencje projektowe dla implementacji.

Przed edycją kodu przeczytaj PRD oraz plany właściwe dla bieżącego zadania. Czytaj tylko dokumenty potrzebne do danego przyrostu.

W razie niejasności lub sprzeczności wskaż konflikt, podaj źródła i poproś użytkownika o rozstrzygnięcie przed zmianą kodu.

## Katalog `.ai/`

| Plik | Rola |
|---|---|
| `KinoMania_PRD_MVP.md` | Wymagania produktu |
| `implementation-roadmap.md` | Przyrosty K00–K17 |
| `tech-stack.md` | Stack |
| `db-plan.md` | Modele i dane |
| `api-plan.md` | Kontrakt API |
| `ui-plan.md` | Interfejs HTML |
| `auth-spec.md` | Auth |
| `test-security-plan.md` | Testy i bezpieczeństwo |
| `screenings-list-implementation-plan.md` | Lista seansów |
| `screening-detail-implementation-plan.md` | Szczegół seansu |
| `grok-task.md` | Szablon zadania |
| `course-coverage-map.md` | Indeks tematów kursu, lekcji i stron do raportowania pokrycia |

## Graf i macierz zależności

[docs/implementation-dependencies.md](docs/implementation-dependencies.md) zawiera graf Mermaid, macierz zależności i gotowość przyrostów. Źródłem zależności jest roadmapa, a potwierdzeniem ukończenia changelog zaakceptowanych przyrostów.

Przy zmianie zakresu, zależności, identyfikatora lub statusu przyrostu zaktualizuj w tym samym PR roadmapę oraz graf, macierz, uzasadnienia i listę gotowych zadań. Po akceptacji i scaleniu przyrostu oznacz jego ukończenie i przelicz gotowość następców. W przeglądzie sprawdź zgodność identyfikatorów, kierunku strzałek, zależności koniecznych i pomocniczych oraz statusów we wszystkich reprezentacjach.

## Grok inspect

Grok automatycznie ładuje ten plik i `.grok/rules/*.md`. Katalogu `.ai/` nie wstrzykuje do kontekstu — otwieraj wskazane pliki narzędziem odczytu.

## Branching, merge i wersjonowanie

Każdy przyrost z roadmapy realizuj na osobnym branchu utworzonym z aktualnego `main`, np. `feat/K15-screenings-list`. Nie łącz na jednym branchu niezależnych przyrostów. Stosuj Conventional Commits.

Przed utworzeniem nowego brancha przedstaw jego proponowaną nazwę i bazę, zapytaj użytkownika o zgodę i poczekaj na odpowiedź. Nie twórz brancha bez tej zgody.

Po utworzeniu brancha, ale przed przełączeniem się na niego, zapytaj użytkownika osobno o zgodę i poczekaj na odpowiedź. Jeśli branch już istnieje, również zapytaj przed przełączeniem się na niego.

Przed scaleniem ukończ kryteria akceptacji przyrostu, uruchom właściwe testy i sprawdź diff. Scalaj branch do `main` dopiero po akceptacji całego przyrostu przez użytkownika.

Zaakceptowane kamienie milowe oznaczaj tagami Git w formacie SemVer. Podczas prac nad MVP używaj wersji `0.x.y`; `v1.0.0` oznacza zaakceptowane MVP. Twórz tag po scaleniu zaakceptowanych zmian i wypychaj go do `origin`.

## Pokrycie materiałami kursu

`.ai/course-coverage-map.md` jest indeksem do raportowania pokrycia kursu, a nie źródłem wymagań produktu ani decyzji architektonicznych. Nie zmienia kolejności źródeł decyzji podanej wyżej.

PDF-y lekcji 1–34 nie są częścią repozytorium. Nie proś o ich dodanie, nie szukaj ich i nie analizuj ich. Przy każdym przyroście otwieraj tylko wpisy mapy odnoszące się do bieżącego zadania.

Po implementacji i sprawdzeniu diffu raportuj wyłącznie technologie i mechanizmy faktycznie użyte w zmianach. Podaj lokalizację w kodzie, kategorię pokrycia oraz lekcję i stronę z mapy. Nie zgaduj odniesień. Kategoria C oznacza tylko zagadnienie, którego brak w materiałach został potwierdzony w mapie. Jeśli mapa nie zawiera wpisu pozwalającego to ustalić, oznacz pokrycie jako D — niepotwierdzone. Brak wpisu w mapie nie dowodzi, że temat nie występuje w kursie.

Po każdym przyroście dopisz wpis do `docs/course-coverage-changelog.md` zgodnie z szablonem. Nie opisuj tam elementów jedynie zaplanowanych. Nie wczytuj całego changeloga przy każdym zadaniu — dopisuj wpis dla bieżącego przyrostu i zaglądaj do wcześniejszych wpisów tylko wtedy, gdy są potrzebne.

## Changelog zaakceptowanych przyrostów

Po wyraźnej akceptacji przyrostu przez użytkownika zapisz jego końcowy stan w `docs/implementation-changelog.md`. Każdy przyrost ma jeden wpis. Jeśli wpis o tym ID już istnieje, uaktualnij go zamiast tworzyć duplikat. Zachowaj wcześniejsze wpisy.
