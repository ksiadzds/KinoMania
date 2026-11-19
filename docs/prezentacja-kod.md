# KinoMania — kluczowe fragmenty kodu do prezentacji

Ściąga do pokazania kodu w edytorze. Kolejność odpowiada przepływowi prezentacji: wymagania z lekcji 28 → model danych → logika biznesowa → strony → panel → seeder → API → testy. Numery linii dotyczą brancha `refactor/drobne-uproszczenia`. Przy każdym punkcie jest: gdzie otworzyć, co pokazać i co powiedzieć.

Szacowany czas części „kod”: 12–15 minut. Punkty oznaczone ★ to minimum, jeśli czasu jest mniej (ok. 6 minut).

---

## 1. ★ Model danych — relacje z lekcji 28

**Pliki:** `catalog/models.py:54-98` (`Film`), `repertoire/models.py:8-63` (`Seans`), `reservations/models.py:6-59` (`Rezerwacja`).

**Pokaż:**
- `Film` ma trzy `ManyToManyField`: `aktorzy`, `rezyserzy`, `gatunki` (l. 72–89) — dokładnie ERD z L28 („Co przećwiczysz: złożone relacje ManyToMany”).
- `Seans.film` to `ForeignKey(..., on_delete=models.PROTECT)` (l. 15–20): filmu z seansami nie da się usunąć.
- `Rezerwacja` ma dwa `ForeignKey` z `CASCADE` — do seansu i do `settings.AUTH_USER_MODEL` (wbudowany użytkownik Django).
- `Seans.Meta.constraints` (l. 38–52): trzy `CheckConstraint` — pojemność ≥ 1, cena ≥ 0, sala ∈ {1, 2, 3}. Reguły pilnuje sama baza, nie tylko formularz.

```python
# repertoire/models.py
@property
def czas_zakonczenia(self):
    return koniec_pokazu(self.czas_rozpoczecia, self.film.czas_trwania_minut)
```

**Powiedz:** koniec seansu nie jest kolumną, tylko wyliczeniem — nie może rozjechać się z czasem trwania filmu. Cena jest w groszach (`cena_grosze`, `IntegerField`), żeby uniknąć błędów zaokrągleń; Admin przyjmuje złotówki i sam przelicza.

---

## 2. ★ Rezerwacja miejsc — transakcja i `select_for_update`

**Pliki:** `reservations/uslugi.py:10-63` (`zarezerwuj`), `repertoire/zajetosc.py:30-40` (`seans_i_zajetosc_po_blokadzie`).

**Pokaż:**

```python
# reservations/uslugi.py
_odrzuc_rozpoczety(seans)                      # szybka ścieżka bez blokady
with transaction.atomic():
    seans, zajete = seans_i_zajetosc_po_blokadzie(seans_id)
    _odrzuc_rozpoczety(seans)                  # mógł się zacząć w czasie czekania
    dostepne = seans.ilosc_miejsc - zajete
    if ilosc_miejsc > dostepne:
        raise ValidationError(..., code="brak_miejsc")
    rezerwacja.save()
```

```python
# repertoire/zajetosc.py
seans = Seans.objects.select_for_update().get(pk=seans_id)
return seans, policz_zajete_miejsca(seans.pk)
```

**Powiedz:** to „logika biznesowa — sprawdzanie dostępności miejsc” z L28. Dwie osoby klikające „Zarezerwuj” w tej samej chwili nie przekroczą pojemności: druga transakcja czeka na blokadę wiersza seansu i dopiero potem liczy zajęte miejsca. Zajętość to suma tylko rezerwacji `potwierdzona`.

**Pytanie z sali — „czemu nie wystarczy `transaction.atomic()`?”** Sama transakcja nie blokuje odczytu: obie mogłyby policzyć te same wolne miejsca. Blokadę daje `SELECT … FOR UPDATE`.

---

## 3. Harmonogram — kolizje sal i blokada doradcza

