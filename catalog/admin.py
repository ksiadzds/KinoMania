from django.contrib import admin
from django.utils.html import format_html

from repertoire.models import Seans

from .models import Aktor, Film, Gatunek, Rezyser


class SeansInline(admin.TabularInline):
    model = Seans
    extra = 1


@admin.register(Aktor)
class AktorAdmin(admin.ModelAdmin):
    list_display = ("imie_nazwisko",)
    search_fields = ("imie_nazwisko",)


@admin.register(Rezyser)
class RezyserAdmin(admin.ModelAdmin):
    list_display = ("imie_nazwisko",)
    search_fields = ("imie_nazwisko",)


@admin.register(Gatunek)
class GatunekAdmin(admin.ModelAdmin):
    list_display = ("nazwa",)
    search_fields = ("nazwa",)


@admin.register(Film)
class FilmAdmin(admin.ModelAdmin):
    list_display = (
        "tytul",
        "data_premiery",
        "czas_trwania_minut",
        "czy_archiwum",
        "display_plakat",
    )
    search_fields = ("tytul", "aktorzy__imie_nazwisko", "rezyserzy__imie_nazwisko")
    list_filter = ("czy_archiwum", "gatunki", "data_premiery")
    ordering = ("tytul",)
    autocomplete_fields = ("aktorzy", "rezyserzy", "gatunki")
    inlines = [SeansInline]

    def has_delete_permission(self, request, obj=None):
        # Film z seansami i tak nie da się usunąć (PROTECT), więc przycisk "Usuń"
        # nie jest pokazywany. Seanse usuwa się checkboxem "Usunąć?" i zapisem.
        if obj is not None and obj.seanse.exists():
            return False
        return super().has_delete_permission(request, obj)

    @admin.display(description="Plakat")
    def display_plakat(self, obj):
        if obj.plakat:
            return format_html('<img src="{}" width="150" />', obj.plakat.url)
        return "Brak plakatu"
