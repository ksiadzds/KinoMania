import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("reservations", "0002_admin_labels"),
    ]

    operations = [
        # default działa tylko przy nakładaniu migracji na istniejące wiersze.
        # preserve_default=False usuwa go ze stanu modelu; nowe zapisy ustawia auto_now_add.
        migrations.AddField(
            model_name="rezerwacja",
            name="czas_utworzenia",
            field=models.DateTimeField(
                auto_now_add=True,
                default=django.utils.timezone.now,
                verbose_name="czas utworzenia",
            ),
            preserve_default=False,
        ),
    ]