**Plik:** `repertoire/harmonogram.py:15-28` (`zablokuj_harmonogram`, `koniec_pokazu`), `:40-60` (`znajdz_kolizje`), `:63-94` (`sprawdz_seans`).

**Pokaż:**

```python
kursor.execute("SELECT pg_advisory_xact_lock(%s)", [KLUCZ_BLOKADY_HARMONOGRAMU])
```

```python
# znajdz_kolizje: przedziały półotwarte [start, koniec)
kandydaci = Seans.objects.select_related("film").filter(
    numer_sali=numer_sali, czas_rozpoczecia__lt=koniec
)
...
if koniec_pokazu(inny.czas_rozpoczecia, minuty_innego) > start:
    kolizje.append(...)
```

**Powiedz:** w jednej sali pokazy nie mogą się nakładać, ale koniec jednego może być początkiem drugiego. Pusta sala nie ma wiersza, który dałoby się zablokować, dlatego zapis harmonogramu bierze jedną blokadę doradczą PostgreSQL na czas transakcji. `koniec_pokazu` liczy w UTC, więc zmiana czasu letni/zimowy nie przesuwa końca seansu.

---

## 4. ★ Repertuar — filtrowanie QuerySet i brak N+1

**Pliki:** `repertoire/repertuar.py:51-82` (`seanse_repertuaru`), `:85-108` (`filmy_repertuaru`), `repertoire/zajetosc.py:7-16`, `repertoire/views.py:30-59`.

**Pokaż:**

```python
# repertoire/zajetosc.py — zajętość w jednym zapytaniu
Coalesce(Sum("rezerwacje__ilosc_miejsc",
             filter=Q(rezerwacje__status=Rezerwacja.Status.POTWIERDZONA)),
         Value(0), output_field=IntegerField())
```

```python
# repertoire/repertuar.py — jedna karta na film
Film.objects.filter(pk__in=identyfikatory)
    .annotate(najwczesniejszy=Min("seanse__czas_rozpoczecia", filter=Q(seanse__pk__in=klucze)))
    .order_by("najwczesniejszy", "pk")
    .prefetch_related(
        Prefetch("gatunki", ...),
        Prefetch("seanse", queryset=seanse..., to_attr="pasujace_seanse"),
    )
```

```python
# repertoire/views.py — formularz filtrów + paginacja
formularz = RepertuarFiltrForm(request.GET)
if formularz.is_valid():
    ...
    strona = _strona(Paginator(filmy_repertuaru(seanse), KART_NA_STRONE), request.GET.get("page"))
```

**Powiedz:** to „zaawansowane zapytania QuerySet do filtrowania repertuaru” z L28. Filtry (data, tytuł `icontains`, gatunek, dostępność, czas trwania) idą przez `forms.Form` z walidacją. Zajętość liczy baza (`annotate`), a seanse i gatunki dochodzą przez `prefetch_related` — liczba zapytań nie rośnie z liczbą filmów (problem N+1 z L18). Stałą liczbę zapytań sprawdzają test strony filmu (`assertNumQueries` w `catalog/test_views.py`) i test API `test_liczba_zapytan_nie_zalezy_od_liczby_relacji` w `repertoire/test_api_szczegoly.py`. Paginacja: 12 kart na stronę, filtry zostają w adresie.

---

## 5. ★ Konta i ochrona stron — Django Auth

**Pliki:** `accounts/urls.py` (`LoginView`, `LogoutView`), `accounts/views.py:18-50`, `reservations/views.py:61-95`, `templates/base.html:107-125`, `config/settings.py:182-183`.

**Pokaż:**

```python
# accounts/views.py — lista tylko własnych rezerwacji
@login_required
def moje_rezerwacje(request):
    rezerwacje = list(
        Rezerwacja.objects.filter(uzytkownik=request.user)
        .select_related("seans__film")
        .order_by("-czas_utworzenia", "-pk")
    )
```

