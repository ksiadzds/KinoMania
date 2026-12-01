from django.db import migrations
from django.db.models import F


def grosze_to_zloty(apps, schema_editor):
    # Osobna migracja bez zmian schematu (PostgreSQL: wiersze i schemat tej samej
    # tabeli nie w jednej transakcji).
    Screening = apps.get_model('repertoire', 'Screening')
    Screening.objects.update(price=F('price') / 100)


def zloty_to_grosze(apps, schema_editor):
    Screening = apps.get_model('repertoire', 'Screening')
    Screening.objects.update(price=F('price') * 100)


class Migration(migrations.Migration):

    dependencies = [
        ('repertoire', '0009_price_decimal'),
    ]

    operations = [
        migrations.RunPython(grosze_to_zloty, zloty_to_grosze),
    ]
