from django.db import migrations

# Słownik gatunków tworzony na czystej bazie (osobna migracja danych,
# żeby nie mieszać zmian schematu i wierszy w jednej transakcji PostgreSQL).
NAZWY_GATUNKOW = (
    "Akcja",
    "Animacja",
    "Dokumentalny",
    "Dramat",
    "Familijny",
    "Fantasy",
    "Horror",
    "Komedia",
    "Kryminał",
    "Przygodowy",
    "Romans",
    "Science fiction",
    "Thriller",
)


def utworz_slownik(apps, schema_editor):
    Genre = apps.get_model("catalog", "Genre")
    Genre.objects.bulk_create([Genre(name=nazwa) for nazwa in NAZWY_GATUNKOW])


def usun_slownik(apps, schema_editor):
    Genre = apps.get_model("catalog", "Genre")
    przypisane = (
        Genre.objects.filter(name__in=NAZWY_GATUNKOW, films__isnull=False)
        .order_by("name")
        .distinct()
    )
    if przypisane.exists():
        nazwy = ", ".join(przypisane.values_list("name", flat=True))
        raise RuntimeError(
            "Nie można cofnąć słownika gatunków, ponieważ są przypisane do filmów: "
            f"{nazwy}."
        )
    Genre.objects.filter(name__in=NAZWY_GATUNKOW).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(utworz_slownik, usun_slownik),
    ]
