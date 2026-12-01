from django.db import migrations

NEW_VALUES = {'potwierdzona': 'confirmed', 'anulowana': 'cancelled'}


def to_english(apps, schema_editor):
    # Osobna migracja bez zmian schematu (PostgreSQL: wiersze i schemat tej samej
    # tabeli nie w jednej transakcji).
    Reservation = apps.get_model('reservations', 'Reservation')
    for old, new in NEW_VALUES.items():
        Reservation.objects.filter(status=old).update(status=new)


def to_polish(apps, schema_editor):
    Reservation = apps.get_model('reservations', 'Reservation')
    for old, new in NEW_VALUES.items():
        Reservation.objects.filter(status=new).update(status=old)


class Migration(migrations.Migration):

    dependencies = [
        ('reservations', '0004_english_names'),
    ]

    operations = [
        migrations.RunPython(to_english, to_polish),
    ]
