from django.contrib import admin
from django.utils.html import format_html

from repertoire.models import Screening

from .models import Actor, Director, Film, Genre


# [TODO] Omówić: inline, czyli seanse filmu edytowane w tym samym widoku co film.
class ScreeningInline(admin.TabularInline):
    # Model, którego rekordy są edytowane w tym widoku.
    model = Screening
    # Liczba pustych wierszy do dodania nowego seansu.
    extra = 1


@admin.register(Actor)
class ActorAdmin(admin.ModelAdmin):
    list_display = ("full_name",)
    search_fields = ("full_name",)


@admin.register(Director)
class DirectorAdmin(admin.ModelAdmin):
    list_display = ("full_name",)
    search_fields = ("full_name",)


@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


# [TODO] Omówić: FilmAdmin, rozbudowany panel filmów (wyszukiwanie, filtry, inline,
# własna kolumna). Dekorator rejestruje model Film w panelu admina.
@admin.register(Film)
class FilmAdmin(admin.ModelAdmin):
    # Kolumny listy filmów; display_poster to własna metoda.
    list_display = (
        "title",
        "release_date",
        "duration_minutes",
        "is_archived",
        "display_poster",
    )
    # Pole wyszukiwania: tytuł oraz imiona aktorów i reżyserów z relacji (podwójne
    # podkreślenie).
    search_fields = ("title", "actors__full_name", "directors__full_name")
    # Filtry z boku listy: archiwum, gatunek i data premiery.
    list_filter = ("is_archived", "genres", "release_date")
    # Domyślne sortowanie po tytule.
    ordering = ("title",)
    # Pola wiele do wielu z wyszukiwarką zamiast długiej listy wyboru.
    autocomplete_fields = ("actors", "directors", "genres")
    # Seanse filmu edytowane na stronie filmu.
    inlines = [ScreeningInline]

    # Film z seansami nie da się usunąć (PROTECT), więc chowamy przycisk „Usuń”.
    def has_delete_permission(self, request, obj=None):
        # Film z seansami i tak nie da się usunąć (PROTECT), więc przycisk "Usuń"
        # nie jest pokazywany. Seanse usuwa się checkboxem "Usunąć?" i zapisem.
        # Dotyczy istniejącego filmu, który ma seanse.
        if obj is not None and obj.screenings.exists():
            # Bez uprawnienia do usunięcia.
            return False
        # W pozostałych przypadkach decydują zwykłe uprawnienia.
        return super().has_delete_permission(request, obj)

    # [TODO] Omówić: własna metoda w list_display, czyli pole ImageField pokazane w
    # panelu. Dekorator nadaje nagłówek kolumny.
    @admin.display(description="Plakat")
    def display_poster(self, obj):
        # Film ma plakat.
        if obj.poster:
            # format_html bezpiecznie wstawia adres obrazu do HTML (miniatura 150 px).
            return format_html('<img src="{}" width="150" />', obj.poster.url)
        # Bez plakatu pokazujemy tekst.
        return "Brak plakatu"
