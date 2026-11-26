from django.db import migrations

# Numer sali -> pojemność.
POJEMNOSCI = {1: 55, 2: 70, 3: 64}


def przypisz_sale(apps, schema_editor):
    # Osobna migracja, bez zmian schematu: PostgreSQL nie pozwala zmieniać tabeli
    # w tej samej transakcji, w której zmieniono jej wiersze.
    Sala = apps.get_model("repertoire", "Sala")
    Seans = apps.get_model("repertoire", "Seans")
    for numer, pojemnosc in POJEMNOSCI.items():
        sala = Sala.objects.create(numer=numer, pojemnosc=pojemnosc)
        Seans.objects.filter(numer_sali=numer).update(sala=sala)


class Migration(migrations.Migration):

    dependencies = [
        ('repertoire', '0005_sala'),
    ]

    operations = [
        migrations.RunPython(przypisz_sale),
    ]
