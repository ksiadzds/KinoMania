import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('repertoire', '0008_english_names'),
        ('reservations', '0003_rezerwacja_czas_utworzenia'),
    ]

    operations = [
        # Stare ograniczenia znikają przed zmianą wartości statusu (następna migracja)
        # i wracają pod nowymi nazwami w migracji 0006.
        migrations.RemoveConstraint(
            model_name='rezerwacja',
            name='reservations_rezerwacja_ilosc_miejsc_gte_1',
        ),
        migrations.RemoveConstraint(
            model_name='rezerwacja',
            name='reservations_rezerwacja_status_dozwolony',
        ),
        migrations.RenameModel(old_name='Rezerwacja', new_name='Reservation'),
        migrations.RenameField(model_name='reservation', old_name='seans', new_name='screening'),
        migrations.RenameField(model_name='reservation', old_name='uzytkownik', new_name='user'),
        migrations.RenameField(model_name='reservation', old_name='ilosc_miejsc', new_name='seats_count'),
        migrations.RenameField(model_name='reservation', old_name='czas_utworzenia', new_name='created_at'),
        migrations.AlterField(
            model_name='reservation',
            name='screening',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='reservations', to='repertoire.screening', verbose_name='seans'),
        ),
        migrations.AlterField(
            model_name='reservation',
            name='user',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='reservations', to=settings.AUTH_USER_MODEL, verbose_name='użytkownik'),
        ),
        migrations.AlterField(
            model_name='reservation',
            name='status',
            field=models.CharField(choices=[('confirmed', 'Potwierdzona'), ('cancelled', 'Anulowana')], default='confirmed', max_length=12, verbose_name='status'),
        ),
    ]
