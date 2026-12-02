from django.db import migrations

# Numer sali -> pojemność. Sale tworzone na czystej bazie (osobna migracja
# danych, żeby nie mieszać zmian schematu i wierszy w jednej transakcji PostgreSQL).
POJEMNOSCI = {1: 55, 2: 70, 3: 64}


def utworz_sale(apps, schema_editor):
    Hall = apps.get_model("repertoire", "Hall")
    Hall.objects.bulk_create(
        [Hall(number=numer, capacity=pojemnosc) for numer, pojemnosc in POJEMNOSCI.items()]
    )


def usun_sale(apps, schema_editor):
    # Sala z seansami jest chroniona (PROTECT), więc cofnięcie przerwie się błędem.
    Hall = apps.get_model("repertoire", "Hall")
    Hall.objects.filter(number__in=POJEMNOSCI).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("repertoire", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(utworz_sale, usun_sale),
    ]
