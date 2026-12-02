from django.contrib import admin
from django.utils.html import format_html

from repertoire.models import Screening

from .models import Actor, Director, Film, Genre


# [TODO] Omówić: inline (seanse edytowane na stronie filmu)
class ScreeningInline(admin.TabularInline):
    model = Screening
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


# [TODO] Omówić: FilmAdmin (search_fields, list_filter, inlines)
@admin.register(Film)
class FilmAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "release_date",
        "duration_minutes",
        "is_archived",
        "display_poster",
    )
    search_fields = ("title", "actors__full_name", "directors__full_name")
    list_filter = ("is_archived", "genres", "release_date")
    ordering = ("title",)
    autocomplete_fields = ("actors", "directors", "genres")
    inlines = [ScreeningInline]

    def has_delete_permission(self, request, obj=None):
        # Film z seansami i tak nie da się usunąć (PROTECT), więc przycisk "Usuń"
        # nie jest pokazywany. Seanse usuwa się checkboxem "Usunąć?" i zapisem.
        # [ROZWIN] - opisz o co chodzi dokładniej w kodzie niej. komentarz wyzej jest niewystarczajacy
        if obj is not None and obj.screenings.exists():
            return False
        return super().has_delete_permission(request, obj)

    # [TODO] Omówić: display_poster (własna metoda w list_display, ImageField)
    @admin.display(description="Plakat")
    def display_poster(self, obj):
        if obj.poster:
            return format_html('<img src="{}" width="150" />', obj.poster.url)
        return "Brak plakatu"
