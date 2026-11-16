from django.contrib import admin

from .models import Aktor, Film, Gatunek, Rezyser


class _RelacjaFilmuInline(admin.TabularInline):
    extra = 1


class ObsadaInline(_RelacjaFilmuInline):
    model = Film.aktorzy.through
    verbose_name = "aktor"
    verbose_name_plural = "obsada"


class RezyserzyInline(_RelacjaFilmuInline):
    model = Film.rezyserzy.through
    verbose_name = "reżyser"
    verbose_name_plural = "reżyserzy"


class GatunkiInline(_RelacjaFilmuInline):
    model = Film.gatunki.through
    verbose_name = "gatunek"
    verbose_name_plural = "gatunki"


@admin.register(Film)
class FilmAdmin(admin.ModelAdmin):
    list_display = ("tytul", "data_premiery", "czas_trwania")
    list_filter = ("gatunki", "data_premiery")
    search_fields = ("tytul",)
    # Relacje są edytowane w inline. Ten sam formularz nie pokazuje drugiego edytora.
    exclude = ("aktorzy", "rezyserzy", "gatunki")
    inlines = (ObsadaInline, RezyserzyInline, GatunkiInline)

    @admin.display(description="Czas trwania")
    def czas_trwania(self, film):
        return f"{film.czas_trwania_minut} min"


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