```python
# reservations/views.py — cudze potwierdzenie = 404
rezerwacja = get_object_or_404(..., pk=pk, uzytkownik=request.user)
```

```html
<!-- templates/base.html -->
{% if user.is_authenticated %}
  <form method="post" action="{% url 'accounts:logout' %}">{% csrf_token %}
    <button type="submit">Wyloguj</button></form>
```

**Powiedz:** rejestracja to `UserCreationForm`, logowanie i wylogowanie to wbudowane `LoginView`/`LogoutView` (wzorzec z L24). `@login_required` przekierowuje gościa na logowanie z `next`, więc po zalogowaniu wraca do formularza rezerwacji. Izolacja danych jest po stronie zapytania (`uzytkownik=request.user`), nie tylko szablonu. Wylogowanie działa wyłącznie przez POST z CSRF (GET → 405).

---

## 6. ★ Panel administracyjny — wymagania z L28

**Pliki:** `catalog/admin.py:10-30` (inline'y), `:65-79` (`FilmAdmin`), `repertoire/admin.py:34-86` (`SeansAdminForm` z `clean`), `:113-148` (`SeansAdmin`), `reservations/admin.py:14-121` (`RezerwacjaAdmin`).

**Pokaż:**

```python
# catalog/admin.py
@admin.register(Film)
class FilmAdmin(admin.ModelAdmin):
    list_display = ("tytul", "data_premiery", "czas_trwania", "czy_archiwum")
    list_filter = ("gatunki", "data_premiery", "czy_archiwum")
    search_fields = ("tytul",)
    inlines = (ObsadaInline, RezyserzyInline, GatunkiInline)

    @admin.display(description="Czas trwania")
    def czas_trwania(self, film):
        return f"{film.czas_trwania_minut} min"
```

```python
# repertoire/admin.py — SeansAdminForm.clean
zablokuj_harmonogram()                          # kolizje sal
zajete = zajete_miejsca_po_blokadzie(self.instance.pk)   # ta sama blokada co rezerwacja
if pojemnosc < zajete:
    self.add_error("ilosc_miejsc", f"Nie można ustawić pojemności na {pojemnosc}. ...")
```

```python
# reservations/admin.py
def has_add_permission(self, request):
    return False
def get_urls(self):          # osobny adres „Anuluj” (POST)
    ...
```

**Powiedz:** wszystkie cztery wymagania L28 dla panelu: `search_fields`, `list_filter`, inline'y (obsada, reżyserzy, gatunki na stronie filmu) i własne metody w `list_display` (`@admin.display`). Ponad wymagania: walidacja pojemności pod tą samą blokadą co rezerwacja, kontrola kolizji sal i archiwum. W formularzu seansu filmy archiwalne są na końcu listy z dopiskiem „(archiwum)”, a seans pokazuje godzinę warszawską. Rezerwacji nie da się dodać, edytować ani usunąć — tylko anulować całą przyciskiem, a anulowany rekord zostaje.

---

## 7. Media — `ImageField` i walidacja plików

**Pliki:** `catalog/models.py:64-70`, `catalog/validators.py:23-55`, `catalog/templates/catalog/film.html` (grafika zastępcza).

**Pokaż:** `validate_catalog_image` — limit 5 MB, format JPEG/PNG, `Image.verify()` i pełne dekodowanie z Pillow.

**Powiedz:** wymaganie L28 „obsługa mediów: `ImageField`”. Plakat i zdjęcia są opcjonalne; gdy brak pliku, szablon i API pokazują wspólną grafikę zastępczą (`static/catalog/grafika-zastepcza.png`).

---

## 8. ★ Seeder — własna komenda `seed_db` z Fakerem

**Pliki:** `catalog/management/commands/seed_db.py:18-63`, `catalog/seed.py:484-557` (`wypelnij_baze`, `usun_dane_domenowe`, `zresetuj_baze`).

**Pokaż:**

```python
# seed_db.py
def add_arguments(self, parser):
    parser.add_argument("--reset", action="store_true", ...)
    parser.add_argument("--yes", action="store_true", ...)

def handle(self, *args, **options):
    if reset and not potwierdzenie:
        raise CommandError(KOMUNIKAT_BEZ_YES)
    statystyki = seed.zresetuj_baze() if reset else seed.wypelnij_baze()
```

```python
# seed.py — reset w jednej transakcji
with transaction.atomic():
    zablokuj_harmonogram()
    usuniete = usun_dane_domenowe()   # kolejność omija PROTECT na Seans.film
    stat = wypelnij_baze(teraz)
```

**Powiedz:** `BaseCommand` + `Faker("pl_PL")` jak w L22, ale ze stałym ziarnem, więc zestaw jest powtarzalny i idempotentny (drugie uruchomienie nic nie duplikuje). Dane są dobrane pod testy: 19 filmów (3 archiwalne), seanse w 3 salach na 5 dni, pokazy pełne i bezpłatne, druga strona repertuaru. Reset wymaga `--yes`, działa w transakcji i zostawia konta użytkowników.

---

## 9. API REST — DRF i dokumentacja OpenAPI

**Pliki:** `repertoire/api_views.py:45-88`, `repertoire/serializers.py:61-89`, `repertoire/api_bledy.py:27-60`, `config/settings.py:62-95`, `config/urls.py` (`/api/schema/`, `/api/docs/`).

**Pokaż:**

```python
# repertoire/serializers.py
class SeansListySerializer(serializers.Serializer):
    room_number = serializers.IntegerField(source="numer_sali")
    movie = FilmListySerializer(source="film")
    available_seats = serializers.SerializerMethodField()
    bookable = serializers.SerializerMethodField()

    def get_bookable(self, seans):
        return seans.czas_rozpoczecia > self.context["teraz"] and self.get_available_seats(seans) > 0
```

```python
# repertoire/api_bledy.py — jednolity format błędów
if isinstance(exc, (Http404, NotFound)):
    return Response(_tresc("not_found", KOMUNIKAT_NIE_ZNALEZIONO), status=404)
...
logger.exception("Nieobsłużony wyjątek API")       # szczegół tylko w logu
return Response(_tresc("internal_error", KOMUNIKAT_SERWERA), status=500)
```

### Swagger / OpenAPI (drf-spectacular)

**Pliki:** `config/settings.py:55,73,78-96`, `config/urls.py`, `repertoire/api_schema.py`, `repertoire/serializers.py:36-83`, `repertoire/api_views.py:46,77`.

**Pokaż (cztery miejsca, od ogółu do szczegółu):**

```python
# 1. config/settings.py — biblioteka generuje schemat z widoków i serializerów
INSTALLED_APPS = [..., "rest_framework", "drf_spectacular", ...]
REST_FRAMEWORK = {"DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema", ...}
SPECTACULAR_SETTINGS = {
    "TITLE": "KinoMania API", "VERSION": "1.0.0",
    "SCHEMA_PATH_PREFIX": "/api/v1",
    "PREPROCESSING_HOOKS": [..., "repertoire.api_schema.przygotuj_sciezki"],  # seans_id -> {id}
}
```

```python
# 2. config/urls.py — dwa adresy: surowy schemat i interfejs Swagger UI
path("api/schema/", SpectacularAPIView.as_view(), name="api_schema"),
path("api/docs/", SpectacularSwaggerView.as_view(url_name="api_schema"), name="api_docs"),
```

```python
# 3. repertoire/api_schema.py — opis operacji w jednym miejscu, widok tylko go używa
schemat_listy = extend_schema(
    operation_id="listScreenings", tags=["screenings"],
    parameters=PARAMETRY_LISTY,                    # date, search, genre, page ...
    responses={200: KopertaListySerializer, 400: BladInvalidQuerySerializer,
               405: ..., 500: ...},                # każdy z przykładem OpenApiExample
)

# repertoire/api_views.py
class ListaSeansow(WidokApiSeansow):
    @schemat_listy
    def get(self, request): ...
```

```python
# 4. repertoire/serializers.py — typ pola liczonego w metodzie
@extend_schema_field(OpenApiTypes.BOOL)
def get_bookable(self, seans): ...
```

**Powiedz:** Swagger nie jest pisany ręcznie. `drf-spectacular` czyta widoki i serializery, a my tylko uzupełniamy to, czego nie da się wywnioskować: parametry zapytania, kody błędów 400/404/405/500 z przykładami i typy pól `SerializerMethodField` (`extend_schema_field`). Opisy operacji siedzą w `api_schema.py`, więc widoki zostają czyste. Hook `przygotuj_sciezki` zmienia nazwę parametru ścieżki z `seans_id` na `id`, bo kontrakt OpenAPI używa `{id}`. Na żywo: `/api/schema/` (YAML/JSON) i `/api/docs/` → „Try it out”.

**Powiedz:** API nie jest wymagane w L28 dla KinoManii — to rozszerzenie na bazie L25 (DRF) i L28 (drf-spectacular). Tylko odczyt: lista z tymi samymi filtrami co strona i szczegóły seansu. Polskie nazwy w modelu, angielski kontrakt JSON przez `source=`. Błędy 400/404/405/500 mają jeden format `{"error": {"code", "message", "details"?}}`, a 500 nie zdradza szczegółów. Na żywo: `/api/docs/` → „Try it out”.

---

## 10. Testy

**Pliki:** `reservations/tests.py:993-1052` (`WspolbiezneRezerwacjeTests`), `catalog/test_seed.py`, `repertoire/test_api.py`.

**Pokaż:** `test_dwie_proby_o_ostatnie_miejsce` — dwa osobne połączenia z PostgreSQL walczą o ostatnie miejsce; test sprawdza w `pg_blocking_pids`, że druga transakcja naprawdę czeka, a potem dostaje `brak_miejsc`.

**Powiedz:** L28 wymaga „kilku podstawowych testów”; projekt ma 319 testów (`python manage.py test`, ok. 76 s), w tym `TestCase` dla modeli, widoków, Admina i seedera, `APIClient` dla API i `TransactionTestCase` dla współbieżności. Testy wymagają PostgreSQL, bo `select_for_update` i blokady doradcze nie istnieją w SQLite.

---

## Pytania, które mogą paść

| Pytanie | Krótka odpowiedź |
|---|---|
| Czemu strona 404 pokazuje listę adresów? | Tryb `DEBUG=True` w `.env` (lokalny rozwój). Przy `DEBUG=False` Django pokazuje standardowe 404. |
| Czemu pojemność nie jest przypisana do sali? | Decyzja z PRD: pojemność jest ustalana per seans, osobny model sal jest poza MVP. Numer sali to stała lista 1–3. |
| Czemu ceny w groszach? | Liczby całkowite nie mają błędów zaokrągleń; złotówki tylko w formularzu i widokach (`24,99 zł`, `Free`). |
| Po co blokady, skoro to mały projekt? | Wymóg PRD §6: równoczesne rezerwacje nie mogą przekroczyć pojemności. Test współbieżności to potwierdza. |
| Czemu formularz pokazuje dymek przeglądarki zamiast komunikatu? | Django dodaje `required` i `min=1` do `<input type="number">`. Przeglądarka waliduje pierwsza, ale decyduje serwer (formularz + `zarezerwuj`). |
| Co z refaktorem? | Etap P1: `python-dotenv` zamiast własnego parsera `.env`, jedna strefa czasu z `TIME_ZONE`, jedno wyliczenie końca seansu. Zachowanie bez zmian, 319/319. |
| Czemu `moje_rezerwacje` ma `@csrf_exempt`? | Żeby każda metoda inna niż GET/HEAD dawała 405 także przy wymuszonym CSRF. Widok nie przyjmuje POST, więc nie ma czego chronić. |
