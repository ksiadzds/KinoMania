from django.db import migrations


def przerwij_gdy_sa_seanse(apps, schema_editor):
    # Osobna migracja, przed zmianą schematu. Przy istniejących seansach nic nie zapisuje.
    Seans = apps.get_model("repertoire", "Seans")
    if Seans.objects.exists():
        raise RuntimeError(
            "Tabela seansów nie jest pusta. Migracja numeru sali nie zmienia danych "
            "i nie przypisuje sal. Uzgodnij numery sal albo wyczyść lokalną bazę "
            "(db-plan §6), a potem ponów migrację."
        )


class Migration(migrations.Migration):

    dependencies = [
        ("repertoire", "0002_admin_labels"),
    ]

    operations = [
        migrations.RunPython(przerwij_gdy_sa_seanse, migrations.RunPython.noop),
    ]
